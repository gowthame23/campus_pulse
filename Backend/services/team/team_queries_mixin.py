from datetime import date
from typing import Any, Dict, Iterable, List, Optional

# Keep IN (...) lists well under SQLite's bound-parameter limit.
_IN_CHUNK = 500


def _chunks(values: List[Any]) -> Iterable[List[Any]]:
    for i in range(0, len(values), _IN_CHUNK):
        yield values[i : i + _IN_CHUNK]


def _group_pairs(conn, sql_template: str, ids: List[Any], extra=()) -> Dict[Any, List[Any]]:
    """Run `sql_template` (with one {in} placeholder, selecting key, value)
    for all ids in a few queries and group the values by key."""
    grouped: Dict[Any, List[Any]] = {}
    for chunk in _chunks(ids):
        sql = sql_template.format(in_=",".join("?" * len(chunk)))
        for row in conn.execute(sql, (*chunk, *extra)).fetchall():
            grouped.setdefault(row[0], []).append(row[1])
    return grouped


OPEN_JOB_STATUSES = ("Assigned", "In Progress", "Waiting for Parts")


def open_job_counts(conn, user_ids: List[str], statuses=OPEN_JOB_STATUSES) -> Dict[str, int]:
    """Open complaints assigned to each user, for many users in a few queries."""
    counts: Dict[str, int] = {}
    status_marks = ",".join("?" * len(statuses))
    for chunk in _chunks(list(user_ids)):
        rows = conn.execute(
            f"SELECT assigned_to, COUNT(*) FROM complaints "
            f"WHERE assigned_to IN ({','.join('?' * len(chunk))}) AND status IN ({status_marks}) "
            f"GROUP BY assigned_to",
            (*chunk, *statuses),
        ).fetchall()
        for row in rows:
            counts[row[0]] = row[1]
    return counts


class TeamQueriesMixin:
    def _attach_team_links(self, conn, teams: List[Dict[str, Any]]) -> None:
        """Set location_ids and member_ids on every team with 2 queries in
        total (instead of 2 per team)."""
        team_ids = [t["team_id"] for t in teams]
        locs = _group_pairs(
            conn,
            "SELECT team_id, location_id FROM team_locations WHERE team_id IN ({in_})",
            team_ids,
        )
        members = _group_pairs(
            conn,
            "SELECT team_id, user_id FROM team_members WHERE team_id IN ({in_})",
            team_ids,
        )
        for t in teams:
            t["location_ids"] = locs.get(t["team_id"], [])
            t["member_ids"] = members.get(t["team_id"], [])

    def get_team(self, team_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM teams WHERE team_id = ?", (team_id,)
            ).fetchone()
            if not row:
                return None
            t = dict(row)
            loc_rows = conn.execute(
                "SELECT location_id FROM team_locations WHERE team_id = ?", (team_id,)
            ).fetchall()
            t["location_ids"] = [r[0] for r in loc_rows]
            mem_rows = conn.execute(
                "SELECT user_id FROM team_members WHERE team_id = ?", (team_id,)
            ).fetchall()
            t["member_ids"] = [r[0] for r in mem_rows]

            today = date.today().isoformat()
            coord_id = t.get("coordinator_id")
            coord_leave_row = None
            coord_name = None
            if coord_id and self.auth_service:
                coord_user = self.auth_service.get_user(coord_id)
                if coord_user:
                    coord_name = coord_user.name
                coord_leave_row = conn.execute(
                    "SELECT to_date FROM user_leaves WHERE user_id = ? AND date(from_date) <= date(?) AND date(?) <= date(to_date) ORDER BY to_date DESC LIMIT 1",
                    (coord_id, today, today),
                ).fetchone()

            t["coordinator_name"] = coord_name
            t["coordinator_on_leave"] = bool(coord_leave_row)
            t["coordinator_leave_until"] = (
                coord_leave_row[0] if coord_leave_row else None
            )

            acting_coord = self.get_acting_coordinator(t)
            t["acting_coordinator_id"] = acting_coord.user_id if acting_coord else None
            t["acting_coordinator_name"] = acting_coord.name if acting_coord else None
            return t

    def get_team_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        if not name:
            return None
        with self._connect() as conn:
            row = conn.execute(
                "SELECT team_id FROM teams WHERE LOWER(name) = ? LIMIT 1",
                (name.strip().lower(),),
            ).fetchone()
            if row:
                return self.get_team(row[0])
        return None

    def list_teams(self, active_only: bool = True) -> List[Dict[str, Any]]:
        query = "SELECT * FROM teams WHERE 1=1"
        if active_only:
            query += " AND active = 1"
        query += " ORDER BY name ASC"

        today = date.today().isoformat()
        with self._connect() as conn:
            teams = [dict(r) for r in conn.execute(query).fetchall()]
            self._attach_team_links(conn, teams)

            # Latest end date of a leave covering today, per coordinator
            # (same as ORDER BY to_date DESC LIMIT 1 per coordinator).
            coord_ids = sorted({t["coordinator_id"] for t in teams if t.get("coordinator_id")})
            leave_until: Dict[str, str] = {}
            if coord_ids and self.auth_service:
                grouped = _group_pairs(
                    conn,
                    "SELECT user_id, MAX(to_date) FROM user_leaves "
                    "WHERE user_id IN ({in_}) AND date(from_date) <= date(?) AND date(?) <= date(to_date) "
                    "GROUP BY user_id",
                    coord_ids,
                    extra=(today, today),
                )
                leave_until = {uid: vals[0] for uid, vals in grouped.items()}

            for t in teams:
                coord_id = t.get("coordinator_id")
                coord_name = None
                until = None
                if coord_id and self.auth_service:
                    coord_user = self.auth_service.get_user(coord_id)
                    if coord_user:
                        coord_name = coord_user.name
                    until = leave_until.get(coord_id)

                t["coordinator_name"] = coord_name
                t["coordinator_on_leave"] = bool(until)
                t["coordinator_leave_until"] = until

                acting_coord = self.get_acting_coordinator(t)
                t["acting_coordinator_id"] = (
                    acting_coord.user_id if acting_coord else None
                )
                t["acting_coordinator_name"] = (
                    acting_coord.name if acting_coord else None
                )
            return teams

    def get_team_for_location_department(
        self, location_id: str, department_id: str
    ) -> Optional[Dict[str, Any]]:
        """Finds the single active team covering the given (location_id, department_id) pair."""
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT t.*
                FROM teams t
                JOIN team_locations tl ON t.team_id = tl.team_id
                WHERE t.department_id = ?
                  AND (tl.location_id = ? OR tl.location_id = 'ALL')
                  AND t.active = 1
                ORDER BY CASE WHEN tl.location_id = ? THEN 0 ELSE 1 END
                LIMIT 1
                """,
                (department_id, location_id, location_id),
            ).fetchone()
            if not row:
                return None
            team = dict(row)
            loc_rows = conn.execute(
                "SELECT location_id FROM team_locations WHERE team_id = ?",
                (team["team_id"],),
            ).fetchall()
            team["location_ids"] = [r[0] for r in loc_rows]
            mem_rows = conn.execute(
                "SELECT user_id FROM team_members WHERE team_id = ?", (team["team_id"],)
            ).fetchall()
            team["member_ids"] = [r[0] for r in mem_rows]
            return team

    def get_acting_coordinator(self, team: Dict[str, Any]) -> Optional[Any]:
        """Rule B4:
        = the coordinator, if active and NOT on leave in this department today
        otherwise = the backup, if set, active and NOT on leave in this department
        otherwise = None (handled by escalation in Part F)
        """
        if not team or not self.auth_service:
            return None

        today = date.today().isoformat()
        dept_id = team.get("department_id")
        coord_id = team.get("coordinator_id")
        if coord_id:
            coord_user = self.auth_service.get_user(coord_id)
            if (
                coord_user
                and coord_user.active
                and not self.is_user_on_leave(
                    coord_id, department_id=dept_id, check_date=today
                )
            ):
                return coord_user

        backup_id = team.get("backup_coordinator_id")
        if backup_id:
            backup_user = self.auth_service.get_user(backup_id)
            if (
                backup_user
                and backup_user.active
                and not self.is_user_on_leave(
                    backup_id, department_id=dept_id, check_date=today
                )
            ):
                return backup_user

        return None

    def is_user_in_team(self, team_id: str, user_id: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM team_members WHERE team_id = ? AND user_id = ?",
                (team_id, user_id),
            ).fetchone()
            return row is not None

    def get_user_teams(self, user_id: str) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT t.* FROM teams t
                JOIN team_members tm ON t.team_id = tm.team_id
                WHERE tm.user_id = ? AND t.active = 1
                """,
                (user_id,),
            ).fetchall()
            teams = [dict(r) for r in rows]
            self._attach_team_links(conn, teams)
            return teams

    def get_team_members_with_load(self, team_id: str) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            mem_rows = conn.execute(
                "SELECT user_id FROM team_members WHERE team_id = ?", (team_id,)
            ).fetchall()
            member_ids = [r[0] for r in mem_rows]
            # One query each for open jobs and leaves, not one per member.
            jobs = open_job_counts(conn, member_ids)
            leave_map = self.get_active_leave_department_map()

            result = []
            for mid in member_ids:
                u = self.auth_service.get_user(mid) if self.auth_service else None
                if (
                    not u
                    or not getattr(u, "active", True)
                    or getattr(u, "is_deleted", False)
                ):
                    continue
                # any current leave, whatever its department (= is_user_on_leave(mid))
                on_leave = bool(leave_map.get(mid))
                open_jobs = jobs.get(mid, 0)
                result.append(
                    {
                        "user_id": mid,
                        "name": getattr(u, "name", mid),
                        "email": getattr(u, "email", ""),
                        "role": getattr(u, "role", "employee"),
                        "department_id": getattr(u, "department_id", None),
                        "open_jobs": open_jobs,
                        "on_leave": on_leave,
                    }
                )
            return result

    def validate_coordinator_uniqueness(
        self,
        coordinator_id: Optional[str],
        backup_coordinator_id: Optional[str] = None,
        exclude_team_id: Optional[str] = None,
    ) -> None:
        """Rules:
        1. An employee CANNOT be both Coordinator 1 and Coordinator 2 within the SAME team.
        2. An employee CAN coordinate multiple departments/teams simultaneously.
        3. An employee may occupy Coordinator 1 in one department/team and Coordinator 2 in another.
        """
        if (
            coordinator_id
            and backup_coordinator_id
            and coordinator_id == backup_coordinator_id
        ):
            raise ValueError(
                "The same employee cannot be both Coordinator 1 and Coordinator 2 on the same team."
            )

    def get_coverage_gaps(self) -> Dict[str, Any]:
        """Returns:
        - departments with no coordinator or team (campus-wide)
        - teams with no backup (warning)
        - teams whose coordinator is deactivated
        - locations with no warden
        """
        with self._connect() as conn:
            # 1. Departments with no coordinator or team (campus-wide)
            depts = conn.execute(
                "SELECT department_id, name, coordinator_id FROM departments WHERE active = 1"
            ).fetchall()
            locs = conn.execute(
                "SELECT location_id, name, in_charge_id FROM locations WHERE active = 1"
            ).fetchall()

            # Active teams with an assigned coordinator
            active_team_depts = {
                t[0]
                for t in conn.execute(
                    "SELECT DISTINCT department_id FROM teams WHERE active = 1 AND coordinator_id IS NOT NULL"
                ).fetchall()
            }
            # Departments with directly assigned active Coordinator 1
            active_dept_coords = {
                d[0]
                for d in conn.execute(
                    """
                    SELECT d.department_id FROM departments d
                    JOIN users u ON d.coordinator_id = u.user_id
                    WHERE d.active = 1 AND u.active = 1 AND (u.is_deleted IS NULL OR u.is_deleted = 0)
                    """
                ).fetchall()
            }
            # Departments with active coordinator assignment mapping
            active_asgn_depts = {
                ca[0]
                for ca in conn.execute(
                    """
                    SELECT DISTINCT ca.department_id FROM coordinator_assignments ca
                    JOIN users u ON ca.coordinator_id = u.user_id
                    WHERE (ca.status IS NULL OR ca.status = 'Active')
                      AND u.active = 1 AND (u.is_deleted IS NULL OR u.is_deleted = 0)
                    """
                ).fetchall()
            }

            covered_depts = active_team_depts | active_dept_coords | active_asgn_depts

            missing_departments = []
            for d in depts:
                if d["department_id"] not in covered_depts:
                    missing_departments.append(
                        {
                            "department_id": d["department_id"],
                            "department_name": d["name"],
                            "location_id": "ALL",
                            "location_name": "Campus-wide",
                        }
                    )

            # 2. Teams with no backup
            no_backup_teams = []
            # 3. Teams whose coordinator is deactivated
            inactive_coord_teams = []
            all_teams = [dict(tr) for tr in conn.execute("SELECT * FROM teams WHERE active = 1").fetchall()]
            # Active flag of every team coordinator in one query (not one per team)
            coord_active = {
                uid: vals[0]
                for uid, vals in _group_pairs(
                    conn,
                    "SELECT user_id, active FROM users WHERE user_id IN ({in_})",
                    sorted({t["coordinator_id"] for t in all_teams if t.get("coordinator_id")}),
                ).items()
            }
            for t_dict in all_teams:
                if not t_dict.get("backup_coordinator_id"):
                    no_backup_teams.append(t_dict)
                coord_id = t_dict["coordinator_id"]
                if coord_id not in coord_active or coord_active[coord_id] == 0:
                    inactive_coord_teams.append(t_dict)

            # 4. Locations with no warden
            missing_wardens = []
            for l in locs:
                if (
                    not l["in_charge_id"]
                    and l["location_id"] != "LOC_OTHER"
                    and not (l["name"] or "").strip().lower().startswith("other")
                ):
                    missing_wardens.append(
                        {"location_id": l["location_id"], "location_name": l["name"]}
                    )

            return {
                "uncovered_departments": missing_departments,
                "uncovered_pairs": missing_departments,  # Retained for backwards compatibility
                "teams_without_backup": no_backup_teams,
                "teams_with_inactive_coordinator": inactive_coord_teams,
                "locations_without_warden": missing_wardens,
            }

    # Who can be picked as coordinator
    def get_eligible_coordinators(
        self, team_id: Optional[str] = None, position: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Returns employees and their eligibility for holding a coordinator role.
        An employee can coordinate multiple departments/teams simultaneously.
        Only within the same team, the same employee cannot be both Coordinator 1 and Coordinator 2.
        """
        with self._connect() as conn:
            active_teams = conn.execute(
                "SELECT team_id, name, department_id, coordinator_id, backup_coordinator_id FROM teams WHERE active = 1"
            ).fetchall()
            coord_map = {}
            for t in active_teams:
                for cid, pos in [
                    (t["coordinator_id"], "Coordinator 1"),
                    (t["backup_coordinator_id"], "Coordinator 2"),
                ]:
                    if cid:
                        if cid not in coord_map:
                            coord_map[cid] = []
                        coord_map[cid].append(
                            {
                                "team_id": t["team_id"],
                                "team_name": t["name"],
                                "position": pos,
                            }
                        )

            users_rows = conn.execute("""
                SELECT user_id, name, email, role, department_id, active 
                FROM users 
                WHERE role IN ('employee', 'coordinator') AND active = 1 AND (is_deleted = 0 OR is_deleted IS NULL)
                ORDER BY name ASC
            """).fetchall()

            target_team = (
                next((t for t in active_teams if t["team_id"] == team_id), None)
                if team_id
                else None
            )

            results = []
            for u in users_rows:
                uid = u["user_id"]
                holding_list = coord_map.get(uid, [])
                is_eligible = True
                ineligible_reason = None

                # Disallow selecting the same employee for both positions within this same team
                if target_team:
                    if (
                        position == "primary"
                        and target_team["backup_coordinator_id"] == uid
                    ):
                        is_eligible = False
                        ineligible_reason = (
                            "Already selected as Coordinator 2 on this team."
                        )
                    elif position == "backup" and target_team["coordinator_id"] == uid:
                        is_eligible = False
                        ineligible_reason = (
                            "Already selected as Coordinator 1 on this team."
                        )

                results.append(
                    {
                        "user_id": uid,
                        "name": u["name"],
                        "email": u["email"],
                        "role": u["role"],
                        "department_id": u["department_id"],
                        "is_eligible": is_eligible,
                        "ineligible_reason": ineligible_reason,
                        "current_position": holding_list[0]["position"]
                        if holding_list
                        else None,
                        "current_team_name": holding_list[0]["team_name"]
                        if holding_list
                        else None,
                        "assigned_teams": holding_list,
                    }
                )
            return results

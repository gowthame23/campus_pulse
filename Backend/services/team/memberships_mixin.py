from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from core.constants import ROLE_COORDINATOR

from .team_queries_mixin import open_job_counts



class TeamMembershipsMixin:
    def list_work_memberships(
        self,
        user_id: Optional[str] = None,
        location_id: Optional[str] = None,
        department_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        query = """
            SELECT 
                ewm.membership_id,
                ewm.user_id,
                u.name as user_name,
                u.email as user_email,
                ewm.department_id,
                d.name as department_name,
                ewm.location_id,
                l.name as location_name,
                l.location_type,
                ewm.created_at,
                ewm.created_by
            FROM employee_work_memberships ewm
            JOIN users u ON ewm.user_id = u.user_id
            JOIN departments d ON ewm.department_id = d.department_id
            JOIN locations l ON ewm.location_id = l.location_id
            WHERE 1=1
        """
        params = []
        if user_id:
            query += " AND ewm.user_id = ?"
            params.append(user_id)
        if location_id:
            query += " AND ewm.location_id = ?"
            params.append(location_id)
        if department_id:
            query += " AND ewm.department_id = ?"
            params.append(department_id)
        query += " ORDER BY u.name ASC, d.name ASC, l.name ASC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def assign_work_membership(
        self,
        user_id: str,
        department_id: str,
        location_id: str,
        created_by: str = "admin",
        caller_user: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """Assigns an employee to work in a specific (department, location) pair.
        Enforces App Manager location scoping. Synchronizes with team_members.
        """
        if caller_user and getattr(caller_user, "role", "").lower() == "app_manager":
            allowed_locs = [
                loc.location_id
                for loc in (
                    self.auth_service.get_app_manager_locations(caller_user.user_id)
                    if self.auth_service
                    else []
                )
            ]
            if location_id not in allowed_locs:
                raise PermissionError(
                    "App Managers can only assign memberships for locations within their assigned scope."
                )

        with self._connect() as conn:
            u = conn.execute(
                "SELECT user_id, name FROM users WHERE user_id = ? AND active = 1 AND (is_deleted = 0 OR is_deleted IS NULL)",
                (user_id,),
            ).fetchone()
            if not u:
                raise ValueError("Active employee user not found.")
            d = conn.execute(
                "SELECT department_id, name FROM departments WHERE department_id = ?",
                (department_id,),
            ).fetchone()
            if not d:
                raise ValueError("Department not found.")
            l = conn.execute(
                "SELECT location_id, name FROM locations WHERE location_id = ?",
                (location_id,),
            ).fetchone()
            if not l:
                raise ValueError("Location not found.")

            existing = conn.execute(
                "SELECT membership_id FROM employee_work_memberships WHERE user_id = ? AND department_id = ? AND location_id = ?",
                (user_id, department_id, location_id),
            ).fetchone()
            if existing:
                res = self.list_work_memberships(
                    user_id=user_id,
                    location_id=location_id,
                    department_id=department_id,
                )
                return res[0] if res else {"membership_id": existing["membership_id"]}

            membership_id = f"EWM_{uuid.uuid4().hex[:12]}"
            now_str = datetime.now().isoformat()
            conn.execute(
                """
                INSERT INTO employee_work_memberships (membership_id, user_id, department_id, location_id, created_at, created_by)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    membership_id,
                    user_id,
                    department_id,
                    location_id,
                    now_str,
                    created_by,
                ),
            )

            # Sync with active team covering this (dept, loc)
            team_row = conn.execute(
                """
                SELECT t.team_id
                FROM teams t
                JOIN team_locations tl ON t.team_id = tl.team_id
                WHERE t.department_id = ? AND (tl.location_id = ? OR tl.location_id = 'ALL') AND t.active = 1
                LIMIT 1
                """,
                (department_id, location_id),
            ).fetchone()
            if team_row:
                conn.execute(
                    "INSERT OR IGNORE INTO team_members (team_id, user_id) VALUES (?, ?)",
                    (team_row["team_id"], user_id),
                )

        res = self.list_work_memberships(
            user_id=user_id, location_id=location_id, department_id=department_id
        )
        return res[0] if res else {"membership_id": membership_id}

    def remove_work_membership(
        self, membership_id: str, caller_user: Optional[Any] = None
    ) -> bool:
        """Removes an employee's department-location work membership.
        Enforces App Manager location scoping. Synchronizes with team_members.
        """
        with self._connect() as conn:
            m_row = conn.execute(
                "SELECT membership_id, user_id, department_id, location_id FROM employee_work_memberships WHERE membership_id = ?",
                (membership_id,),
            ).fetchone()
            if not m_row:
                raise ValueError("Work membership not found.")

            m_dict = dict(m_row)
            user_id = m_dict["user_id"]
            dept_id = m_dict["department_id"]
            loc_id = m_dict["location_id"]

            if (
                caller_user
                and getattr(caller_user, "role", "").lower() == "app_manager"
            ):
                allowed_locs = [
                    loc.location_id
                    for loc in (
                        self.auth_service.get_app_manager_locations(caller_user.user_id)
                        if self.auth_service
                        else []
                    )
                ]
                if loc_id not in allowed_locs:
                    raise PermissionError(
                        "App Managers can only remove memberships for locations within their assigned scope."
                    )

            conn.execute(
                "DELETE FROM employee_work_memberships WHERE membership_id = ?",
                (membership_id,),
            )

            # Check if user has other memberships in any team covering (dept, loc)
            team_rows = conn.execute(
                """
                SELECT t.team_id, t.coordinator_id, t.backup_coordinator_id
                FROM teams t
                JOIN team_locations tl ON t.team_id = tl.team_id
                WHERE t.department_id = ? AND (tl.location_id = ? OR tl.location_id = 'ALL') AND t.active = 1
                """,
                (dept_id, loc_id),
            ).fetchall()

            for trow in team_rows:
                tid = trow["team_id"]
                if (
                    trow["coordinator_id"] == user_id
                    or trow["backup_coordinator_id"] == user_id
                ):
                    continue
                remaining = conn.execute(
                    """
                    SELECT 1 FROM employee_work_memberships ewm
                    JOIN team_locations tl ON ewm.location_id = tl.location_id
                    WHERE tl.team_id = ? AND ewm.department_id = ? AND ewm.user_id = ?
                    LIMIT 1
                    """,
                    (tid, dept_id, user_id),
                ).fetchone()
                if not remaining:
                    conn.execute(
                        "DELETE FROM team_members WHERE team_id = ? AND user_id = ?",
                        (tid, user_id),
                    )

        return True

    def get_member_ids_of_teams_run_by(self, coordinator_id: str) -> set:
        """User IDs on the active teams this coordinator runs (as coordinator or backup).

        Same rule as the coordinator check in SetupImportService.reset_worker_password.
        """
        member_ids = set()
        if not coordinator_id:
            return member_ids
        for team in self.list_teams() or []:
            if coordinator_id in (
                team.get("coordinator_id"),
                team.get("backup_coordinator_id"),
            ):
                member_ids.update(team.get("member_ids") or [])
        return member_ids

    def list_employees_overview(
        self, caller_user: Optional[Any] = None
    ) -> List[Dict[str, Any]]:
        """Returns all employees with their work memberships, coordinator assignments, open jobs, and leave status.

        Coordinators only get the members of the teams they run; every other caller gets everyone.
        """
        coordinator_member_ids = None
        if (getattr(caller_user, "role", "") or "").lower() == ROLE_COORDINATOR:
            coordinator_member_ids = self.get_member_ids_of_teams_run_by(
                getattr(caller_user, "user_id", "")
            )

        with self._connect() as conn:
            dept_coords = conn.execute(
                "SELECT department_id, name, coordinator_id, coordinator_2_id FROM departments WHERE active = 1"
            ).fetchall()
            coord_roles_map = {}
            for d in dept_coords:
                if d["coordinator_id"]:
                    cid = d["coordinator_id"]
                    if cid not in coord_roles_map:
                        coord_roles_map[cid] = []
                    coord_roles_map[cid].append(
                        {
                            "position": f"Coordinator 1 ({d['name']})",
                            "department_name": d["name"],
                            "department_id": d["department_id"],
                        }
                    )
                if d["coordinator_2_id"]:
                    cid = d["coordinator_2_id"]
                    if cid not in coord_roles_map:
                        coord_roles_map[cid] = []
                    coord_roles_map[cid].append(
                        {
                            "position": f"Coordinator 2 ({d['name']})",
                            "department_name": d["name"],
                            "department_id": d["department_id"],
                        }
                    )

            coord_asgns = conn.execute("""
                SELECT ca.coordinator_id, ca.department_id, d.name as department_name, ca.location_id, l.name as location_name
                FROM coordinator_assignments ca
                LEFT JOIN departments d ON ca.department_id = d.department_id
                LEFT JOIN locations l ON ca.location_id = l.location_id
                WHERE (ca.status IS NULL OR ca.status = 'Active')
            """).fetchall()
            for ca in coord_asgns:
                cid = ca["coordinator_id"]
                dept_n = ca["department_name"] or "Department"
                if cid not in coord_roles_map:
                    coord_roles_map[cid] = []
                # Check if already present
                if not any(
                    r["department_id"] == ca["department_id"]
                    for r in coord_roles_map[cid]
                ):
                    coord_roles_map[cid].append(
                        {
                            "position": f"Coordinator ({dept_n})",
                            "department_name": dept_n,
                            "location_name": ca["location_name"] or "Campus",
                            "department_id": ca["department_id"],
                        }
                    )

            users_rows = conn.execute("""
                SELECT user_id, name, email, phone_number as phone, role, department_id, active 
                FROM users 
                WHERE role IN ('employee', 'coordinator') AND active = 1 AND (is_deleted = 0 OR is_deleted IS NULL)
                ORDER BY name ASC
            """).fetchall()
            if coordinator_member_ids is not None:
                users_rows = [
                    u for u in users_rows if u["user_id"] in coordinator_member_ids
                ]

            m_rows = conn.execute("""
                SELECT 
                    ewm.membership_id,
                    ewm.user_id,
                    ewm.department_id,
                    d.name as department_name,
                    ewm.location_id,
                    l.name as location_name,
                    ewm.created_at
                FROM employee_work_memberships ewm
                JOIN departments d ON ewm.department_id = d.department_id
                JOIN locations l ON ewm.location_id = l.location_id
                ORDER BY d.name ASC, l.name ASC
            """).fetchall()

            user_memberships = {}
            for mr in m_rows:
                uid = mr["user_id"]
                if uid not in user_memberships:
                    user_memberships[uid] = []
                user_memberships[uid].append(dict(mr))

            # Open jobs and leaves for everyone in one query each, not per user.
            jobs = open_job_counts(conn, [u["user_id"] for u in users_rows])
            leave_map = self.get_active_leave_department_map()

            results = []
            for u in users_rows:
                uid = u["user_id"]
                coord_roles = coord_roles_map.get(uid, [])
                coord_pos = coord_roles[0] if coord_roles else None
                m_list = user_memberships.get(uid, [])

                open_jobs = jobs.get(uid, 0)
                # any current leave, whatever its department (= is_user_on_leave(uid))
                on_leave = bool(leave_map.get(uid))

                results.append(
                    {
                        "user_id": uid,
                        "name": u["name"],
                        "email": u["email"],
                        "phone": u["phone"],
                        "role": u["role"],
                        "department_id": u["department_id"],
                        "active": bool(u["active"]),
                        "coordinator_role": coord_pos,
                        "coordinator_roles": coord_roles,
                        "memberships": m_list,
                        "open_jobs": open_jobs,
                        "on_leave": on_leave,
                    }
                )

            return results

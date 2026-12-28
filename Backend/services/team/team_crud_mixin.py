from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid



class TeamCrudMixin:
    def create_team(
        self,
        name: str,
        department_id: str,
        coordinator_id: str,
        location_ids: List[str],
        backup_coordinator_id: Optional[str] = None,
        member_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Creates a new team in a single transaction, validating Rule C2:
        each (location, department) pair belongs to EXACTLY ONE active team.
        Also validates Global One-Coordinator-Position Rule.
        """
        if not name or not name.strip():
            raise ValueError("Team name is required.")
        if not department_id:
            raise ValueError("Department is required.")
        if not coordinator_id:
            raise ValueError("Coordinator is required.")
        if not location_ids:
            raise ValueError("At least one location must be assigned to the team.")

        # Global One-Coordinator-Position Rule validation
        self.validate_coordinator_uniqueness(
            coordinator_id, backup_coordinator_id, exclude_team_id=None
        )

        member_ids = list(member_ids or [])
        if coordinator_id not in member_ids:
            member_ids.append(coordinator_id)
        if backup_coordinator_id and backup_coordinator_id not in member_ids:
            member_ids.append(backup_coordinator_id)

        team_id = f"TEAM_{uuid.uuid4().hex[:8].upper()}"
        now_str = datetime.now().isoformat()

        with self._connect() as conn:
            # Rule C2: Check conflict for every (location, department)
            dept_row = conn.execute(
                "SELECT name FROM departments WHERE department_id = ?", (department_id,)
            ).fetchone()
            dept_name = dept_row["name"] if dept_row else department_id

            for loc_id in location_ids:
                conflict = conn.execute(
                    """
                    SELECT t.name
                    FROM teams t
                    JOIN team_locations tl ON t.team_id = tl.team_id
                    WHERE t.department_id = ?
                      AND tl.location_id = ?
                      AND t.active = 1
                    LIMIT 1
                    """,
                    (department_id, loc_id),
                ).fetchone()
                if conflict:
                    loc_row = conn.execute(
                        "SELECT name FROM locations WHERE location_id = ?", (loc_id,)
                    ).fetchone()
                    loc_name = loc_row["name"] if loc_row else loc_id
                    raise ValueError(
                        f"{loc_name} – {dept_name} already belongs to team {conflict['name']}."
                    )

            conn.execute(
                """
                INSERT INTO teams (team_id, name, department_id, coordinator_id, backup_coordinator_id, active, created_at)
                VALUES (?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    team_id,
                    name.strip(),
                    department_id,
                    coordinator_id,
                    backup_coordinator_id,
                    now_str,
                ),
            )
            for lid in location_ids:
                conn.execute(
                    "INSERT INTO team_locations (team_id, location_id) VALUES (?, ?)",
                    (team_id, lid),
                )
                conn.execute(
                    """
                    INSERT INTO location_departments (id, location_id, department_id, created_at, created_by, is_active)
                    VALUES (?, ?, ?, ?, 'system', 1)
                    ON CONFLICT(location_id, department_id) DO UPDATE SET is_active = 1
                    """,
                    (f"LD_{uuid.uuid4().hex[:12]}", lid, department_id, now_str),
                )
            for mid in member_ids:
                conn.execute(
                    "INSERT INTO team_members (team_id, user_id) VALUES (?, ?)",
                    (team_id, mid),
                )

        return self.get_team(team_id)

    def update_team(
        self,
        team_id: str,
        name: str,
        department_id: str,
        coordinator_id: str,
        location_ids: List[str],
        backup_coordinator_id: Optional[str] = None,
        member_ids: Optional[List[str]] = None,
        active: bool = True,
    ) -> Dict[str, Any]:
        """Updates team in a single transaction.
        Checks C2 pair uniqueness.
        Handles C5 (changing coordinator) and C6 (removing member).
        """
        old_team = self.get_team(team_id)
        if not old_team:
            raise ValueError("Team not found.")

        member_ids = list(member_ids or [])
        if coordinator_id not in member_ids:
            member_ids.append(coordinator_id)
        if backup_coordinator_id and backup_coordinator_id not in member_ids:
            member_ids.append(backup_coordinator_id)

        with self._connect() as conn:
            # Rule C2: Check conflict if active
            if active:
                self.validate_coordinator_uniqueness(
                    coordinator_id, backup_coordinator_id, exclude_team_id=team_id
                )
                dept_row = conn.execute(
                    "SELECT name FROM departments WHERE department_id = ?",
                    (department_id,),
                ).fetchone()
                dept_name = dept_row["name"] if dept_row else department_id
                for loc_id in location_ids:
                    conflict = conn.execute(
                        """
                        SELECT t.name
                        FROM teams t
                        JOIN team_locations tl ON t.team_id = tl.team_id
                        WHERE t.department_id = ?
                          AND tl.location_id = ?
                          AND t.active = 1
                          AND t.team_id != ?
                        LIMIT 1
                        """,
                        (department_id, loc_id, team_id),
                    ).fetchone()
                    if conflict:
                        loc_row = conn.execute(
                            "SELECT name FROM locations WHERE location_id = ?",
                            (loc_id,),
                        ).fetchone()
                        loc_name = loc_row["name"] if loc_row else loc_id
                        raise ValueError(
                            f"{loc_name} – {dept_name} already belongs to team {conflict['name']}."
                        )

            # Update team record
            conn.execute(
                """
                UPDATE teams
                SET name = ?, department_id = ?, coordinator_id = ?, backup_coordinator_id = ?, active = ?
                WHERE team_id = ?
                """,
                (
                    name.strip(),
                    department_id,
                    coordinator_id,
                    backup_coordinator_id,
                    1 if active else 0,
                    team_id,
                ),
            )

            # Rule C5: Changing coordinator -> complaints waiting to be assigned now show for the new coordinator
            old_coord = old_team.get("coordinator_id")
            if old_coord != coordinator_id:
                # Link unassigned complaints of this team
                conn.execute(
                    """
                    UPDATE complaints
                    SET team_id = ?
                    WHERE department_id = ?
                      AND location_id IN (SELECT location_id FROM team_locations WHERE team_id = ?)
                      AND status = 'Submitted'
                      AND (assigned_to IS NULL OR assigned_to = '')
                    """,
                    (team_id, department_id, team_id),
                )

            # Rule C6: Removing a member -> his open jobs get the flag "Assignee removed — reassign"
            old_members = set(old_team.get("member_ids") or [])
            new_members = set(member_ids)
            removed_members = old_members - new_members
            for rem_uid in removed_members:
                conn.execute(
                    """
                    UPDATE complaints
                    SET assignee_removed_flag = 1
                    WHERE team_id = ?
                      AND assigned_to = ?
                      AND status IN ('Assigned', 'In Progress', 'Waiting for Parts')
                    """,
                    (team_id, rem_uid),
                )

            # Update locations
            conn.execute("DELETE FROM team_locations WHERE team_id = ?", (team_id,))
            for lid in location_ids:
                conn.execute(
                    "INSERT INTO team_locations (team_id, location_id) VALUES (?, ?)",
                    (team_id, lid),
                )

            # Update members
            conn.execute("DELETE FROM team_members WHERE team_id = ?", (team_id,))
            for mid in member_ids:
                conn.execute(
                    "INSERT INTO team_members (team_id, user_id) VALUES (?, ?)",
                    (team_id, mid),
                )

        return self.get_team(team_id)

    def delete_team(self, team_id: str) -> bool:
        with self._connect() as conn:
            conn.execute("UPDATE teams SET active = 0 WHERE team_id = ?", (team_id,))
        return True

from datetime import datetime, date
from typing import Any, Dict, List, Optional
import uuid

from core.constants import (
    ROLE_ADMINISTRATOR,
    ROLE_APP_MANAGER,
    ROLE_WARDEN,
)


class TeamLeavesMixin:
    def is_user_on_leave(
        self,
        user_id: str,
        department_id: Optional[str] = None,
        check_date: Optional[str] = None,
    ) -> bool:
        """Returns True if user_id is on an active leave on check_date (default: today).
        If department_id is supplied, checks for leaves specifically for that department
        or general (campus-wide) leaves.
        """
        if not user_id:
            return False
        if not check_date:
            check_date = date.today().isoformat()
        with self._connect() as conn:
            if department_id:
                row = conn.execute(
                    """
                    SELECT 1 FROM user_leaves
                    WHERE user_id = ?
                      AND date(from_date) <= date(?)
                      AND date(?) <= date(to_date)
                      AND (department_id IS NULL OR department_id = '' OR department_id = 'ALL' OR department_id = ?)
                    LIMIT 1
                    """,
                    (user_id, check_date, check_date, department_id),
                ).fetchone()
            else:
                row = conn.execute(
                    """
                    SELECT 1 FROM user_leaves
                    WHERE user_id = ?
                      AND date(from_date) <= date(?)
                      AND date(?) <= date(to_date)
                    LIMIT 1
                    """,
                    (user_id, check_date, check_date),
                ).fetchone()
            return row is not None

    def get_active_leave_department_map(
        self, check_date: Optional[str] = None
    ) -> Dict[str, List[Optional[str]]]:
        """Bulk equivalent of is_user_on_leave(): returns {user_id: [department_id_or_None, ...]}
        for every currently active leave in one query, so callers formatting many rows
        (e.g. the complaints list endpoint) can check leave status in memory instead of
        issuing one is_user_on_leave() DB round-trip per row.
        """
        if not check_date:
            check_date = date.today().isoformat()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT user_id, department_id FROM user_leaves
                WHERE date(from_date) <= date(?) AND date(?) <= date(to_date)
                """,
                (check_date, check_date),
            ).fetchall()
        leave_map: Dict[str, List[Optional[str]]] = {}
        for r in rows:
            leave_map.setdefault(r["user_id"], []).append(r["department_id"])
        return leave_map

    @staticmethod
    def is_user_on_leave_cached(
        leave_map: Dict[str, List[Optional[str]]],
        user_id: Optional[str],
        department_id: Optional[str] = None,
    ) -> bool:
        """In-memory equivalent of is_user_on_leave() against a map from
        get_active_leave_department_map(). Same matching rules: a leave with no
        department_id (or '' / 'ALL') covers every department; otherwise it must
        match department_id exactly.
        """
        if not user_id:
            return False
        depts = leave_map.get(user_id)
        if not depts:
            return False
        for d in depts:
            if not d or d == "ALL":
                return True
            if department_id and d == department_id:
                return True
        return False

    def get_user_leaves(
        self, user_id: Optional[str] = None, active_only: bool = False
    ) -> List[Dict[str, Any]]:
        today = date.today().isoformat()
        query = "SELECT * FROM user_leaves WHERE 1=1"
        params = []
        if user_id:
            query += " AND user_id = ?"
            params.append(user_id)
        if active_only:
            query += " AND date(from_date) <= date(?) AND date(?) <= date(to_date)"
            params.extend([today, today])
        query += " ORDER BY from_date DESC"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    def set_leave(
        self,
        user_id: str,
        from_date: str,
        to_date: str,
        reason: Optional[str] = None,
        set_by: str = "system",
        caller_user: Optional[Any] = None,
        department_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Sets a leave record for user_id.
        Who can set: self, App Manager, Admin, or warden for members at their locations.
        Can optionally be scoped to a specific department_id.
        """
        # Authorization check
        if caller_user:
            is_self = caller_user.user_id == user_id
            c_role = (caller_user.role or "").lower()
            is_admin_mgr = c_role in (
                ROLE_ADMINISTRATOR,
                ROLE_APP_MANAGER,
                "administrator",
                "app_manager",
                "admin",
            )
            is_warden = c_role in (ROLE_WARDEN, "warden", "location_in_charge")
            if not (is_self or is_admin_mgr or is_warden):
                raise PermissionError(
                    "You are not authorized to set leave for this user."
                )

            if is_warden and not is_self:
                warden_locs = set()
                if getattr(caller_user, "location_id", None):
                    warden_locs.add(caller_user.location_id)
                assigned = getattr(caller_user, "assigned_locations", None)
                if isinstance(assigned, list):
                    warden_locs.update(assigned)
                elif isinstance(assigned, str):
                    try:
                        import json

                        parsed = json.loads(assigned)
                        if isinstance(parsed, list):
                            warden_locs.update(parsed)
                    except Exception:
                        if assigned:
                            warden_locs.add(assigned)

                with self._connect() as conn:
                    w_rows = conn.execute(
                        "SELECT location_id FROM locations WHERE in_charge_id = ?",
                        (caller_user.user_id,),
                    ).fetchall()
                    for wr in w_rows:
                        warden_locs.add(wr[0])

                    t_locs = conn.execute(
                        """
                        SELECT DISTINCT tl.location_id
                        FROM team_locations tl
                        JOIN teams t ON t.team_id = tl.team_id
                        WHERE (t.coordinator_id = ? OR t.backup_coordinator_id = ? OR t.team_id IN (
                            SELECT team_id FROM team_members WHERE user_id = ?
                        ))
                    """,
                        (user_id, user_id, user_id),
                    ).fetchall()
                    target_locs = {r[0] for r in t_locs}

                    ca_locs = conn.execute(
                        "SELECT DISTINCT location_id FROM coordinator_assignments WHERE coordinator_id = ? AND (status IS NULL OR status = 'Active')",
                        (user_id,),
                    ).fetchall()
                    target_locs.update(r[0] for r in ca_locs)

                    u_row = conn.execute(
                        "SELECT location_id FROM users WHERE user_id = ?", (user_id,)
                    ).fetchone()
                    if u_row and u_row[0]:
                        target_locs.add(u_row[0])
                    sp_row = conn.execute(
                        "SELECT assigned_locations FROM staff_profiles WHERE user_id = ?",
                        (user_id,),
                    ).fetchone()
                    if sp_row and sp_row[0]:
                        try:
                            import json

                            p_locs = json.loads(sp_row[0])
                            if isinstance(p_locs, list):
                                target_locs.update(p_locs)
                        except Exception:
                            target_locs.add(sp_row[0])

                user_covers_warden_loc = bool(target_locs & warden_locs) or (
                    "ALL" in target_locs and bool(warden_locs)
                )
                if not user_covers_warden_loc:
                    raise PermissionError(
                        "Wardens can only set leave for members covering their assigned locations."
                    )

        leave_id = f"LV_{uuid.uuid4().hex[:8].upper()}"
        now_str = datetime.now().isoformat()

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_leaves (leave_id, user_id, from_date, to_date, reason, set_by, created_at, department_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    leave_id,
                    user_id,
                    from_date,
                    to_date,
                    reason or "",
                    set_by,
                    now_str,
                    department_id or None,
                ),
            )
            # Flag open jobs of this user as assignee on leave only if leave is active today
            today_iso = date.today().isoformat()
            if from_date <= today_iso <= to_date:
                if department_id and department_id != "ALL":
                    conn.execute(
                        """
                        UPDATE complaints
                        SET assignee_on_leave_flag = 1
                        WHERE assigned_to = ?
                          AND department_id = ?
                          AND status IN ('Assigned', 'In Progress', 'Going On', 'Waiting for Parts')
                        """,
                        (user_id, department_id),
                    )
                else:
                    conn.execute(
                        """
                        UPDATE complaints
                        SET assignee_on_leave_flag = 1
                        WHERE assigned_to = ?
                          AND status IN ('Assigned', 'In Progress', 'Going On', 'Waiting for Parts')
                        """,
                        (user_id,),
                    )

        # Notify backup coordinator if this user is a coordinator of any matching team
        user_obj = self.auth_service.get_user(user_id) if self.auth_service else None
        user_name = user_obj.name if user_obj else user_id
        teams = self.list_teams(active_only=True)
        for t in teams:
            team_dept = t.get("department_id")
            dept_matches = (not department_id) or (department_id in ("ALL", team_dept))
            if (
                dept_matches
                and t["coordinator_id"] == user_id
                and t.get("backup_coordinator_id")
            ):
                backup_id = t["backup_coordinator_id"]
                if self.notification_service:
                    self.notification_service.notify(
                        backup_id,
                        f"Coordinator {user_name} is on leave from {from_date} to {to_date}. You are acting coordinator for {t['name']}.",
                        title="Acting Coordinator Coverage",
                    )

        return {
            "leave_id": leave_id,
            "user_id": user_id,
            "from_date": from_date,
            "to_date": to_date,
            "reason": reason,
            "set_by": set_by,
            "created_at": now_str,
        }

    def cancel_leave(self, leave_id: str, caller_user: Optional[Any] = None) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM user_leaves WHERE leave_id = ?", (leave_id,)
            ).fetchone()
            if not row:
                raise ValueError("Leave record not found.")
            l_dict = dict(row)
            if caller_user:
                is_self = caller_user.user_id == l_dict["user_id"]
                c_role = (caller_user.role or "").lower()
                is_admin_mgr = c_role in (ROLE_ADMINISTRATOR, ROLE_APP_MANAGER)
                if not (is_self or is_admin_mgr):
                    raise PermissionError(
                        "You are not authorized to cancel this leave."
                    )

            conn.execute("DELETE FROM user_leaves WHERE leave_id = ?", (leave_id,))
            # Reset leave flags on complaints if user has no other active leaves
            user_id = l_dict["user_id"]
            today = date.today().isoformat()
            rem = conn.execute(
                """
                SELECT 1 FROM user_leaves
                WHERE user_id = ?
                  AND date(from_date) <= date(?)
                  AND date(?) <= date(to_date)
                LIMIT 1
                """,
                (user_id, today, today),
            ).fetchone()
            if not rem:
                conn.execute(
                    """
                    UPDATE complaints
                    SET assignee_on_leave_flag = 0
                    WHERE assigned_to = ?
                    """,
                    (user_id,),
                )
        return True

    def sync_expired_leaves(self):
        """Clears assignee_on_leave_flag on complaints whose assignees are no longer on active leave."""
        today_iso = date.today().isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE complaints
                SET assignee_on_leave_flag = 0
                WHERE assignee_on_leave_flag = 1
                  AND (
                      assigned_to IS NULL
                      OR assigned_to NOT IN (
                          SELECT user_id FROM user_leaves
                          WHERE date(from_date) <= date(?)
                            AND date(?) <= date(to_date)
                      )
                  )
            """,
                (today_iso, today_iso),
            )

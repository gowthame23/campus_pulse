from utils.helper import generate_id, now_string

from utils.logger import get_logger


logger = get_logger(__name__)


class AuthCoordinatorCrudMixin:
    def list_coordinator_assignments(
        self, coordinator_id=None, location_id=None, department_id=None
    ):

        search_ids = []

        if coordinator_id:
            search_ids.append(coordinator_id)

            resolved = self.get_user(coordinator_id)

            if resolved and resolved.user_id not in search_ids:
                search_ids.append(resolved.user_id)

        with self._connect() as conn:
            query = "SELECT * FROM coordinator_assignments WHERE (status IS NULL OR status = 'Active')"

            params = []

            if search_ids:
                placeholders = ",".join("?" for _ in search_ids)

                query += f" AND coordinator_id IN ({placeholders})"

                params.extend(search_ids)

            if location_id:
                query += " AND (location_id = ? OR location_id IN (SELECT location_id FROM locations WHERE location_type = ?))"

                params.extend([location_id, location_id])

            if department_id:
                query += " AND (department_id = ? OR department_id IN (SELECT department_id FROM departments WHERE name = ?))"

                params.extend([department_id, department_id])

            rows = conn.execute(query, params).fetchall()

            results = [dict(r) for r in rows]

        # Check fallback user single department/location fields for legacy compatibility

        if coordinator_id and not results:
            user = self.get_user(coordinator_id)

            if user and (user.role or "").lower() == "coordinator":
                u_dept = getattr(user, "department_id", None)

                u_loc = getattr(user, "location_id", None)

                if u_dept and u_loc:
                    results.append(
                        {
                            "assignment_id": f"LEGACY_{user.user_id}",
                            "coordinator_id": user.user_id,
                            "department_id": u_dept,
                            "location_id": u_loc,
                            "assigned_at": getattr(user, "created_at", now_string()),
                            "assigned_by": "legacy",
                            "status": "Active",
                        }
                    )

        return results

    def assign_coordinator(
        self,
        coordinator_id,
        location_id=None,
        department_id=None,
        assigned_by="system",
        confirm_replacement=False,
    ):

        user = self.get_user(coordinator_id)

        if not user:
            raise ValueError("Coordinator user not found.")

        if (user.role or "").lower() not in ("coordinator", "employee"):
            raise ValueError("User must have coordinator or employee role.")

        loc_target = (
            location_id
            if (location_id and location_id.strip() and location_id != "unassigned")
            else "ALL"
        )

        loc = self.get_location(loc_target) if loc_target != "ALL" else None

        loc_name = loc.name if loc else loc_target

        dept = self.get_department(department_id) if department_id else None

        dept_name = dept.name if dept else (department_id or "General")

        # Only one coordinator per location + department

        existing = self.list_coordinator_assignments(
            location_id=loc_target, department_id=department_id
        )

        for ex in existing:
            if ex["coordinator_id"] != coordinator_id:
                if confirm_replacement:
                    with self._connect() as conn:
                        conn.execute(
                            "UPDATE coordinator_assignments SET status = 'Inactive' WHERE assignment_id = ? OR (location_id = ? AND department_id = ?)",
                            (ex.get("assignment_id"), loc_target, department_id),
                        )

                        conn.commit()

                else:
                    other_user = self.get_user(ex["coordinator_id"])

                    other_name = other_user.name if other_user else ex["coordinator_id"]

                    raise ValueError(
                        f"The combination '{loc_name} -> {dept_name}' is already assigned to {other_name}. "
                        "Unassign or replace the existing assignment first."
                    )

            elif ex["coordinator_id"] == coordinator_id:
                return ex

        asgn_id = generate_id("ASGN")

        now_str = now_string()

        with self._connect() as conn:
            conn.execute(
                """

                INSERT INTO coordinator_assignments (assignment_id, coordinator_id, department_id, location_id, assigned_at, assigned_by, status)

                VALUES (?, ?, ?, ?, ?, ?, 'Active')

                """,
                (
                    asgn_id,
                    coordinator_id,
                    department_id,
                    loc_target,
                    now_str,
                    assigned_by,
                ),
            )

        if dept:
            dept.coordinator_id = coordinator_id

            self.save_department(dept)

        return {
            "assignment_id": asgn_id,
            "coordinator_id": coordinator_id,
            "department_id": department_id,
            "location_id": loc_target,
            "assigned_at": now_str,
            "assigned_by": assigned_by,
            "status": "Active",
        }

    def remove_coordinator_assignment(self, assignment_id):

        with self._connect() as conn:
            conn.execute(
                "DELETE FROM coordinator_assignments WHERE assignment_id = ?",
                (assignment_id,),
            )

        return True

    def set_coordinator_assignments(
        self, coordinator_id, assignments, assigned_by="system"
    ):

        user = self.get_user(coordinator_id)

        if not user:
            raise ValueError("Coordinator user not found.")

        if (user.role or "").lower() not in ("coordinator", "employee"):
            raise ValueError("User must have coordinator or employee role.")

        now_str = now_string()

        with self._connect() as conn:
            conn.execute(
                "UPDATE coordinator_assignments SET status = 'Inactive' WHERE coordinator_id = ?",
                (coordinator_id,),
            )

            inserted = []

            for item in assignments:
                loc_id = item.get("location_id") or "ALL"

                dept_id = item.get("department_id")

                if not dept_id:
                    continue

                asgn_id = generate_id("ASGN")

                conn.execute(
                    """

                    INSERT INTO coordinator_assignments (assignment_id, coordinator_id, department_id, location_id, assigned_at, assigned_by, status)

                    VALUES (?, ?, ?, ?, ?, ?, 'Active')

                    ON CONFLICT(coordinator_id, location_id, department_id) DO UPDATE SET

                        status = 'Active',

                        assigned_at = excluded.assigned_at,

                        assigned_by = excluded.assigned_by

                    """,
                    (asgn_id, coordinator_id, dept_id, loc_id, now_str, assigned_by),
                )

                inserted.append(
                    {
                        "assignment_id": asgn_id,
                        "coordinator_id": coordinator_id,
                        "department_id": dept_id,
                        "location_id": loc_id,
                        "assigned_at": now_str,
                        "assigned_by": assigned_by,
                        "status": "Active",
                    }
                )

            conn.commit()

            return inserted

    def get_coverage_gaps(self):

        all_locs = [
            l
            for l in self.list_locations()
            if getattr(l, "active", True) and not getattr(l, "archived", False)
        ]

        all_depts = [
            d
            for d in self.list_departments()
            if getattr(d, "active", True) and not getattr(d, "archived", False)
        ]

        with self._connect() as conn:
            rows = conn.execute(
                """

                SELECT DISTINCT ca.location_id, ca.department_id

                FROM coordinator_assignments ca

                JOIN users u ON ca.coordinator_id = u.user_id

                WHERE (ca.status IS NULL OR ca.status = 'Active')

                  AND u.active = 1 AND (u.is_deleted IS NULL OR u.is_deleted = 0)

                  AND (u.status IS NULL OR u.status = 'Active')

                """
            ).fetchall()

            all_loc_depts = set()

            for r in rows:
                dept_id = r["department_id"]

                all_loc_depts.add(dept_id)

            # Also check direct coordinator_id on departments

            dept_rows = conn.execute(
                """

                SELECT d.department_id FROM departments d

                JOIN users u ON d.coordinator_id = u.user_id

                WHERE d.active = 1 AND u.active = 1 AND (u.is_deleted IS NULL OR u.is_deleted = 0)

                """
            ).fetchall()

            for dr in dept_rows:
                all_loc_depts.add(dr["department_id"])

            # Also check teams

            team_rows = conn.execute(
                """

                SELECT DISTINCT t.department_id FROM teams t

                JOIN users u ON t.coordinator_id = u.user_id

                WHERE t.active = 1 AND u.active = 1 AND (u.is_deleted IS NULL OR u.is_deleted = 0)

                """
            ).fetchall()

            for tr in team_rows:
                all_loc_depts.add(tr["department_id"])

        unassigned_departments = []

        for dept in all_depts:
            if dept.department_id not in all_loc_depts:
                unassigned_departments.append(
                    {
                        "department_id": dept.department_id,
                        "department_name": dept.name,
                        "location_id": "ALL",
                        "location_name": "Campus-wide",
                    }
                )

        unassigned_warden_locations = []

        for loc in all_locs:
            warden_id = getattr(loc, "in_charge_id", None)

            warden_user = self.get_user(warden_id) if warden_id else None

            if (
                not warden_user
                or not warden_user.active
                or getattr(warden_user, "is_deleted", False)
                or getattr(warden_user, "status", "Active") != "Active"
            ):
                unassigned_warden_locations.append(
                    {
                        "location_id": loc.location_id,
                        "location_name": loc.name,
                        "in_charge_id": warden_id,
                    }
                )

        return {
            "unassigned_departments": unassigned_departments,
            "unassigned_pairs": unassigned_departments,
            "unassigned_warden_locations": unassigned_warden_locations,
        }

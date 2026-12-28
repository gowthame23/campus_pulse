from utils.logger import get_logger


logger = get_logger(__name__)


class AuthCoordinatorLookupMixin:
    def is_coordinator_assigned(self, coordinator_id, location_id, department_id):

        user = self.get_user(coordinator_id)

        if not user or (user.role or "").lower() not in ("coordinator", "employee"):
            return False

        effective_ids = {coordinator_id, user.user_id}

        dept_obj = self.get_department(department_id)

        if dept_obj and (
            getattr(dept_obj, "coordinator_id", None) in effective_ids
            or getattr(dept_obj, "coordinator_2_id", None) in effective_ids
        ):
            return True

        for cid in effective_ids:
            if self.is_coordinator_assigned_legacy(cid, location_id, department_id):
                return True

        return False

    def get_active_coordinator_for_department(self, department_id: str):

        dept = self.get_department(department_id)

        if not dept:
            return None

        team_svc = getattr(self, "team_service", None)

        if not team_svc:
            try:
                from services.team_service import TeamService

                team_svc = TeamService(
                    db_path=str(self.db_path)
                    if hasattr(self, "db_path")
                    else "storage/campus_pulse.db"
                )

            except Exception:
                team_svc = None

        from datetime import datetime

        today_str = datetime.now().strftime("%Y-%m-%d")

        def _is_on_leave(uid):

            if team_svc:
                try:
                    return team_svc.is_user_on_leave(uid, department_id=department_id)

                except Exception:
                    pass

            with self._connect() as conn:
                row = conn.execute(
                    """

                    SELECT 1 FROM user_leaves

                    WHERE user_id = ?

                      AND date(from_date) <= date(?)

                      AND date(?) <= date(to_date)

                      AND (department_id IS NULL OR department_id = '' OR department_id = 'ALL' OR department_id = ?)

                    LIMIT 1

                    """,
                    (uid, today_str, today_str, department_id),
                ).fetchone()

                return bool(row)

        c1_id = getattr(dept, "coordinator_id", None)

        if c1_id:
            if not _is_on_leave(c1_id):
                u1 = self.get_user(c1_id)

                if (
                    u1
                    and getattr(u1, "active", True)
                    and not getattr(u1, "is_deleted", False)
                ):
                    return u1

        c2_id = getattr(dept, "coordinator_2_id", None)

        if c2_id:
            if not _is_on_leave(c2_id):
                u2 = self.get_user(c2_id)

                if (
                    u2
                    and getattr(u2, "active", True)
                    and not getattr(u2, "is_deleted", False)
                ):
                    return u2

        return None

    def is_coordinator_assigned_legacy(
        self, coordinator_id, location_id, department_id
    ):

        assignments = self.list_coordinator_assignments(coordinator_id=coordinator_id)

        if not assignments:
            return False

        loc_obj = self.get_location(location_id)

        loc_id = loc_obj.location_id if loc_obj else location_id

        loc_type = getattr(loc_obj, "location_type", None) or (
            loc_obj.infer_location_type(loc_obj.name) if loc_obj else location_id
        )

        dept_obj = self.get_department(department_id)

        dept_id = dept_obj.department_id if dept_obj else department_id

        dept_name = dept_obj.name if dept_obj else department_id

        for asgn in assignments:
            a_loc = asgn.get("location_id")

            a_dept = asgn.get("department_id")

            loc_match = (
                a_loc in ("ALL", None)
                or a_loc == loc_id
                or a_loc == loc_type
                or (loc_obj and a_loc.lower() == loc_obj.name.lower())
            )

            dept_match = (
                a_dept in ("ALL", None)
                or a_dept == dept_id
                or a_dept.lower() == dept_name.lower()
            )

            if loc_match and dept_match:
                return True

        return False

    def get_unassigned_location_departments(self):

        locations = [
            l
            for l in self.list_locations()
            if not getattr(l, "archived", False) and getattr(l, "active", True)
        ]

        departments = [
            d
            for d in self.list_departments()
            if not getattr(d, "archived", False) and getattr(d, "active", True)
        ]

        all_assignments = self.list_coordinator_assignments()

        unassigned = []

        for loc in locations:
            loc_type = getattr(loc, "location_type", None) or loc.infer_location_type(
                loc.name
            )

            type_to_template_id = {
                "Hostel": "LOC_HOSTEL_A",
                "Academic Block": "LOC_ACADEMIC",
                "Mess": "LOC_MESS",
                "Student Activity Center": "LOC_SAC",
                "Sports Complex": "LOC_SPORTS",
                "Other / Not Sure": "LOC_OTHER",
            }

            template_id = type_to_template_id.get(loc_type)

            loc_depts = [
                d
                for d in departments
                if d.location_id == loc.location_id
                or d.location_id == loc_type
                or (template_id and d.location_id == template_id)
            ]

            for d in loc_depts:
                is_assigned = False

                for asgn in all_assignments:
                    a_loc = asgn.get("location_id")

                    a_dept = asgn.get("department_id")

                    l_match = (
                        a_loc == loc.location_id
                        or a_loc == loc_type
                        or (loc.name and a_loc and a_loc.lower() == loc.name.lower())
                    )

                    d_match = a_dept == d.department_id or (
                        d.name and a_dept and a_dept.lower() == d.name.lower()
                    )

                    if l_match and d_match:
                        is_assigned = True

                        break

                if not is_assigned:
                    unassigned.append(
                        {
                            "location_id": loc.location_id,
                            "location_name": loc.name,
                            "location_type": loc_type,
                            "department_id": d.department_id,
                            "department_name": d.name,
                            "status": "Unassigned",
                        }
                    )

        return unassigned

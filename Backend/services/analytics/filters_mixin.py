import json
from datetime import datetime



class AnalyticsFiltersMixin:
    def _parse_date(self, date_str):
        if not date_str:
            return None
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(date_str.split(".")[0], fmt)
            except ValueError:
                pass
        return None

    def _get_app_manager_locations(self, user_id):
        """Resolves an App Manager's assigned locations checking:
        locations.app_manager_id, staff_profiles JSON, and users.location_id."""
        assigned = set()
        with self._connect() as conn:
            # 1. Check locations table app_manager_id
            rows = conn.execute(
                "SELECT location_id FROM locations WHERE app_manager_id = ?", (user_id,)
            ).fetchall()
            for r in rows:
                assigned.add(r["location_id"])

            # 2. Check staff_profiles JSON
            row = conn.execute(
                "SELECT assigned_locations FROM staff_profiles WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if row and row["assigned_locations"]:
                try:
                    for l in json.loads(row["assigned_locations"]) or []:
                        assigned.add(l)
                except Exception:
                    pass

            # 3. Check users.location_id
            loc_row = conn.execute(
                "SELECT location_id FROM users WHERE user_id = ?", (user_id,)
            ).fetchone()
            if loc_row and loc_row["location_id"]:
                assigned.add(loc_row["location_id"])

        return list(assigned)

    def _get_warden_locations(self, user_id):
        """Resolves a Warden / Location In-Charge's assigned locations checking:
        locations.in_charge_id, staff_profiles JSON, and users.location_id."""
        assigned = set()
        with self._connect() as conn:
            # 1. Check locations table in_charge_id
            rows = conn.execute(
                "SELECT location_id FROM locations WHERE in_charge_id = ?", (user_id,)
            ).fetchall()
            for r in rows:
                assigned.add(r["location_id"])

            # 2. Check staff_profiles JSON
            row = conn.execute(
                "SELECT assigned_locations FROM staff_profiles WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if row and row["assigned_locations"]:
                try:
                    for l in json.loads(row["assigned_locations"]) or []:
                        assigned.add(l)
                except Exception:
                    pass

            # 3. Check users.location_id
            loc_row = conn.execute(
                "SELECT location_id FROM users WHERE user_id = ?", (user_id,)
            ).fetchone()
            if loc_row and loc_row["location_id"]:
                assigned.add(loc_row["location_id"])

        return list(assigned)

    def _build_complaint_where(self, filters, user=None):
        where = ["(archived = 0 OR archived IS NULL)"]
        params = []

        if user:
            role = (user.role or "").lower()
            if role == "student":
                where.append(
                    "(created_by = ? OR (visibility_type = 'Community' AND location_id = ?))"
                )
                params.extend([user.user_id, getattr(user, "location_id", "") or ""])
            elif role == "coordinator":
                where.append("(assigned_to = ? OR department_id = ?)")
                params.extend([user.user_id, getattr(user, "department_id", "") or ""])
            elif role == "location_in_charge":
                assigned = self._get_warden_locations(user.user_id)
                if assigned:
                    placeholders = ",".join(["?"] * len(assigned))
                    where.append(f"location_id IN ({placeholders})")
                    params.extend(assigned)
                else:
                    where.append("1 = 0")
            elif role == "app_manager":
                assigned = self._get_app_manager_locations(user.user_id)
                if assigned:
                    placeholders = ",".join(["?"] * len(assigned))
                    where.append(f"location_id IN ({placeholders})")
                    params.extend(assigned)
                else:
                    where.append("1 = 0")

        if filters.get("date_from"):
            where.append("created_at >= ?")
            params.append(filters["date_from"])
        if filters.get("date_to"):
            where.append("date(created_at) <= date(?)")
            params.append(filters["date_to"])
        if filters.get("department_id"):
            where.append("department_id = ?")
            params.append(filters["department_id"])
        if filters.get("location_id") or filters.get("building_id"):
            loc = filters.get("location_id") or filters.get("building_id")
            where.append("location_id = ?")
            params.append(loc)
        if filters.get("category_id"):
            where.append("(category = ? OR complaint_type = ?)")
            params.extend([filters["category_id"], filters["category_id"]])
        if filters.get("coordinator_id"):
            where.append("assigned_to = ?")
            params.append(filters["coordinator_id"])
        if filters.get("priority"):
            where.append("priority = ?")
            params.append(filters["priority"])
        if filters.get("status"):
            where.append("status = ?")
            params.append(filters["status"])
        if filters.get("complaint_type"):
            where.append("complaint_type = ?")
            params.append(filters["complaint_type"])

        return " AND ".join(where), params

import json


from utils.logger import get_logger


logger = get_logger(__name__)


class AuthUserAssignmentsMixin:
    def assign_user_locations(self, user_id, location_ids):

        user = self.get_user(user_id)

        if not user:
            raise ValueError("User not found.")

        role = (user.role or "").lower()

        if role not in (
            "app_manager",
            "location_in_charge",
            "warden",
            "employee",
            "coordinator",
        ):
            raise ValueError(
                "User must have 'app_manager', 'location_in_charge', 'employee', or 'coordinator' role."
            )

        user.assigned_locations = list(set(location_ids or []))

        if user.assigned_locations and not user.location_id:
            user.location_id = user.assigned_locations[0]

        self.save_user(user)

        with self._connect() as conn:
            conn.execute(
                "UPDATE staff_profiles SET assigned_locations = ? WHERE user_id = ?",
                (json.dumps(user.assigned_locations), user_id),
            )

            conn.commit()

        # Update locations table app_manager_id or in_charge_id for each location

        if role == "app_manager":
            other_mgrs = [
                u for u in self.list_users(role="app_manager") if u.user_id != user_id
            ]

            for loc in self.list_locations():
                if loc.location_id in user.assigned_locations:
                    loc.app_manager_id = user_id

                    self.save_location(loc)

                    # If this location was assigned to another App Manager, strip it from their profile

                    for other in other_mgrs:
                        other_locs = getattr(other, "assigned_locations", None) or []

                        if loc.location_id in other_locs or loc.name in other_locs:
                            other.assigned_locations = [
                                lid
                                for lid in other_locs
                                if lid != loc.location_id and lid != loc.name
                            ]

                            if other.location_id == loc.location_id:
                                other.location_id = (
                                    other.assigned_locations[0]
                                    if other.assigned_locations
                                    else None
                                )

                            self.save_user(other)

                            with self._connect() as conn:
                                conn.execute(
                                    "UPDATE staff_profiles SET assigned_locations = ? WHERE user_id = ?",
                                    (
                                        json.dumps(other.assigned_locations),
                                        other.user_id,
                                    ),
                                )

                                conn.commit()

                elif getattr(loc, "app_manager_id", None) == user_id:
                    loc.app_manager_id = None

                    self.save_location(loc)

        elif role in ("location_in_charge", "warden"):
            other_wardens = [
                u
                for u in self.list_users()
                if (u.role or "").lower() in ("location_in_charge", "warden")
                and u.user_id != user_id
            ]

            for loc in self.list_locations():
                if loc.location_id in user.assigned_locations:
                    loc.in_charge_id = user_id

                    self.save_location(loc)

                    # If this location was assigned to another Warden, strip it from their profile

                    for other in other_wardens:
                        other_locs = getattr(other, "assigned_locations", None) or []

                        if loc.location_id in other_locs or loc.name in other_locs:
                            other.assigned_locations = [
                                lid
                                for lid in other_locs
                                if lid != loc.location_id and lid != loc.name
                            ]

                            if other.location_id == loc.location_id:
                                other.location_id = (
                                    other.assigned_locations[0]
                                    if other.assigned_locations
                                    else None
                                )

                            self.save_user(other)

                            with self._connect() as conn:
                                conn.execute(
                                    "UPDATE staff_profiles SET assigned_locations = ? WHERE user_id = ?",
                                    (
                                        json.dumps(other.assigned_locations),
                                        other.user_id,
                                    ),
                                )

                                conn.commit()

                elif getattr(loc, "in_charge_id", None) == user_id:
                    loc.in_charge_id = None

                    self.save_location(loc)

        elif role in ("employee", "coordinator"):
            import uuid

            from datetime import datetime

            user.assigned_locations = list(set(location_ids or []))

            if user.assigned_locations and not user.location_id:
                user.location_id = user.assigned_locations[0]

            elif not user.assigned_locations:
                user.location_id = None

            self.save_user(user)

            with self._connect() as conn:
                conn.execute(
                    "UPDATE users SET location_id = ? WHERE user_id = ?",
                    (user.location_id, user_id),
                )

                conn.execute(
                    "UPDATE staff_profiles SET assigned_locations = ? WHERE user_id = ?",
                    (json.dumps(user.assigned_locations), user_id),
                )

                # Synchronize employee_work_memberships with authorized locations

                dept_rows = conn.execute(
                    "SELECT DISTINCT department_id FROM employee_work_memberships WHERE user_id = ?",
                    (user_id,),
                ).fetchall()

                user_depts = [r[0] for r in dept_rows]

                if user.department_id and user.department_id not in user_depts:
                    user_depts.append(user.department_id)

                if user.assigned_locations:
                    loc_placeholders = ",".join("?" for _ in user.assigned_locations)

                    conn.execute(
                        f"DELETE FROM employee_work_memberships WHERE user_id = ? AND location_id NOT IN ({loc_placeholders})",
                        (user_id, *user.assigned_locations),
                    )

                else:
                    conn.execute(
                        "DELETE FROM employee_work_memberships WHERE user_id = ?",
                        (user_id,),
                    )

                now_str = datetime.now().isoformat()

                for did in user_depts:
                    for lid in user.assigned_locations:
                        exists = conn.execute(
                            "SELECT 1 FROM employee_work_memberships WHERE user_id = ? AND department_id = ? AND location_id = ?",
                            (user_id, did, lid),
                        ).fetchone()

                        if not exists:
                            m_id = f"EWM_{uuid.uuid4().hex[:12]}"

                            conn.execute(
                                "INSERT INTO employee_work_memberships (membership_id, user_id, department_id, location_id, created_at, created_by) VALUES (?, ?, ?, ?, ?, ?)",
                                (m_id, user_id, did, lid, now_str, "admin"),
                            )

                conn.commit()

        return user

    def assign_app_manager_locations(self, app_manager_id, location_ids):

        return self.assign_user_locations(app_manager_id, location_ids)

    def assign_user_departments(self, user_id, department_ids, caller_user=None):

        import uuid

        from datetime import datetime

        user = self.get_user(user_id)

        if not user:
            raise ValueError("User not found.")

        role = (user.role or "").lower()

        if role not in ("employee", "coordinator"):
            raise ValueError(
                "Department eligibility can only be assigned to Coordinators."
            )

        # App manager location scoping check: verify employee shares authorized location

        if caller_user and (caller_user.role or "").lower() == "app_manager":
            mgr_locs = {
                loc.location_id
                for loc in self.get_app_manager_locations(caller_user.user_id)
            }

            user_locs = set(getattr(user, "assigned_locations", None) or [])

            if getattr(user, "location_id", None):
                user_locs.add(user.location_id)

            if not user_locs.intersection(mgr_locs):
                raise PermissionError(
                    "App Managers can only manage employees within their assigned locations."
                )

        all_depts = {d.department_id: d for d in self.list_departments()}

        for did in department_ids:
            if did not in all_depts:
                raise ValueError(f"Invalid department ID: {did}")

        # Protect coordinator positions from accidental removal

        with self._connect() as conn:
            coord_rows = conn.execute(
                "SELECT department_id, name, 'Coordinator 1' as pos FROM departments WHERE coordinator_id = ? "
                "UNION ALL "
                "SELECT department_id, name, 'Coordinator 2' as pos FROM departments WHERE coordinator_2_id = ?",
                (user_id, user_id),
            ).fetchall()

            for cr in coord_rows:
                if cr["department_id"] not in department_ids:
                    raise ValueError(
                        f"Cannot remove '{cr['name']}' because {user.name} is currently assigned as {cr['pos']} for this department. Please reassign the coordinator position first."
                    )

        # Update primary department

        new_primary = department_ids[0] if department_ids else None

        user.department_id = new_primary

        self.save_user(user)

        with self._connect() as conn:
            primary_name = (
                all_depts[new_primary].name
                if new_primary and new_primary in all_depts
                else None
            )

            conn.execute(
                "UPDATE users SET department_id = ? WHERE user_id = ?",
                (new_primary, user_id),
            )

            conn.execute(
                "UPDATE staff_profiles SET department = ? WHERE user_id = ?",
                (primary_name, user_id),
            )

            # Every employee is eligible across all locations on campus

            all_loc_ids = [
                l.location_id
                for l in self.list_locations()
                if not getattr(l, "archived", False)
            ]

            user_locs = all_loc_ids

            user.assigned_locations = all_loc_ids

            conn.execute(
                "UPDATE staff_profiles SET assigned_locations = ? WHERE user_id = ?",
                (json.dumps(all_loc_ids), user_id),
            )

            # Remove memberships for departments no longer eligible

            if department_ids:
                placeholders = ",".join("?" for _ in department_ids)

                conn.execute(
                    f"DELETE FROM employee_work_memberships WHERE user_id = ? AND department_id NOT IN ({placeholders})",
                    (user_id, *department_ids),
                )

            else:
                conn.execute(
                    "DELETE FROM employee_work_memberships WHERE user_id = ?",
                    (user_id,),
                )

            # Add memberships for newly eligible departments

            now_str = datetime.now().isoformat()

            creator_id = getattr(caller_user, "user_id", "admin")

            for did in department_ids:
                for lid in user_locs:
                    exists = conn.execute(
                        "SELECT 1 FROM employee_work_memberships WHERE user_id = ? AND department_id = ? AND location_id = ?",
                        (user_id, did, lid),
                    ).fetchone()

                    if not exists:
                        m_id = f"EWM_{uuid.uuid4().hex[:12]}"

                        conn.execute(
                            "INSERT INTO employee_work_memberships (membership_id, user_id, department_id, location_id, created_at, created_by) VALUES (?, ?, ?, ?, ?, ?)",
                            (m_id, user_id, did, lid, now_str, creator_id),
                        )

            conn.commit()

        return user

    def assign_employee_work_assignments(
        self, user_id, department_ids, location_ids, caller_user=None
    ):

        import uuid

        from datetime import datetime

        user = self.get_user(user_id)

        if not user:
            raise ValueError("User not found.")

        role = (user.role or "").lower()

        if role not in ("employee", "coordinator"):
            raise ValueError(
                "Work assignments can only be configured for Coordinators."
            )

        # App manager location scoping check: verify employee shares authorized location

        if caller_user and (caller_user.role or "").lower() == "app_manager":
            mgr_locs = {
                loc.location_id
                for loc in self.get_app_manager_locations(caller_user.user_id)
            }

            user_locs = set(getattr(user, "assigned_locations", None) or [])

            if getattr(user, "location_id", None):
                user_locs.add(user.location_id)

            if not user_locs.intersection(mgr_locs):
                raise PermissionError(
                    "App Managers can only manage employees within their assigned locations."
                )

        all_depts = {d.department_id: d for d in self.list_departments()}

        for did in department_ids:
            if did not in all_depts:
                raise ValueError(f"Invalid department ID: {did}")

        all_locs = {l.location_id: l for l in self.list_locations()}

        for lid in location_ids:
            if lid not in all_locs:
                raise ValueError(f"Invalid location ID: {lid}")

        # Protect coordinator positions from accidental removal

        with self._connect() as conn:
            coord_rows = conn.execute(
                "SELECT department_id, name, 'Coordinator 1' as pos FROM departments WHERE coordinator_id = ? "
                "UNION ALL "
                "SELECT department_id, name, 'Coordinator 2' as pos FROM departments WHERE coordinator_2_id = ?",
                (user_id, user_id),
            ).fetchall()

            for cr in coord_rows:
                if cr["department_id"] not in department_ids:
                    raise ValueError(
                        f"Cannot remove '{cr['name']}' because {user.name} is currently assigned as {cr['pos']} for this department. Please reassign the coordinator position first."
                    )

        # Clean duplicates preserving order

        clean_dept_ids = list(dict.fromkeys(department_ids or []))

        clean_loc_ids = list(dict.fromkeys(location_ids or []))

        user.department_id = clean_dept_ids[0] if clean_dept_ids else None

        user.assigned_departments = clean_dept_ids

        user.assigned_locations = clean_loc_ids

        if clean_loc_ids and (
            not user.location_id or user.location_id not in clean_loc_ids
        ):
            user.location_id = clean_loc_ids[0]

        elif not clean_loc_ids:
            user.location_id = None

        self.save_user(user)

        with self._connect() as conn:
            primary_dept_name = (
                all_depts[user.department_id].name
                if user.department_id and user.department_id in all_depts
                else None
            )

            conn.execute(
                "UPDATE users SET department_id = ?, location_id = ? WHERE user_id = ?",
                (user.department_id, user.location_id, user_id),
            )

            conn.execute(
                "UPDATE staff_profiles SET department = ?, assigned_locations = ? WHERE user_id = ?",
                (primary_dept_name, json.dumps(clean_loc_ids), user_id),
            )

            # Synchronize employee_work_memberships

            if not clean_dept_ids or not clean_loc_ids:
                conn.execute(
                    "DELETE FROM employee_work_memberships WHERE user_id = ?",
                    (user_id,),
                )

            else:
                dept_placeholders = ",".join("?" for _ in clean_dept_ids)

                loc_placeholders = ",".join("?" for _ in clean_loc_ids)

                conn.execute(
                    f"DELETE FROM employee_work_memberships WHERE user_id = ? AND (department_id NOT IN ({dept_placeholders}) OR location_id NOT IN ({loc_placeholders}))",
                    (user_id, *clean_dept_ids, *clean_loc_ids),
                )

                now_str = datetime.now().isoformat()

                creator_id = getattr(caller_user, "user_id", "admin")

                for did in clean_dept_ids:
                    for lid in clean_loc_ids:
                        exists = conn.execute(
                            "SELECT 1 FROM employee_work_memberships WHERE user_id = ? AND department_id = ? AND location_id = ?",
                            (user_id, did, lid),
                        ).fetchone()

                        if not exists:
                            m_id = f"EWM_{uuid.uuid4().hex[:12]}"

                            conn.execute(
                                "INSERT INTO employee_work_memberships (membership_id, user_id, department_id, location_id, created_at, created_by) VALUES (?, ?, ?, ?, ?, ?)",
                                (m_id, user_id, did, lid, now_str, creator_id),
                            )

            conn.commit()

        return user

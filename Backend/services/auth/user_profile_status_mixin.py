from models.user import User


from utils.helper import now_string

from utils.logger import get_logger


logger = get_logger(__name__)


class AuthUserProfileStatusMixin:
    def update_user_status(self, user_id, new_status, performer, remarks=None):

        user = self.get_user(user_id)

        if not user:
            raise ValueError("User not found.")

        p_role = (performer.role or "").lower()

        if p_role == "app_manager" and user.role in ("administrator", "app_manager"):
            raise PermissionError(
                "App Managers are not authorized to manage Admin or App Manager accounts."
            )

        valid_statuses = (
            User.STATUS_ACTIVE,
            User.STATUS_INACTIVE,
            User.STATUS_SUSPENDED,
            User.STATUS_ARCHIVED,
            User.STATUS_GRADUATED,
            User.STATUS_LEFT_COLLEGE,
            User.STATUS_TRANSFERRED,
        )

        if new_status not in valid_statuses:
            raise ValueError(f"Invalid status. Allowed: {', '.join(valid_statuses)}")

        # Reactivation Hierarchy Enforcement:

        # App Manager cannot reactivate an account originally deactivated by an Administrator

        if new_status == User.STATUS_ACTIVE:
            prev_deactivator_role = (
                getattr(user, "deactivated_by_role", "") or ""
            ).lower()

            if (
                prev_deactivator_role in ("administrator", "admin")
                and p_role == "app_manager"
            ):
                raise PermissionError(
                    "This account was deactivated by an Admin. Only an Admin can reactivate it."
                )

        old_status = user.status

        user.status = new_status

        user.active = new_status == User.STATUS_ACTIVE

        user.updated_at = now_string()

        if not user.active:
            user.deactivated_by_user_id = performer.user_id

            user.deactivated_by_role = p_role

            user.deactivated_at = now_string()

            # Invalidate all active sessions for deactivated user

            try:
                from api.security import invalidate_user_sessions

                invalidate_user_sessions(user_id)

            except Exception:
                pass

            with self._connect() as conn:
                conn.execute(
                    "UPDATE coordinator_assignments SET status = 'Inactive' WHERE coordinator_id = ?",
                    (user_id,),
                )

                conn.commit()

            locs = [
                l
                for l in self.list_locations()
                if l.in_charge_id == user_id
                or getattr(l, "app_manager_id", None) == user_id
            ]

            for loc in locs:
                if loc.in_charge_id == user_id:
                    loc.in_charge_id = None

                if getattr(loc, "app_manager_id", None) == user_id:
                    loc.app_manager_id = None

                self.save_location(loc)

        else:
            # Clear deactivation fields on reactivation

            user.deactivated_by_user_id = None

            user.deactivated_by_role = None

            user.deactivated_at = None

        self.save_user(user)

        self.log_activity(
            user_id,
            "Status Change",
            performer.user_id,
            f"Changed from {old_status} to {new_status}",
        )

        return user

    def update_user_profile(self, user_id, updates_dict, performer):

        user = self.get_user(user_id)

        if not user:
            raise ValueError("User not found.")

        p_role = (performer.role or "").lower()

        is_self = performer.user_id == user_id

        is_admin = p_role == "administrator"

        if (
            not is_self
            and p_role == "app_manager"
            and user.role in ("administrator", "app_manager")
        ):
            raise PermissionError(
                "App Managers are not authorized to manage Admin or App Manager accounts."
            )

        if not is_self and not is_admin and p_role != "app_manager":
            raise PermissionError("You are not authorized to edit this profile.")

        # Enforcement of editable fields by role (password explicitly excluded for security)

        allowed_fields = set()

        if is_admin:
            allowed_fields = {
                "name",
                "phone_number",
                "profile_photo",
                "email",
                "role",
                "roll_number",
                "student_department",
                "program",
                "year",
                "section",
                "hostel",
                "block",
                "room_number",
                "employee_id",
                "designation",
                "staff_department",
                "assigned_locations",
                "assigned_categories",
                "department_id",
                "location_id",
            }

        elif (user.role or "").lower() == "student" and is_self:
            allowed_fields = {"phone_number", "profile_photo"}

        elif is_self:  # Staff / Coordinator / Warden / Manager editing own profile
            allowed_fields = {"phone_number", "profile_photo"}

        else:  # App Manager editing other staff
            allowed_fields = {
                "name",
                "phone_number",
                "profile_photo",
                "department_id",
                "location_id",
                "designation",
            }

        # Status changes go through update_user_status (which has its own guards).

        req_role = updates_dict.get("role")

        if "role" in allowed_fields and req_role is not None and req_role != user.role:
            if user.role in ("administrator", "super_admin") or req_role not in (
                "app_manager",
                "coordinator",
                "location_in_charge",
                "student",
                "employee",
            ):
                raise ValueError("Invalid role change.")

        new_loc_id = updates_dict.get("location_id")

        if (
            "location_id" in allowed_fields
            and new_loc_id
            and not self.get_location(new_loc_id)
        ):
            raise ValueError("Location not found.")

        # Validate inputs if changing restricted fields

        new_name = updates_dict.get("name", user.name)

        new_email = updates_dict.get("email", user.email)

        new_phone = updates_dict.get("phone_number", user.phone_number)

        new_roll = updates_dict.get("roll_number", user.roll_number)

        new_emp = updates_dict.get("employee_id", user.employee_id)

        self.validate_user_fields(
            email=new_email,
            phone=new_phone,
            name=new_name,
            roll_number=new_roll,
            employee_id=new_emp,
            role=user.role,
            current_user_id=user_id,
            is_admin=is_admin,
        )

        old_role = user.role

        old_loc = getattr(user, "location_id", None)

        if not old_loc:
            c_asgns = self.list_coordinator_assignments(coordinator_id=user_id)

            if c_asgns:
                old_loc = c_asgns[0]["location_id"]

            else:
                w_locs = [
                    l.location_id
                    for l in self.list_locations()
                    if l.in_charge_id == user_id
                ]

                if w_locs:
                    old_loc = w_locs[0]

        for key, val in updates_dict.items():
            if key in allowed_fields:
                setattr(user, key, val)

        new_role = user.role

        new_loc = user.location_id

        # Role change synchronization

        if old_role != new_role:
            if (old_role or "").lower() == "coordinator" and (
                new_role or ""
            ).lower() != "coordinator":
                with self._connect() as conn:
                    conn.execute(
                        "UPDATE coordinator_assignments SET status = 'Inactive' WHERE coordinator_id = ?",
                        (user_id,),
                    )

                    conn.commit()

            if (old_role or "").lower() == "location_in_charge" and (
                new_role or ""
            ).lower() != "location_in_charge":
                locs = [l for l in self.list_locations() if l.in_charge_id == user_id]

                for loc in locs:
                    loc.in_charge_id = None

                    self.save_location(loc)

            if (old_role or "").lower() == "app_manager" and (
                new_role or ""
            ).lower() != "app_manager":
                locs = [
                    l
                    for l in self.list_locations()
                    if getattr(l, "app_manager_id", None) == user_id
                ]

                for loc in locs:
                    loc.app_manager_id = None

                    self.save_location(loc)

        # Location change synchronization for Coordinators / Wardens

        if old_loc != new_loc and new_loc:
            if (new_role or "").lower() == "coordinator":
                # Deactivate previous location assignments for this coordinator

                with self._connect() as conn:
                    conn.execute(
                        "UPDATE coordinator_assignments SET status = 'Inactive' WHERE coordinator_id = ?",
                        (user_id,),
                    )

                    conn.commit()

                # Find matching department in new location if possible

                if user.department_id:
                    old_dept = self.get_department(user.department_id)

                    if old_dept:
                        new_depts = [
                            d
                            for d in self.list_departments()
                            if (
                                getattr(d, "location_id", None) == new_loc
                                or getattr(d, "location_name", "").lower()
                                == new_loc.lower()
                            )
                            and d.name.lower() == old_dept.name.lower()
                        ]

                        if new_depts:
                            user.department_id = new_depts[0].department_id

                            self.assign_coordinator(
                                user_id,
                                new_loc,
                                user.department_id,
                                assigned_by=performer.user_id,
                            )

                        else:
                            user.department_id = None

            elif (new_role or "").lower() == "location_in_charge":
                # Unassign from old location

                if old_loc:
                    old_loc_obj = self.get_location(old_loc)

                    if old_loc_obj and old_loc_obj.in_charge_id == user_id:
                        old_loc_obj.in_charge_id = None

                        self.save_location(old_loc_obj)

                # Assign to new location

                new_loc_obj = self.get_location(new_loc)

                if new_loc_obj:
                    new_loc_obj.in_charge_id = user_id

                    self.save_location(new_loc_obj)

        user.updated_at = now_string()

        self.save_user(user)

        self.log_activity(
            user_id, "Profile Update", performer.user_id, "Profile fields updated"
        )

        return user

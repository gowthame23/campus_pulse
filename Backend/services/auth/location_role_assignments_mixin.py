import json


from utils.logger import get_logger


logger = get_logger(__name__)


class AuthLocationRoleAssignmentsMixin:
    def is_warden_assigned(self, warden_id, location_id):

        user = self.get_user(warden_id)

        if not user or (user.role or "").lower() != "location_in_charge":
            return False

        loc = self.get_location(location_id)

        target_loc_id = loc.location_id if loc else location_id

        target_loc_name = loc.name if loc else location_id

        if loc and loc.in_charge_id == warden_id:
            return True

        assigned = getattr(user, "assigned_locations", None) or []

        for a in assigned:
            if a == target_loc_id or (
                target_loc_name and a.lower() == target_loc_name.lower()
            ):
                return True

        if getattr(user, "location_id", None):
            u_loc = user.location_id

            if u_loc == target_loc_id or (
                target_loc_name and u_loc.lower() == target_loc_name.lower()
            ):
                return True

        return False

    def get_location_in_charge_assignments(self):

        locations = [
            l
            for l in self.list_locations()
            if not getattr(l, "archived", False) and getattr(l, "active", True)
        ]

        assignments = []

        for loc in locations:
            in_charge_user = (
                self.get_user(loc.in_charge_id) if loc.in_charge_id else None
            )

            assignments.append(
                {
                    "location_id": loc.location_id,
                    "location_name": loc.name,
                    "location_type": getattr(loc, "location_type", None)
                    or loc.infer_location_type(loc.name),
                    "in_charge_id": loc.in_charge_id,
                    "in_charge_name": in_charge_user.name if in_charge_user else None,
                    "status": "Assigned"
                    if (loc.in_charge_id and in_charge_user)
                    else "Unassigned",
                }
            )

        return assignments

    def unassign_location_in_charge(self, location_id):

        loc = self.get_location(location_id)

        if not loc:
            raise ValueError("Location not found.")

        old_in_charge = loc.in_charge_id

        loc.in_charge_id = None

        self.save_location(loc)

        if old_in_charge:
            user = self.get_user(old_in_charge)

            if user:
                assigned = [
                    l
                    for l in (getattr(user, "assigned_locations", None) or [])
                    if l != location_id and l != loc.name
                ]

                user.assigned_locations = assigned

                if user.location_id == location_id:
                    user.location_id = assigned[0] if assigned else None

                self.save_user(user)

        return True

    def get_location_coordinator_assignments(self):

        locations = [
            l
            for l in self.list_locations()
            if not getattr(l, "archived", False) and getattr(l, "active", True)
        ]

        assignments = []

        for loc in locations:
            coord_user = (
                self.get_user(loc.coordinator_id) if loc.coordinator_id else None
            )

            assignments.append(
                {
                    "location_id": loc.location_id,
                    "location_name": loc.name,
                    "location_type": getattr(loc, "location_type", None)
                    or loc.infer_location_type(loc.name),
                    "coordinator_id": loc.coordinator_id,
                    "coordinator_name": coord_user.name if coord_user else None,
                    "status": "Assigned"
                    if (loc.coordinator_id and coord_user)
                    else "Unassigned",
                }
            )

        return assignments

    def assign_location_coordinator(self, location_id, coordinator_id):

        loc = self.get_location(location_id)

        if not loc:
            raise ValueError("Location not found.")

        # Verify that only a valid active Coordinator user can be assigned.

        user = self.get_user(coordinator_id)

        if not user:
            raise ValueError("User not found.")

        if (user.role or "").lower() not in ("coordinator", "employee"):
            raise ValueError(
                "Only users with role 'coordinator' or 'employee' can be assigned as location coordinators."
            )

        if not user.active:
            raise ValueError("Only active users can be assigned.")

        loc.coordinator_id = coordinator_id

        self.save_location(loc)

        return True

    def unassign_location_coordinator(self, location_id):

        loc = self.get_location(location_id)

        if not loc:
            raise ValueError("Location not found.")

        loc.coordinator_id = None

        self.save_location(loc)

        return True

    def is_app_manager_assigned(self, app_manager_id, location_id):

        user = self.get_user(app_manager_id)

        if not user or (user.role or "").lower() != "app_manager":
            return False

        loc = self.get_location(location_id)

        if loc and getattr(loc, "app_manager_id", None) == app_manager_id:
            return True

        target_loc_id = loc.location_id if loc else location_id

        target_loc_name = loc.name if loc else location_id

        return self._manager_covers_location(user, target_loc_id, target_loc_name)

    def _manager_covers_location(self, user, target_loc_id, target_loc_name):

        loc = self.get_location(target_loc_id)

        if loc and getattr(loc, "app_manager_id", None) == user.user_id:
            return True

        # Check assigned_locations list

        assigned = getattr(user, "assigned_locations", None) or []

        for a in assigned:
            if a == target_loc_id or (
                target_loc_name and a.lower() == target_loc_name.lower()
            ):
                return True

        # Check single location_id field

        if getattr(user, "location_id", None):
            u_loc = user.location_id

            if u_loc == target_loc_id or (
                target_loc_name and u_loc.lower() == target_loc_name.lower()
            ):
                return True

        return False

    def get_app_manager_locations(self, manager_id):

        user = self.get_user(manager_id)

        assigned_ids = set()

        if user:
            for l_val in getattr(user, "assigned_locations", None) or []:
                assigned_ids.add(l_val)

            if getattr(user, "location_id", None):
                assigned_ids.add(user.location_id)

        all_locs = self.list_locations()

        results = []

        seen = set()

        for loc in all_locs:
            if getattr(loc, "archived", False) or not getattr(loc, "active", True):
                continue

            if (
                getattr(loc, "app_manager_id", None) == manager_id
                or loc.location_id in assigned_ids
                or (loc.name and loc.name in assigned_ids)
            ):
                if loc.location_id not in seen:
                    results.append(loc)

                    seen.add(loc.location_id)

        return results

    def get_warden_locations(self, warden_id):

        user = self.get_user(warden_id)

        assigned_ids = set()

        if user:
            for l_val in getattr(user, "assigned_locations", None) or []:
                assigned_ids.add(l_val)

            if getattr(user, "location_id", None):
                assigned_ids.add(user.location_id)

        all_locs = self.list_locations()

        results = []

        seen = set()

        for loc in all_locs:
            if getattr(loc, "archived", False) or not getattr(loc, "active", True):
                continue

            if (
                getattr(loc, "in_charge_id", None) == warden_id
                or loc.location_id in assigned_ids
                or (loc.name and loc.name in assigned_ids)
            ):
                if loc.location_id not in seen:
                    results.append(loc)

                    seen.add(loc.location_id)

        return results

    def get_app_manager_assignments(self):

        app_managers = [
            u for u in self.list_users(role="app_manager") if getattr(u, "active", True)
        ]

        locations = [
            l
            for l in self.list_locations()
            if not getattr(l, "archived", False) and getattr(l, "active", True)
        ]

        manager_list = []

        assigned_location_ids = set()

        for mgr in app_managers:
            mgr_locs = self.get_app_manager_locations(mgr.user_id)

            loc_objs = []

            for loc in mgr_locs:
                loc_objs.append(
                    {"location_id": loc.location_id, "location_name": loc.name}
                )

                assigned_location_ids.add(loc.location_id)

            manager_list.append(
                {
                    "user_id": mgr.user_id,
                    "name": mgr.name,
                    "email": mgr.email,
                    "assigned_locations": loc_objs,
                    "status": "Assigned" if loc_objs else "No locations assigned",
                }
            )

        unassigned_locations = [
            {
                "location_id": loc.location_id,
                "location_name": loc.name,
                "location_type": getattr(loc, "location_type", None)
                or loc.infer_location_type(loc.name),
                "status": "Unassigned",
            }
            for loc in locations
            if loc.location_id not in assigned_location_ids
            and loc.name not in assigned_location_ids
        ]

        return {
            "app_managers": manager_list,
            "unassigned_locations": unassigned_locations,
        }

    def get_location_app_manager_id(self, location_id):

        loc = self.get_location(location_id)

        if loc and getattr(loc, "app_manager_id", None):
            return loc.app_manager_id

        target_loc_id = loc.location_id if loc else location_id

        target_loc_name = loc.name if loc else location_id

        for mgr in self.list_users(role="app_manager"):
            if self._manager_covers_location(mgr, target_loc_id, target_loc_name):
                return mgr.user_id

        return None

    def assign_location_app_manager(self, location_id, app_manager_id):

        user = self.get_user(app_manager_id)

        if not user:
            raise ValueError("App Manager user not found.")

        if (user.role or "").lower() != "app_manager":
            raise ValueError("User must have 'app_manager' role.")

        loc = self.get_location(location_id)

        if not loc:
            raise ValueError("Location not found.")

        target_loc_id = loc.location_id

        self.unassign_location_app_manager(target_loc_id)

        loc.app_manager_id = app_manager_id

        self.save_location(loc)

        assigned = getattr(user, "assigned_locations", None) or []

        if target_loc_id not in assigned:
            assigned.append(target_loc_id)

        user.assigned_locations = list(set(assigned))

        if not getattr(user, "location_id", None):
            user.location_id = target_loc_id

        self.save_user(user)

        with self._connect() as conn:
            conn.execute(
                "UPDATE staff_profiles SET assigned_locations = ? WHERE user_id = ?",
                (json.dumps(user.assigned_locations), app_manager_id),
            )

            conn.commit()

        return user

    def unassign_location_app_manager(self, location_id):

        loc = self.get_location(location_id)

        target_loc_id = loc.location_id if loc else location_id

        target_loc_name = loc.name if loc else location_id

        if loc and loc.app_manager_id:
            loc.app_manager_id = None

            self.save_location(loc)

        for mgr in self.list_users(role="app_manager"):
            assigned = getattr(mgr, "assigned_locations", None) or []

            new_assigned = [
                l
                for l in assigned
                if l != target_loc_id
                and (not target_loc_name or l.lower() != target_loc_name.lower())
            ]

            if len(new_assigned) != len(assigned):
                mgr.assigned_locations = new_assigned

                if mgr.location_id in (target_loc_id, target_loc_name):
                    mgr.location_id = new_assigned[0] if new_assigned else None

                self.save_user(mgr)

                with self._connect() as conn:
                    conn.execute(
                        "UPDATE staff_profiles SET assigned_locations = ? WHERE user_id = ?",
                        (json.dumps(mgr.assigned_locations), mgr.user_id),
                    )

                    conn.commit()

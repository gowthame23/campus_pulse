import re
from typing import Any, Dict, List, Tuple

from core.constants import (
    ROLE_APP_MANAGER,
    ROLE_COORDINATOR,
    ROLE_EMPLOYEE,
    ROLE_LOCATION_IN_CHARGE,
    ROLE_DISPLAY_NAMES,
)
from utils.logger import get_logger

logger = get_logger(__name__)


from services.setup_import.helpers import normalize_phone


class SetupValidationMixin:
    def _validate_location_rows(
        self, rows_data: List[Tuple[int, Dict[str, str]]]
    ) -> List[Dict[str, Any]]:
        existing_locs = self.auth_service.list_locations() or []
        loc_by_name = {l.name.lower(): l for l in existing_locs}
        file_loc_names = {
            r.get("name", "").strip().lower() for _, r in rows_data if r.get("name")
        }

        valid_types = {"hostel", "academic", "common", "mess", "other"}

        results = []
        for row_idx, row in rows_data:
            name = row.get("name", "").strip()
            parent = row.get("parent", "").strip()
            raw_type = row.get("type", "").strip().lower()
            warden_val = row.get("warden_email_or_phone", "").strip()

            errors = []
            if not name:
                errors.append("Location name is required.")

            parent_id = None
            if parent:
                parent_loc = loc_by_name.get(parent.lower())
                if parent_loc:
                    parent_id = parent_loc.location_id
                elif parent.lower() in file_loc_names:
                    # Valid: parent location is defined in this same import batch
                    parent_id = None
                else:
                    errors.append(f"Parent location '{parent}' not found.")

            if raw_type and raw_type not in valid_types:
                errors.append(
                    f"Invalid type '{raw_type}'. Must be one of: hostel, academic, common, mess, other."
                )

            warden_id = None
            if warden_val:
                warden_user = self.auth_service.get_user_by_email(warden_val.lower())
                if not warden_user:
                    clean_phone = normalize_phone(warden_val)
                    if clean_phone:
                        warden_user = self.auth_service.get_user_by_phone(clean_phone)
                if warden_user:
                    warden_id = warden_user.user_id
                else:
                    errors.append(f"Warden '{warden_val}' not found by email or phone.")

            results.append(
                {
                    "row_index": row_idx,
                    "raw_data": row,
                    "is_valid": len(errors) == 0,
                    "errors": errors,
                    "parsed_data": {
                        "name": name,
                        "parent_name": parent,
                        "parent_id": parent_id,
                        "location_type": self._map_location_type(raw_type or "other"),
                        "in_charge_id": warden_id,
                    },
                }
            )
        return results

    def _map_location_type(self, raw: str) -> str:
        mapping = {
            "hostel": "Hostel",
            "academic": "Academic Block",
            "common": "Student Activity Center",
            "mess": "Mess",
            "other": "Other / Not Sure",
        }
        return mapping.get(raw.lower(), "Other / Not Sure")

    def _validate_staff_rows(
        self, rows_data: List[Tuple[int, Dict[str, str]]]
    ) -> List[Dict[str, Any]]:
        # STAFF: name, role ('Employee'|'Coordinator'|'Warden'|'App Manager'),
        # email (optional for Employees), phone (REQUIRED for Employee, Coordinator, Warden; optional for App Manager),
        # teams (optional, comma-separated)
        role_map = {
            "employee": ROLE_EMPLOYEE,
            "coordinator": ROLE_COORDINATOR,
            "warden": ROLE_LOCATION_IN_CHARGE,
            "location in-charge": ROLE_LOCATION_IN_CHARGE,
            "location_in_charge": ROLE_LOCATION_IN_CHARGE,
            "app manager": ROLE_APP_MANAGER,
            "app_manager": ROLE_APP_MANAGER,
        }

        seen_phones = set()
        seen_emails = set()

        results = []
        for row_idx, row in rows_data:
            name = row.get("name", "").strip()
            raw_role = row.get("role", "").strip().lower()
            email = row.get("email", "").strip().lower()
            raw_phone = row.get("phone", "").strip()
            teams_str = row.get("teams", "").strip()

            errors = []
            if not name:
                errors.append("Name is required.")

            canonical_role = role_map.get(raw_role)
            if not canonical_role:
                errors.append(
                    f"Invalid role '{row.get('role')}'. Allowed: Employee, Coordinator, Warden, App Manager."
                )

            phone = normalize_phone(raw_phone)
            if canonical_role in (
                ROLE_EMPLOYEE,
                ROLE_COORDINATOR,
                ROLE_LOCATION_IN_CHARGE,
            ):
                if not phone:
                    errors.append(
                        f"Phone number is required for {ROLE_DISPLAY_NAMES.get(canonical_role, 'Staff')}."
                    )
                elif not (10 <= len(phone) <= 15):
                    errors.append(
                        f"Phone number '{raw_phone}' must be 10 to 15 digits."
                    )
            elif raw_phone and not phone:
                errors.append(f"Invalid phone number format: '{raw_phone}'.")

            is_update = False
            matched_user_id = None
            if (
                canonical_role
                in (ROLE_COORDINATOR, ROLE_LOCATION_IN_CHARGE, ROLE_APP_MANAGER)
                and not email
            ):
                errors.append(
                    f"Email is required for {ROLE_DISPLAY_NAMES.get(canonical_role, 'Staff')}."
                )
            elif email:
                if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
                    errors.append(f"Invalid email format: '{email}'.")
                elif email in seen_emails:
                    errors.append(f"Duplicate email '{email}' within file.")
                else:
                    existing_user = self.auth_service.get_user_by_email(email)
                    if existing_user:
                        is_update = True
                        matched_user_id = getattr(existing_user, "user_id", None) or (
                            existing_user.get("user_id")
                            if isinstance(existing_user, dict)
                            else None
                        )
                seen_emails.add(email)

            if phone:
                if phone in seen_phones:
                    errors.append(f"Duplicate phone '{phone}' within file.")
                else:
                    existing_user = self.auth_service.get_user_by_phone(phone)
                    if existing_user:
                        is_update = True
                        matched_user_id = getattr(existing_user, "user_id", None) or (
                            existing_user.get("user_id")
                            if isinstance(existing_user, dict)
                            else None
                        )
                seen_phones.add(phone)

            team_names = (
                [t.strip() for t in teams_str.split(",") if t.strip()]
                if teams_str
                else []
            )

            results.append(
                {
                    "row_index": row_idx,
                    "raw_data": row,
                    "is_valid": len(errors) == 0,
                    "errors": errors,
                    "parsed_data": {
                        "name": name,
                        "role": canonical_role,
                        "email": email,
                        "phone": phone,
                        "team_names": team_names,
                        "is_update": is_update,
                        "matched_user_id": matched_user_id,
                    },
                }
            )
        return results

    def _validate_team_rows(
        self, rows_data: List[Tuple[int, Dict[str, str]]]
    ) -> List[Dict[str, Any]]:
        # TEAMS: team name, department, places (comma-separated), coordinator (email/phone),
        # backup (optional, email/phone), members (comma-separated emails/phones)
        # Rule: one team per (place, department). If a row tries to overlap, show row error.
        all_depts = self.auth_service.list_departments() or []
        dept_by_name = {d.name.lower(): d for d in all_depts}
        for d in all_depts:
            dept_by_name[d.department_id.lower()] = d

        all_locs = self.auth_service.list_locations() or []
        loc_by_name = {l.name.lower(): l for l in all_locs}
        for l in all_locs:
            loc_by_name[l.location_id.lower()] = l

        existing_teams = self.team_service.list_teams() or []

        # Build coverage map of existing teams: (location_id, dept_id) -> team_name
        covered_pairs = {}
        for t in existing_teams:
            is_active = (
                t.get("active", True)
                if isinstance(t, dict)
                else getattr(t, "active", True)
            )
            if is_active:
                d_id = (
                    t.get("department_id")
                    if isinstance(t, dict)
                    else getattr(t, "department_id", None)
                )
                l_ids = (
                    t.get("location_ids", [])
                    if isinstance(t, dict)
                    else (getattr(t, "location_ids", []) or [])
                )
                t_name = (
                    t.get("name") if isinstance(t, dict) else getattr(t, "name", "")
                )
                for l_id in l_ids or []:
                    covered_pairs[(l_id, d_id)] = t_name

        file_covered_pairs = {}
        results = []

        for row_idx, row in rows_data:
            team_name = (
                row.get("team name", "").strip()
                or row.get("team_name", "").strip()
                or row.get("name", "").strip()
            )
            dept_val = row.get("department", "").strip()
            places_val = (
                row.get("places", "").strip() or row.get("locations", "").strip()
            )
            coord_val = row.get("coordinator", "").strip()
            backup_val = row.get("backup", "").strip()
            members_val = row.get("members", "").strip()

            errors = []
            if not team_name:
                errors.append("Team name is required.")

            dept_obj = dept_by_name.get(dept_val.lower())
            if not dept_obj:
                errors.append(f"Department '{dept_val}' not found.")

            place_objs = []
            if not places_val:
                errors.append("Places (assigned locations) are required.")
            else:
                for p_name in [p.strip() for p in places_val.split(",") if p.strip()]:
                    loc_obj = loc_by_name.get(p_name.lower())
                    if loc_obj:
                        place_objs.append(loc_obj)
                    else:
                        errors.append(f"Location '{p_name}' not found.")

            # Coordinator lookup
            coord_user = None
            if not coord_val:
                errors.append("Coordinator is required.")
            else:
                coord_user = self._resolve_user(coord_val)
                if not coord_user:
                    errors.append(
                        f"Coordinator '{coord_val}' not found by email or phone."
                    )

            # Backup coordinator lookup
            backup_user = None
            if backup_val:
                backup_user = self._resolve_user(backup_val)
                if not backup_user:
                    errors.append(
                        f"Backup coordinator '{backup_val}' not found by email or phone."
                    )

            # Members lookup
            member_users = []
            if members_val:
                for m_val in [m.strip() for m in members_val.split(",") if m.strip()]:
                    u = self._resolve_user(m_val)
                    if u:
                        member_users.append(u)
                    else:
                        errors.append(f"Member '{m_val}' not found by email or phone.")

            # Check coverage overlap rule: one team per (place, department)
            if dept_obj and place_objs:
                for p in place_objs:
                    pair = (p.location_id, dept_obj.department_id)
                    if pair in covered_pairs:
                        errors.append(
                            f"Coverage overlap: {p.name} + {dept_obj.name} is already assigned to team '{covered_pairs[pair]}'."
                        )
                    elif pair in file_covered_pairs:
                        errors.append(
                            f"Coverage overlap: {p.name} + {dept_obj.name} is already assigned to team '{file_covered_pairs[pair]}' earlier in this file."
                        )
                    else:
                        file_covered_pairs[pair] = team_name

            results.append(
                {
                    "row_index": row_idx,
                    "raw_data": row,
                    "is_valid": len(errors) == 0,
                    "errors": errors,
                    "parsed_data": {
                        "name": team_name,
                        "department_id": dept_obj.department_id if dept_obj else None,
                        "location_ids": [p.location_id for p in place_objs],
                        "coordinator_id": coord_user.user_id if coord_user else None,
                        "backup_coordinator_id": backup_user.user_id
                        if backup_user
                        else None,
                        "member_ids": [m.user_id for m in member_users],
                    },
                }
            )
        return results

    def _validate_emergency_contact_rows(
        self, rows_data: List[Tuple[int, Dict[str, str]]]
    ) -> List[Dict[str, Any]]:
        # EMERGENCY CONTACTS: department, location (optional), name, phone, order (1, 2, 3...), day_only (yes/no), night_only (yes/no)
        all_depts = self.auth_service.list_departments() or []
        dept_by_name = {d.name.lower(): d for d in all_depts}
        for d in all_depts:
            dept_by_name[d.department_id.lower()] = d

        all_locs = self.auth_service.list_locations() or []
        loc_by_name = {l.name.lower(): l for l in all_locs}
        for l in all_locs:
            loc_by_name[l.location_id.lower()] = l

        results = []
        for row_idx, row in rows_data:
            dept_val = row.get("department", "").strip()
            loc_val = row.get("location", "").strip()
            name = row.get("name", "").strip()
            raw_phone = row.get("phone", "").strip()
            order_val = row.get("order", "1").strip()
            day_only_val = row.get("day_only", "no").strip().lower()
            night_only_val = row.get("night_only", "no").strip().lower()

            errors = []
            if not name:
                errors.append("Contact name is required.")

            dept_obj = dept_by_name.get(dept_val.lower())
            if not dept_obj:
                errors.append(f"Department '{dept_val}' not found.")

            loc_obj = None
            if loc_val:
                loc_obj = loc_by_name.get(loc_val.lower())
                if not loc_obj:
                    errors.append(f"Location '{loc_val}' not found.")

            phone = normalize_phone(raw_phone)
            if not phone:
                errors.append("Phone number is required.")
            elif not (10 <= len(phone) <= 15):
                errors.append(f"Phone number '{raw_phone}' must be 10 to 15 digits.")

            sort_order = 1
            try:
                sort_order = int(order_val)
            except ValueError:
                errors.append(f"Order '{order_val}' must be an integer.")

            day_only = 1 if day_only_val in ("yes", "1", "true") else 0
            night_only = 1 if night_only_val in ("yes", "1", "true") else 0

            results.append(
                {
                    "row_index": row_idx,
                    "raw_data": row,
                    "is_valid": len(errors) == 0,
                    "errors": errors,
                    "parsed_data": {
                        "name": name,
                        "phone": phone,
                        "department_id": dept_obj.department_id if dept_obj else None,
                        "location_id": loc_obj.location_id if loc_obj else None,
                        "sort_order": sort_order,
                        "day_only": day_only,
                        "night_only": night_only,
                    },
                }
            )
        return results

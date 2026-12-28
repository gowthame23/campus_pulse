from typing import Any, Dict, List

from core.constants import (
    ROLE_APP_MANAGER,
    ROLE_EMPLOYEE,
    ROLE_DISPLAY_NAMES,
)
from utils.logger import get_logger

logger = get_logger(__name__)


from services.setup_import.helpers import generate_worker_temp_password, normalize_phone


class SetupExecutionMixin:
    def _resolve_user(self, identifier: str):
        if not identifier:
            return None
        clean = identifier.strip()
        # 1. By email
        user = self.auth_service.get_user_by_email(clean.lower())
        if user:
            return user
        # 2. By phone
        clean_phone = normalize_phone(clean)
        if clean_phone:
            user = self.auth_service.get_user_by_phone(clean_phone)
            if user:
                return user
        # 3. By user_id
        user = self.auth_service.get_user(clean)
        return user

    def _execute_location_import(
        self,
        valid_rows: List[Dict[str, Any]],
        invalid_rows: List[Dict[str, Any]],
        creator,
    ) -> Dict[str, Any]:
        from models.location import Location

        report = []
        imported_count = 0
        updated_count = 0

        # Existing locations
        existing_locs = {
            l.name.lower(): l for l in self.auth_service.list_locations() or []
        }

        for r in valid_rows:
            pdata = r["parsed_data"]
            loc_name = pdata["name"]
            existing = existing_locs.get(loc_name.lower())

            # Resolve parent_id if parent was created in this same batch
            resolved_parent_id = pdata.get("parent_id")
            if not resolved_parent_id and pdata.get("parent_name"):
                parent_entry = existing_locs.get(pdata["parent_name"].lower())
                if parent_entry:
                    resolved_parent_id = parent_entry.location_id

            try:
                if existing:
                    existing.location_type = pdata["location_type"]
                    if pdata.get("in_charge_id"):
                        existing.in_charge_id = pdata["in_charge_id"]
                    if resolved_parent_id:
                        existing.parent_id = resolved_parent_id
                    self.auth_service.save_location(existing)
                    updated_count += 1
                    report.append(
                        {
                            "row_index": r["row_index"],
                            "name": loc_name,
                            "status": "Success",
                            "action": "Updated",
                            "reason": "Updated existing location details.",
                        }
                    )
                else:
                    new_loc = Location(
                        name=loc_name,
                        location_type=pdata["location_type"],
                        in_charge_id=pdata.get("in_charge_id"),
                        parent_id=resolved_parent_id,
                    )
                    self.auth_service.save_location(new_loc)
                    existing_locs[loc_name.lower()] = new_loc
                    imported_count += 1
                    report.append(
                        {
                            "row_index": r["row_index"],
                            "name": loc_name,
                            "status": "Success",
                            "action": "Imported",
                            "reason": "Created new location.",
                        }
                    )
            except Exception as e:
                report.append(
                    {
                        "row_index": r["row_index"],
                        "name": loc_name,
                        "status": "Failed",
                        "action": "Skipped",
                        "reason": str(e),
                    }
                )

        for r in invalid_rows:
            report.append(
                {
                    "row_index": r["row_index"],
                    "name": r["raw_data"].get("name", "Unknown"),
                    "status": "Failed",
                    "action": "Skipped",
                    "reason": "; ".join(r["errors"]),
                }
            )

        return {
            "import_type": "locations",
            "total_rows": len(valid_rows) + len(invalid_rows),
            "success_count": imported_count + updated_count,
            "imported_count": imported_count,
            "updated_count": updated_count,
            "failed_count": len(invalid_rows)
            + (len(valid_rows) - imported_count - updated_count),
            "skipped_count": len(invalid_rows)
            + (len(valid_rows) - imported_count - updated_count),
            "report": report,
            "credentials_slips": [],
        }

    def _execute_staff_import(
        self,
        valid_rows: List[Dict[str, Any]],
        invalid_rows: List[Dict[str, Any]],
        creator,
    ) -> Dict[str, Any]:
        report = []
        slips = []
        imported_count = 0
        updated_count = 0

        for r in valid_rows:
            pdata = r["parsed_data"]
            name = pdata["name"]
            role = pdata["role"]
            email = pdata.get("email")
            phone = pdata.get("phone")
            team_names = pdata.get("team_names", [])

            # For worker without email: generate worker temp password
            is_worker_without_email = role == ROLE_EMPLOYEE and not email
            temp_password = (
                generate_worker_temp_password() if is_worker_without_email else None
            )

            try:
                user_to_link = None
                action_type = "Imported"
                action_reason = "Created user account."

                if pdata.get("matched_user_id"):
                    existing_user = self.auth_service.get_user(pdata["matched_user_id"])
                    if existing_user:
                        creator_role = (getattr(creator, "role", "") or "").lower()
                        # Privilege Escalation Guard: App Managers cannot overwrite roles to/from Administrator or App Manager
                        if creator_role == "app_manager":
                            if existing_user.role in (
                                "administrator",
                                "super_admin",
                                "app_manager",
                            ) or role in (
                                ROLE_APP_MANAGER,
                                "administrator",
                                "super_admin",
                            ):
                                raise PermissionError(
                                    "App Managers cannot modify administrative or App Manager accounts."
                                )

                        existing_user.name = name
                        existing_user.role = role
                        if phone:
                            existing_user.phone_number = phone
                        self.auth_service.save_user(existing_user)
                        user_to_link = existing_user
                        updated_count += 1
                        action_type = "Updated"
                        action_reason = f"Updated existing user '{name}' ({role})."

                if not user_to_link:
                    created_user = self.auth_service.create_user(
                        name=name,
                        email=email if email else None,
                        password=temp_password,
                        role=role,
                        creator=creator,
                        phone_number=phone,
                    )
                    user_to_link = created_user
                    imported_count += 1

                u_name = getattr(user_to_link, "name", None) or (
                    user_to_link.get("name") if isinstance(user_to_link, dict) else name
                )
                u_role = getattr(user_to_link, "role", None) or (
                    user_to_link.get("role") if isinstance(user_to_link, dict) else role
                )
                u_id = getattr(user_to_link, "user_id", None) or (
                    user_to_link.get("user_id")
                    if isinstance(user_to_link, dict)
                    else ""
                )

                if is_worker_without_email:
                    slips.append(
                        {
                            "name": u_name,
                            "role": ROLE_DISPLAY_NAMES.get(u_role, "Employee"),
                            "phone": phone,
                            "temporary_password": temp_password,
                        }
                    )

                # Attach user to requested teams if they exist
                for tname in team_names:
                    team = self.team_service.get_team_by_name(tname)
                    if team:
                        t_id = (
                            team["team_id"] if isinstance(team, dict) else team.team_id
                        )
                        mem_list = (
                            team.get("member_ids")
                            if isinstance(team, dict)
                            else getattr(team, "member_ids", [])
                        )
                        members = set(mem_list or [])
                        members.add(u_id)
                        payload = (
                            team.copy() if isinstance(team, dict) else team.to_dict()
                        )
                        payload["member_ids"] = list(members)
                        self.team_service.update_team(t_id, payload)

                report.append(
                    {
                        "row_index": r["row_index"],
                        "name": name,
                        "role": ROLE_DISPLAY_NAMES.get(role, role),
                        "phone": phone,
                        "email": email or "",
                        "temporary_password": temp_password,
                        "status": "Success",
                        "action": action_type,
                        "reason": action_reason,
                    }
                )
            except Exception as e:
                report.append(
                    {
                        "row_index": r["row_index"],
                        "name": name,
                        "role": ROLE_DISPLAY_NAMES.get(role, role),
                        "phone": phone,
                        "email": email or "",
                        "status": "Failed",
                        "action": "Skipped",
                        "reason": str(e),
                    }
                )

        for r in invalid_rows:
            report.append(
                {
                    "row_index": r["row_index"],
                    "name": r["raw_data"].get("name", "Unknown"),
                    "status": "Failed",
                    "action": "Skipped",
                    "reason": "; ".join(r["errors"]),
                }
            )

        return {
            "import_type": "staff",
            "total_rows": len(valid_rows) + len(invalid_rows),
            "success_count": imported_count + updated_count,
            "imported_count": imported_count,
            "updated_count": updated_count,
            "failed_count": len(invalid_rows)
            + (len(valid_rows) - imported_count - updated_count),
            "skipped_count": len(invalid_rows)
            + (len(valid_rows) - imported_count - updated_count),
            "report": report,
            "credentials_slips": slips,
        }

    def _execute_team_import(
        self,
        valid_rows: List[Dict[str, Any]],
        invalid_rows: List[Dict[str, Any]],
        creator,
    ) -> Dict[str, Any]:
        report = []
        imported_count = 0

        for r in valid_rows:
            pdata = r["parsed_data"]
            try:
                self.team_service.create_team(
                    name=pdata["name"],
                    department_id=pdata["department_id"],
                    location_ids=pdata["location_ids"],
                    coordinator_id=pdata["coordinator_id"],
                    backup_coordinator_id=pdata.get("backup_coordinator_id"),
                    member_ids=pdata.get("member_ids", []),
                )
                imported_count += 1
                report.append(
                    {
                        "row_index": r["row_index"],
                        "name": pdata["name"],
                        "status": "Success",
                        "action": "Imported",
                        "reason": f"Created team {pdata['name']}.",
                    }
                )
            except Exception as e:
                report.append(
                    {
                        "row_index": r["row_index"],
                        "name": pdata["name"],
                        "status": "Failed",
                        "action": "Skipped",
                        "reason": str(e),
                    }
                )

        for r in invalid_rows:
            report.append(
                {
                    "row_index": r["row_index"],
                    "name": r["raw_data"].get(
                        "team name", r["raw_data"].get("name", "Unknown")
                    ),
                    "status": "Failed",
                    "action": "Skipped",
                    "reason": "; ".join(r["errors"]),
                }
            )

        return {
            "import_type": "teams",
            "total_rows": len(valid_rows) + len(invalid_rows),
            "success_count": imported_count,
            "imported_count": imported_count,
            "updated_count": 0,
            "failed_count": len(invalid_rows) + (len(valid_rows) - imported_count),
            "skipped_count": len(invalid_rows) + (len(valid_rows) - imported_count),
            "report": report,
            "credentials_slips": [],
        }

    def _execute_emergency_contacts_import(
        self,
        valid_rows: List[Dict[str, Any]],
        invalid_rows: List[Dict[str, Any]],
        creator,
    ) -> Dict[str, Any]:
        report = []
        imported_count = 0

        for r in valid_rows:
            pdata = r["parsed_data"]
            try:
                self.emergency_service.create_contact(
                    department_id=pdata["department_id"],
                    name=pdata["name"],
                    phone=pdata["phone"],
                    location_id=pdata.get("location_id"),
                    sort_order=pdata.get("sort_order", 1),
                    day_only=pdata.get("day_only", 0),
                    night_only=pdata.get("night_only", 0),
                )
                imported_count += 1
                report.append(
                    {
                        "row_index": r["row_index"],
                        "name": pdata["name"],
                        "phone": pdata["phone"],
                        "status": "Success",
                        "action": "Imported",
                        "reason": "Created emergency contact.",
                    }
                )
            except Exception as e:
                report.append(
                    {
                        "row_index": r["row_index"],
                        "name": pdata["name"],
                        "phone": pdata["phone"],
                        "status": "Failed",
                        "action": "Skipped",
                        "reason": str(e),
                    }
                )

        for r in invalid_rows:
            report.append(
                {
                    "row_index": r["row_index"],
                    "name": r["raw_data"].get("name", "Unknown"),
                    "status": "Failed",
                    "action": "Skipped",
                    "reason": "; ".join(r["errors"]),
                }
            )

        return {
            "import_type": "emergency_contacts",
            "total_rows": len(valid_rows) + len(invalid_rows),
            "success_count": imported_count,
            "imported_count": imported_count,
            "updated_count": 0,
            "failed_count": len(invalid_rows) + (len(valid_rows) - imported_count),
            "skipped_count": len(invalid_rows) + (len(valid_rows) - imported_count),
            "report": report,
            "credentials_slips": [],
        }

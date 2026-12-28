from typing import Any, Dict

from core.constants import (
    ROLE_ADMINISTRATOR,
    ROLE_APP_MANAGER,
    ROLE_COORDINATOR,
    ROLE_LOCATION_IN_CHARGE,
    ROLE_STUDENT,
    ROLE_DISPLAY_NAMES,
)
from utils.logger import get_logger
from utils.passwords import hash_password

logger = get_logger(__name__)


from services.setup_import.helpers import generate_worker_temp_password, normalize_phone


class SetupChecklistMixin:
    def get_setup_checklist(self) -> Dict[str, Any]:
        """Provides live counts and checks for the College Setup Checklist:
        - Students imported (count)
        - Locations added (count)
        - Departments / places with no team (list count, link to Teams)
        - Teams with no backup (list count, link to Teams)
        - Locations with no Warden (list count, link to Locations)
        - Coordinators / Wardens without phone number (list count, link to Users)
        - Departments with < 2 emergency contacts (list count, link to Emergency setup)
        """
        # 1. Students count
        students = self.auth_service.list_users(role=ROLE_STUDENT) or []
        students_count = len([s for s in students if getattr(s, "active", True)])

        # 2. Locations count
        locations = self.auth_service.list_locations() or []
        active_locations = [
            l
            for l in locations
            if getattr(l, "active", True) and not getattr(l, "archived", False)
        ]
        locations_count = len(active_locations)

        # 3. Coverage gaps: departments with no coordinator or team
        gaps_data = (
            self.team_service.get_coverage_gaps()
            if hasattr(self.team_service, "get_coverage_gaps")
            else {}
        )
        coverage_gaps = (
            gaps_data.get("uncovered_departments")
            or gaps_data.get("uncovered_pairs", [])
            if isinstance(gaps_data, dict)
            else (gaps_data or [])
        )
        uncovered_count = len(coverage_gaps)

        # 4. Teams with no backup
        teams = self.team_service.list_teams() or []
        teams_no_backup = [
            {
                "team_id": t.get("team_id") if isinstance(t, dict) else t.team_id,
                "name": t.get("name") if isinstance(t, dict) else t.name,
            }
            for t in teams
            if (
                t.get("active", True)
                if isinstance(t, dict)
                else getattr(t, "active", True)
            )
            and not (
                t.get("backup_coordinator_id")
                if isinstance(t, dict)
                else getattr(t, "backup_coordinator_id", None)
            )
        ]

        # 5. Locations with no Warden (Hostels and physical locations lacking in_charge_id; excluding system-level Admin-managed locations like LOC_OTHER)
        locations_no_warden = [
            {
                "location_id": l.location_id,
                "name": l.name,
                "type": getattr(l, "location_type", ""),
            }
            for l in active_locations
            if not getattr(l, "in_charge_id", None)
            and l.location_id != "LOC_OTHER"
            and not (getattr(l, "name", "") or "").strip().lower().startswith("other")
        ]

        # 6. Coordinators / Wardens without phone number
        all_staff = (self.auth_service.list_users(role=ROLE_COORDINATOR) or []) + (
            self.auth_service.list_users(role=ROLE_LOCATION_IN_CHARGE) or []
        )
        staff_no_phone = [
            {
                "user_id": u.user_id,
                "name": u.name,
                "role": ROLE_DISPLAY_NAMES.get(u.role, u.role),
            }
            for u in all_staff
            if getattr(u, "active", True)
            and not normalize_phone(getattr(u, "phone_number", None))
        ]

        # 7. Departments with < 2 emergency contacts
        active_depts = [
            d
            for d in (self.auth_service.list_departments() or [])
            if getattr(d, "active", True)
        ]
        dept_contacts = (
            self.emergency_service.list_contacts()
            if hasattr(self.emergency_service, "list_contacts")
            else []
        )
        depts_few_contacts = []
        for d in active_depts:
            cnt = sum(
                1
                for c in dept_contacts
                if c.get("department_id") == d.department_id and c.get("active")
            )
            if cnt < 2:
                depts_few_contacts.append(
                    {
                        "department_id": d.department_id,
                        "name": d.name,
                        "contacts_count": cnt,
                    }
                )

        is_complete = (
            students_count > 0
            and locations_count > 0
            and uncovered_count == 0
            and len(teams_no_backup) == 0
            and len(locations_no_warden) == 0
            and len(staff_no_phone) == 0
            and len(depts_few_contacts) == 0
        )

        return {
            "is_complete": is_complete,
            "students": {
                "count": students_count,
                "is_ready": students_count > 0,
                "link": "/admin/users",
            },
            "locations": {
                "count": locations_count,
                "is_ready": locations_count > 0,
                "link": "/admin/locations",
            },
            "uncovered_places": {
                "count": uncovered_count,
                "items": coverage_gaps,
                "is_ready": uncovered_count == 0,
                "link": "/admin/departments",
            },
            "teams_no_backup": {
                "count": len(teams_no_backup),
                "items": teams_no_backup,
                "is_ready": len(teams_no_backup) == 0,
                "link": "/admin/teams",
            },
            "locations_no_warden": {
                "count": len(locations_no_warden),
                "items": locations_no_warden,
                "is_ready": len(locations_no_warden) == 0,
                "link": "/admin/locations",
            },
            "staff_no_phone": {
                "count": len(staff_no_phone),
                "items": staff_no_phone,
                "is_ready": len(staff_no_phone) == 0,
                "link": "/admin/users",
            },
            "departments_few_emergency_contacts": {
                "count": len(depts_few_contacts),
                "items": depts_few_contacts,
                "is_ready": len(depts_few_contacts) == 0,
                "link": "/admin/emergency",
            },
        }

    def reset_worker_password(self, target_user_id: str, actor_user) -> Dict[str, Any]:
        target_user = self.auth_service.get_user(target_user_id)
        if not target_user:
            raise ValueError("User not found.")

        actor_role = getattr(actor_user, "role", "").lower()
        actor_id = getattr(actor_user, "user_id", "")

        # If coordinator, ensure target user belongs to a team controlled by this coordinator
        if actor_role == ROLE_COORDINATOR:
            teams = self.team_service.list_teams() or []
            controlled_teams = []
            for t in teams:
                c_id = (
                    t.get("coordinator_id")
                    if isinstance(t, dict)
                    else getattr(t, "coordinator_id", None)
                )
                b_id = (
                    t.get("backup_coordinator_id")
                    if isinstance(t, dict)
                    else getattr(t, "backup_coordinator_id", None)
                )
                if c_id == actor_id or b_id == actor_id:
                    controlled_teams.append(t)

            worker_in_team = False
            for t in controlled_teams:
                m_ids = (
                    t.get("member_ids")
                    if isinstance(t, dict)
                    else getattr(t, "member_ids", None)
                ) or []
                if target_user_id in m_ids:
                    worker_in_team = True
                    break
            if not worker_in_team:
                raise PermissionError(
                    "Coordinators can only reset passwords for members of their own team."
                )
        elif actor_role not in (ROLE_ADMINISTRATOR, ROLE_APP_MANAGER):
            raise PermissionError("Unauthorized to reset worker password.")

        new_temp_pwd = generate_worker_temp_password()
        target_user.password = hash_password(new_temp_pwd)
        target_user.first_login = True
        self.auth_service.save_user(target_user)

        # Invalidate existing user sessions
        from api.security import invalidate_user_sessions

        invalidate_user_sessions(target_user.user_id)

        clean_phone = normalize_phone(getattr(target_user, "phone_number", ""))
        return {
            "user_id": target_user.user_id,
            "name": target_user.name,
            "role": ROLE_DISPLAY_NAMES.get(target_user.role, target_user.role),
            "phone": clean_phone or getattr(target_user, "phone_number", ""),
            "temporary_password": new_temp_pwd,
            "temp_password": new_temp_pwd,
        }

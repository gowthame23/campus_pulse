from storage import db_engine
import logging
from datetime import timedelta

from core.constants import (
    CATEGORY_PRIORITY_MAP,
    is_category_priority_enabled,
    get_sla_hours,
    normalize_priority,
)
from models.complaint import Complaint
from utils.helper import now, now_string, parse_date

logger = logging.getLogger(__name__)


class ComplaintCreateMixin:
    def create_complaint(
        self,
        user,
        location_id,
        department_id,
        complaint_type,
        description,
        title=None,
        attachment_url=None,
        category=None,
        visibility_type="Private",
        issue_id=None,
        visibility=None,
        priority=None,
        is_urgent=False,
        urgent_reason=None,
        exact_spot=None,
    ):
        # 1. Role Verification - Only Students and Location In-Charges can create complaints
        if (getattr(user, "role", "") or "").lower() not in (
            "student",
            "location_in_charge",
        ):
            raise PermissionError(
                "Only students and location in-charges can create complaints."
            )

        # 2. Input Validation
        if not description or not description.strip():
            raise ValueError("Description is required.")
        if not location_id or not location_id.strip():
            raise ValueError("Location is required.")
        if not department_id or not department_id.strip():
            raise ValueError("Department is required.")

        title = title or f"Issue reported by {user.name}"
        category = category or complaint_type or "General"
        complaint_type = complaint_type or category
        if visibility:
            visibility_type = visibility.capitalize()

        # 3. Active Structure Validation
        location = self.auth_service.get_location(location_id)
        if not location:
            raise ValueError("Location does not exist.")
        if hasattr(location, "active") and not location.active:
            raise ValueError("Selected location is inactive.")

        # Student location and public complaint access rules:
        # Option A ('everyone'): Any student can submit a public complaint.
        # Option B ('location_only'): Only students assigned to this location can submit complaints.
        # Hostels default to location_only, other campus facilities default to everyone.
        if (getattr(user, "role", "") or "").lower() == "student":
            loc_type = (
                getattr(location, "location_type", "") or getattr(location, "name", "")
            ).lower()
            is_hostel = "hostel" in loc_type

            student_loc_id = getattr(user, "location_id", None)
            student_hostel = getattr(user, "hostel", None)
            profile = (
                self.auth_service.get_student_profile(user.user_id)
                if hasattr(self.auth_service, "get_student_profile")
                else None
            )
            if profile:
                student_loc_id = student_loc_id or profile.get("location_id")
                student_hostel = student_hostel or profile.get("hostel")

            allowed_ids = set()
            allowed_names = set()
            if student_loc_id:
                allowed_ids.add(str(student_loc_id).lower())
                st_loc = self.auth_service.get_location(student_loc_id)
                if st_loc:
                    allowed_ids.add(st_loc.location_id.lower())
                    allowed_names.add(st_loc.name.lower())
            if student_hostel:
                allowed_names.add(str(student_hostel).lower())
                st_loc_by_name = self.auth_service.get_location(student_hostel)
                if st_loc_by_name:
                    allowed_ids.add(st_loc_by_name.location_id.lower())
                    allowed_names.add(st_loc_by_name.name.lower())
                for l in self.auth_service.list_locations():
                    if (
                        l.name.lower() == str(student_hostel).lower()
                        or l.location_id.lower() == str(student_hostel).lower()
                    ):
                        allowed_ids.add(l.location_id.lower())
                        allowed_names.add(l.name.lower())
            assigned_locations = getattr(user, "assigned_locations", None) or []
            if isinstance(assigned_locations, list):
                for al in assigned_locations:
                    if isinstance(al, str):
                        allowed_ids.add(al.lower())
                        allowed_names.add(al.lower())

            target_id = location.location_id.lower()
            target_name = location.name.lower()
            is_student_at_location = (target_id in allowed_ids) or (
                target_name in allowed_names
            )

            raw_policy = getattr(
                location, "complaint_submission_policy", None
            ) or getattr(location, "public_complaint_access", None)
            if raw_policy:
                p_str = str(raw_policy).strip().lower()
                if p_str in (
                    "everyone",
                    "allow_all",
                    "all",
                    "public",
                    "allow_everyone",
                ):
                    submission_policy = "everyone"
                else:
                    submission_policy = "location_only"
            else:
                submission_policy = "location_only" if is_hostel else "everyone"

            if submission_policy == "location_only" and not is_student_at_location:
                raise PermissionError(
                    "This location only accepts complaints from residents or assigned students of this assigned hostel."
                )

        # Resolve 'other' / 'DEPT_OTHER' aliases to the canonical department in database
        if department_id in (
            "DEPT_OTHER",
            "DEPT_OTHER_GENERAL",
            "DEPT_HOSTEL_OTHER",
        ) or (department_id or "").lower() in (
            "other",
            "dept_other",
            "dept_hostel_other",
        ):
            dept_obj = self.auth_service.get_department(
                "DEPT_OTHER_GENERAL"
            ) or self.auth_service.get_department("DEPT_OTHER")
            if dept_obj:
                department = dept_obj
                department_id = dept_obj.department_id
            else:
                from models.department import Department

                department = Department("Other", 1, department_id="DEPT_OTHER_GENERAL")
                department_id = "DEPT_OTHER_GENERAL"
        else:
            department = self.auth_service.get_department(department_id)

        if not department:
            raise ValueError("Department does not exist.")
        if hasattr(department, "active") and not department.active:
            raise ValueError("Selected department is inactive.")

        # Validate that department is associated with the selected location (if the department has location mappings configured)
        with self.auth_service._connect() as conn:
            has_mappings = conn.execute(
                "SELECT 1 FROM location_departments WHERE department_id = ? AND is_active = 1",
                (department.department_id,),
            ).fetchone()
            if has_mappings:
                assoc = conn.execute(
                    "SELECT 1 FROM location_departments WHERE location_id = ? AND department_id = ? AND is_active = 1",
                    (location.location_id, department.department_id),
                ).fetchone()
                if not assoc and department.department_id not in (
                    "DEPT_OTHER",
                    "DEPT_OTHER_GENERAL",
                ):
                    raise ValueError(
                        "Department is not available or associated with the selected location."
                    )

        # 4. Issue & Priority Validation
        final_priority = None
        if priority:
            final_priority = normalize_priority(priority)
        elif issue_id:
            try:
                import sqlite3

                conn = db_engine.connect(self.repository.path)
                conn.row_factory = sqlite3.Row
                issue_row = conn.execute(
                    "SELECT * FROM department_issues WHERE issue_id = ?", (issue_id,)
                ).fetchone()
                conn.close()
                if issue_row:
                    iss_dict = dict(issue_row)
                    if iss_dict.get("department_id") != department_id:
                        raise ValueError(
                            "Selected issue does not belong to the chosen department."
                        )
                    if iss_dict.get("active") == 0:
                        raise ValueError("Selected issue is inactive.")
                    final_priority = normalize_priority(
                        iss_dict.get("default_priority")
                    )
            except Exception as e:
                if isinstance(e, ValueError):
                    raise e

        if not final_priority and department_id and is_category_priority_enabled():
            try:
                target_cat = (category or complaint_type or "").strip()
                if target_cat:
                    dept_svc = getattr(self, "department_service", None)
                    if not dept_svc:
                        from services.department_service import DepartmentService

                        dept_svc = DepartmentService(self.auth_service)
                    eff_priority = dept_svc.resolve_category_priority(
                        department_id, target_cat, location_id
                    )
                    if eff_priority:
                        final_priority = eff_priority
            except Exception as e:
                logger.warning(
                    f"Error resolving category priority for department='{department_id}', category='{target_cat}', location='{location_id}': {e}"
                )

        if not final_priority:
            cat_key = (category or "").strip().lower()
            ct_key = (complaint_type or "").strip().lower()
            if cat_key in CATEGORY_PRIORITY_MAP:
                final_priority = CATEGORY_PRIORITY_MAP[cat_key]
            elif ct_key in CATEGORY_PRIORITY_MAP:
                final_priority = CATEGORY_PRIORITY_MAP[ct_key]
            else:
                final_priority = "Medium"

        if is_urgent:
            if final_priority in ("Low", "Medium"):
                final_priority = "High"

        final_priority = normalize_priority(final_priority)

        # 5. Prevent duplicate rapid submissions from same student
        current_time = now()
        for c in self.list_all():
            if (
                c.created_by == user.user_id
                and c.location_id == location_id
                and c.department_id == department_id
                and c.description.strip().lower() == description.strip().lower()
            ):
                created_time = parse_date(c.created_at)
                if created_time and (current_time - created_time).total_seconds() < 300:
                    raise ValueError(
                        "Duplicate complaint detected. You have already submitted this issue recently."
                    )

        # 6. Compute initial SLA deadline (Bypassed for Other / Not Sure)
        is_other_submission = (
            location_id == "LOC_OTHER"
            or department_id
            in ("DEPT_OTHER", "DEPT_OTHER_GENERAL", "DEPT_HOSTEL_OTHER")
            or (
                department
                and (department.name or "").lower() in ("other", "other / not sure")
            )
        )
        if is_other_submission:
            sla_deadline = None
        else:
            sla_hours = get_sla_hours(final_priority, category=category)
            if hasattr(self.repository, "get_department_sla_config"):
                try:
                    sla_cfg = self.repository.get_department_sla_config(department_id)
                    if sla_cfg:
                        p_norm = (normalize_priority(final_priority) or "").lower()
                        if p_norm == "critical":
                            sla_hours = int(
                                sla_cfg.get("critical_duration_hours", sla_hours)
                            )
                        elif p_norm == "high":
                            sla_hours = int(
                                sla_cfg.get("high_duration_hours", sla_hours)
                            )
                        elif p_norm == "medium":
                            sla_hours = int(
                                sla_cfg.get("medium_duration_hours", sla_hours)
                            )
                        elif p_norm in ("normal", "low"):
                            sla_hours = int(
                                sla_cfg.get("normal_duration_hours", sla_hours)
                            )
                except Exception:
                    pass
            sla_deadline = (current_time + timedelta(hours=sla_hours)).isoformat()

        # 7. Create Complaint instance
        complaint = Complaint(
            user.user_id,
            user.role,
            location_id,
            department_id,
            complaint_type,
            description,
            attachment_url=attachment_url,
            priority=final_priority,
            category=category,
            visibility_type=visibility_type,
            title=title,
        )
        complaint.sla_deadline = sla_deadline
        complaint.is_urgent = bool(is_urgent)
        complaint.urgent_reason = urgent_reason if is_urgent else None
        complaint.exact_spot = exact_spot

        # 8. Department-Level Campus-Wide & Team Coordinator Routing
        acting_coord = None
        dept_obj = self.auth_service.get_department(department_id)

        # 0. Active Team mapped to (location_id, department_id)
        team = None
        if hasattr(self, "team_service") and self.team_service:
            try:
                team = self.team_service.get_team_for_location_department(
                    location_id, department_id
                )
            except Exception:
                team = None

        if team:
            complaint.team_id = team.get("team_id")
            acting_team_coord = self.team_service.get_acting_coordinator(team)
            if acting_team_coord:
                acting_coord = acting_team_coord
            else:
                t_coord = team.get("coordinator_id")
                if t_coord and not self.team_service.is_user_on_leave(
                    t_coord, department_id=department_id
                ):
                    u = self.auth_service.get_user(t_coord)
                    if (
                        u
                        and getattr(u, "active", True)
                        and not getattr(u, "is_deleted", False)
                    ):
                        acting_coord = u
                if not acting_coord:
                    t_backup = team.get("backup_coordinator_id")
                    if t_backup and not self.team_service.is_user_on_leave(
                        t_backup, department_id=department_id
                    ):
                        u = self.auth_service.get_user(t_backup)
                        if (
                            u
                            and getattr(u, "active", True)
                            and not getattr(u, "is_deleted", False)
                        ):
                            acting_coord = u

        # 1. Primary: Department Coordinator 1
        if not acting_coord and dept_obj and getattr(dept_obj, "coordinator_id", None):
            c1_id = dept_obj.coordinator_id
            if not self.team_service.is_user_on_leave(
                c1_id, department_id=department_id
            ):
                u1 = self.auth_service.get_user(c1_id)
                if (
                    u1
                    and getattr(u1, "active", True)
                    and not getattr(u1, "is_deleted", False)
                ):
                    acting_coord = u1

        # 2. Backup: Department Coordinator 2 (takes over when Coordinator 1 is on leave or unassigned)
        if (
            not acting_coord
            and dept_obj
            and getattr(dept_obj, "coordinator_2_id", None)
        ):
            c2_id = dept_obj.coordinator_2_id
            if not self.team_service.is_user_on_leave(
                c2_id, department_id=department_id
            ):
                u2 = self.auth_service.get_user(c2_id)
                if (
                    u2
                    and getattr(u2, "active", True)
                    and not getattr(u2, "is_deleted", False)
                ):
                    acting_coord = u2

        # 3. Fallback: Direct coordinator assignments if any
        if not acting_coord:
            coord_asgns = self.auth_service.list_coordinator_assignments(
                location_id=location_id, department_id=department_id
            )
            if coord_asgns:
                for asgn in coord_asgns:
                    c_id = asgn.get("coordinator_id")
                    if c_id and not self.team_service.is_user_on_leave(
                        c_id, department_id=department_id
                    ):
                        u = self.auth_service.get_user(c_id)
                        if (
                            u
                            and getattr(u, "active", True)
                            and not getattr(u, "is_deleted", False)
                        ):
                            acting_coord = u
                            break

        now_ts = now_string()
        complaint.status = Complaint.SUBMITTED
        complaint.assigned_to = None
        complaint.awaiting_assign_since = now_ts
        complaint.assign_escalation_level = 0

        loc_obj = self.auth_service.get_location(location_id)
        warden_id = getattr(loc_obj, "in_charge_id", None)
        loc_label = loc_obj.name if loc_obj else location_id
        dept_label = dept_obj.name if dept_obj else department_id

        if is_other_submission:
            complaint.status = "Under Review"
            complaint.sla_status = "Under Review"
            complaint.due_date = None
            complaint.sla_deadline = None
            complaint.team_id = None
            complaint.add_history(
                "Thank you! Submission received under Other / Not Sure. Routed directly to Administration for triage and review."
            )
            for admin_u in self.auth_service.list_users(role="administrator"):
                if admin_u.active and not getattr(admin_u, "is_deleted", False):
                    self.notification_service.notify(
                        admin_u.user_id,
                        f"New submission under Other / Not Sure: {complaint.title or complaint.category}",
                        complaint_id=complaint.complaint_id,
                        title="New Admin Triage Submission",
                    )
        elif acting_coord:
            complaint.add_history(
                f"Awaiting assignment by coordinator {acting_coord.name}."
            )
            self.notification_service.notify(
                acting_coord.user_id,
                f"New complaint waiting to be assigned: {complaint.title or complaint.category}",
                complaint_id=complaint.complaint_id,
                title="Awaiting Assignment - New Complaint to Assign",
            )
            if warden_id:
                self.notification_service.notify(
                    warden_id,
                    f"New complaint filed at your location: {complaint.title or complaint.category}",
                    complaint_id=complaint.complaint_id,
                    title="New Complaint in Your Location",
                )
        else:
            complaint.team_id = None
            complaint.assign_escalation_level = 2
            complaint.add_history(
                f"No active coordinator available for {dept_label} at {loc_label}. Escalated to Warden and App Manager."
            )
            esc2_msg = f"No active coordinator for {dept_label} at {loc_label}. Complaint {complaint.complaint_id} escalated to Warden and App Manager for assignment."
            if warden_id:
                self.notification_service.notify(
                    warden_id,
                    esc2_msg,
                    complaint_id=complaint.complaint_id,
                    title="Unrouted Complaint - Coverage Gap",
                )
            app_mgr_id = (
                getattr(loc_obj, "app_manager_id", None)
                or self.get_active_app_manager()
            )
            if app_mgr_id:
                self.notification_service.notify(
                    app_mgr_id,
                    esc2_msg,
                    complaint_id=complaint.complaint_id,
                    title="Unrouted Complaint - Coverage Gap",
                )
            for admin_u in self.auth_service.list_users(role="administrator"):
                if admin_u.active and not getattr(admin_u, "is_deleted", False):
                    self.notification_service.notify(
                        admin_u.user_id,
                        esc2_msg,
                        complaint_id=complaint.complaint_id,
                        title="Unrouted Complaint - Needs Coordinator",
                    )

        # 9. Notify submitter
        is_other_submission = (
            complaint.location_id == "LOC_OTHER"
            or complaint.department_id
            in ("DEPT_OTHER", "DEPT_OTHER_GENERAL", "DEPT_HOSTEL_OTHER")
            or (
                dept_obj
                and (dept_obj.name or "").lower() in ("other", "other / not sure")
            )
        )
        if is_other_submission:
            sub_msg = f"Thank you for your information. Your submission {complaint.complaint_id} has been routed to Administration for review."
        else:
            sub_msg = f"Your complaint {complaint.complaint_id} has been submitted successfully."

        self.notification_service.notify(
            user.user_id,
            sub_msg,
            complaint_id=complaint.complaint_id,
            title="Complaint Submitted",
        )

        self._enrich_sla(complaint)
        self.save_complaint(complaint)
        return complaint

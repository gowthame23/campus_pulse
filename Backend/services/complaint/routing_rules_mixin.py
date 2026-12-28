import logging
from datetime import timedelta

from core.constants import (
    AUTO_CLOSE_HOURS,
    AUTO_CLOSE_REMINDER_HOURS,
    INACTIVE_STATUSES,
    SLA_ACTIVE_STATUSES,
    SLA_HOURS,
    STATUS_AUTO_CLOSED,
    STATUS_BLOCKED,
    STATUS_WAITING_STUDENT,
    normalize_priority,
)
from models.complaint import Complaint
from utils.helper import now, parse_date

logger = logging.getLogger(__name__)


class ComplaintRoutingRulesMixin:
    def apply_automatic_rules(self, complaints=None):
        complaints = complaints or self._load_complaints()
        changed_complaints = []
        current_time = now()
        loc_cache = {}
        team_cache = {}
        loc_dept_team_cache = {}

        def _get_loc(loc_id):
            if loc_id not in loc_cache:
                loc_cache[loc_id] = self.auth_service.get_location(loc_id)
            return loc_cache[loc_id]

        def _get_team(team_id):
            if not team_id:
                return None
            if team_id not in team_cache:
                team_cache[team_id] = self.team_service.get_team(team_id)
            return team_cache[team_id]

        def _get_team_for_loc_dept(loc_id, dept_id):
            key = (loc_id, dept_id)
            if key not in loc_dept_team_cache:
                loc_dept_team_cache[key] = (
                    self.team_service.get_team_for_location_department(loc_id, dept_id)
                )
            return loc_dept_team_cache[key]

        for complaint in complaints:
            c_changed = False
            # 1. 48h Auto-Close & 24h Reminder for Waiting for Verification
            if complaint.status in (
                Complaint.WAITING_VERIFICATION,
                "Waiting for Verification",
            ):
                due_at = parse_date(complaint.verification_due_at)
                # Check 24h reminder
                if not getattr(complaint, "auto_close_reminded", False):
                    stage_start = parse_date(
                        getattr(complaint, "student_stage_at", None)
                        or complaint.resolved_at
                        or complaint.updated_at
                    )
                    if stage_start and current_time > stage_start + timedelta(hours=24):
                        complaint.auto_close_reminded = True
                        complaint.add_history(
                            "24-hour auto-close reminder sent to student."
                        )
                        self.notification_service.notify(
                            complaint.created_by,
                            f"Reminder: Complaint {complaint.complaint_id} was resolved. It will auto-close in 24 hours if no action is taken.",
                            complaint_id=complaint.complaint_id,
                            title="Resolution Auto-Close Reminder",
                        )
                        c_changed = True

                # Check 48h deadline for auto-close
                if due_at and current_time > due_at:
                    complaint.auto_close()
                    complaint.add_history("Auto-closed after 48h student inactivity.")
                    c_changed = True

            # 2. SLA Countdown & Escalation Ladder for active tickets
            if complaint.status in SLA_ACTIVE_STATUSES or (
                complaint.status not in INACTIVE_STATUSES
                and complaint.status
                not in (Complaint.WAITING_VERIFICATION, "Waiting for Verification")
            ):
                sla_deadline_dt = parse_date(complaint.sla_deadline)
                if not sla_deadline_dt:
                    created_dt = parse_date(complaint.created_at) or current_time
                    p = normalize_priority(complaint.priority)
                    sla_hours = SLA_HOURS.get(p, 48)
                    sla_deadline_dt = created_dt + timedelta(hours=sla_hours)
                    complaint.sla_deadline = sla_deadline_dt.isoformat()
                    c_changed = True

                # 50% and 90% SLA Reminders to coordinator
                created_dt = parse_date(complaint.created_at) or current_time
                total_seconds = (sla_deadline_dt - created_dt).total_seconds()
                if total_seconds > 0 and current_time < sla_deadline_dt:
                    ratio = (current_time - created_dt).total_seconds() / total_seconds
                    if (
                        ratio >= 0.50
                        and int(getattr(complaint, "sla_reminders_sent", 0) or 0) < 1
                    ):
                        complaint.sla_reminders_sent = 1
                        complaint.add_history("50% of SLA time elapsed. Reminder sent.")
                        if complaint.assigned_to:
                            self.notification_service.notify(
                                complaint.assigned_to,
                                f"SLA 50% Reminder: Complaint {complaint.complaint_id} ({complaint.priority}) is halfway through its SLA window.",
                                complaint_id=complaint.complaint_id,
                                title="SLA 50% Reminder",
                            )
                        c_changed = True
                    if (
                        ratio >= 0.90
                        and int(getattr(complaint, "sla_reminders_sent", 0) or 0) < 2
                    ):
                        complaint.sla_reminders_sent = 2
                        complaint.add_history(
                            "90% of SLA time elapsed. Urgency reminder sent."
                        )
                        if complaint.assigned_to:
                            self.notification_service.notify(
                                complaint.assigned_to,
                                f"SLA 90% Warning: Complaint {complaint.complaint_id} ({complaint.priority}) is approaching its deadline ({complaint.sla_deadline}).",
                                complaint_id=complaint.complaint_id,
                                title="SLA 90% Urgency Warning",
                            )
                        c_changed = True

                if current_time > sla_deadline_dt:
                    loc = _get_loc(complaint.location_id)
                    warden_id = getattr(loc, "in_charge_id", None)
                    app_mgr_id = (
                        getattr(loc, "app_manager_id", None)
                        or self.get_active_app_manager()
                    )

                    # Load department SLA escalation configuration
                    sla_cfg = None
                    if (
                        hasattr(self.repository, "get_department_sla_config")
                        and complaint.department_id
                    ):
                        try:
                            sla_cfg = self.repository.get_department_sla_config(
                                complaint.department_id
                            )
                        except Exception:
                            sla_cfg = None
                    app_mgr_esc_hours = (
                        int(sla_cfg.get("app_manager_escalation_hours", 24))
                        if sla_cfg
                        else 24
                    )
                    admin_esc_hours = (
                        int(sla_cfg.get("admin_escalation_hours", 48))
                        if sla_cfg
                        else 48
                    )

                    # Level 1: Overdue (SLA Deadline Expired) -> Alert ONLY App Manager (not coordinator or warden)
                    if int(getattr(complaint, "escalation_level", 0)) < 1:
                        complaint.escalation_level = 1
                        complaint.escalated = True
                        complaint.add_history(
                            "SLA deadline exceeded. Escalated to App Manager."
                        )
                        if app_mgr_id:
                            self.notification_service.notify(
                                app_mgr_id,
                                f"Complaint {complaint.complaint_id} ({complaint.priority}) has passed its resolution deadline ({complaint.sla_deadline}). Action required.",
                                complaint_id=complaint.complaint_id,
                                title="SLA Deadline Exceeded - App Manager Alert",
                            )
                        if complaint.assigned_to:
                            self.notification_service.notify(
                                complaint.assigned_to,
                                f"Complaint {complaint.complaint_id} ({complaint.priority}) is OVERDUE. Deadline was {complaint.sla_deadline}.",
                                complaint_id=complaint.complaint_id,
                                title="SLA Overdue Alert",
                            )
                        c_changed = True

                    # Level 2: Overdue + 24 hours (or configured app_manager_escalation_hours) -> Alert App Manager again
                    if current_time > sla_deadline_dt + timedelta(
                        hours=app_mgr_esc_hours
                    ):
                        if int(getattr(complaint, "escalation_level", 0)) < 2:
                            complaint.escalation_level = 2
                            complaint.add_history(
                                f"SLA deadline exceeded by {app_mgr_esc_hours}h. Second escalation alert to App Manager."
                            )
                            if app_mgr_id:
                                self.notification_service.notify(
                                    app_mgr_id,
                                    f"URGENT: Complaint {complaint.complaint_id} ({complaint.priority}) is now {app_mgr_esc_hours}h past SLA deadline. Escalated to App Manager (2nd Alert).",
                                    complaint_id=complaint.complaint_id,
                                    title=f"SLA +{app_mgr_esc_hours}h App Manager Escalation",
                                )
                            c_changed = True

                    # Level 3: Overdue + 48 hours (or configured admin_escalation_hours) -> Escalate to Administrators
                    if current_time > sla_deadline_dt + timedelta(
                        hours=admin_esc_hours
                    ):
                        if int(getattr(complaint, "escalation_level", 0)) < 3:
                            complaint.escalation_level = 3
                            complaint.admin_notified = True
                            complaint.add_history(
                                f"SLA deadline exceeded by {admin_esc_hours}h. Escalated to Administrator."
                            )
                            for admin_u in self.auth_service.list_users(
                                role="administrator"
                            ):
                                if admin_u.active and not getattr(
                                    admin_u, "is_deleted", False
                                ):
                                    self.notification_service.notify(
                                        admin_u.user_id,
                                        f"CRITICAL: Complaint {complaint.complaint_id} ({complaint.priority}) is {admin_esc_hours}h past SLA. Escalated to Administrator.",
                                        complaint_id=complaint.complaint_id,
                                        title="SLA Critical Admin Escalation",
                                    )
                            c_changed = True

                # Part F: Escalation when nobody assigns (NO AUTO-ASSIGNMENT!)
                if (
                    complaint.status == Complaint.SUBMITTED
                    and not complaint.assigned_to
                ):
                    from core.constants import ASSIGN_DEADLINE_HOURS

                    assign_since = (
                        parse_date(
                            getattr(complaint, "awaiting_assign_since", None)
                            or complaint.created_at
                        )
                        or current_time
                    )
                    p = normalize_priority(complaint.priority)
                    assign_hours = ASSIGN_DEADLINE_HOURS.get(p, 4)
                    elapsed_hours = (
                        current_time - assign_since
                    ).total_seconds() / 3600.0

                    team = (
                        _get_team(complaint.team_id)
                        if getattr(complaint, "team_id", None)
                        else None
                    )
                    if not team:
                        team = _get_team_for_loc_dept(
                            complaint.location_id, complaint.department_id
                        )
                        if team:
                            complaint.team_id = team["team_id"]

                    curr_esc = int(
                        getattr(complaint, "assign_escalation_level", 0) or 0
                    )
                    loc = _get_loc(complaint.location_id)
                    warden_id = getattr(loc, "in_charge_id", None)
                    app_mgr_id = (
                        getattr(loc, "app_manager_id", None)
                        or self.get_active_app_manager()
                    )

                    dept_obj_esc = self.auth_service.get_department(
                        complaint.department_id
                    )
                    dept_c1 = getattr(dept_obj_esc, "coordinator_id", None)
                    dept_c2 = getattr(dept_obj_esc, "coordinator_2_id", None)

                    # Level 0 -> 1 (Escalate to backup coordinator: Coordinator 2)
                    if curr_esc == 0 and elapsed_hours >= assign_hours:
                        backup_id = dept_c2 or (
                            team.get("backup_coordinator_id") if team else None
                        )
                        if backup_id:
                            complaint.assign_escalation_level = 1
                            complaint.add_history(
                                f"Assignment deadline exceeded ({assign_hours}h). Escalated to backup coordinator {backup_id}."
                            )
                            backup_u = self.auth_service.get_user(backup_id)
                            if (
                                backup_u
                                and backup_u.active
                                and not self.team_service.is_user_on_leave(backup_id)
                            ):
                                self.notification_service.notify(
                                    backup_id,
                                    f"Complaint {complaint.complaint_id} has been waiting {round(elapsed_hours, 1)}h for assignment. Please assign.",
                                    complaint_id=complaint.complaint_id,
                                    title="Assignment Escalated to Backup",
                                )
                            primary_id = dept_c1 or (
                                team.get("coordinator_id") if team else None
                            )
                            if primary_id:
                                self.notification_service.notify(
                                    primary_id,
                                    f"Complaint {complaint.complaint_id} was escalated to backup for assignment.",
                                    complaint_id=complaint.complaint_id,
                                    title="Assignment Escalated to Backup",
                                )
                            c_changed = True
                        else:
                            # If no backup coordinator, jump straight to Level 2 (Warden & App Manager)
                            complaint.assign_escalation_level = 2
                            complaint.add_history(
                                f"Assignment deadline exceeded ({assign_hours}h). No backup coordinator; escalated to Warden and App Manager."
                            )
                            esc2_msg = f"Complaint {complaint.complaint_id} not assigned after {round(elapsed_hours, 1)}h. Warden or App Manager can now assign."
                            if warden_id:
                                self.notification_service.notify(
                                    warden_id,
                                    esc2_msg,
                                    complaint_id=complaint.complaint_id,
                                    title="Unassigned Complaint Escalation",
                                )
                            if app_mgr_id:
                                self.notification_service.notify(
                                    app_mgr_id,
                                    esc2_msg,
                                    complaint_id=complaint.complaint_id,
                                    title="Unassigned Complaint Escalation",
                                )
                            c_changed = True

                            c_changed = True

                    # Level 1 -> 2
                    elif curr_esc == 1 and elapsed_hours >= 2 * assign_hours:
                        complaint.assign_escalation_level = 2
                        complaint.add_history(
                            f"Assignment deadline exceeded by 2x ({round(2 * assign_hours, 1)}h). Escalated to Warden and App Manager."
                        )
                        esc2_msg = f"Complaint {complaint.complaint_id} not assigned after {round(elapsed_hours, 1)}h. Warden or App Manager can now assign."
                        if warden_id:
                            self.notification_service.notify(
                                warden_id,
                                esc2_msg,
                                complaint_id=complaint.complaint_id,
                                title="Unassigned Complaint Escalation",
                            )
                        if app_mgr_id:
                            self.notification_service.notify(
                                app_mgr_id,
                                esc2_msg,
                                complaint_id=complaint.complaint_id,
                                title="Unassigned Complaint Escalation",
                            )
                        c_changed = True

            # Blocked status monitoring: if blocked >72h or past blocked_until without update
            if complaint.status == STATUS_BLOCKED:
                blocked_dt = parse_date(
                    getattr(complaint, "blocked_at", None) or complaint.updated_at
                )
                until_dt = parse_date(getattr(complaint, "blocked_until", None))
                is_past_72h = bool(
                    blocked_dt and current_time > blocked_dt + timedelta(hours=72)
                )
                is_past_until = bool(until_dt and current_time > until_dt)
                if (is_past_72h or is_past_until) and not getattr(
                    complaint, "blocked_alerted", False
                ):
                    complaint.blocked_alerted = True
                    loc = _get_loc(complaint.location_id)
                    warden_id = getattr(loc, "in_charge_id", None)
                    app_mgr_id = (
                        getattr(loc, "app_manager_id", None)
                        or self.get_active_app_manager()
                    )
                    reason = getattr(complaint, "blocked_reason", "None specified")
                    alert_text = f"BLOCKED DELAY: Complaint {complaint.complaint_id} has been blocked for >72h or past expected date. Reason: {reason}"
                    if warden_id:
                        self.notification_service.notify(
                            warden_id,
                            alert_text,
                            complaint_id=complaint.complaint_id,
                            title="Blocked Delay Alert",
                        )
                    if app_mgr_id:
                        self.notification_service.notify(
                            app_mgr_id,
                            alert_text,
                            complaint_id=complaint.complaint_id,
                            title="Blocked Delay Alert",
                        )
                    complaint.add_history(
                        "Blocked duration exceeded threshold. Alerted Warden and App Manager."
                    )
                    c_changed = True

            # 3. Complaints pending warden verification (>24h reminder to warden, >48h to App Manager)
            if complaint.status in (
                Complaint.PENDING_WARDEN_VERIFICATION,
                "Pending Warden Verification",
            ):
                fixed_dt = parse_date(
                    getattr(complaint, "fixed_at", None)
                    or complaint.resolved_at
                    or complaint.updated_at
                )
                loc = _get_loc(complaint.location_id)
                warden_id = getattr(loc, "in_charge_id", None)
                app_mgr_id = (
                    getattr(loc, "app_manager_id", None)
                    or self.get_active_app_manager()
                )

                if not warden_id and not getattr(complaint, "no_warden_alerted", False):
                    complaint.no_warden_alerted = True
                    loc_name = loc.name if loc else complaint.location_id
                    self.notification_service.notify(
                        app_mgr_id,
                        f"SETUP GAP: Location {loc_name} has no warden assigned. Complaint {complaint.complaint_id} is pending verification. Please assign a warden.",
                        complaint_id=complaint.complaint_id,
                        title="Setup Gap: No Warden Assigned",
                    )
                    complaint.add_history(
                        f"Setup gap: Location {loc_name} has no warden. Alerted App Manager."
                    )
                    c_changed = True

                if fixed_dt:
                    if current_time > fixed_dt + timedelta(hours=24):
                        if int(getattr(complaint, "warden_escalation_level", 0)) < 1:
                            complaint.warden_escalation_level = 1
                            complaint.add_history(
                                "Pending warden verification >24h. Reminder sent to Warden."
                            )
                            if warden_id:
                                self.notification_service.notify(
                                    warden_id,
                                    f"Complaint {complaint.complaint_id} has been waiting for your verification for >24 hours. Please inspect.",
                                    complaint_id=complaint.complaint_id,
                                    title="Pending Verification Reminder",
                                )
                            c_changed = True

                    if current_time > fixed_dt + timedelta(hours=48):
                        if int(getattr(complaint, "warden_escalation_level", 0)) < 2:
                            complaint.warden_escalation_level = 2
                            complaint.add_history(
                                "Pending warden verification >48h. Escalated to App Manager."
                            )
                            if app_mgr_id:
                                self.notification_service.notify(
                                    app_mgr_id,
                                    f"Complaint {complaint.complaint_id} has been waiting for warden verification for >48 hours in {loc.name if loc else complaint.location_id}.",
                                    complaint_id=complaint.complaint_id,
                                    title="Warden Verification Overdue",
                                )
                            c_changed = True

            # 4. Auto-close background check for Waiting for Verification tickets
            if complaint.status in (
                Complaint.WAITING_VERIFICATION,
                STATUS_WAITING_STUDENT,
                "Waiting for Verification",
                "Waiting For Verification",
            ):
                due_dt = parse_date(complaint.verification_due_at)
                if not due_dt:
                    stage_dt = (
                        parse_date(getattr(complaint, "student_stage_at", None))
                        or parse_date(getattr(complaint, "fixed_at", None))
                        or parse_date(complaint.resolved_at)
                        or parse_date(complaint.updated_at)
                    )
                    if stage_dt:
                        due_dt = stage_dt + timedelta(hours=AUTO_CLOSE_HOURS)

                if due_dt:
                    # 24h reminder before auto-close
                    if current_time > (
                        due_dt - timedelta(hours=AUTO_CLOSE_REMINDER_HOURS)
                    ) and not getattr(complaint, "auto_close_reminded", False):
                        complaint.auto_close_reminded = True
                        self.notification_service.notify(
                            complaint.created_by,
                            f"Reminder: Complaint {complaint.complaint_id} will auto-close in 24 hours. Please confirm if fixed.",
                            complaint_id=complaint.complaint_id,
                            title="Auto-Close Reminder",
                        )
                        if complaint.visibility_type in (
                            "Public",
                            "Community",
                            "public",
                            "community",
                        ):
                            for aff_id in self.get_affected_student_ids(
                                complaint.complaint_id
                            ):
                                if aff_id != complaint.created_by:
                                    self.notification_service.notify(
                                        aff_id,
                                        f"Reminder: Community complaint {complaint.complaint_id} will auto-close in 24 hours.",
                                        complaint_id=complaint.complaint_id,
                                        title="Auto-Close Reminder",
                                    )
                        c_changed = True

                    # Expired -> Auto close
                    if current_time > due_dt:
                        complaint.status = STATUS_AUTO_CLOSED
                        complaint.auto_closed = True
                        complaint.closed_at = current_time.strftime("%Y-%m-%d %H:%M:%S")
                        complaint.closed_by = "system"
                        complaint.add_history(
                            "Auto-closed after 48 hours without student response."
                        )
                        self.notification_service.notify(
                            complaint.created_by,
                            f"Complaint {complaint.complaint_id} was automatically closed after 48h of inactivity. You may reopen within 48h if not fixed.",
                            complaint_id=complaint.complaint_id,
                            title="Complaint Auto-Closed",
                        )
                        if complaint.visibility_type in (
                            "Public",
                            "Community",
                            "public",
                            "community",
                        ):
                            for aff_id in self.get_affected_student_ids(
                                complaint.complaint_id
                            ):
                                if aff_id != complaint.created_by:
                                    self.notification_service.notify(
                                        aff_id,
                                        f"Community complaint {complaint.complaint_id} was automatically closed after 48h of inactivity.",
                                        complaint_id=complaint.complaint_id,
                                        title="Complaint Auto-Closed",
                                    )
                        if complaint.assigned_to:
                            self.notification_service.notify(
                                complaint.assigned_to,
                                f"Complaint {complaint.complaint_id} was automatically closed as the student did not respond within 48 hours.",
                                complaint_id=complaint.complaint_id,
                                title="Complaint Auto-Closed",
                            )
                        c_changed = True

            # 5. Check unacknowledged emergencies (>10m)
            if getattr(complaint, "is_emergency", False) and not getattr(
                complaint, "acknowledged_at", None
            ):
                if not getattr(complaint, "emergency_realert_sent", False):
                    c_dt = parse_date(complaint.created_at)
                    if c_dt and current_time >= c_dt + timedelta(minutes=10):
                        complaint.emergency_realert_sent = True
                        c_changed = True

            if c_changed:
                changed_complaints.append(complaint)

        # Save only the complaints that actually changed
        if changed_complaints:
            for mod_c in changed_complaints:
                self.save_complaint(mod_c)

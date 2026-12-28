import logging
from datetime import timedelta

from core.constants import (
    SLA_HOURS,
    normalize_priority,
)
from models.complaint import Complaint
from services.complaint.exceptions import ComplaintConflictError
from utils.helper import now, now_string, parse_date

logger = logging.getLogger(__name__)


class ComplaintCancellationEscalationMixin:
    def change_priority(self, complaint_id, user, new_priority, reason=None):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")
        old_priority = complaint.priority
        norm_priority = normalize_priority(new_priority)
        if norm_priority == old_priority:
            return complaint

        complaint.priority = norm_priority
        created_dt = parse_date(complaint.created_at) or now()
        hours = SLA_HOURS.get(norm_priority, 48)
        if (
            hasattr(self.repository, "get_department_sla_config")
            and complaint.department_id
        ):
            try:
                sla_cfg = self.repository.get_department_sla_config(
                    complaint.department_id
                )
                if sla_cfg:
                    p_norm = norm_priority.lower()
                    if p_norm == "critical":
                        hours = int(sla_cfg.get("critical_duration_hours", hours))
                    elif p_norm == "high":
                        hours = int(sla_cfg.get("high_duration_hours", hours))
                    elif p_norm == "medium":
                        hours = int(sla_cfg.get("medium_duration_hours", hours))
                    elif p_norm in ("normal", "low"):
                        hours = int(sla_cfg.get("normal_duration_hours", hours))
            except Exception:
                pass
        complaint.sla_deadline = (created_dt + timedelta(hours=hours)).isoformat()

        msg = f"Priority changed from {old_priority} to {norm_priority} by {user.name}."
        if reason:
            msg += f" Reason: {reason.strip()}"
        complaint.add_history(msg)
        self.save_complaint(complaint)

        p_order = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}
        if p_order.get(norm_priority, 0) < p_order.get(old_priority, 0):
            loc = self.auth_service.get_location(complaint.location_id)
            warden_id = getattr(loc, "in_charge_id", None)
            app_mgr_id = getattr(loc, "app_manager_id", None)
            alert_msg = f"Complaint {complaint.complaint_id} downgraded from {old_priority} to {norm_priority}. Reason: {reason or 'None'}"
            if warden_id:
                self.notification_service.notify(
                    warden_id,
                    alert_msg,
                    complaint_id=complaint.complaint_id,
                    title="Priority Downgrade Alert",
                )
            if app_mgr_id:
                self.notification_service.notify(
                    app_mgr_id,
                    alert_msg,
                    complaint_id=complaint.complaint_id,
                    title="Priority Downgrade Alert",
                )
        return complaint

    def escalate_complaint(self, complaint_id, user, reason):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")
        if not reason or not reason.strip():
            raise ValueError("Escalation reason is mandatory.")
        if complaint.status in (Complaint.CLOSED, Complaint.AUTO_CLOSED):
            raise ValueError("Closed complaints cannot be escalated.")

        u_role = (user.role or "").lower()
        if u_role == "coordinator":
            location = self.auth_service.get_location(complaint.location_id)
            if location and location.in_charge_id:
                target_id = location.in_charge_id
                target_role = "Warden"
            else:
                target_id = self.get_active_app_manager()
                target_role = "App Manager"

            complaint.escalated = True
            complaint.add_history(
                f"Escalated to {target_role} by Coordinator {user.user_id}. Reason: {reason}"
            )
            self.notification_service.notify(
                target_id,
                f"Escalated complaint: {complaint_id}. Reason: {reason}",
                complaint_id=complaint_id,
                title="Complaint Escalated",
            )

        elif u_role == "location_in_charge":
            app_manager_id = self.get_active_app_manager()
            complaint.escalated = True
            complaint.add_history(
                f"Escalated to App Manager by Warden {user.user_id}. Reason: {reason}"
            )
            self.notification_service.notify(
                app_manager_id,
                f"Escalated complaint: {complaint_id}. Reason: {reason}",
                complaint_id=complaint_id,
                title="Complaint Escalated",
            )

        elif u_role == "app_manager":
            with self._db_conn() as conn:
                row = conn.execute(
                    "SELECT user_id FROM users WHERE role = 'administrator' AND active = 1 LIMIT 1"
                ).fetchone()
                admin_id = row["user_id"] if row else "USR_ADMIN"

            complaint.escalated = True
            complaint.add_history(
                f"Escalated to Admin by App Manager {user.user_id}. Reason: {reason}"
            )
            self.notification_service.notify(
                admin_id,
                f"Escalated complaint: {complaint_id}. Reason: {reason}",
                complaint_id=complaint_id,
                title="Complaint Escalated",
            )
        else:
            raise PermissionError("Your role is not authorized to escalate complaints.")

        self.save_complaint(complaint)
        return complaint

    def request_cancellation(self, complaint_id: str, user, reason: str):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError(f"Complaint {complaint_id} not found.")

        if getattr(complaint, "is_deleted", False):
            raise ValueError("Complaint has been deleted.")

        # Check authorization: must be creator or administrator
        u_role = (getattr(user, "role", "") or "").lower()
        is_creator = (
            complaint.created_by == user.user_id
            or getattr(user, "email", None) == complaint.created_by
        )
        if not is_creator and u_role != "administrator":
            raise PermissionError(
                "Only the reporter or an administrator can request cancellation."
            )

        clean_reason = (reason or "").strip()
        if len(clean_reason) < 3:
            raise ValueError(
                "A reason for cancellation is required (minimum 3 characters)."
            )

        # Disallow cancelling closed/terminal complaints
        if complaint.status in (
            Complaint.CLOSED,
            Complaint.AUTO_CLOSED,
            Complaint.CANCELLED,
            Complaint.REJECTED,
        ):
            raise ValueError(
                f"Cannot request cancellation for a complaint in '{complaint.status}' status."
            )

        if complaint.status == Complaint.CANCELLATION_REQUESTED or getattr(
            complaint, "cancellation_requested", False
        ):
            raise ComplaintConflictError(
                "A cancellation request is already pending review for this complaint."
            )

        complaint.previous_status = complaint.status
        complaint.cancellation_requested = True
        complaint.cancellation_requested_by = user.user_id
        complaint.cancellation_reason = clean_reason
        complaint.cancellation_requested_at = now_string()
        complaint.status = Complaint.CANCELLATION_REQUESTED
        complaint.add_history(
            f"Cancellation requested by {getattr(user, 'name', user.user_id)} ({getattr(user, 'role', 'Student')}): {clean_reason}"
        )
        self.save_complaint(complaint)

        # Notify assigned employee/worker if assigned
        if complaint.assigned_to:
            try:
                self.notification_service.create_notification(
                    receiver_id=complaint.assigned_to,
                    title=f"Cancellation Requested: {complaint.complaint_id}",
                    message=f'Submitter requested cancellation for complaint {complaint.complaint_id}: "{clean_reason}"',
                    reference_type="Complaint",
                    reference_id=complaint.complaint_id,
                    priority="High",
                )
            except Exception:
                pass

        # Notify responsible coordinators
        try:
            mapped_coords = self._get_mapped_coordinators(
                complaint.location_id, complaint.department_id
            )
            for cid in mapped_coords:
                if cid != complaint.assigned_to:
                    self.notification_service.create_notification(
                        receiver_id=cid,
                        title=f"Review Cancellation Request: {complaint.complaint_id}",
                        message=f'{getattr(user, "name", "Student")} requested cancellation for complaint {complaint.complaint_id}: "{clean_reason}". Please review.',
                        reference_type="Complaint",
                        reference_id=complaint.complaint_id,
                        priority="High",
                    )
        except Exception:
            pass

        return complaint

    def approve_cancellation(self, complaint_id: str, user, note: str = ""):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError(f"Complaint {complaint_id} not found.")

        u_role = (getattr(user, "role", "") or "").lower()
        if u_role not in ("administrator", "app_manager", "coordinator", "employee"):
            raise PermissionError(
                "Only coordinators or administrators can approve cancellation requests."
            )

        if u_role in ("coordinator", "employee") and not self.is_coordinator_in_scope(
            user, complaint
        ):
            raise PermissionError(
                "Coordinators can only approve cancellations within their assigned location and department scope."
            )

        if complaint.status != Complaint.CANCELLATION_REQUESTED and not getattr(
            complaint, "cancellation_requested", False
        ):
            raise ValueError(
                f"Complaint {complaint_id} does not have a pending cancellation request."
            )

        decision_note = (note or "").strip() or "Cancellation approved."
        complaint.status = Complaint.CANCELLED
        complaint.cancellation_requested = False
        complaint.cancellation_decided_by = user.user_id
        complaint.cancellation_decided_at = now_string()
        complaint.cancellation_decision_note = decision_note
        complaint.closed_at = now_string()
        complaint.closed_by = user.user_id
        complaint.add_history(
            f"Cancellation approved by {getattr(user, 'name', user.user_id)} ({getattr(user, 'role', 'Coordinator')}): {decision_note}. Status changed to Cancelled."
        )
        self.save_complaint(complaint)

        # Notify reporter
        try:
            self.notification_service.create_notification(
                receiver_id=complaint.created_by,
                title=f"Cancellation Approved: {complaint.complaint_id}",
                message=f"Your cancellation request for complaint {complaint.complaint_id} was approved by {getattr(user, 'name', 'Coordinator')}. Note: {decision_note}",
                reference_type="Complaint",
                reference_id=complaint.complaint_id,
                priority="Normal",
            )
        except Exception:
            pass

        # Notify assigned worker
        if complaint.assigned_to:
            try:
                self.notification_service.create_notification(
                    receiver_id=complaint.assigned_to,
                    title=f"Complaint Cancelled: {complaint.complaint_id}",
                    message=f"Complaint {complaint.complaint_id} was cancelled by {getattr(user, 'name', 'Coordinator')}.",
                    reference_type="Complaint",
                    reference_id=complaint.complaint_id,
                    priority="Normal",
                )
            except Exception:
                pass

        return complaint

    def reject_cancellation(self, complaint_id: str, user, reason: str):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError(f"Complaint {complaint_id} not found.")

        u_role = (getattr(user, "role", "") or "").lower()
        if u_role not in ("administrator", "app_manager", "coordinator", "employee"):
            raise PermissionError(
                "Only coordinators or administrators can reject cancellation requests."
            )

        if u_role in ("coordinator", "employee") and not self.is_coordinator_in_scope(
            user, complaint
        ):
            raise PermissionError(
                "Coordinators can only reject cancellations within their assigned location and department scope."
            )

        if complaint.status != Complaint.CANCELLATION_REQUESTED and not getattr(
            complaint, "cancellation_requested", False
        ):
            raise ValueError(
                f"Complaint {complaint_id} does not have a pending cancellation request."
            )

        clean_reason = (reason or "").strip()
        if not clean_reason:
            raise ValueError(
                "A reason for rejecting the cancellation request is required."
            )

        restored_status = (
            getattr(complaint, "previous_status", None) or Complaint.ASSIGNED
        )
        complaint.status = restored_status
        complaint.cancellation_requested = False
        complaint.cancellation_decided_by = user.user_id
        complaint.cancellation_decided_at = now_string()
        complaint.cancellation_decision_note = clean_reason
        complaint.add_history(
            f"Cancellation rejected by {getattr(user, 'name', user.user_id)} ({getattr(user, 'role', 'Coordinator')}): {clean_reason}. Status restored to {restored_status}."
        )
        self.save_complaint(complaint)

        # Notify reporter
        try:
            self.notification_service.create_notification(
                receiver_id=complaint.created_by,
                title=f"Cancellation Rejected: {complaint.complaint_id}",
                message=f"Your cancellation request for complaint {complaint.complaint_id} was rejected by {getattr(user, 'name', 'Coordinator')}. Reason: {clean_reason}. Status restored to {restored_status}.",
                reference_type="Complaint",
                reference_id=complaint.complaint_id,
                priority="High",
            )
        except Exception:
            pass

        return complaint

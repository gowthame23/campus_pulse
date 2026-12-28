import logging

from core.constants import (
    AFFECTED_CONFIRM_AFTER_HOURS,
    MAX_REOPENS,
    STATUS_ADMIN_REVIEW,
    STATUS_ASSIGNED,
    STATUS_GOING_ON,
    STATUS_FIXED,
    STATUS_AUTO_CLOSED,
    STATUS_CLOSED,
    STATUS_IN_PROGRESS,
    STATUS_WAITING_STUDENT,
)
from models.complaint import Complaint
from models.location_in_charge import LocationInCharge
from models.student import Student
from utils.helper import now, now_string, parse_date

logger = logging.getLogger(__name__)


class ComplaintVerificationReopenMixin:
    def can_verify(self, complaint, user):
        uid = getattr(user, "user_id", str(user))
        if uid in (
            complaint.assigned_to,
            getattr(complaint, "fixed_by", None),
            getattr(complaint, "marked_by", None),
        ):
            return False
        if complaint.creator_role == Student.ROLE:
            if uid == complaint.created_by:
                return True
            if (
                getattr(user, "role", "") == LocationInCharge.ROLE
                and getattr(user, "location_id", "") == complaint.location_id
            ):
                return True
        if complaint.creator_role == LocationInCharge.ROLE:
            return uid == complaint.created_by
        return False

    def verify_fixed(self, complaint_id, user):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")
        if complaint.status not in (
            STATUS_FIXED,
            "Fixed",
            Complaint.WAITING_VERIFICATION,
            "Waiting for Verification",
            "Waiting For Verification",
            "Resolved",
        ):
            raise ValueError("Complaint is not waiting for verification.")

        uid = getattr(user, "user_id", str(user))
        u_role = getattr(user, "role", "").lower()
        u_name = getattr(user, "name", uid)

        if uid in (
            complaint.assigned_to,
            getattr(complaint, "fixed_by", None),
            getattr(complaint, "marked_by", None),
        ):
            raise PermissionError("You cannot verify a complaint you worked on.")

        if u_role != "administrator":
            user_identities = {str(uid).lower()}
            if getattr(user, "email", None):
                user_identities.add(str(user.email).lower())

            is_creator = str(complaint.created_by).lower() in user_identities

            is_affected_allowed = False
            stage_start = parse_date(
                getattr(complaint, "student_stage_at", None)
                or complaint.resolved_at
                or complaint.updated_at
            )
            if (
                stage_start
                and (now() - stage_start).total_seconds()
                >= AFFECTED_CONFIRM_AFTER_HOURS * 3600
            ):
                if self.is_student_affected(complaint_id, uid):
                    is_affected_allowed = True

            if not is_creator and not is_affected_allowed:
                raise PermissionError(
                    "Only the student who filed the complaint, an affected student after 24h, or an administrator can close it."
                )

        now_ts = now_string()
        complaint.status = Complaint.CLOSED
        complaint.closed_at = now_ts
        complaint.closed_by = uid
        complaint.verification_reports.append(
            {"by": uid, "result": "Fixed", "at": now_ts}
        )
        complaint.add_history(f"Verified and closed by {u_name}.")
        self.save_complaint(complaint)

        # Notify coordinator and warden
        if complaint.assigned_to:
            self.notification_service.notify(
                complaint.assigned_to,
                f"Complaint {complaint_id} confirmed fixed and closed by student.",
                complaint_id=complaint_id,
                title="Complaint Closed",
            )
        loc = self.auth_service.get_location(complaint.location_id)
        warden_id = getattr(loc, "in_charge_id", None)
        if warden_id and warden_id != uid:
            self.notification_service.notify(
                warden_id,
                f"Complaint {complaint_id} verified and closed by student.",
                complaint_id=complaint_id,
                title="Complaint Closed",
            )

        try:
            from utils.websocket_manager import manager

            manager.push_sync(
                "coordinator",
                {
                    "event": "complaint_closed",
                    "complaint_id": complaint_id,
                    "status": "Closed",
                },
            )
        except Exception:
            pass

        return complaint

    def report_not_fixed(self, complaint_id, user, reason):
        return self.reopen_complaint(complaint_id, user, reason)

    def reopen_complaint(self, complaint_id, user, reason):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")

        if not (reason or "").strip():
            raise ValueError("Reopen reason is mandatory.")

        uid = getattr(user, "user_id", str(user))
        u_role = getattr(user, "role", "").lower()

        if u_role != "administrator":
            user_identities = {str(uid).lower()}
            if getattr(user, "email", None):
                user_identities.add(str(user.email).lower())

            is_creator = str(complaint.created_by).lower() in user_identities
            is_affected = False
            if complaint.visibility_type in (
                "Public",
                "Community",
                "public",
                "community",
            ):
                if self.is_student_affected(complaint_id, uid):
                    is_affected = True

            if not is_creator and not is_affected:
                raise PermissionError(
                    "Only the student who filed the complaint or an affected student can reopen it."
                )

        valid_status = False
        if complaint.status in (
            STATUS_FIXED,
            "Fixed",
            STATUS_WAITING_STUDENT,
            Complaint.WAITING_VERIFICATION,
            "Waiting for Verification",
            "Waiting For Verification",
            "Resolved",
        ):
            valid_status = True
        elif complaint.status in (
            STATUS_CLOSED,
            STATUS_AUTO_CLOSED,
            Complaint.CLOSED,
            Complaint.AUTO_CLOSED,
        ):
            closed_dt = parse_date(complaint.closed_at)
            if closed_dt and (now() - closed_dt).total_seconds() <= 48 * 3600:
                valid_status = True
            elif not closed_dt:
                valid_status = True

        if not valid_status:
            raise ValueError(
                "Complaint can only be reopened when waiting for verification or within 48 hours of closing."
            )

        complaint.reopen_count = int(getattr(complaint, "reopen_count", 0)) + 1
        complaint.verification_due_at = None
        complaint.student_stage_at = None
        complaint.auto_close_reminded = False

        loc = self.auth_service.get_location(complaint.location_id)
        warden_id = getattr(loc, "in_charge_id", None)

        if complaint.reopen_count < MAX_REOPENS:
            complaint.status = STATUS_GOING_ON
            complaint.requires_warden_check = True
            complaint.reopen_notes = reason
            complaint.add_history(
                f"Student reported Not Fixed (reopen #{complaint.reopen_count}): {reason}. Status set to Going On. Warden inspection initiated."
            )
            self.save_complaint(complaint)

            coord_id = complaint.assigned_to
            if not coord_id and complaint.team_id and hasattr(self, "team_service"):
                team = self.team_service.get_team(complaint.team_id)
                if team:
                    acting_c = self.team_service.get_acting_coordinator(team)
                    if acting_c:
                        coord_id = acting_c.user_id
            if coord_id:
                self.notification_service.notify(
                    coord_id,
                    f"Complaint {complaint_id} reported Not Fixed by student: {reason}. Work must continue under Coordinator.",
                    complaint_id=complaint_id,
                    title="Complaint Not Fixed",
                )

            if warden_id:
                self.notification_service.notify(
                    warden_id,
                    f"DISPUTE / INSPECTION REQUIRED: Student reported complaint {complaint_id} Not Fixed: {reason}. Please inspect on-site.",
                    complaint_id=complaint_id,
                    title="Warden Inspection Required",
                )
            event_name = "complaint_reopened"
        else:
            complaint.status = STATUS_ADMIN_REVIEW
            complaint.admin_review_reason = f"Exceeded maximum reopens ({MAX_REOPENS}). Disputed between student and coordinator: {reason}"
            complaint.add_history(
                f"Complaint escalated to Admin Review after {MAX_REOPENS} reopens."
            )
            self.save_complaint(complaint)

            for admin_u in self.auth_service.list_users(role="administrator"):
                if admin_u.active and not getattr(admin_u, "is_deleted", False):
                    self.notification_service.notify(
                        admin_u.user_id,
                        f"DISPUTED TICKET: Complaint {complaint_id} has been reopened {complaint.reopen_count} times. Requires administrator intervention.",
                        complaint_id=complaint_id,
                        title="Disputed Ticket (Admin Review)",
                    )
            self.notification_service.notify(
                complaint.created_by,
                "Your complaint has reached the maximum reopens and is now under Admin review.",
                complaint_id=complaint_id,
                title="Under Admin Review",
            )
            if complaint.assigned_to:
                self.notification_service.notify(
                    complaint.assigned_to,
                    f"Complaint {complaint_id} reached {MAX_REOPENS} reopens and escalated to Admin Review.",
                    complaint_id=complaint_id,
                    title="Escalated to Admin Review",
                )
            if warden_id:
                self.notification_service.notify(
                    warden_id,
                    f"Complaint {complaint_id} escalated to Admin Review.",
                    complaint_id=complaint_id,
                    title="Escalated to Admin Review",
                )
            event_name = "complaint_admin_review"

        try:
            from utils.websocket_manager import manager

            manager.push_sync(
                "coordinator",
                {
                    "event": event_name,
                    "complaint_id": complaint_id,
                    "status": complaint.status,
                    "reopen_count": complaint.reopen_count,
                },
            )
            manager.push_sync(
                complaint.created_by,
                {
                    "event": event_name,
                    "complaint_id": complaint_id,
                    "status": complaint.status,
                },
            )
        except Exception:
            pass

        return complaint

    def admin_decision(
        self, complaint_id, admin_user, decision, notes="", reassign_to=None
    ):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")

        admin_id = getattr(admin_user, "user_id", str(admin_user))
        admin_name = getattr(admin_user, "name", admin_id)

        if complaint.status not in (STATUS_ADMIN_REVIEW, "Admin Review") and not (
            complaint.reopen_count >= MAX_REOPENS
            and getattr(complaint, "admin_review_reason", None)
        ):
            raise ValueError("Complaint is not in Admin Review status.")

        d_norm = (decision or "").strip().lower()
        loc = self.auth_service.get_location(complaint.location_id)
        warden_id = getattr(loc, "in_charge_id", None)
        now_ts = now_string()

        if d_norm == "close":
            complaint.status = STATUS_CLOSED
            complaint.closed_at = now_ts
            complaint.closed_by = admin_id
            complaint.admin_decision = f"Closed: {notes}"
            complaint.admin_decided_by = admin_id
            complaint.admin_decided_at = now_ts
            complaint.add_history(
                f"Admin Review decision by {admin_name}: Closed. Notes: {notes}"
            )
            self.save_complaint(complaint)

            self.notification_service.notify(
                complaint.created_by,
                f"Your complaint {complaint_id} was reviewed and closed by Admin: {notes}",
                complaint_id=complaint_id,
                title="Admin Decision: Closed",
            )
            if complaint.assigned_to:
                self.notification_service.notify(
                    complaint.assigned_to,
                    f"Complaint {complaint_id} closed by Admin: {notes}",
                    complaint_id=complaint_id,
                    title="Admin Decision: Closed",
                )
            if warden_id:
                self.notification_service.notify(
                    warden_id,
                    f"Complaint {complaint_id} closed by Admin: {notes}",
                    complaint_id=complaint_id,
                    title="Admin Decision: Closed",
                )
        elif d_norm in ("reopen", "reassign"):
            if d_norm == "reassign" or reassign_to:
                if not reassign_to:
                    raise ValueError("Target coordinator is required when reassigning.")
                new_coord = self.auth_service.get_user(reassign_to)
                if not new_coord or (new_coord.role or "").lower() != "coordinator":
                    raise ValueError("Reassign target must be a valid coordinator.")
                complaint.assigned_to = reassign_to
                complaint.assigned_at = now_ts
                complaint.status = STATUS_ASSIGNED
                action_text = f"Reassigned to {new_coord.name}"
            else:
                complaint.status = STATUS_IN_PROGRESS
                action_text = "Reopened"

            complaint.admin_decision = f"{action_text}: {notes}"
            complaint.admin_decided_by = admin_id
            complaint.admin_decided_at = now_ts
            complaint.add_history(
                f"Admin Review decision by {admin_name}: {action_text}. Notes: {notes}"
            )
            self.save_complaint(complaint)

            self.notification_service.notify(
                complaint.created_by,
                f"Your complaint {complaint_id} has been {action_text.lower()} following Admin review.",
                complaint_id=complaint_id,
                title=f"Admin Decision: {action_text}",
            )
            if complaint.assigned_to:
                self.notification_service.notify(
                    complaint.assigned_to,
                    f"Complaint {complaint_id} {action_text.lower()} by Admin: {notes}",
                    complaint_id=complaint_id,
                    title=f"Admin Decision: {action_text}",
                )
            if warden_id:
                self.notification_service.notify(
                    warden_id,
                    f"Complaint {complaint_id} {action_text.lower()} by Admin.",
                    complaint_id=complaint_id,
                    title=f"Admin Decision: {action_text}",
                )
        else:
            raise ValueError("Decision must be 'close', 'reopen', or 'reassign'.")

        try:
            from utils.websocket_manager import manager

            manager.push_sync(
                "coordinator",
                {
                    "event": "complaint_admin_decision",
                    "complaint_id": complaint_id,
                    "status": complaint.status,
                    "admin_decision": complaint.admin_decision,
                },
            )
        except Exception:
            pass

        return complaint

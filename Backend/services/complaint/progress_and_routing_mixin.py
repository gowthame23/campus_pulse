import logging
from typing import Optional

from core.constants import (
    PRESET_PROGRESS_NOTES,
    STATUS_RAISED,
    STATUS_GOING_ON,
    STATUS_BLOCKED,
    STATUS_IN_PROGRESS,
)
from models.complaint import Complaint
from utils.helper import now_string

logger = logging.getLogger(__name__)


class ComplaintProgressAndRoutingMixin:
    def take_complaint(self, complaint_id, user_id):
        from fastapi import HTTPException

        raise HTTPException(
            status_code=410,
            detail="The accept queue has been replaced by team coordinator assignment.",
        )

    def accept_complaint(self, complaint_id, coordinator_id):
        from fastapi import HTTPException

        raise HTTPException(
            status_code=410,
            detail="The accept queue has been replaced by team coordinator assignment.",
        )

    def start_work(self, complaint_id, coordinator_id):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")
        if complaint.status not in (
            Complaint.ASSIGNED,
            Complaint.REOPENED,
            Complaint.SUBMITTED,
            STATUS_RAISED,
            "Complaint Raised",
            STATUS_GOING_ON,
            "Going On",
        ):
            raise ValueError(
                "Complaint must be in Complaint Raised or Going On before starting work."
            )

        if not complaint.assigned_at:
            complaint.assigned_at = now_string()
        if not complaint.assigned_by:
            complaint.assigned_by = coordinator_id
        complaint.awaiting_assign_since = None
        complaint.status = Complaint.IN_PROGRESS
        complaint.assigned_to = coordinator_id
        complaint.started_at = complaint.started_at or now_string()
        complaint.add_history(f"Work started by {coordinator_id}.")
        self.save_complaint(complaint)
        return complaint

    def record_progress(
        self, complaint_id, coordinator_id, note=None, photo_url=None, note_code=None
    ):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")
        if complaint.assigned_to != coordinator_id:
            raise ValueError("You can only update complaints assigned to you.")

        final_note = (note or "").strip()
        if note_code:
            code_upper = note_code.strip().upper()
            if code_upper in PRESET_PROGRESS_NOTES:
                complaint.last_progress_code = code_upper
                if not final_note:
                    final_note = PRESET_PROGRESS_NOTES[code_upper]
            else:
                complaint.last_progress_code = note_code

        if not final_note:
            raise ValueError("Progress note or preset note code is required.")

        msg = f"Progress update: {final_note}"
        if note_code:
            msg += f" [{note_code}]"
        if photo_url:
            msg += " (photo attached)"
        complaint.add_history(msg)
        self.save_complaint(complaint)

        self.notification_service.notify(
            complaint.created_by,
            f"Update on your complaint {complaint.complaint_id}: {final_note}",
            complaint_id=complaint.complaint_id,
            title="Complaint Progress Update",
        )
        return complaint

    def correct_location(self, complaint_id, correct_location_id, user, note=None):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")
        new_loc = self.auth_service.get_location(correct_location_id)
        if not new_loc:
            raise ValueError("Target location not found.")
        if not getattr(new_loc, "active", True):
            raise ValueError("Target location is inactive.")

        old_loc_id = complaint.location_id
        old_loc = self.auth_service.get_location(old_loc_id)
        old_loc_name = old_loc.name if old_loc else old_loc_id
        new_loc_name = new_loc.name or correct_location_id

        complaint.location_id = correct_location_id
        complaint.wrong_location_corrected_at = now_string()
        complaint.wrong_location_corrections = (
            int(getattr(complaint, "wrong_location_corrections", 0) or 0) + 1
        )

        u_name = getattr(user, "name", str(getattr(user, "user_id", user)))
        hist_msg = (
            f"Location corrected from {old_loc_name} to {new_loc_name} by {u_name}."
        )
        if note and note.strip():
            hist_msg += f" Note: {note.strip()}"
        complaint.add_history(hist_msg)

        # Re-route according to new location & team model (Part H2)
        new_team = self.team_service.get_team_for_location_department(
            correct_location_id, complaint.department_id
        )
        current_team_id = getattr(complaint, "team_id", None)
        new_team_id = new_team["team_id"] if new_team else None

        if new_team_id != current_team_id:
            # Belongs to a different team: moves to that team's coordinator to assign
            complaint.team_id = new_team_id
            complaint.status = Complaint.SUBMITTED
            complaint.assigned_to = None
            complaint.awaiting_assign_since = now_string()
            complaint.assign_escalation_level = 0
            complaint.add_history(
                f"Complaint relocated to different team area ({new_loc_name}). Returned to Submitted for new team to assign."
            )
            if new_team:
                acting_coord = self.team_service.get_acting_coordinator(new_team)
                if acting_coord:
                    self.notification_service.notify(
                        acting_coord.user_id,
                        f"Complaint {complaint.complaint_id} relocated to your team: waiting to be assigned.",
                        complaint_id=complaint.complaint_id,
                        title="Relocated Complaint to Assign",
                    )
            else:
                dept_obj = self.auth_service.get_department(complaint.department_id)
                dept_label = dept_obj.name if dept_obj else complaint.department_id
                alert_msg = f"Complaint {complaint.complaint_id} moved to {new_loc_name}/{dept_label} has no team assigned."
                new_w_id = getattr(new_loc, "in_charge_id", None)
                if new_w_id:
                    self.notification_service.notify(
                        new_w_id,
                        alert_msg,
                        complaint_id=complaint.complaint_id,
                        title="Coverage Gap Alert",
                    )
                app_mgr_id = (
                    getattr(new_loc, "app_manager_id", None)
                    or self.get_active_app_manager()
                )
                if app_mgr_id:
                    self.notification_service.notify(
                        app_mgr_id,
                        alert_msg,
                        complaint_id=complaint.complaint_id,
                        title="Coverage Gap Alert",
                    )
        # If same team: stays with current worker or coordinator

        # Notify old warden and new warden
        old_warden_id = getattr(old_loc, "in_charge_id", None)
        new_warden_id = getattr(new_loc, "in_charge_id", None)
        if old_warden_id:
            self.notification_service.notify(
                old_warden_id,
                f"Complaint {complaint.complaint_id} was relocated from {old_loc_name} to {new_loc_name}.",
                complaint_id=complaint.complaint_id,
                title="Complaint Relocated",
            )
        if new_warden_id and new_warden_id != old_warden_id:
            self.notification_service.notify(
                new_warden_id,
                f"Complaint {complaint.complaint_id} was relocated to your location ({new_loc_name}).",
                complaint_id=complaint.complaint_id,
                title="Complaint Relocated to Your Location",
            )

        # Notify student submitter
        self.notification_service.notify(
            complaint.created_by,
            f"The location for your complaint {complaint.complaint_id} was updated to {new_loc_name}.",
            complaint_id=complaint.complaint_id,
            title="Complaint Location Updated",
        )

        self._enrich_sla(complaint)
        self.save_complaint(complaint)
        return complaint

    def reroute_complaint(
        self,
        complaint_id: str,
        destination_department_id: str,
        reason: str,
        actor_id: Optional[str] = None,
    ) -> Complaint:
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError(f"Complaint {complaint_id} not found.")

        dest_dept = self.auth_service.get_department(destination_department_id)
        if not dest_dept:
            raise ValueError(
                f"Destination department {destination_department_id} does not exist."
            )
        if not getattr(dest_dept, "active", True):
            raise ValueError(f"Destination department {dest_dept.name} is inactive.")

        if complaint.department_id == destination_department_id:
            raise ValueError(
                "Complaint is already in this department. Destination department must be different."
            )

        if not reason or not reason.strip():
            raise ValueError("Rerouting requires a mandatory reason.")

        src_dept = self.auth_service.get_department(complaint.department_id)
        src_dept_name = src_dept.name if src_dept else complaint.department_id
        dest_dept_name = dest_dept.name

        actor = self.auth_service.get_user(actor_id) if actor_id else None
        if actor_id:
            if not actor:
                raise PermissionError("Actor not found.")
            actor_role = (actor.role or "").lower()
            if actor_role in ("administrator", "app_manager"):
                allowed = True
            elif actor_role in ("coordinator", "employee"):
                is_src_coord = src_dept and actor_id in (
                    getattr(src_dept, "coordinator_id", None),
                    getattr(src_dept, "coordinator_2_id", None),
                )
                is_dest_coord = actor_id in (
                    getattr(dest_dept, "coordinator_id", None),
                    getattr(dest_dept, "coordinator_2_id", None),
                )
                allowed = bool(is_src_coord or is_dest_coord)
            else:
                allowed = False
            if not allowed:
                raise PermissionError(
                    "You are not authorized to reroute this complaint."
                )

        actor_name = actor.name if actor else (actor_id or "System")
        now_str = now_string()

        # Record history with source, destination, actor, reason, timestamp
        complaint.add_history(
            f"Complaint rerouted from {src_dept_name} to {dest_dept_name} by {actor_name}. Reason: {reason.strip()}"
        )

        complaint.department_id = destination_department_id
        complaint.department_name = dest_dept_name
        complaint.updated_at = now_str

        # Re-link team if exists
        new_team = self.team_service.get_team_for_location_department(
            complaint.location_id, destination_department_id
        )
        complaint.team_id = new_team["team_id"] if new_team else None

        # Revalidate current employee assignment
        if complaint.assigned_to:
            is_worker_eligible = False
            worker_on_leave = self.team_service.is_user_on_leave(
                complaint.assigned_to, department_id=destination_department_id
            )
            if not worker_on_leave:
                with self.auth_service._connect() as conn:
                    m_count = conn.execute(
                        "SELECT COUNT(*) FROM employee_work_memberships WHERE department_id = ? AND location_id = ?",
                        (destination_department_id, complaint.location_id),
                    ).fetchone()[0]
                    if m_count > 0:
                        is_member = conn.execute(
                            "SELECT 1 FROM employee_work_memberships WHERE user_id = ? AND department_id = ? AND location_id = ?",
                            (
                                complaint.assigned_to,
                                destination_department_id,
                                complaint.location_id,
                            ),
                        ).fetchone()
                        is_dept_coord = complaint.assigned_to in (
                            getattr(dest_dept, "coordinator_id", None),
                            getattr(dest_dept, "coordinator_2_id", None),
                        )
                        is_worker_eligible = bool(is_member or is_dept_coord)
                    elif new_team:
                        is_worker_eligible = self.team_service.is_user_in_team(
                            new_team["team_id"], complaint.assigned_to
                        ) or complaint.assigned_to in (
                            new_team.get("coordinator_id"),
                            new_team.get("backup_coordinator_id"),
                        )
                    else:
                        is_worker_eligible = False

            if not is_worker_eligible:
                old_worker = complaint.assigned_to
                complaint.assigned_to = None
                if complaint.status in (Complaint.ASSIGNED, Complaint.IN_PROGRESS):
                    complaint.status = Complaint.SUBMITTED
                complaint.add_history(
                    f"Worker {old_worker} unassigned upon reroute because they are not eligible for {dest_dept_name} at this location."
                )

        self.save_complaint(complaint)

        # Notify responsible coordinators of destination department
        try:
            mapped_coords = self._get_mapped_coordinators(
                complaint.location_id, destination_department_id
            )
            for cid in mapped_coords:
                if cid != actor_id:
                    self.notification_service.create_notification(
                        receiver_id=cid,
                        title=f"Complaint Rerouted to {dest_dept_name}: {complaint.complaint_id}",
                        message=f"Complaint {complaint.complaint_id} was rerouted from {src_dept_name} to {dest_dept_name} by {actor_name}. Reason: {reason.strip()}",
                        reference_type="Complaint",
                        reference_id=complaint.complaint_id,
                        priority="Medium",
                    )
        except Exception:
            pass

        return complaint

    def block_complaint(self, complaint_id, coordinator_id, reason, expected_date=None):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")
        if complaint.assigned_to != coordinator_id:
            raise ValueError("You can only block complaints assigned to you.")
        if not reason or not reason.strip():
            raise ValueError("Block reason is required.")

        complaint.status = STATUS_BLOCKED
        complaint.blocked_reason = reason.strip()
        complaint.blocked_until = expected_date
        complaint.blocked_at = now_string()
        complaint.add_history(
            f"Work paused: {reason.strip()} (Expected: {expected_date or 'TBD'})"
        )
        self.save_complaint(complaint)

        loc = self.auth_service.get_location(complaint.location_id)
        warden_id = getattr(loc, "in_charge_id", None)
        if warden_id:
            self.notification_service.notify(
                warden_id,
                f"Complaint {complaint.complaint_id} blocked: {reason.strip()}",
                complaint_id=complaint.complaint_id,
                title="Complaint Work Paused",
            )
        self.notification_service.notify(
            complaint.created_by,
            f"Work on your complaint {complaint.complaint_id} is temporarily paused: {reason.strip()}",
            complaint_id=complaint.complaint_id,
            title="Complaint Work Paused",
        )
        return complaint

    def unblock_complaint(self, complaint_id, coordinator_id):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")
        if complaint.assigned_to != coordinator_id:
            raise ValueError("You can only resume complaints assigned to you.")
        if complaint.status != STATUS_BLOCKED:
            raise ValueError("Complaint is not currently blocked.")

        complaint.status = STATUS_IN_PROGRESS
        complaint.blocked_reason = None
        complaint.blocked_until = None
        complaint.add_history("Work resumed by coordinator.")
        self.save_complaint(complaint)

        self.notification_service.notify(
            complaint.created_by,
            f"Work on your complaint {complaint.complaint_id} has resumed.",
            complaint_id=complaint.complaint_id,
            title="Complaint Resumed",
        )
        return complaint

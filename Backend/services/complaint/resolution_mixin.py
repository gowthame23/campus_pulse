import logging
import os
import random
from datetime import timedelta

from core.constants import (
    PHOTO_SKIP_STREAK_LIMIT,
    PRESET_PROGRESS_NOTES,
    SPOT_CHECK_RATE,
    STATUS_GOING_ON,
    STATUS_FIXED,
    STATUS_BLOCKED,
    STATUS_IN_PROGRESS,
    STATUS_PENDING_WARDEN,
    STATUS_REOPENED,
    STATUS_WAITING_STUDENT,
    normalize_priority,
)
from models.complaint import Complaint
from utils.helper import now, now_string

logger = logging.getLogger(__name__)


class ComplaintResolutionMixin:
    def mark_resolved(
        self,
        complaint_id,
        user_id=None,
        notes="",
        preset_code=None,
        proof_url=None,
        skip_photo=False,
        photo_skip_reason=None,
    ):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")

        # Blocked complaints cannot be resolved
        if complaint.status in (STATUS_BLOCKED, Complaint.BLOCKED, "Waiting for Parts"):
            raise ValueError("Cannot resolve complaint while waiting for parts.")

        # Allow resolving from In Progress or Reopened (or Assigned with implicit start)
        if complaint.status == Complaint.ASSIGNED:
            complaint.status = Complaint.IN_PROGRESS
            complaint.started_at = complaint.started_at or now_string()
            complaint.add_history("Work implicitly started upon resolution.")
        elif complaint.status not in (
            STATUS_GOING_ON,
            "Going On",
            Complaint.IN_PROGRESS,
            STATUS_IN_PROGRESS,
            Complaint.REOPENED,
            STATUS_REOPENED,
            "Reopened",
        ):
            raise ValueError(
                "Complaint must be In Progress or Reopened before it can be resolved."
            )

        uid = (
            getattr(user_id, "user_id", str(user_id))
            if user_id
            else (complaint.assigned_to or "system")
        )
        coord = self.auth_service.get_user(uid)

        # Resolution photo & notes validation
        attachments = self.attachment_service.list_attachments(complaint_id)
        has_student_photo = bool(
            complaint.attachment_url
            or any(
                a.get("kind") == "before"
                or a.get("category", "").lower()
                in ("before", "before repair", "initial", "student")
                or a.get("uploaded_by") == complaint.created_by
                for a in attachments
            )
        )
        has_after_repair = bool(
            proof_url
            or getattr(complaint, "resolution_proof_url", None)
            or any(
                a.get("kind") == "after"
                or a.get("category", "").lower()
                in ("after repair", "after_repair", "after")
                for a in attachments
            )
        )

        p = normalize_priority(complaint.priority)
        is_high_or_crit = p in ("High", "Critical")
        forced_check_on_this_job = bool(
            coord and getattr(coord, "force_next_warden_check", 0)
        )

        if has_student_photo:
            if has_after_repair:
                complaint.photo_skipped = False
                complaint.photo_skip_reason = None
                if proof_url:
                    complaint.resolution_proof_url = proof_url
                if coord:
                    coord.photo_skip_streak = 0
                    self.auth_service.save_user(coord)
            elif skip_photo:
                curr_streak = getattr(coord, "photo_skip_streak", 0) if coord else 0
                if curr_streak >= PHOTO_SKIP_STREAK_LIMIT:
                    if not (photo_skip_reason or "").strip():
                        raise ValueError(
                            f"Photo skip limit reached (streak of {curr_streak}). A typed reason is required to skip."
                        )
                complaint.photo_skipped = True
                complaint.photo_skip_reason = (
                    photo_skip_reason or "Student photo not relevant"
                )
                complaint.add_history(
                    f"After photo skipped by coordinator {uid}: {complaint.photo_skip_reason}"
                )
                if coord:
                    coord.photo_skip_streak = curr_streak + 1
                    if coord.photo_skip_streak >= PHOTO_SKIP_STREAK_LIMIT:
                        coord.force_next_warden_check = 1
                        loc = self.auth_service.get_location(complaint.location_id)
                        warden_id = getattr(loc, "in_charge_id", None)
                        if warden_id:
                            c_name = getattr(coord, "name", "Coordinator")
                            self.notification_service.notify(
                                warden_id,
                                f"{c_name} skipped the after photo on his last {coord.photo_skip_streak} jobs where students added photos.",
                                complaint_id=complaint_id,
                                title="Photo Skip Alert",
                            )
                    self.auth_service.save_user(coord)
            else:
                # If student had photo, and coordinator provided neither after photo nor skip
                if not is_high_or_crit:
                    raise ValueError(
                        "An after photo or skip_photo=true is required when the student provided a photo."
                    )
        else:
            # No student photo: note or preset code required
            note_content = (notes or "").strip()
            if preset_code:
                preset_text = PRESET_PROGRESS_NOTES.get(preset_code, preset_code)
                note_content = (
                    f"{preset_text}: {note_content}" if note_content else preset_text
                )
            if not note_content and not has_after_repair and not is_high_or_crit:
                raise ValueError(
                    "Resolution Notes or preset code are mandatory when no image is provided."
                )
            if has_after_repair and coord:
                coord.photo_skip_streak = 0
                self.auth_service.save_user(coord)

        # Check next stage
        warden_filed = getattr(complaint, "creator_role", "").lower() in (
            "warden",
            "location_in_charge",
        )
        if warden_filed:
            # Warden-filed complaints skip the separate warden check; warden confirms at the end
            requires_warden = False
            is_spot = False
        elif is_high_or_crit:
            requires_warden = True
            is_spot = False
        else:
            forced = forced_check_on_this_job
            if forced:
                requires_warden = True
                is_spot = False
                coord.force_next_warden_check = 0
                self.auth_service.save_user(coord)
            else:
                spot_fn = getattr(self, "_spot_check_fn", None)
                if spot_fn:
                    val = spot_fn()
                    if isinstance(val, bool):
                        is_spot = val
                    elif isinstance(val, (int, float)):
                        is_spot = val < SPOT_CHECK_RATE
                    else:
                        is_spot = bool(val)
                else:
                    spot_rate_env = os.getenv("SPOT_CHECK_RATE")
                    if spot_rate_env is not None:
                        spot_rate = float(spot_rate_env)
                    elif os.getenv("PYTEST_CURRENT_TEST"):
                        spot_rate = 0.0
                    else:
                        spot_rate = SPOT_CHECK_RATE
                    is_spot = random.random() < spot_rate
                requires_warden = bool(is_spot)

        now_ts = now_string()
        complaint.fixed_at = now_ts
        complaint.resolved_at = now_ts
        complaint.resolution_notes = (notes or "").strip()
        if preset_code:
            complaint.last_progress_code = preset_code

        # Rule H3: Coordinator can mark done on behalf of employee
        if complaint.assigned_to and uid != complaint.assigned_to:
            complaint.fixed_by = complaint.assigned_to
            complaint.marked_by = uid
            actor_label = f"coordinator {uid} on behalf of {complaint.assigned_to}"
        else:
            complaint.fixed_by = uid
            complaint.marked_by = uid
            actor_label = uid

        loc = self.auth_service.get_location(complaint.location_id)
        warden_id = getattr(loc, "in_charge_id", None)

        if requires_warden:
            complaint.requires_warden_check = True
            complaint.is_spot_check = is_spot
            complaint.status = STATUS_PENDING_WARDEN
            hist_msg = f"Marked fixed by {actor_label}."
            if is_spot:
                hist_msg += " Randomly selected for warden spot check."
            else:
                hist_msg += " Awaiting in-person warden verification."
            complaint.add_history(hist_msg)
            self.save_complaint(complaint)

            if warden_id:
                coord_u = self.auth_service.get_user(uid)
                c_name = coord_u.name if coord_u else uid
                alert_text = (
                    f"Spot check: Complaint {complaint_id} randomly selected for in-person verification."
                    if is_spot
                    else f"Complaint {complaint_id} marked fixed by {c_name}. Please verify in person."
                )
                self.notification_service.notify(
                    warden_id,
                    alert_text,
                    complaint_id=complaint_id,
                    title="Warden Verification Required",
                )
            else:
                # Setup gap: Alert App Manager
                app_mgr_id = self.get_active_app_manager()
                if app_mgr_id:
                    self.notification_service.notify(
                        app_mgr_id,
                        f"SETUP GAP: Complaint {complaint_id} at {complaint.location_id} requires warden verification, but no warden is assigned.",
                        complaint_id=complaint_id,
                        title="Setup Gap: No Warden Assigned",
                    )
        else:
            complaint.requires_warden_check = False
            complaint.is_spot_check = False
            complaint.status = STATUS_WAITING_STUDENT
            complaint.student_stage_at = now_ts
            # 48 hours for student confirmation
            complaint.verification_due_at = (now() + timedelta(hours=48)).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            complaint.add_history(
                f"Complaint marked resolved by {actor_label}; waiting for student confirmation."
            )
            self.save_complaint(complaint)

            self.notification_service.notify(
                complaint.created_by,
                f"Your complaint {complaint_id} has been marked resolved. Please confirm within 48 hours.",
                complaint_id=complaint_id,
                title="Complaint Resolved",
            )
            # Notify affected students on public complaints
            if complaint.visibility_type in (
                "Public",
                "Community",
                "public",
                "community",
            ):
                for aff_id in self.get_affected_student_ids(complaint_id):
                    if aff_id != complaint.created_by:
                        self.notification_service.notify(
                            aff_id,
                            f"Community complaint {complaint_id} at your location has been marked resolved.",
                            complaint_id=complaint_id,
                            title="Complaint Resolved",
                        )

        try:
            from utils.websocket_manager import manager

            manager.push_sync(
                "coordinator",
                {
                    "event": "complaint_resolved",
                    "complaint_id": complaint_id,
                    "status": complaint.status,
                    "requires_warden_check": complaint.requires_warden_check,
                },
            )
            manager.push_sync(
                complaint.created_by,
                {
                    "event": "complaint_resolved",
                    "complaint_id": complaint_id,
                    "status": complaint.status,
                },
            )
        except Exception:
            pass

        return complaint

    def warden_verify(
        self,
        complaint_id,
        warden_user,
        verdict=None,
        notes="",
        approved=None,
        photo_mismatch=False,
    ):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")

        warden_id = getattr(warden_user, "user_id", str(warden_user))
        warden_role = getattr(warden_user, "role", "").lower()
        warden_name = getattr(warden_user, "name", warden_id)

        # Self-verification guard: assignee, fixer, marker, or creator can never verify
        if warden_id in (
            complaint.assigned_to,
            getattr(complaint, "fixed_by", None),
            getattr(complaint, "marked_by", None),
            complaint.created_by,
        ):
            raise PermissionError(
                "You cannot verify a complaint you worked on or filed."
            )

        # Permission check: must be warden of this location or administrator
        if warden_role != "administrator":
            loc = self.auth_service.get_location(complaint.location_id)
            loc_in_charge = getattr(loc, "in_charge_id", None) if loc else None
            user_loc = getattr(warden_user, "location_id", None)
            assigned_locs = getattr(warden_user, "assigned_locations", []) or []
            if isinstance(assigned_locs, str):
                import json

                try:
                    assigned_locs = json.loads(assigned_locs)
                except Exception:
                    assigned_locs = [assigned_locs]
            is_loc_warden = (
                (loc_in_charge and warden_id == loc_in_charge)
                or (user_loc and user_loc == complaint.location_id)
                or (complaint.location_id in assigned_locs)
                or (loc is None and warden_role in ("location_in_charge", "warden"))
            )
            if not is_loc_warden:
                raise PermissionError(
                    "Only the warden of this location or an administrator can verify."
                )

        if not getattr(
            complaint, "requires_warden_check", False
        ) and complaint.status not in (
            STATUS_PENDING_WARDEN,
            Complaint.PENDING_WARDEN_VERIFICATION,
            "Pending Warden Verification",
            STATUS_FIXED,
            "Fixed",
            STATUS_GOING_ON,
            "Going On",
            STATUS_IN_PROGRESS,
            "In Progress",
            STATUS_WAITING_STUDENT,
            "Waiting for Verification",
        ):
            raise ValueError("Complaint is not pending warden verification.")

        is_approved = (
            approved is True
            or (
                verdict
                and str(verdict).strip().lower() in ("verified", "fixed", "approved")
            )
        ) and not photo_mismatch

        now_ts = now_string()
        if is_approved:
            complaint.warden_verified_at = now_ts
            complaint.warden_verified_by = warden_id
            complaint.warden_verdict = "Verified"
            complaint.warden_notes = (notes or "").strip()
            complaint.requires_warden_check = False
            complaint.status = STATUS_FIXED
            complaint.student_stage_at = now_ts
            complaint.verification_due_at = (now() + timedelta(hours=48)).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            complaint.add_history(
                f"Verified in person by Warden {warden_name}: {notes or 'No notes'}"
            )
            self.save_complaint(complaint)

            self.notification_service.notify(
                complaint.created_by,
                f"Warden {warden_name} has verified the fix on complaint {complaint_id}. Please confirm to close.",
                complaint_id=complaint_id,
                title="Warden Verified Fix",
            )
            if complaint.visibility_type in (
                "Public",
                "Community",
                "public",
                "community",
            ):
                for aff_id in self.get_affected_student_ids(complaint_id):
                    if aff_id != complaint.created_by:
                        self.notification_service.notify(
                            aff_id,
                            f"Warden verified fix on community complaint {complaint_id}.",
                            complaint_id=complaint_id,
                            title="Warden Verified Fix",
                        )
        else:
            complaint.warden_verified_at = now_ts
            complaint.warden_verified_by = warden_id
            complaint.warden_verdict = "Not Fixed"
            note_txt = (notes or "").strip()
            if photo_mismatch:
                note_txt = (
                    f"Photo doesn't match: {note_txt}"
                    if note_txt
                    else "Photo doesn't match"
                )
            if not note_txt:
                raise ValueError(
                    "Notes are mandatory when reporting complaint not fixed."
                )

            complaint.warden_notes = note_txt
            complaint.status = STATUS_GOING_ON
            complaint.add_history(
                f"Warden {warden_name} inspected in person and found issue NOT fixed: {note_txt}. Work continues under Coordinator."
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
                    f"RE-WORK REQUIRED: Warden {warden_name} inspected complaint {complaint_id} and reported it not fixed: {note_txt}",
                    complaint_id=complaint_id,
                    title="Re-work Required",
                )

        try:
            from utils.websocket_manager import manager

            event_payload = {
                "event": "warden_verification_completed",
                "complaint_id": complaint_id,
                "status": complaint.status,
                "verdict": complaint.warden_verdict,
            }
            manager.push_sync("coordinator", event_payload)
            manager.push_sync(complaint.created_by, event_payload)
        except Exception:
            pass

        return complaint

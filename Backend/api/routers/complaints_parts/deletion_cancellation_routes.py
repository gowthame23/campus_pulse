from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from services.complaint_service import ComplaintConflictError

from api.dependencies import (
    get_audit_service,
    get_complaint_service,
)
from api.schemas import (
    ComplaintDeleteRequestPayload,
    ComplaintCancellationRequestPayload,
    ComplaintCancellationReviewPayload,
    ComplaintCancellationRejectPayload,
    ComplaintResponse,
)
from api.security import get_current_user, require_roles
from models.administrator import Administrator
from models.app_manager import AppManager
from models.complaint import Complaint
from models.coordinator import Coordinator
from utils.logger import get_logger

logger = get_logger(__name__)


from api.routers.complaints_parts.formatting_helpers import (
    _broadcast_complaint_event,
    _format_complaint,
)
from api.routers.complaints_parts.visibility_helpers import (
    _ensure_visible,
)

router = APIRouter(prefix="/complaints", tags=["complaints"])


@router.delete("/{complaint_id}")
def delete_complaint(
    complaint_id: str,
    payload: ComplaintDeleteRequestPayload = None,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
    audit_service=Depends(get_audit_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )

    _ensure_visible(complaint, current_user, complaint_service)
    u_role = (current_user.role or "").lower()
    reason = (
        payload.reason if payload and payload.reason else ""
    ).strip() or "No reason provided."

    # 1. Administrator or App Manager -> Direct Soft Delete
    if u_role in ("administrator", "app_manager"):
        old_value = complaint.to_dict()
        complaint.archived = True
        complaint.is_deleted = True
        complaint.deletion_requested = False
        from utils.helper import now_string

        complaint.deleted_at = now_string()
        complaint.deleted_by = current_user.user_id
        complaint.add_history(f"Deleted by {current_user.name} ({current_user.role}).")
        complaint_service.save_complaint(complaint)

        audit_service.log_event(
            module="Complaint",
            entity_type="Complaint",
            entity_id=complaint_id,
            action="DELETE",
            performed_by=current_user.user_id,
            performed_role=current_user.role,
            old_value=old_value,
            new_value={"is_deleted": True, "deleted_at": complaint.deleted_at},
            description=f"Admin soft-deleted complaint {complaint_id}",
        )
        return {
            "message": "Complaint deleted successfully.",
            "complaint_id": complaint_id,
            "status": "deleted",
        }

    # 2. Coordinator or Location In-Charge (Warden) -> Submit Deletion Request to App Manager
    elif u_role in ("coordinator", "location_in_charge"):
        from utils.helper import now_string

        complaint.deletion_requested = True
        complaint.deletion_requested_by = current_user.user_id
        complaint.deletion_requested_name = current_user.name
        complaint.deletion_requested_role = current_user.role
        complaint.deletion_reason = reason
        complaint.deletion_requested_at = now_string()
        complaint.add_history(
            f"Deletion requested by {current_user.name} ({current_user.role}): {reason}"
        )
        complaint_service.save_complaint(complaint)

        # Send High Priority Notification to App Manager(s)
        try:
            auth_svc = complaint_service.auth_service
            app_managers = auth_svc.list_users(role="app_manager")
            target_managers = [
                mgr
                for mgr in app_managers
                if auth_svc.is_app_manager_assigned(mgr.user_id, complaint.location_id)
            ]
            if not target_managers:
                target_managers = app_managers

            for mgr in target_managers:
                complaint_service.notification_service.create_notification(
                    receiver_id=mgr.user_id,
                    title=f"Deletion Requested: {complaint_id}",
                    message=f'{current_user.name} ({current_user.role}) requested deletion of ticket {complaint_id}: "{reason}". Click to review.',
                    reference_type="Complaint",
                    reference_id=complaint_id,
                    priority="High",
                )
        except Exception:
            pass

        return {
            "message": "Deletion request submitted to App Manager for approval.",
            "complaint_id": complaint_id,
            "status": "deletion_requested",
        }

    # 3. Student -> Direct Soft Delete if status is Submitted and complaint is not assigned
    elif u_role == "student":
        allowed_creators = {current_user.user_id}
        if getattr(current_user, "email", None):
            allowed_creators.add(current_user.email)
        if complaint.created_by not in allowed_creators:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only delete your own complaints.",
            )
        if complaint.status != Complaint.SUBMITTED or complaint.assigned_to:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Complaints can only be deleted in Submitted status without an assignee. Assigned complaints cannot be deleted directly; please submit a cancellation request instead.",
            )
        old_value = complaint.to_dict()
        complaint.archived = True
        complaint.is_deleted = True
        from utils.helper import now_string

        complaint.deleted_at = now_string()
        complaint.deleted_by = current_user.user_id
        complaint.add_history(f"Soft deleted by student {current_user.name}.")
        complaint_service.save_complaint(complaint)
        audit_service.log_event(
            module="Complaint",
            entity_type="Complaint",
            entity_id=complaint_id,
            action="DELETE",
            performed_by=current_user.user_id,
            performed_role=current_user.role,
            old_value=old_value,
            new_value={"is_deleted": True, "deleted_at": complaint.deleted_at},
            description=f"Student soft-deleted unassigned complaint {complaint_id}",
        )
        return {
            "message": "Complaint deleted successfully.",
            "complaint_id": complaint_id,
            "status": "deleted",
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized to delete complaint.",
        )


@router.post("/{complaint_id}/approve-deletion", response_model=ComplaintResponse)
def approve_deletion(
    complaint_id: str,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    complaint_service=Depends(get_complaint_service),
    audit_service=Depends(get_audit_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )

    old_value = complaint.to_dict()
    complaint.archived = True
    complaint.is_deleted = True
    complaint.deletion_requested = False
    from utils.helper import now_string

    complaint.deleted_at = now_string()
    complaint.deleted_by = current_user.user_id
    complaint.add_history(
        f"Deletion approved by {current_user.name} ({current_user.role}). Complaint soft-deleted."
    )
    complaint_service.save_complaint(complaint)

    if complaint.deletion_requested_by:
        try:
            complaint_service.notification_service.create_notification(
                receiver_id=complaint.deletion_requested_by,
                title=f"Deletion Approved: {complaint_id}",
                message=f"Your deletion request for ticket {complaint_id} was approved by {current_user.name}.",
                reference_type="Complaint",
                reference_id=complaint_id,
                priority="Normal",
            )
        except Exception:
            pass

    audit_service.log(
        current_user.user_id,
        "Approve Complaint Deletion",
        complaint_id,
        old_value=old_value,
        new_value={"is_deleted": True, "deleted_at": complaint.deleted_at},
    )
    return _format_complaint(complaint, complaint_service)


@router.post("/{complaint_id}/reject-deletion", response_model=ComplaintResponse)
def reject_deletion(
    complaint_id: str,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )

    req_by = complaint.deletion_requested_by
    complaint.deletion_requested = False
    complaint.add_history(
        f"Deletion request rejected by {current_user.name} ({current_user.role})."
    )
    complaint_service.save_complaint(complaint)

    if req_by:
        try:
            complaint_service.notification_service.create_notification(
                receiver_id=req_by,
                title=f"Deletion Request Rejected: {complaint_id}",
                message=f"Your deletion request for ticket {complaint_id} was rejected by {current_user.name}.",
                reference_type="Complaint",
                reference_id=complaint_id,
                priority="Normal",
            )
        except Exception:
            pass

    return _format_complaint(complaint, complaint_service)


@router.post("/{complaint_id}/request-cancellation", response_model=ComplaintResponse)
def request_cancellation(
    complaint_id: str,
    payload: ComplaintCancellationRequestPayload,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
    audit_service=Depends(get_audit_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)
    try:
        old_val = complaint.to_dict()
        updated = complaint_service.request_cancellation(
            complaint_id=complaint_id,
            user=current_user,
            reason=payload.reason,
        )
        audit_service.log_event(
            module="Complaint",
            entity_type="Complaint",
            entity_id=complaint_id,
            action="REQUEST_CANCELLATION",
            performed_by=current_user.user_id,
            performed_role=current_user.role,
            old_value=old_val,
            new_value={"status": updated.status, "cancellation_reason": payload.reason},
            description=f"Cancellation requested for {complaint_id}: {payload.reason}",
        )
        _broadcast_complaint_event(
            "complaint_cancellation_requested", updated, {"reason": payload.reason}
        )
        _broadcast_complaint_event("complaint_updated", updated)
        return _format_complaint(updated, complaint_service)
    except ComplaintConflictError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/{complaint_id}/approve-cancellation", response_model=ComplaintResponse)
def approve_cancellation(
    complaint_id: str,
    payload: Optional[ComplaintCancellationReviewPayload] = None,
    current_user=Depends(
        require_roles(Coordinator.ROLE, Administrator.ROLE, AppManager.ROLE)
    ),
    complaint_service=Depends(get_complaint_service),
    audit_service=Depends(get_audit_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)
    note = payload.note if payload and payload.note else ""
    try:
        old_val = complaint.to_dict()
        updated = complaint_service.approve_cancellation(
            complaint_id=complaint_id,
            user=current_user,
            note=note,
        )
        audit_service.log_event(
            module="Complaint",
            entity_type="Complaint",
            entity_id=complaint_id,
            action="APPROVE_CANCELLATION",
            performed_by=current_user.user_id,
            performed_role=current_user.role,
            old_value=old_val,
            new_value={"status": updated.status, "note": note},
            description=f"Cancellation approved for {complaint_id}",
        )
        _broadcast_complaint_event("complaint_cancelled", updated, {"note": note})
        _broadcast_complaint_event("complaint_updated", updated)
        return _format_complaint(updated, complaint_service)
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/{complaint_id}/reject-cancellation", response_model=ComplaintResponse)
def reject_cancellation(
    complaint_id: str,
    payload: ComplaintCancellationRejectPayload,
    current_user=Depends(
        require_roles(Coordinator.ROLE, Administrator.ROLE, AppManager.ROLE)
    ),
    complaint_service=Depends(get_complaint_service),
    audit_service=Depends(get_audit_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)
    try:
        old_val = complaint.to_dict()
        updated = complaint_service.reject_cancellation(
            complaint_id=complaint_id,
            user=current_user,
            reason=payload.reason,
        )
        audit_service.log_event(
            module="Complaint",
            entity_type="Complaint",
            entity_id=complaint_id,
            action="REJECT_CANCELLATION",
            performed_by=current_user.user_id,
            performed_role=current_user.role,
            old_value=old_val,
            new_value={"status": updated.status, "reason": payload.reason},
            description=f"Cancellation rejected for {complaint_id}: {payload.reason}",
        )
        _broadcast_complaint_event(
            "complaint_cancellation_rejected", updated, {"reason": payload.reason}
        )
        _broadcast_complaint_event("complaint_updated", updated)
        return _format_complaint(updated, complaint_service)
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

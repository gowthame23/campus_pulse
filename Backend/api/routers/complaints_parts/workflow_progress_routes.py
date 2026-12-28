from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from services.complaint_service import ComplaintConflictError

from api.dependencies import (
    get_audit_service,
    get_complaint_service,
)
from api.schemas import (
    ComplaintAssignRequest,
    ComplaintRerouteRequest,
    ComplaintResponse,
    ComplaintReturnRequest,
    ComplaintWrongLocationRequest,
)
from api.security import get_current_user, require_roles
from models.administrator import Administrator
from models.app_manager import AppManager
from models.coordinator import Coordinator
from models.location_in_charge import LocationInCharge
from models.student import Student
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


class ComplaintProgressRequest(BaseModel):
    note_code: Optional[str] = None
    note: Optional[str] = None
    photo_url: Optional[str] = None


class ComplaintBlockRequest(BaseModel):
    reason: str
    expected_date: Optional[str] = None


@router.post("/{complaint_id}/take", response_model=ComplaintResponse)
@router.post("/{complaint_id}/accept", response_model=ComplaintResponse)
def accept_complaint(
    complaint_id: str,
    current_user=Depends(require_roles(Coordinator.ROLE, Administrator.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)

    u_role = (current_user.role or "").lower()
    if u_role in ("coordinator", "employee"):
        is_coord = complaint_service.auth_service.is_coordinator_assigned(
            current_user.user_id, complaint.location_id, complaint.department_id
        )
        if (
            not is_coord
            and getattr(complaint, "team_id", None)
            and hasattr(complaint_service, "team_service")
        ):
            team = complaint_service.team_service.get_team(complaint.team_id)
            if team:
                acting = complaint_service.team_service.get_acting_coordinator(team)
                if acting and acting.user_id == current_user.user_id:
                    is_coord = True
        if not is_coord:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to coordinate complaints for this department.",
            )

    try:
        complaint = complaint_service.accept_complaint(
            complaint_id, current_user.user_id
        )
        try:
            from utils.websocket_manager import manager

            event = {
                "event": "complaint_accepted",
                "complaint_id": complaint_id,
                "assigned_to": current_user.user_id,
                "status": "In Progress",
            }
            manager.push_sync("coordinator", event)
            manager.push_sync(complaint.created_by, event)
            loc = complaint_service.auth_service.get_location(complaint.location_id)
            if loc and getattr(loc, "in_charge_id", None):
                manager.push_sync(loc.in_charge_id, event)
            _broadcast_complaint_event(
                "complaint_accepted", complaint, {"assigned_to": current_user.user_id}
            )
            _broadcast_complaint_event("complaint_updated", complaint)
        except Exception:
            pass
        return _format_complaint(complaint, complaint_service)
    except ComplaintConflictError as c_err:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(c_err))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/{complaint_id}/start", response_model=ComplaintResponse)
@router.post("/{complaint_id}/start-work", response_model=ComplaintResponse)
def start_work_on_complaint(
    complaint_id: str,
    current_user=Depends(require_roles(Coordinator.ROLE, Administrator.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)
    try:
        complaint = complaint_service.start_work(complaint_id, current_user.user_id)
        _broadcast_complaint_event("complaint_updated", complaint)
        return _format_complaint(complaint, complaint_service)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/{complaint_id}/progress", response_model=ComplaintResponse)
@router.post("/{complaint_id}/progress-notes", response_model=ComplaintResponse)
def record_complaint_progress(
    complaint_id: str,
    payload: ComplaintProgressRequest,
    current_user=Depends(require_roles(Coordinator.ROLE, Administrator.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)
    try:
        complaint = complaint_service.record_progress(
            complaint_id,
            current_user.user_id,
            note=payload.note,
            photo_url=payload.photo_url,
            note_code=payload.note_code,
        )
        _broadcast_complaint_event("complaint_updated", complaint)
        return _format_complaint(complaint, complaint_service)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/{complaint_id}/block", response_model=ComplaintResponse)
@router.post("/{complaint_id}/pause", response_model=ComplaintResponse)
def block_complaint(
    complaint_id: str,
    payload: ComplaintBlockRequest,
    current_user=Depends(require_roles(Coordinator.ROLE, Administrator.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)
    try:
        complaint = complaint_service.block_complaint(
            complaint_id, current_user.user_id, payload.reason, payload.expected_date
        )
        _broadcast_complaint_event("complaint_updated", complaint)
        return _format_complaint(complaint, complaint_service)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/{complaint_id}/unblock", response_model=ComplaintResponse)
@router.post("/{complaint_id}/resume", response_model=ComplaintResponse)
def unblock_complaint(
    complaint_id: str,
    current_user=Depends(require_roles(Coordinator.ROLE, Administrator.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)
    try:
        complaint = complaint_service.unblock_complaint(
            complaint_id, current_user.user_id
        )
        _broadcast_complaint_event("complaint_updated", complaint)
        return _format_complaint(complaint, complaint_service)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/{complaint_id}/close", response_model=ComplaintResponse)
@router.post("/{complaint_id}/confirm", response_model=ComplaintResponse)
def close_complaint(
    complaint_id: str,
    current_user=Depends(
        require_roles(Student.ROLE, LocationInCharge.ROLE, Administrator.ROLE)
    ),
    complaint_service=Depends(get_complaint_service),
):
    # Backwards-compatible alias for the explicit verification endpoint.
    try:
        complaint = complaint_service.verify_fixed(complaint_id, current_user)
        return _format_complaint(complaint, complaint_service)
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.get("/{complaint_id}/eligible-assignees")
def get_eligible_assignees(
    complaint_id: str,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)
    try:
        return complaint_service.get_eligible_assignees(complaint_id)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/{complaint_id}/reassign", response_model=ComplaintResponse)
@router.post("/{complaint_id}/assign", response_model=ComplaintResponse)
def assign_complaint(
    complaint_id: str,
    payload: ComplaintAssignRequest,
    current_user=Depends(
        require_roles(
            Administrator.ROLE, Coordinator.ROLE, AppManager.ROLE, LocationInCharge.ROLE
        )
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

    target_id = payload.assigned_to or payload.assignee_id or payload.coordinator_id
    if not target_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Target assignee is required.",
        )

    old_assigned = complaint.assigned_to
    is_reassign = bool(old_assigned and old_assigned != target_id)

    try:
        complaint = complaint_service.assign_work(
            complaint_id,
            target_id,
            reason=payload.reason,
            actor_id=current_user.user_id,
        )
        action_name = "REASSIGN_COMPLAINT" if is_reassign else "ASSIGN_COMPLAINT"
        audit_service.log(
            current_user.user_id,
            action_name,
            complaint_id,
            old_value={"assigned_to": old_assigned},
            new_value={"assigned_to": target_id, "reason": payload.reason},
        )
        return _format_complaint(complaint, complaint_service)
    except ComplaintConflictError as c_err:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(c_err))
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/{complaint_id}/reroute", response_model=ComplaintResponse)
def reroute_complaint(
    complaint_id: str,
    payload: ComplaintRerouteRequest,
    current_user=Depends(
        require_roles(
            Administrator.ROLE, Coordinator.ROLE, AppManager.ROLE, LocationInCharge.ROLE
        )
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

    u_role = (current_user.role or "").lower()
    if u_role in ("coordinator", "employee"):
        if not complaint_service.is_coordinator_in_scope(current_user, complaint):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to reroute complaints from this department.",
            )

    old_dept_id = complaint.department_id
    try:
        updated = complaint_service.reroute_complaint(
            complaint_id=complaint_id,
            destination_department_id=payload.destination_department_id,
            reason=payload.reason,
            actor_id=current_user.user_id,
        )
        audit_service.log(
            current_user.user_id,
            "REROUTE_COMPLAINT",
            complaint_id,
            old_value={"department_id": old_dept_id},
            new_value={
                "department_id": payload.destination_department_id,
                "reason": payload.reason,
            },
        )
        _broadcast_complaint_event(
            "complaint_rerouted",
            updated,
            {
                "source_department_id": old_dept_id,
                "destination_department_id": payload.destination_department_id,
                "reason": payload.reason,
            },
        )
        _broadcast_complaint_event("complaint_updated", updated)
        return _format_complaint(updated, complaint_service)
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as v_err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(v_err))
    except ComplaintConflictError as c_err:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(c_err))


@router.post("/{complaint_id}/return", response_model=ComplaintResponse)
def return_complaint_to_coordinator(
    complaint_id: str,
    payload: ComplaintReturnRequest,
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
        complaint = complaint_service.return_to_coordinator(
            complaint_id, current_user.user_id, reason=payload.reason
        )
        audit_service.log(
            current_user.user_id,
            "RETURN_COMPLAINT",
            complaint_id,
            new_value={"reason": payload.reason},
        )
        return _format_complaint(complaint, complaint_service)
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/{complaint_id}/wrong-location", response_model=ComplaintResponse)
def report_wrong_location(
    complaint_id: str,
    payload: ComplaintWrongLocationRequest,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
    audit_service=Depends(get_audit_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )

    u_role = (current_user.role or "").lower()
    is_assignee = complaint.assigned_to == current_user.user_id
    is_warden = u_role in (
        "location_in_charge",
        "warden",
    ) and complaint_service.auth_service.is_warden_assigned(
        current_user.user_id, complaint.location_id
    )
    is_mgr_or_admin = u_role in ("app_manager", "administrator")

    if not (is_assignee or is_warden or is_mgr_or_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the assigned coordinator, Warden, App Manager, or Admin can report a wrong location.",
        )

    old_location_id = complaint.location_id
    try:
        complaint = complaint_service.correct_location(
            complaint_id,
            payload.correct_location_id,
            user=current_user,
            note=payload.note,
        )
        audit_service.log(
            current_user.user_id,
            "CORRECT_LOCATION",
            complaint_id,
            old_value={"location_id": old_location_id},
            new_value={
                "location_id": payload.correct_location_id,
                "note": payload.note,
            },
        )
        return _format_complaint(complaint, complaint_service)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

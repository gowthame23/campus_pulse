from fastapi import APIRouter, Depends, HTTPException, status

from core.constants import (
    STATUS_GOING_ON,
)

from api.dependencies import (
    get_audit_service,
    get_complaint_service,
)
from api.schemas import (
    ComplaintReopenRequest,
    ComplaintResolveRequest,
    ComplaintResponse,
    ComplaintStatusRequest,
    ComplaintUpdateRequest,
    WardenVerifyRequest,
    AdminDecisionRequest,
)
from api.security import get_current_user, require_roles, require_feature
from models.administrator import Administrator
from models.complaint import Complaint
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


@router.patch("/{complaint_id}/status", response_model=ComplaintResponse)
def update_status(
    complaint_id: str,
    payload: ComplaintStatusRequest,
    current_user=Depends(require_roles(Coordinator.ROLE, Administrator.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )

    u_role = current_user.role.lower()
    if (
        u_role in ("coordinator", "employee")
        and complaint.assigned_to != current_user.user_id
    ):
        is_coord = False
        if complaint.team_id and hasattr(complaint_service, "team_service"):
            team = complaint_service.team_service.get_team(complaint.team_id)
            if team:
                acting = complaint_service.team_service.get_acting_coordinator(team)
                if acting and acting.user_id == current_user.user_id:
                    is_coord = True
        if not is_coord:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only change status for complaints assigned to you or in your team.",
            )

    target_status = payload.status
    if target_status == "Assigned":
        if complaint.status not in (
            Complaint.PENDING,
            Complaint.SUBMITTED,
            Complaint.REOPENED,
            "Complaint Raised",
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only transition to Assigned from Pending, Submitted, or Reopened status.",
            )
        try:
            if u_role in ("coordinator", "employee"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Please assign this complaint using the assign endpoint.",
                )
            else:
                complaint.status = Complaint.ASSIGNED
                complaint.add_history(
                    f"Status changed to Assigned by {current_user.name}."
                )
                complaint_service.save_complaint(complaint)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    elif target_status in ("In Progress", "Going On", Complaint.IN_PROGRESS):
        if complaint.status not in (
            Complaint.ASSIGNED,
            Complaint.REOPENED,
            "Going On",
            "Assigned",
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Can only transition to In Progress from Assigned, Reopened, or Going On status.",
            )
        try:
            if u_role in ("coordinator", "employee"):
                complaint = complaint_service.start_work(
                    complaint_id, current_user.user_id
                )
            else:
                complaint.status = Complaint.IN_PROGRESS
                complaint.add_history(
                    f"Status changed to In Progress by {current_user.name}."
                )
                complaint_service.save_complaint(complaint)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported status transition.",
        )

    return _format_complaint(complaint, complaint_service)


@router.put("/{complaint_id}/resolve", response_model=ComplaintResponse)
@router.post("/{complaint_id}/resolve", response_model=ComplaintResponse)
@router.post("/{complaint_id}/done", response_model=ComplaintResponse)
def resolve_complaint(
    complaint_id: str,
    payload: ComplaintResolveRequest,
    current_user=Depends(require_roles(Coordinator.ROLE, Administrator.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    if complaint.status not in (
        STATUS_GOING_ON,
        "Going On",
        Complaint.IN_PROGRESS,
        Complaint.ASSIGNED,
        "In Progress",
        "Assigned",
        "Reopened",
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complaint must be Going On before it can be resolved.",
        )

    u_role = current_user.role.lower()
    if u_role == "employee" and complaint.assigned_to != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only resolve complaints assigned to you.",
        )
    if u_role == "coordinator" and complaint.assigned_to != current_user.user_id:
        is_team_coord = False
        if complaint.team_id and hasattr(complaint_service, "team_service"):
            team = complaint_service.team_service.get_team(complaint.team_id)
            if team:
                acting = complaint_service.team_service.get_acting_coordinator(team)
                if acting and acting.user_id == current_user.user_id:
                    is_team_coord = True
        if not is_team_coord:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only resolve complaints assigned to you or in your team.",
            )
    try:
        complaint = complaint_service.mark_resolved(
            complaint_id,
            current_user.user_id,
            notes=payload.notes or "",
            preset_code=payload.preset_code,
            proof_url=payload.proof_url,
            skip_photo=bool(payload.skip_photo or payload.photo_skipped),
            photo_skip_reason=payload.photo_skip_reason,
        )
        _broadcast_complaint_event("complaint_updated", complaint)
        _broadcast_complaint_event("health_map_changed", complaint)
        return _format_complaint(complaint, complaint_service)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.put("/{complaint_id}/warden-verify", response_model=ComplaintResponse)
@router.post("/{complaint_id}/warden-verify", response_model=ComplaintResponse)
def warden_verify_complaint(
    complaint_id: str,
    payload: WardenVerifyRequest,
    current_user=Depends(require_roles(LocationInCharge.ROLE, Administrator.ROLE)),
    _feature=Depends(require_feature("warden_inspection")),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)
    try:
        complaint = complaint_service.warden_verify(
            complaint_id,
            current_user,
            verdict=payload.verdict,
            notes=payload.notes or "",
            approved=payload.approved,
            photo_mismatch=bool(payload.photo_mismatch),
        )
        _broadcast_complaint_event("complaint_updated", complaint)
        _broadcast_complaint_event("health_map_changed", complaint)
        return _format_complaint(complaint, complaint_service)
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.put("/{complaint_id}/verify", response_model=ComplaintResponse)
@router.post("/{complaint_id}/verify", response_model=ComplaintResponse)
def verify_complaint(
    complaint_id: str,
    current_user=Depends(
        require_roles(Student.ROLE, LocationInCharge.ROLE, Administrator.ROLE)
    ),
    complaint_service=Depends(get_complaint_service),
):
    try:
        complaint = complaint_service.verify_fixed(complaint_id, current_user)
        _broadcast_complaint_event("complaint_updated", complaint)
        _broadcast_complaint_event("health_map_changed", complaint)
        return _format_complaint(complaint, complaint_service)
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/{complaint_id}/reopen", response_model=ComplaintResponse)
def reopen_complaint(
    complaint_id: str,
    payload: ComplaintReopenRequest,
    current_user=Depends(
        require_roles(Student.ROLE, LocationInCharge.ROLE, Administrator.ROLE)
    ),
    complaint_service=Depends(get_complaint_service),
):
    try:
        complaint = complaint_service.reopen_complaint(
            complaint_id, current_user, payload.reason
        )
        _broadcast_complaint_event("complaint_updated", complaint)
        _broadcast_complaint_event("health_map_changed", complaint)
        return _format_complaint(complaint, complaint_service)
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/{complaint_id}/admin-decision", response_model=ComplaintResponse)
def admin_decision_on_complaint(
    complaint_id: str,
    payload: AdminDecisionRequest,
    current_user=Depends(require_roles(Administrator.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    try:
        reassign_target = payload.reassign_to or payload.assign_to
        complaint = complaint_service.admin_decision(
            complaint_id, current_user, payload.decision, payload.notes, reassign_target
        )
        _broadcast_complaint_event("complaint_updated", complaint)
        _broadcast_complaint_event("health_map_changed", complaint)
        return _format_complaint(complaint, complaint_service)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.patch("/{complaint_id}", response_model=ComplaintResponse)
def update_complaint(
    complaint_id: str,
    payload: ComplaintUpdateRequest,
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

    # Rule: only the owner, an Administrator or an App Manager can edit a complaint
    if (
        u_role not in ("administrator", "app_manager")
        and complaint.created_by != current_user.user_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own complaints.",
        )

    # Rule: Student can only edit while status is Submitted
    if u_role == "student" and complaint.status != Complaint.SUBMITTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complaints can only be edited while in Submitted status.",
        )

    if complaint.status in (
        Complaint.CLOSED,
        Complaint.AUTO_CLOSED,
        Complaint.WAITING_VERIFICATION,
        Complaint.RESOLVED,
    ):
        if payload.status is None and payload.archived is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot edit complaint details after resolution unless reopened.",
            )

    old_value = complaint.to_dict()

    # Hierarchy validation for edited fields
    auth_service = complaint_service.auth_service
    loc_or_dept_changed = False
    if payload.location_id and payload.location_id != complaint.location_id:
        loc = auth_service.get_location(payload.location_id)
        if not loc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Location does not exist.",
            )
        if u_role == "student":
            loc_type = (
                getattr(loc, "location_type", "") or getattr(loc, "name", "")
            ).lower()
            if "hostel" in loc_type:
                student_loc_id = getattr(current_user, "location_id", None)
                if not student_loc_id:
                    profile = auth_service.get_student_profile(current_user.user_id)
                    student_loc_id = profile.get("location_id") if profile else None
                student_loc = (
                    auth_service.get_location(student_loc_id)
                    if student_loc_id
                    else None
                )
                is_match = False
                if student_loc_id and loc.location_id == student_loc_id:
                    is_match = True
                elif student_loc and (
                    loc.location_id == student_loc.location_id
                    or loc.name.lower() == student_loc.name.lower()
                ):
                    is_match = True
                if not is_match:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Students can only submit complaints for their assigned hostel.",
                    )
        complaint.location_id = payload.location_id
        loc_or_dept_changed = True

    if payload.department_id and payload.department_id != complaint.department_id:
        dept = auth_service.get_department(payload.department_id)
        if not dept:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Department does not exist.",
            )
        complaint.department_id = payload.department_id
        loc_or_dept_changed = True

    if loc_or_dept_changed and complaint.assigned_to:
        is_still_auth = auth_service.is_coordinator_assigned(
            complaint.assigned_to, complaint.location_id, complaint.department_id
        )
        if not is_still_auth:
            old_assigned = complaint.assigned_to
            complaint.assigned_to = None
            if complaint.status in (Complaint.ASSIGNED, Complaint.IN_PROGRESS):
                complaint.status = Complaint.SUBMITTED
            complaint.add_history(
                f"Complaint unassigned from coordinator {old_assigned} and returned to Submitted because location/department was modified."
            )

    if payload.complaint_type or payload.category:
        c_type = payload.complaint_type or payload.category
        complaint.complaint_type = c_type
        complaint.category = payload.category or c_type

    if payload.description is not None:
        if not payload.description.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Description is required.",
            )
        new_desc = payload.description.strip()
        if complaint.description != new_desc:
            complaint.description = new_desc

    if payload.title is not None:
        complaint.title = payload.title.strip()

    if payload.attachment_url is not None:
        complaint.attachment_url = payload.attachment_url

    if payload.visibility_type is not None:
        complaint.visibility_type = payload.visibility_type

    if payload.archived is not None:
        if u_role not in ("administrator", "app_manager"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Admins or App Managers can archive complaints.",
            )
        complaint.archived = payload.archived
        complaint.add_history(
            f"Complaint {'archived' if payload.archived else 'restored'}."
        )

    if payload.status is not None or payload.assigned_to is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use the status or assignment endpoint for workflow changes.",
        )

    complaint.add_history(f"Complaint details updated by {current_user.name}.")
    complaint_service.save_complaint(complaint)
    new_value = complaint.to_dict()

    audit_service.log(
        current_user.user_id,
        "Update Complaint",
        complaint_id,
        old_value=old_value,
        new_value=new_value,
    )
    return _format_complaint(complaint, complaint_service)

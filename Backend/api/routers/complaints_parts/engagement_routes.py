from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from core.constants import (
    STATUS_CLOSED,
    STATUS_AUTO_CLOSED,
)

from api.dependencies import (
    get_audit_service,
    get_comment_service,
    get_complaint_service,
)
from api.schemas import (
    CommentCreateRequest,
    CommentResponse,
    ComplaintPriorityUpdateRequest,
    ComplaintResponse,
    EscalateRequest,
    ComplaintFeedbackRequest,
)
from api.security import get_current_user, require_roles
from models.administrator import Administrator
from models.app_manager import AppManager
from models.complaint import Complaint
from models.coordinator import Coordinator
from models.location_in_charge import LocationInCharge
from models.student import Student
from utils.helper import generate_id, now_string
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


@router.get("/coordinators/stats")
@router.get("/coordinator-stats")
def get_coordinator_stats_endpoint(
    location_id: Optional[str] = None,
    department_id: Optional[str] = None,
    from_date: Optional[str] = Query(None, alias="from"),
    to_date: Optional[str] = Query(None, alias="to"),
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
    return complaint_service.get_coordinator_stats(
        location_id=location_id,
        department_id=department_id,
        from_date=from_date,
        to_date=to_date,
        current_user=current_user,
    )


@router.put("/{complaint_id}/priority", response_model=ComplaintResponse)
@router.patch("/{complaint_id}/priority", response_model=ComplaintResponse)
def update_priority(
    complaint_id: str,
    payload: ComplaintPriorityUpdateRequest,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
    audit_service=Depends(get_audit_service),
):
    if current_user.role == Student.ROLE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Students cannot change complaint priority.",
        )

    if current_user.role == Coordinator.ROLE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Coordinators cannot change complaint priority.",
        )

    if (current_user.role or "").lower() == "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super Admin cannot access institutional operational data.",
        )

    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )

    if (current_user.role or "").lower() == AppManager.ROLE.lower():
        if not complaint_service.auth_service.is_app_manager_assigned(
            current_user.user_id, complaint.location_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="App Managers can only change priority for complaints in their assigned locations.",
            )

    if current_user.role == LocationInCharge.ROLE:
        if not complaint_service.auth_service.is_warden_assigned(
            current_user.user_id, complaint.location_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Wardens can only change priority for complaints in their assigned locations.",
            )

    if current_user.role == Coordinator.ROLE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Coordinators cannot change complaint priority.",
        )

    allowed_priorities = {"Low", "Medium", "High", "Critical"}
    if payload.priority not in allowed_priorities:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid priority. Allowed priorities: {', '.join(allowed_priorities)}",
        )

    if not payload.reason.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reason for priority change is required.",
        )

    old_priority = complaint.priority
    complaint = complaint_service.change_priority(
        complaint_id, current_user, payload.priority, payload.reason
    )

    audit_service.log(
        current_user.user_id,
        "Update Priority",
        complaint_id,
        old_value={"priority": old_priority},
        new_value={
            "priority": payload.priority,
            "reason": payload.reason,
            "changed_by": current_user.user_id,
        },
    )

    return _format_complaint(complaint, complaint_service)


@router.get("/{complaint_id}/comments", response_model=list[CommentResponse])
def get_comments(
    complaint_id: str,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
    comment_service=Depends(get_comment_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)

    comments = comment_service.get_comments(complaint_id)
    if current_user.role == Student.ROLE:
        comments = [c for c in comments if not c["is_internal"]]
    return comments


@router.post(
    "/{complaint_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_comment(
    complaint_id: str,
    payload: CommentCreateRequest,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
    comment_service=Depends(get_comment_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)

    if not payload.message.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Comment message cannot be empty.",
        )

    if payload.is_internal:
        if current_user.role not in (
            Coordinator.ROLE,
            LocationInCharge.ROLE,
            AppManager.ROLE,
            Administrator.ROLE,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Students are not authorized to create internal comments.",
            )

    res = comment_service.add_comment(
        complaint_id,
        current_user.user_id,
        payload.message,
        is_internal=payload.is_internal,
    )
    complaint.add_history(f"Comment Added by {current_user.name}.")
    complaint_service.save_complaint(complaint)
    return res


@router.post("/{complaint_id}/affected", response_model=ComplaintResponse)
def mark_affected(
    complaint_id: str,
    current_user=Depends(require_roles(Student.ROLE, LocationInCharge.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    _ensure_visible(complaint, current_user, complaint_service)

    if (
        current_user.role == Student.ROLE
        and current_user.location_id
        and complaint.location_id != current_user.location_id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only mark yourself as affected for community complaints in your own location block.",
        )

    try:
        complaint = complaint_service.add_affected_student(
            complaint_id, current_user.user_id
        )
        _broadcast_complaint_event(
            "affected_changed",
            complaint,
            {"affected_count": getattr(complaint, "affected_count", 1)},
        )
        _broadcast_complaint_event("complaint_updated", complaint)
        return _format_complaint(complaint, complaint_service)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{complaint_id}/affected", response_model=ComplaintResponse)
def unmark_affected(
    complaint_id: str,
    current_user=Depends(require_roles(Student.ROLE, LocationInCharge.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    _ensure_visible(complaint, current_user, complaint_service)

    try:
        complaint = complaint_service.remove_affected_student(
            complaint_id, current_user.user_id
        )
        _broadcast_complaint_event(
            "affected_changed",
            complaint,
            {"affected_count": getattr(complaint, "affected_count", 0)},
        )
        _broadcast_complaint_event("complaint_updated", complaint)
        return _format_complaint(complaint, complaint_service)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{complaint_id}/escalate", response_model=ComplaintResponse)
def escalate_complaint(
    complaint_id: str,
    payload: EscalateRequest,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)

    u_role = (current_user.role or "").lower()
    if u_role == "app_manager":
        if not complaint_service.auth_service.is_app_manager_assigned(
            current_user.user_id, complaint.location_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="App Managers can only escalate complaints in their assigned locations.",
            )

    try:
        complaint = complaint_service.escalate_complaint(
            complaint_id, current_user, payload.reason
        )
        return _format_complaint(complaint, complaint_service)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))


@router.post("/{complaint_id}/feedback", status_code=status.HTTP_201_CREATED)
def submit_complaint_feedback(
    complaint_id: str,
    payload: ComplaintFeedbackRequest,
    current_user=Depends(require_roles(Student.ROLE)),
    complaint_service=Depends(get_complaint_service),
    audit_service=Depends(get_audit_service),
):
    """Students can rate (-1 to 5) and leave a thank you note once per complaint."""
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )

    # Must be closed
    if complaint.status not in (
        STATUS_CLOSED,
        STATUS_AUTO_CLOSED,
        "Closed",
        "Closed (Auto Closed)",
        "Fixed",
        getattr(Complaint, "CLOSED", "Fixed"),
    ) and not getattr(complaint, "closed_at", None):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Feedback can only be submitted once the complaint is closed.",
        )

    # Must be the student who filed it or an affected student
    is_author = (
        current_user.user_id == complaint.created_by
        or getattr(current_user, "email", None) == complaint.created_by
    )
    is_affected = complaint_service.is_student_affected(
        complaint_id, current_user.user_id
    )
    if not is_author and not is_affected:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the student who reported this complaint or an affected student can submit feedback.",
        )

    db = complaint_service.repository
    now_ts = now_string()
    feedback_id = generate_id("FBK")

    with db.get_connection() as conn:
        existing = conn.execute(
            "SELECT feedback_id FROM complaint_feedback WHERE complaint_id = ? AND student_id = ?",
            (complaint_id, current_user.user_id),
        ).fetchone()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You have already submitted feedback for this complaint.",
            )

        conn.execute(
            """
            INSERT INTO complaint_feedback (feedback_id, complaint_id, student_id, rating, thank_you_note, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                feedback_id,
                complaint_id,
                current_user.user_id,
                payload.rating,
                payload.thank_you_note or "",
                now_ts,
            ),
        )
        conn.commit()

    # Notify coordinator if thank you note is provided
    if (
        payload.thank_you_note
        and payload.thank_you_note.strip()
        and complaint.assigned_to
    ):
        complaint_service.notification_service.notify(
            complaint.assigned_to,
            f'A student left a thank you note: "{payload.thank_you_note.strip()}"',
            complaint_id=complaint_id,
            title="Thank You Note Received",
        )

    audit_service.log(
        current_user.user_id,
        "SUBMIT_FEEDBACK",
        complaint_id,
        new_value={
            "feedback_id": feedback_id,
            "rating": payload.rating,
            "has_thank_you": bool(payload.thank_you_note),
        },
    )

    return {
        "message": "Feedback submitted successfully.",
        "feedback_id": feedback_id,
        "rating": payload.rating,
        "thank_you_note": payload.thank_you_note or "",
    }


@router.get("/{complaint_id}/feedback")
def get_complaint_feedback(
    complaint_id: str,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
    """Retrieve feedback entries for a complaint."""
    complaint = complaint_service.get_complaint(complaint_id)
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found."
        )
    _ensure_visible(complaint, current_user, complaint_service)

    db = complaint_service.repository
    with db.get_connection() as conn:
        rows = conn.execute(
            """
            SELECT fb.feedback_id, fb.complaint_id, fb.student_id, fb.rating, fb.thank_you_note, fb.created_at, u.name as student_name
            FROM complaint_feedback fb
            LEFT JOIN users u ON u.user_id = fb.student_id
            WHERE fb.complaint_id = ?
            ORDER BY fb.created_at DESC
            """,
            (complaint_id,),
        ).fetchall()

    return [dict(r) for r in rows]

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status

from core.constants import (
    INACTIVE_STATUSES,
    STATUS_CLOSED,
    STATUS_AUTO_CLOSED,
    STATUS_REJECTED,
    STATUS_CANCELLED,
)

from api.dependencies import (
    get_classification_service,
    get_complaint_service,
)
from api.schemas import (
    AnalyticsResponse,
    ComplaintCreateRequest,
    ComplaintResponse,
)
from api.security import get_current_user, require_roles
from models.administrator import Administrator
from models.app_manager import AppManager
from models.complaint import Complaint
from models.location_in_charge import LocationInCharge
from models.student import Student
from utils.helper import csv_safe
from utils.logger import get_logger

logger = get_logger(__name__)


from api.routers.complaints_parts.formatting_helpers import (
    _broadcast_complaint_event,
    _format_complaint,
    _get_critical_emergency_contacts,
)
from api.routers.complaints_parts.visibility_helpers import (
    _ensure_visible,
    _visible_complaints,
)

router = APIRouter(prefix="/complaints", tags=["complaints"])


@router.get("/export/csv")
def export_complaints_csv(
    status_filter: str | None = None,
    department_id: str | None = None,
    location_id: str | None = None,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
    import csv
    import io

    from fastapi.responses import StreamingResponse

    complaints = _visible_complaints(
        current_user, complaint_service, include_archived=False
    )
    if status_filter:
        complaints = [item for item in complaints if item.status == status_filter]
    if department_id:
        complaints = [
            item for item in complaints if item.department_id == department_id
        ]
    if location_id:
        complaints = [item for item in complaints if item.location_id == location_id]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Complaint ID",
            "Title",
            "Category",
            "Complaint Type",
            "Status",
            "Priority",
            "Location ID",
            "Department ID",
            "Assigned To",
            "Created By",
            "Created At",
            "Resolved At",
            "SLA Status",
            "Visibility",
        ]
    )

    for c in complaints:
        writer.writerow(
            [
                csv_safe(c.complaint_id),
                csv_safe(c.title or ""),
                csv_safe(c.category or ""),
                csv_safe(c.complaint_type or ""),
                csv_safe(c.status),
                csv_safe(c.priority or "Medium"),
                csv_safe(c.location_id),
                csv_safe(c.department_id),
                csv_safe(c.assigned_to or "Unassigned"),
                csv_safe(c.created_by),
                csv_safe(c.created_at),
                csv_safe(c.resolved_at or ""),
                csv_safe(getattr(c, "sla_status", "🟢 On Time")),
                csv_safe(c.visibility_type),
            ]
        )

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="complaints_export.csv"'},
    )


@router.get("/analytics", response_model=AnalyticsResponse)
def analytics(
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    return complaint_service.analytics()


@router.get("/unassigned", response_model=list[ComplaintResponse])
def unassigned(
    current_user=Depends(require_roles(AppManager.ROLE, Administrator.ROLE)),
    complaint_service=Depends(get_complaint_service),
):
    return [
        _format_complaint(complaint, complaint_service)
        for complaint in complaint_service.unassigned_complaints()
    ]


@router.get("/duplicates")
def search_duplicate_complaints(
    location_id: str,
    department_id: str,
    issue_id: str | None = None,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
    return complaint_service.get_duplicate_complaints(
        location_id=location_id,
        department_id=department_id,
        issue_id=issue_id,
    )


@router.get("/similar", response_model=list[dict])
@router.get("/suggestions/list", response_model=list[dict])
def get_complaint_suggestions(
    location_id: Optional[str] = None,
    category: Optional[str] = None,
    q: Optional[str] = None,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
    all_complaints = complaint_service.list_all()
    suggestions = []

    inactive_statuses = set(INACTIVE_STATUSES) | {
        Complaint.CLOSED,
        Complaint.AUTO_CLOSED,
        STATUS_CLOSED,
        STATUS_AUTO_CLOSED,
        STATUS_REJECTED,
        STATUS_CANCELLED,
    }

    user_loc_id = getattr(current_user, "location_id", None)

    for c in all_complaints:
        if c.status in inactive_statuses:
            continue
        if c.visibility_type not in ("Community", "Public", "public", "community"):
            continue
        if location_id and c.location_id != location_id:
            continue
        if category and (c.category or "").lower() != category.lower():
            continue
        if (
            not location_id
            and current_user.role == Student.ROLE
            and user_loc_id
            and c.location_id != user_loc_id
        ):
            continue
        match = True
        if q and q.strip():
            query_lower = q.strip().lower()
            match = (query_lower in (c.title or "").lower()) or (
                query_lower in (c.description or "").lower()
            )
        if match:
            suggestions.append(
                {
                    "complaint_id": c.complaint_id,
                    "title": c.title,
                    "status": c.status,
                    "priority": c.priority,
                    "category": c.category,
                    "location_id": c.location_id,
                    "description": c.description,
                    "affected_count": complaint_service.get_affected_count(
                        c.complaint_id
                    ),
                    "created_at": c.created_at,
                }
            )
    return suggestions


@router.get("/{complaint_id}", response_model=ComplaintResponse)
def get_complaint(
    complaint_id: str,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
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
    _ensure_visible(complaint, current_user, complaint_service)
    return _format_complaint(complaint, complaint_service)


@router.get("/{complaint_id}/emergency-contacts")
def get_complaint_emergency_contacts(
    complaint_id: str,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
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
    _ensure_visible(complaint, current_user, complaint_service)
    contacts = _get_critical_emergency_contacts(complaint, complaint_service)
    return {
        "complaint_id": complaint_id,
        "priority": complaint.priority,
        "contacts": contacts,
    }


@router.post("", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED)
def create_complaint(
    payload: ComplaintCreateRequest,
    current_user=Depends(require_roles(Student.ROLE, LocationInCharge.ROLE)),
    complaint_service=Depends(get_complaint_service),
    classification_service=Depends(get_classification_service),
):
    logger.info(
        f"Creating complaint for user {current_user.user_id} ({current_user.role})"
    )
    try:
        cat = payload.category or payload.complaint_type
        ct = payload.complaint_type or payload.category

        # Auto-classification: always runs on submission for visibility/audit.
        # It only fills in complaint_type when the caller left it blank, and
        # only ever logs a department_id suggestion — department_id is a
        # required, routing-critical field validated by complaint_service, so
        # it is never silently overridden here.
        try:
            prediction = classification_service.predict(payload.description)
            if not ct and prediction.complaint_type:
                ct = prediction.complaint_type
                cat = cat or ct
                logger.info(
                    f"Auto-classified complaint_type='{ct}' "
                    f"(confidence={prediction.complaint_type_confidence:.2f}, "
                    f"trained_on={prediction.trained_on}) for user {current_user.user_id}"
                )
            if (
                prediction.department_id
                and prediction.department_id != payload.department_id
            ):
                logger.info(
                    f"classification_service suggests department_id='{prediction.department_id}' "
                    f"(confidence={prediction.department_confidence:.2f}); submitted "
                    f"department_id='{payload.department_id}' was kept as selected by the user."
                )
        except Exception:
            logger.exception(
                "Complaint auto-classification failed; continuing without it."
            )

        complaint = complaint_service.create_complaint(
            current_user,
            payload.location_id,
            payload.department_id,
            ct,
            payload.description,
            payload.title,
            attachment_url=payload.attachment_url,
            category=cat,
            visibility_type=payload.visibility_type,
            issue_id=payload.issue_id,
            visibility=payload.visibility,
            priority=payload.priority,
            is_urgent=payload.is_urgent,
            urgent_reason=payload.urgent_reason,
            exact_spot=payload.exact_spot,
        )
        _broadcast_complaint_event("complaint_created", complaint)
        _broadcast_complaint_event("health_map_changed", complaint)
        return _format_complaint(complaint, complaint_service)
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as error:
        logger.error(f"Complaint creation failed: {error}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))

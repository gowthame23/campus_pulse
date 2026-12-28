from fastapi import APIRouter

from api.routers.complaints_parts.formatting_helpers import (
    _broadcast_complaint_event,
    _build_format_caches,
    _format_complaint,
    _get_critical_emergency_contacts,
)
from api.routers.complaints_parts.visibility_helpers import (
    _ensure_visible,
    _visible_complaints,
    is_complaint_visible,
)
from api.routers.complaints_parts.listing_routes import (
    router as listing_routes_router,
    list_complaints,
    list_complaints_paginated,
    get_workload_summary,
    get_resolved_complaints,
)
from api.routers.complaints_parts.query_and_create_routes import (
    router as query_and_create_routes_router,
    export_complaints_csv,
    analytics,
    unassigned,
    search_duplicate_complaints,
    get_complaint_suggestions,
    get_complaint,
    get_complaint_emergency_contacts,
    create_complaint,
)
from api.routers.complaints_parts.workflow_progress_routes import (
    router as workflow_progress_routes_router,
    ComplaintProgressRequest,
    ComplaintBlockRequest,
    accept_complaint,
    start_work_on_complaint,
    record_complaint_progress,
    block_complaint,
    unblock_complaint,
    close_complaint,
    get_eligible_assignees,
    assign_complaint,
    reroute_complaint,
    return_complaint_to_coordinator,
    report_wrong_location,
)
from api.routers.complaints_parts.resolution_routes import (
    router as resolution_routes_router,
    update_status,
    resolve_complaint,
    warden_verify_complaint,
    verify_complaint,
    reopen_complaint,
    admin_decision_on_complaint,
    update_complaint,
)
from api.routers.complaints_parts.deletion_cancellation_routes import (
    router as deletion_cancellation_routes_router,
    delete_complaint,
    approve_deletion,
    reject_deletion,
    request_cancellation,
    approve_cancellation,
    reject_cancellation,
)
from api.routers.complaints_parts.engagement_routes import (
    router as engagement_routes_router,
    get_coordinator_stats_endpoint,
    update_priority,
    get_comments,
    add_comment,
    mark_affected,
    unmark_affected,
    escalate_complaint,
    submit_complaint_feedback,
    get_complaint_feedback,
)

router = APIRouter()
router.include_router(listing_routes_router)
router.include_router(query_and_create_routes_router)
router.include_router(workflow_progress_routes_router)
router.include_router(resolution_routes_router)
router.include_router(deletion_cancellation_routes_router)
router.include_router(engagement_routes_router)

__all__ = [
    "router",
    "_broadcast_complaint_event",
    "_build_format_caches",
    "_get_critical_emergency_contacts",
    "_format_complaint",
    "_visible_complaints",
    "is_complaint_visible",
    "_ensure_visible",
    "list_complaints",
    "list_complaints_paginated",
    "get_workload_summary",
    "get_resolved_complaints",
    "export_complaints_csv",
    "analytics",
    "unassigned",
    "search_duplicate_complaints",
    "get_complaint_suggestions",
    "get_complaint",
    "get_complaint_emergency_contacts",
    "create_complaint",
    "ComplaintProgressRequest",
    "ComplaintBlockRequest",
    "accept_complaint",
    "start_work_on_complaint",
    "record_complaint_progress",
    "block_complaint",
    "unblock_complaint",
    "close_complaint",
    "get_eligible_assignees",
    "assign_complaint",
    "reroute_complaint",
    "return_complaint_to_coordinator",
    "report_wrong_location",
    "update_status",
    "resolve_complaint",
    "warden_verify_complaint",
    "verify_complaint",
    "reopen_complaint",
    "admin_decision_on_complaint",
    "update_complaint",
    "delete_complaint",
    "approve_deletion",
    "reject_deletion",
    "request_cancellation",
    "approve_cancellation",
    "reject_cancellation",
    "get_coordinator_stats_endpoint",
    "update_priority",
    "get_comments",
    "add_comment",
    "mark_affected",
    "unmark_affected",
    "escalate_complaint",
    "submit_complaint_feedback",
    "get_complaint_feedback",
]

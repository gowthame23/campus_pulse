from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ComplaintCreateRequest(BaseModel):
    location_id: str
    department_id: str
    issue_id: Optional[str] = None
    complaint_type: Optional[str] = None
    category: Optional[str] = None
    visibility_type: str = "Private"
    visibility: Optional[str] = None
    title: Optional[str] = Field("", max_length=200)
    description: str = Field(..., max_length=5000)
    attachment_url: Optional[str] = None
    priority: Optional[str] = None
    is_urgent: bool = False
    urgent_reason: Optional[str] = None
    exact_spot: Optional[str] = None


class ComplaintAffectedRequest(BaseModel):
    room_note: Optional[str] = None


class ComplaintStatusRequest(BaseModel):
    status: str


class ComplaintAssignRequest(BaseModel):
    assigned_to: Optional[str] = None
    coordinator_id: Optional[str] = None
    assignee_id: Optional[str] = None
    reason: Optional[str] = None


class ComplaintReturnRequest(BaseModel):
    reason: str


class ComplaintRerouteRequest(BaseModel):
    destination_department_id: str
    reason: str


class ComplaintWrongLocationRequest(BaseModel):
    correct_location_id: str
    note: Optional[str] = None


class ComplaintResolveRequest(BaseModel):
    notes: Optional[str] = ""
    preset_code: Optional[str] = None
    proof_url: Optional[str] = None
    skip_photo: Optional[bool] = False
    photo_skipped: Optional[bool] = False
    photo_skip_reason: Optional[str] = None


class WardenVerifyRequest(BaseModel):
    approved: Optional[bool] = None
    verdict: Optional[str] = None
    notes: Optional[str] = ""
    photo_mismatch: Optional[bool] = False


class AdminDecisionRequest(BaseModel):
    decision: str
    notes: Optional[str] = ""
    reassign_to: Optional[str] = None
    assign_to: Optional[str] = None


class LostFoundModerateRequest(BaseModel):
    reason: str
    action: Optional[str] = "hide"


class ComplaintReopenRequest(BaseModel):
    reason: str


class ComplaintPriorityUpdateRequest(BaseModel):
    priority: str
    reason: str


class EscalateRequest(BaseModel):
    reason: str


class CommentCreateRequest(BaseModel):
    message: str = Field(..., max_length=2000)
    is_internal: Optional[bool] = False


class CommentResponse(BaseModel):
    comment_id: str
    complaint_id: str
    user_id: str
    message: str
    created_at: str
    is_internal: bool = False


class ComplaintResponse(BaseModel):
    complaint_id: str
    created_by: str
    creator_role: str
    location_id: str
    department_id: str
    complaint_type: str
    description: str
    attachment_url: Optional[str] = None
    status: str
    assigned_to: Optional[str] = None
    created_at: str
    updated_at: str
    resolved_at: Optional[str] = None
    verification_due_at: Optional[str] = None
    reopen_count: int
    auto_closed: bool
    escalated: bool
    admin_notified: bool
    resolution_notes: Optional[str] = ""
    verification_reports: List[Dict]
    history: List[Dict]
    archived: bool = False
    due_date: Optional[str] = None
    sla_status: Optional[str] = None
    priority: str = "Medium"
    category: Optional[str] = None
    visibility_type: str = "Private"
    title: str = ""
    affected_count: int = 0
    deletion_requested: Optional[bool] = False
    deletion_requested_by: Optional[str] = None
    deletion_requested_name: Optional[str] = None
    deletion_requested_role: Optional[str] = None
    deletion_reason: Optional[str] = None
    deletion_requested_at: Optional[str] = None

    # Tracking & Lifecycle extensions
    sla_deadline: Optional[str] = None
    assigned_at: Optional[str] = None
    started_at: Optional[str] = None
    fixed_at: Optional[str] = None
    fixed_by: Optional[str] = None
    warden_verified_at: Optional[str] = None
    warden_verified_by: Optional[str] = None
    warden_verdict: Optional[str] = None
    warden_notes: Optional[str] = None
    student_stage_at: Optional[str] = None
    closed_at: Optional[str] = None
    closed_by: Optional[str] = None
    requires_warden_check: Optional[bool] = False
    is_spot_check: Optional[bool] = False
    is_urgent: Optional[bool] = False
    urgent_reason: Optional[str] = None
    exact_spot: Optional[str] = None
    affected_upgraded: Optional[bool] = False
    auto_assigned: Optional[bool] = False
    blocked_reason: Optional[str] = None
    blocked_until: Optional[str] = None
    blocked_at: Optional[str] = None
    sla_reminders_sent: Optional[int] = 0
    escalation_level: Optional[int] = 0
    warden_escalation_level: Optional[int] = 0
    team_location_id: Optional[str] = None
    team_department_id: Optional[str] = None
    admin_review_reason: Optional[str] = None
    admin_decision: Optional[str] = None
    admin_decided_by: Optional[str] = None
    admin_decided_at: Optional[str] = None
    location_name: Optional[str] = None
    department_name: Optional[str] = None
    awaiting_assign_since: Optional[str] = None
    assigned_by: Optional[str] = None
    assign_escalation_level: Optional[int] = 0
    marked_by: Optional[str] = None
    team_id: Optional[str] = None
    returned_reason: Optional[str] = None
    assignee_on_leave_flag: Optional[bool] = False
    assignee_removed_flag: Optional[bool] = False
    assigned_coordinator_name: Optional[str] = None
    assigned_coordinator_id: Optional[str] = None
    location_in_charge_name: Optional[str] = None
    location_in_charge_id: Optional[str] = None
    progress_updates: Optional[List[Dict[str, Any]]] = None
    assigned_employee_name: Optional[str] = None
    assigned_to_name: Optional[str] = None
    team_name: Optional[str] = None
    emergency_contacts: Optional[List[Dict[str, Any]]] = None

    model_config = ConfigDict(extra="allow")


class ComplaintDeleteRequestPayload(BaseModel):
    reason: Optional[str] = ""


class ComplaintCancellationRequestPayload(BaseModel):
    reason: str


class ComplaintCancellationReviewPayload(BaseModel):
    note: Optional[str] = ""


class ComplaintCancellationRejectPayload(BaseModel):
    reason: str


class NotificationCreateRequest(BaseModel):
    receiver_id: str
    title: str
    message: str
    module: Optional[str] = "Complaint"
    notification_type: Optional[str] = "info"
    reference_type: Optional[str] = "Complaint"
    reference_id: Optional[str] = None
    priority: Optional[str] = "Medium"
    expires_at: Optional[str] = None


class NotificationResponse(BaseModel):
    notification_id: str
    receiver_id: Optional[str] = None
    recipient: Optional[str] = None
    sender_id: Optional[str] = None
    module: Optional[str] = "Complaint"
    notification_type: Optional[str] = "info"
    title: Optional[str] = ""
    message: str
    reference_type: Optional[str] = "Complaint"
    reference_id: Optional[str] = None
    complaint_id: Optional[str] = None
    priority: Optional[str] = "Medium"
    is_read: Optional[bool] = False
    read: Optional[bool] = False
    delivery_status: Optional[str] = "Delivered"
    read_at: Optional[str] = None
    expires_at: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None


class NotificationPreferencesRequest(BaseModel):
    in_app_enabled: Optional[bool] = True
    email_enabled: Optional[bool] = False
    push_enabled: Optional[bool] = False


class NotificationPreferencesResponse(BaseModel):
    preference_id: Optional[str] = None
    user_id: str
    in_app_enabled: bool = True
    email_enabled: bool = False
    push_enabled: bool = False


class AnalyticsResponse(BaseModel):
    total: int
    by_status: Dict[str, int]
    auto_closed: int
    escalated: int
    reopened: int
    unassigned: int
    average_resolution_time: Optional[float] = 0.0
    by_department: Optional[Dict[str, int]] = {}
    by_location: Optional[Dict[str, int]] = {}


class ComplaintUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    location_id: Optional[str] = None
    department_id: Optional[str] = None
    complaint_type: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = Field(None, max_length=5000)
    attachment_url: Optional[str] = None
    visibility_type: Optional[str] = None
    status: Optional[str] = None
    assigned_to: Optional[str] = None
    archived: Optional[bool] = None


class AttachmentResponse(BaseModel):
    attachment_id: str
    complaint_id: str
    uploaded_by: str
    uploader_role: str
    category: str
    original_filename: str
    stored_filename: str
    file_path: str
    file_size: int
    uploaded_at: str
    source: Optional[str] = "gallery"
    sha256: Optional[str] = None
    exif_taken_at: Optional[str] = None
    kind: Optional[str] = None
    flags: Optional[Any] = None


class ComplaintFeedbackRequest(BaseModel):
    rating: int = Field(..., ge=-1, le=5)
    thank_you_note: Optional[str] = ""


class SafetyReportCreateRequest(BaseModel):
    category: str = Field(..., max_length=100)
    description: str = Field(..., max_length=5000)


class SafetyReportMessageRequest(BaseModel):
    body: str = Field(..., max_length=3000)


class SafetyReportDecisionRequest(BaseModel):
    outcome: str = Field(
        ...,
        description="action_taken | could_not_confirm | not_a_safety_issue | false_misuse",
    )
    notes: Optional[str] = ""


class SafetyReportRevealRequest(BaseModel):
    admin_password: str = Field(
        ...,
        min_length=1,
        description="Admin account password for step-up re-authentication",
    )
    reason: str = Field(
        ...,
        min_length=5,
        description="Mandatory reason for reveal under abuse investigation",
    )

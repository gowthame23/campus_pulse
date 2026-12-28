from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DepartmentCreateRequest(BaseModel):
    name: str
    sla_days: int = Field(gt=0)
    complaint_types: List[str] = []
    description: Optional[str] = None
    location_id: Optional[str] = None
    location_ids: Optional[List[str]] = None


class DepartmentResponse(BaseModel):
    department_id: str
    name: str
    sla_days: int
    complaint_types: List[str]
    description: Optional[str] = None
    coordinator_id: Optional[str] = None
    coordinator_2_id: Optional[str] = None
    active: bool = True
    archived: bool = False
    location_id: Optional[str] = None
    archived_by_role: Optional[str] = None
    archived_by: Optional[str] = None
    operating_locations: Optional[List[Dict[str, Any]]] = []
    location_count: Optional[int] = 0
    eligible_employee_count: Optional[int] = 0
    active_complaints_count: Optional[int] = 0
    coordinator_1: Optional[Dict[str, Any]] = None
    coordinator_2: Optional[Dict[str, Any]] = None
    location_ids: Optional[List[str]] = []
    category_priorities: Optional[Dict[str, str]] = {}


class CategoryPriorityUpdateRequest(BaseModel):
    category_name: str
    priority: str
    location_id: Optional[str] = "ALL"


class DepartmentSlaConfigResponse(BaseModel):
    config_id: Optional[str] = None
    department_id: str
    normal_start_time: str = "10:00"
    normal_end_time: str = "16:00"
    normal_duration_hours: int = 72
    medium_start_time: str = "10:00"
    medium_end_time: str = "16:00"
    medium_duration_hours: int = 48
    high_start_time: str = "10:00"
    high_end_time: str = "18:00"
    high_duration_hours: int = 24
    critical_start_time: str = "00:00"
    critical_end_time: str = "23:59"
    critical_duration_hours: int = 4
    app_manager_escalation_hours: int = 24
    admin_escalation_hours: int = 48
    updated_at: Optional[str] = None
    updated_by: Optional[str] = None


class DepartmentSlaConfigUpdateRequest(BaseModel):
    normal_start_time: Optional[str] = "10:00"
    normal_end_time: Optional[str] = "16:00"
    normal_duration_hours: Optional[int] = Field(72, gt=0)
    medium_start_time: Optional[str] = "10:00"
    medium_end_time: Optional[str] = "16:00"
    medium_duration_hours: Optional[int] = Field(48, gt=0)
    high_start_time: Optional[str] = "10:00"
    high_end_time: Optional[str] = "18:00"
    high_duration_hours: Optional[int] = Field(24, gt=0)
    critical_start_time: Optional[str] = "00:00"
    critical_end_time: Optional[str] = "23:59"
    critical_duration_hours: Optional[int] = Field(4, gt=0)
    app_manager_escalation_hours: int = Field(24, gt=0)
    admin_escalation_hours: Optional[int] = Field(None, gt=0)


class LocationCreateDepartmentItem(BaseModel):
    name: str
    sla_days: int = Field(2, gt=0)
    complaint_types: List[str] = []


class LocationCreateRequest(BaseModel):
    name: str
    location_type: Optional[str] = None
    coordinator_id: Optional[str] = None
    departments: Optional[List[Any]] = None
    department_ids: Optional[List[str]] = None
    public_complaint_access: Optional[str] = None
    complaint_submission_policy: Optional[str] = None


class LocationResponse(BaseModel):
    location_id: str
    name: str
    location_type: Optional[str] = None
    app_manager_id: Optional[str] = None
    in_charge_id: Optional[str] = None
    coordinator_id: Optional[str] = None
    active: bool = True
    archived: bool = False
    archived_by_role: Optional[str] = None
    archived_by: Optional[str] = None
    public_complaint_access: Optional[str] = "everyone"
    complaint_submission_policy: Optional[str] = "everyone"
    department_ids: Optional[List[str]] = []
    departments: Optional[List[Dict[str, Any]]] = []


class LocationTypeCreateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    departments: Optional[List[LocationCreateDepartmentItem]] = None


class LocationTypeGroupResponse(BaseModel):
    type_id: Optional[str] = None
    type_name: str
    description: Optional[str] = None
    locations: list[LocationResponse]


class AssignCoordinatorRequest(BaseModel):
    coordinator_id: str
    confirm_replacement: bool = False


class CoordinatorAssignmentCreateRequest(BaseModel):
    coordinator_id: str
    location_id: str
    department_id: str
    confirm_replacement: bool = False


class AssignLocationAppManagerRequest(BaseModel):
    app_manager_id: Optional[str] = None
    confirm_replacement: bool = False


class AssignLocationInChargeRequest(BaseModel):
    in_charge_id: str
    confirm_replacement: bool = False


class AssignLocationCoordinatorRequest(BaseModel):
    coordinator_id: str
    confirm_replacement: bool = False


class AssignLocationsRequest(BaseModel):
    location_ids: list[str]


class AssignDepartmentsRequest(BaseModel):
    department_ids: list[str]


class EmployeeWorkAssignmentsRequest(BaseModel):
    department_ids: list[str]
    location_ids: list[str]


class CoordinatorTransferRequest(BaseModel):
    old_coordinator_id: str
    new_coordinator_id: str


class DepartmentUpdateRequest(BaseModel):
    name: Optional[str] = None
    sla_days: Optional[int] = None
    complaint_types: Optional[List[str]] = None
    coordinator_id: Optional[str] = None
    coordinator_2_id: Optional[str] = None
    active: Optional[bool] = None
    archived: Optional[bool] = None
    description: Optional[str] = None
    location_ids: Optional[List[str]] = None


class AssignDepartmentCoordinatorsRequest(BaseModel):
    coordinator_1_id: Optional[str] = None
    coordinator_2_id: Optional[str] = None


class AssignLocationsToDepartmentRequest(BaseModel):
    location_ids: List[str]


class AssignDepartmentsToLocationRequest(BaseModel):
    department_ids: List[str]


class LocationUpdateRequest(BaseModel):
    name: Optional[str] = None
    location_type: Optional[str] = None
    app_manager_id: Optional[str] = None
    in_charge_id: Optional[str] = None
    coordinator_id: Optional[str] = None
    active: Optional[bool] = None
    archived: Optional[bool] = None
    public_complaint_access: Optional[str] = None
    complaint_submission_policy: Optional[str] = None
    department_ids: Optional[List[str]] = None


class SettingItemUpdateRequest(BaseModel):
    setting_key: Optional[str] = None
    setting_value: Any
    reason: Optional[str] = ""


class BulkSettingsUpdateRequest(BaseModel):
    settings: List[SettingItemUpdateRequest]
    reason: Optional[str] = ""
    admin_password: Optional[str] = (
        None  # Re-authentication confirmation for sensitive changes
    )


class CreateLocationFromSpotRequest(BaseModel):
    location_id: str
    exact_spot: str
    child_name: Optional[str] = None


class TeamCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    department_id: str
    coordinator_id: str
    backup_coordinator_id: Optional[str] = None
    location_ids: List[str] = Field(default_factory=list)
    member_ids: List[str] = Field(default_factory=list)


class TeamUpdateRequest(BaseModel):
    name: Optional[str] = None
    department_id: Optional[str] = None
    coordinator_id: Optional[str] = None
    backup_coordinator_id: Optional[str] = None
    location_ids: Optional[List[str]] = None
    member_ids: Optional[List[str]] = None
    active: Optional[bool] = None


class WorkMembershipCreateRequest(BaseModel):
    user_id: str
    department_id: str
    location_id: str


class LeaveCreateRequest(BaseModel):
    user_id: Optional[str] = None
    from_date: str = Field(..., description="YYYY-MM-DD")
    to_date: str = Field(..., description="YYYY-MM-DD")
    reason: Optional[str] = None
    department_id: Optional[str] = None


class EmergencyCategoryCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    department_id: Optional[str] = None
    sort_order: Optional[int] = 0
    is_active: Optional[bool] = True


class EmergencyCategoryUpdateRequest(BaseModel):
    name: Optional[str] = None
    department_id: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class EmergencyContactCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    phone: str = Field(..., min_length=3, max_length=50)
    department_id: Optional[str] = None
    location_id: Optional[str] = None
    user_id: Optional[str] = None
    sort_order: Optional[int] = 0
    active: Optional[bool] = True
    night_only: Optional[bool] = False
    day_only: Optional[bool] = False


class EmergencyContactUpdateRequest(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    department_id: Optional[str] = None
    location_id: Optional[str] = None
    user_id: Optional[str] = None
    sort_order: Optional[int] = None
    active: Optional[bool] = None
    night_only: Optional[bool] = None
    day_only: Optional[bool] = None


class EmergencyCreateRequest(BaseModel):
    category: str = Field(..., min_length=1, max_length=100)
    location_id: Optional[str] = None


class EmergencyReachedRequest(BaseModel):
    reached: bool


class EmergencyOutcomeRequest(BaseModel):
    outcome: str = Field(..., description="real | mistake | misuse")

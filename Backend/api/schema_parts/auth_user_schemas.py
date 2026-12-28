from typing import Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    username: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"
    user: Dict
    role: str
    redirect: str
    first_login: bool = False
    permissions: List[str] = []


class ChangePasswordRequest(BaseModel):
    old_password: Optional[str] = None
    current_password: Optional[str] = None
    new_password: str = Field(min_length=8)
    confirm_password: Optional[str] = None


class AdminPasswordResetRequest(BaseModel):
    new_password: str = Field(min_length=8)


class PasswordResetStartRequest(BaseModel):
    email: EmailStr


class PasswordResetStartResponse(BaseModel):
    reset_id: str
    message: str


class PasswordResetVerifyRequest(BaseModel):
    reset_id: str
    otp: str


class PasswordResetVerifyResponse(BaseModel):
    reset_token: str
    message: str


class PasswordResetCompleteRequest(BaseModel):
    reset_token: str
    new_password: str = Field(min_length=8)


class AccountActivationRequest(BaseModel):
    activation_token: Optional[str] = None
    token: Optional[str] = None
    password: Optional[str] = None
    new_password: Optional[str] = None
    confirm_password: Optional[str] = None


class UserCreateRequest(BaseModel):
    name: str
    email: EmailStr
    role: str
    password: Optional[str] = Field(None, min_length=8)
    confirm_password: Optional[str] = None
    phone_number: Optional[str] = None
    department_id: Optional[str] = None
    location_id: Optional[str] = None

    # Student specific
    roll_number: Optional[str] = None
    program: Optional[str] = None
    year: Optional[str] = None
    section: Optional[str] = None
    hostel: Optional[str] = None
    block: Optional[str] = None
    room_number: Optional[str] = None

    # Staff specific
    employee_id: Optional[str] = None
    designation: Optional[str] = None
    assigned_locations: Optional[List[str]] = None
    assigned_categories: Optional[List[str]] = None


class UserStatusUpdateRequest(BaseModel):
    status: str
    remarks: Optional[str] = None


class UserUpdateRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = None
    phone_number: Optional[str] = None
    profile_photo: Optional[str] = Field(None, max_length=7_000_000)
    status: Optional[str] = None
    department_id: Optional[str] = None
    location_id: Optional[str] = None
    active: Optional[bool] = None

    # Student fields (immutable: roll_number)
    roll_number: Optional[str] = None
    program: Optional[str] = None
    year: Optional[str] = None
    section: Optional[str] = None
    hostel: Optional[str] = None
    block: Optional[str] = None
    room_number: Optional[str] = None

    # Staff fields (immutable: employee_id)
    employee_id: Optional[str] = None
    designation: Optional[str] = None
    assigned_locations: Optional[List[str]] = None
    assigned_categories: Optional[List[str]] = None


class ExcelImportRowReport(BaseModel):
    row_index: int
    identifier: str
    name: str
    email: Optional[str] = None
    role: str
    temporary_password: Optional[str] = None
    activation_token: Optional[str] = None
    activation_link: Optional[str] = None
    activation_token: Optional[str] = None
    activation_link: Optional[str] = None
    action: Optional[str] = "created"
    status: str  # "Success" or "Failed"
    reason: Optional[str] = None


class ExcelImportReportResponse(BaseModel):
    total_rows: int
    success_count: int
    failed_count: int
    report: List[ExcelImportRowReport]


class UserResponse(BaseModel):
    user_id: str
    name: str
    full_name: Optional[str] = None
    email: str
    role: str
    phone_number: Optional[str] = None
    status: str = "Active"
    profile_photo: Optional[str] = None
    first_login: bool = True
    active: bool = True
    department_id: Optional[str] = None
    location_id: Optional[str] = None
    temporary_password: Optional[str] = None
    activation_token: Optional[str] = None
    activation_link: Optional[str] = None
    created_at: str
    updated_at: Optional[str] = None
    last_login: Optional[str] = None
    last_logout: Optional[str] = None
    created_by: Optional[str] = "system"
    is_deleted: Optional[bool] = False
    deleted_at: Optional[str] = None
    deleted_by: Optional[str] = None
    deactivated_by_user_id: Optional[str] = None
    deactivated_by_role: Optional[str] = None
    deactivated_at: Optional[str] = None

    # Student details
    roll_number: Optional[str] = None
    department: Optional[str] = None
    program: Optional[str] = None
    year: Optional[str] = None
    section: Optional[str] = None
    hostel: Optional[str] = None
    block: Optional[str] = None
    room_number: Optional[str] = None

    # Staff details
    employee_id: Optional[str] = None
    designation: Optional[str] = None
    location_name: Optional[str] = None
    department_name: Optional[str] = None
    assigned_locations: Optional[List[str]] = []
    assigned_location_names: Optional[List[str]] = []
    assigned_departments: Optional[List[str]] = []
    assigned_department_names: Optional[List[str]] = []
    coordinator_position: Optional[str] = None
    coordinator_department_id: Optional[str] = None
    coordinator_department_name: Optional[str] = None
    coordinator_slot: Optional[int] = None
    work_memberships_count: Optional[int] = 0
    assigned_categories: Optional[List[str]] = []
    safety_blocked_until: Optional[str] = None


class UserResponsibilityUpdateRequest(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    coordinator_type: Optional[str] = None  # "none", "coordinator_1", "coordinator_2"
    department_id: Optional[str] = None


class UserActivityResponse(BaseModel):
    activity_id: str
    user_id: str
    action: str
    performed_by: str
    timestamp: str
    remarks: Optional[str] = ""


def get_role_permissions(role: str) -> List[str]:
    role_lower = (role or "").lower()
    if role_lower == "student":
        return [
            "Login",
            "Create Complaint",
            "View Own Complaints",
            "View Community Complaints",
            "Upload Attachments",
            "Comment",
            "Verify Resolution",
            "Update Own Profile",
        ]
    elif role_lower == "coordinator":
        return [
            "Login",
            "View Assigned Complaints",
            "Update Status",
            "Resolve Complaint",
            "Upload Repair Images",
            "Internal Comments",
            "Public Replies",
        ]
    elif role_lower == "location_in_charge":
        return [
            "Login",
            "View Hostel Complaints",
            "Review Reopened Complaints",
            "Escalate Complaints",
            "View Location Analytics",
        ]
    elif role_lower == "app_manager":
        return [
            "Login",
            "Assign Coordinators",
            "Manage Departments",
            "Manage Locations",
            "Monitor Complaints",
            "View Reports",
            "Manage Wardens",
            "Create Users",
        ]
    elif role_lower == "administrator":
        return [
            "Login",
            "User Management",
            "Role Management",
            "Configuration",
            "Analytics",
            "Reports",
            "Audit Logs",
            "Backup",
            "Restore",
            "Archive",
            "Full Control",
        ]
    return ["Login"]


def user_to_response(user):
    if hasattr(user, "to_dict"):
        data = user.to_dict()
    elif isinstance(user, dict):
        data = user.copy()
    else:
        data = user.__dict__.copy()
    data.pop("password", None)
    temp_pw = getattr(user, "temporary_password", None) or (
        user.get("temporary_password") if isinstance(user, dict) else None
    )
    if temp_pw:
        data["temporary_password"] = temp_pw
    return data


def model_to_dict(model):
    if hasattr(model, "to_dict"):
        return model.to_dict()
    return model

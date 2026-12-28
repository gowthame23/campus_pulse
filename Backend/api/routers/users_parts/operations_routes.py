from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)

from api.dependencies import (
    get_audit_service,
    get_auth_service,
    get_complaint_service,
    get_notification_service,
)
from api.schemas import (
    AdminPasswordResetRequest,
    AssignLocationsRequest,
    AssignDepartmentsRequest,
    EmployeeWorkAssignmentsRequest,
    CoordinatorTransferRequest,
    ExcelImportReportResponse,
    UserResponse,
    user_to_response,
)
from api.security import invalidate_user_sessions, require_roles
from models.administrator import Administrator
from models.app_manager import AppManager


router = APIRouter(prefix="/users", tags=["users"])

from api.routers.users_parts.helpers import _hide_super_admin


@router.post("/transfer-coordinator")
def transfer_coordinator(
    payload: CoordinatorTransferRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
    complaint_service=Depends(get_complaint_service),
    notification_service=Depends(get_notification_service),
    audit_service=Depends(get_audit_service),
):
    old_coord = auth_service.get_user(payload.old_coordinator_id)
    new_coord = auth_service.get_user(payload.new_coordinator_id)
    if not old_coord or old_coord.role != "coordinator":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Old coordinator not found or invalid.",
        )
    if not new_coord or new_coord.role != "coordinator":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New coordinator not found or invalid.",
        )

    assigned_complaints = [
        c
        for c in complaint_service.list_all(include_archived=True)
        if c.assigned_to == payload.old_coordinator_id
    ]

    for complaint in assigned_complaints:
        complaint.assigned_to = payload.new_coordinator_id
        complaint.add_history(
            f"Coordinator changed from {old_coord.name} to {new_coord.name}. Reason: Transferred during account deactivation."
        )
        complaint_service.save_complaint(complaint)

    if len(assigned_complaints) > 0:
        notification_service.notify(
            payload.new_coordinator_id,
            f"You have been assigned {len(assigned_complaints)} complaints from {old_coord.name}.",
        )

    auth_service.update_user_status(
        payload.old_coordinator_id,
        "Inactive",
        current_user,
        remarks="Deactivated after coordinator transfer",
    )

    audit_service.log(
        current_user.user_id,
        "Transfer Coordinator Complaints",
        payload.old_coordinator_id,
        old_value={
            "status": old_coord.status,
            "assigned_count": len(assigned_complaints),
        },
        new_value={"status": "Inactive", "transferred_to": payload.new_coordinator_id},
    )
    return {
        "message": f"Successfully transferred {len(assigned_complaints)} complaints to {new_coord.name} and deactivated {old_coord.name}."
    }


@router.put("/{user_id}/reset-password", response_model=UserResponse)
def reset_user_password(
    user_id: str,
    payload: AdminPasswordResetRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
):
    target_user = auth_service.get_user(user_id)
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )
    _hide_super_admin(target_user, current_user)

    new_password = payload.new_password
    if not new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="new_password is required."
        )

    if (current_user.role or "").lower() == AppManager.ROLE.lower():
        if (target_user.role or "").lower() not in (
            "coordinator",
            "location_in_charge",
            "student",
            "employee",
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="App Managers can only reset passwords for Coordinators, Employees, Wardens, or Students.",
            )
    elif (current_user.role or "").lower() == Administrator.ROLE.lower():
        if (target_user.role or "").lower() == "super_admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administrators cannot reset Super Admin passwords.",
            )

    from utils.passwords import hash_password, validate_password_complexity

    if not validate_password_complexity(new_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password complexity requirements not met (min 8 chars, 1 uppercase, 1 lowercase, 1 number, 1 special character).",
        )

    target_user.password = hash_password(new_password)
    target_user.first_login = True
    auth_service.save_user(target_user)
    invalidate_user_sessions(user_id)
    return user_to_response(target_user)


@router.post("/{user_id}/resend-activation")
def resend_activation_email(
    user_id: str,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
):
    target_user = auth_service.get_user(user_id)
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )
    if not target_user.email or str(target_user.email).endswith("@worker.campuspulse"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot send activation link to an account without a valid email address.",
        )
    act_token = auth_service.generate_activation_token(
        target_user.user_id, target_user.email
    )
    act_link = f"/activate?token={act_token}"
    try:
        from utils.email import send_activation_email

        send_activation_email(target_user.email, act_link, target_user.name)
    except Exception:
        pass
    return {
        "message": f"Activation email dispatched successfully to {target_user.email}.",
        "activation_token": act_token,
        "activation_link": act_link,
    }


@router.post("/import", response_model=ExcelImportReportResponse)
def import_users(
    file: UploadFile = File(...),
    program: str | None = Form(None),
    academic_year: str | None = Form(None),
    year: str | None = Form(None),
    location_id: str | None = Form(None),
    update_existing: bool = Form(False),
    default_program: str | None = Form(None),
    default_academic_year: str | None = Form(None),
    default_year: str | None = Form(None),
    default_location_id: str | None = Form(None),
    q_program: str | None = Query(None, alias="program"),
    q_academic_year: str | None = Query(None, alias="academic_year"),
    q_year: str | None = Query(None, alias="year"),
    q_location_id: str | None = Query(None, alias="location_id"),
    q_default_program: str | None = Query(None, alias="default_program"),
    q_default_academic_year: str | None = Query(None, alias="default_academic_year"),
    q_default_year: str | None = Query(None, alias="default_year"),
    q_default_location_id: str | None = Query(None, alias="default_location_id"),
    q_update_existing: bool | None = Query(None, alias="update_existing"),
    current_user=Depends(require_roles(AppManager.ROLE, Administrator.ROLE)),
    auth_service=Depends(get_auth_service),
    audit_service=Depends(get_audit_service),
):
    from utils.excel_importer import parse_user_import_file

    eff_program = program or default_program or q_program or q_default_program
    eff_academic_year = (
        academic_year
        or default_academic_year
        or q_academic_year
        or q_default_academic_year
    )
    eff_year = year or default_year or q_year or q_default_year
    eff_location_id = (
        location_id or default_location_id or q_location_id or q_default_location_id
    )
    eff_update_existing = bool(update_existing or q_update_existing)

    file_bytes = file.file.read()
    report_data = parse_user_import_file(
        file_contents=file_bytes,
        filename=file.filename or "import.csv",
        auth_service=auth_service,
        creator=current_user,
        default_program=eff_program,
        default_academic_year=eff_academic_year,
        default_year=eff_year,
        default_location_id=eff_location_id,
        update_existing=eff_update_existing,
    )

    audit_service.log(
        current_user.user_id,
        "Excel Import Users",
        f"Total: {report_data['total_rows']}, Success: {report_data['success_count']}, Failed: {report_data['failed_count']}",
        old_value=None,
        new_value={
            **report_data,
            "report": [
                {
                    k: v
                    for k, v in row.items()
                    if k
                    not in ("temporary_password", "activation_token", "activation_link")
                }
                for row in report_data["report"]
            ],
        },
    )

    return report_data


@router.get("/audit-logs/list")
def list_audit_logs(
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    audit_service=Depends(get_audit_service),
):
    return audit_service.list_logs()


@router.get("/audit-logs/paginated")
def list_audit_logs_paginated(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    audit_service=Depends(get_audit_service),
):
    from utils.pagination import paginate

    logs = audit_service.list_logs()
    return paginate(logs, page=page, limit=limit)


@router.get("/app-managers/assignments")
def get_app_manager_assignments(
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
):
    result = auth_service.get_app_manager_assignments()
    if (current_user.role or "").lower() == AppManager.ROLE.lower():
        # App Managers may only see their own assigned-locations entry, plus
        # the genuinely-unassigned list (which belongs to no one) — never
        # another App Manager's assignments.
        result = {
            "app_managers": [
                m
                for m in result["app_managers"]
                if m["user_id"] == current_user.user_id
            ],
            "unassigned_locations": result["unassigned_locations"],
        }
    return result


@router.post("/{user_id}/assigned-locations")
@router.put("/{user_id}/assigned-locations")
def assign_app_manager_locations(
    user_id: str,
    payload: AssignLocationsRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
):
    try:
        updated_user = auth_service.assign_app_manager_locations(
            user_id, payload.location_ids
        )
        return {
            "message": "Assigned locations updated successfully.",
            "assigned_locations": updated_user.assigned_locations,
        }
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.post("/{user_id}/assigned-departments")
@router.put("/{user_id}/assigned-departments")
def assign_employee_departments(
    user_id: str,
    payload: AssignDepartmentsRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
    audit_service=Depends(get_audit_service),
):
    try:
        auth_service.assign_user_departments(
            user_id, payload.department_ids, caller_user=current_user
        )
        all_depts = {d.department_id: d.name for d in auth_service.list_departments()}
        dept_names = [all_depts.get(did, did) for did in payload.department_ids]
        audit_service.log(
            current_user.user_id,
            "Assign Eligible Departments",
            user_id,
            old_value=None,
            new_value={
                "department_ids": payload.department_ids,
                "department_names": dept_names,
            },
        )
        return {
            "message": "Eligible departments updated successfully.",
            "assigned_departments": payload.department_ids,
            "assigned_department_names": dept_names,
        }
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))


@router.post("/{user_id}/employee-work-assignments")
@router.put("/{user_id}/employee-work-assignments")
def assign_employee_work_assignments(
    user_id: str,
    payload: EmployeeWorkAssignmentsRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
    audit_service=Depends(get_audit_service),
):
    try:
        auth_service.assign_employee_work_assignments(
            user_id,
            payload.department_ids,
            payload.location_ids,
            caller_user=current_user,
        )
        all_depts = {d.department_id: d.name for d in auth_service.list_departments()}
        dept_names = [all_depts.get(did, did) for did in payload.department_ids]
        audit_service.log(
            current_user.user_id,
            "Assign Employee Work Assignments",
            user_id,
            old_value=None,
            new_value={
                "department_ids": payload.department_ids,
                "department_names": dept_names,
                "location_ids": payload.location_ids,
            },
        )
        return {
            "message": "Employee work assignments updated successfully.",
            "assigned_departments": payload.department_ids,
            "assigned_department_names": dept_names,
            "assigned_locations": payload.location_ids,
        }
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))

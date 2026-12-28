from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from api.dependencies import (
    get_audit_service,
    get_auth_service,
    get_complaint_service,
    get_department_service,
)
from api.schemas import (
    UserActivityResponse,
    UserCreateRequest,
    UserResponse,
    UserResponsibilityUpdateRequest,
    UserStatusUpdateRequest,
    UserUpdateRequest,
    user_to_response,
)
from api.security import get_current_user, require_roles
from models.administrator import Administrator
from models.app_manager import AppManager


router = APIRouter(prefix="/users", tags=["users"])

from api.routers.users_parts.helpers import _hide_super_admin


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: str,
    current_user=Depends(get_current_user),
    auth_service=Depends(get_auth_service),
):
    if (
        current_user.role not in (Administrator.ROLE, AppManager.ROLE)
        and current_user.user_id != user_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to view this user profile.",
        )
    if current_user.role == AppManager.ROLE and current_user.user_id != user_id:
        # ensure target user is within assigned locations
        assigned = getattr(current_user, "assigned_locations", []) or []
        if assigned:
            target = auth_service.get_user(user_id)
            if target:
                loc = getattr(target, "location_id", None)
                a_locs = getattr(target, "assigned_locations", []) or []
                if not (loc in assigned or any(al in assigned for al in a_locs)):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Insufficient permissions to view this user profile.",
                    )
    user = auth_service.get_user(user_id)
    _hide_super_admin(user, current_user)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )
    return user_to_response(user)


@router.get("/{user_id}/activities", response_model=list[UserActivityResponse])
def get_user_activities(
    user_id: str,
    current_user=Depends(get_current_user),
    auth_service=Depends(get_auth_service),
):
    if (
        current_user.role not in (Administrator.ROLE, AppManager.ROLE)
        and current_user.user_id != user_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions."
        )
    _hide_super_admin(auth_service.get_user(user_id), current_user)
    return auth_service.get_user_activities(user_id=user_id)


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
    audit_service=Depends(get_audit_service),
):
    if (
        payload.confirm_password is not None
        and payload.password != payload.confirm_password
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Passwords do not match."
        )

    try:
        user = auth_service.create_user(
            name=payload.name,
            email=payload.email,
            password=payload.password,
            role=payload.role,
            department_id=payload.department_id,
            location_id=payload.location_id,
            creator=current_user,
            roll_number=payload.roll_number,
            program=payload.program,
            year=payload.year,
            section=payload.section,
            hostel=payload.hostel,
            block=payload.block,
            room_number=payload.room_number,
            employee_id=payload.employee_id,
            designation=payload.designation,
            phone_number=payload.phone_number,
        )

        audit_service.log(
            current_user.user_id,
            "Create User",
            user.user_id,
            old_value=None,
            new_value={"name": user.name, "email": user.email, "role": user.role},
        )

        # Generate activation token & link, and dispatch welcome/activation email
        act_token = None
        act_link = None
        if user.email and not str(user.email).endswith("@worker.campuspulse"):
            try:
                act_token = auth_service.generate_activation_token(
                    user.user_id, user.email
                )
                act_link = f"/activate?token={act_token}"
                from utils.email import send_activation_email

                send_activation_email(user.email, act_link, user.name)
            except Exception:
                pass

        resp_data = user_to_response(user)
        if act_token:
            resp_data["activation_token"] = act_token
            resp_data["activation_link"] = act_link
        return resp_data
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.put("/{user_id}", response_model=UserResponse)
@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: str,
    payload: UserUpdateRequest,
    current_user=Depends(get_current_user),
    auth_service=Depends(get_auth_service),
    audit_service=Depends(get_audit_service),
):
    target_user = auth_service.get_user(user_id)
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )
    _hide_super_admin(target_user, current_user)

    old_data = user_to_response(target_user)
    updates = payload.dict(exclude_unset=True)

    try:
        updated_user = auth_service.update_user_profile(user_id, updates, current_user)
        new_data = user_to_response(updated_user)
        audit_service.log(
            current_user.user_id,
            "Update Profile",
            user_id,
            old_value=old_data,
            new_value=new_data,
        )
        return new_data
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.put("/{user_id}/responsibility-and-role", response_model=UserResponse)
def update_user_responsibility_and_role(
    user_id: str,
    payload: UserResponsibilityUpdateRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
    department_service=Depends(get_department_service),
    audit_service=Depends(get_audit_service),
):
    target_user = auth_service.get_user(user_id)
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )
    _hide_super_admin(target_user, current_user)

    if (current_user.role or "").lower() == "app_manager" and target_user.role in (
        "administrator",
        "app_manager",
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="App Managers are not authorized to manage Admin or App Manager accounts.",
        )

    old_data = user_to_response(target_user)

    # 1. Update Name if provided
    if payload.name is not None and payload.name.strip():
        target_user.name = payload.name.strip()

    # 2. Update Role if provided
    new_role = (payload.role or "").strip().lower() if payload.role else None
    if new_role and new_role != (target_user.role or "").lower():
        if target_user.role in ("administrator", "super_admin"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot alter administrator system role.",
            )
        valid_roles = (
            "coordinator",
            "location_in_charge",
            "app_manager",
            "student",
            "administrator",
        )
        if new_role not in valid_roles:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid target role: {new_role}",
            )
        target_user.role = new_role

        # If role changed away from coordinator or employee, deactivate any coordinator roles
        if new_role not in ("employee", "coordinator"):
            all_depts = auth_service.list_departments()
            for d in all_depts:
                changed = False
                if d.coordinator_id == user_id:
                    d.coordinator_id = None
                    changed = True
                if getattr(d, "coordinator_2_id", None) == user_id:
                    d.coordinator_2_id = None
                    changed = True
                if changed:
                    auth_service.save_department(d)
            with auth_service._connect() as conn:
                conn.execute(
                    "UPDATE coordinator_assignments SET status = 'Inactive' WHERE coordinator_id = ?",
                    (user_id,),
                )
                conn.commit()

    # 3. Update Coordinator Responsibility if provided
    coord_type = (
        (payload.coordinator_type or "").strip().lower()
        if payload.coordinator_type
        else None
    )
    if coord_type:
        all_depts = auth_service.list_departments()

        if coord_type == "none":
            # Demote/clear to standard operational staff - remove from all coordinator slots
            for d in all_depts:
                changed = False
                if d.coordinator_id == user_id:
                    d.coordinator_id = None
                    changed = True
                if getattr(d, "coordinator_2_id", None) == user_id:
                    d.coordinator_2_id = None
                    changed = True
                if changed:
                    auth_service.save_department(d)
            with auth_service._connect() as conn:
                conn.execute(
                    "UPDATE coordinator_assignments SET status = 'Inactive' WHERE coordinator_id = ?",
                    (user_id,),
                )
                conn.commit()

        elif coord_type in ("coordinator_1", "coordinator_2"):
            if not payload.department_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Department is required for coordinator assignment.",
                )
            target_dept = department_service.get_department(payload.department_id)
            if not target_dept:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Target department not found.",
                )

            # Clear user from any other departments
            for d in all_depts:
                if d.department_id != payload.department_id:
                    changed = False
                    if d.coordinator_id == user_id:
                        d.coordinator_id = None
                        changed = True
                    if getattr(d, "coordinator_2_id", None) == user_id:
                        d.coordinator_2_id = None
                        changed = True
                    if changed:
                        auth_service.save_department(d)

            # Assign to target department slot
            if coord_type == "coordinator_1":
                if getattr(target_dept, "coordinator_2_id", None) == user_id:
                    target_dept.coordinator_2_id = None
                target_dept.coordinator_id = user_id
            else:
                if target_dept.coordinator_id == user_id:
                    target_dept.coordinator_id = None
                target_dept.coordinator_2_id = user_id
            auth_service.save_department(target_dept)

            # Ensure user is eligible for this department so they can service it
            assigned_depts = list(target_user.assigned_departments or [])
            if target_dept.department_id not in assigned_depts:
                assigned_depts.append(target_dept.department_id)
                auth_service.assign_user_departments(user_id, assigned_depts)

    auth_service.save_user(target_user)
    new_data = user_to_response(target_user)
    audit_service.log(
        current_user.user_id,
        "Update Responsibility and Role",
        user_id,
        old_value=old_data,
        new_value=new_data,
    )
    return new_data


@router.put("/{user_id}/status", response_model=UserResponse)
@router.patch("/{user_id}/status", response_model=UserResponse)
def patch_user_status(
    user_id: str,
    payload: UserStatusUpdateRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
    audit_service=Depends(get_audit_service),
    complaint_service=Depends(get_complaint_service),
):
    target_user = auth_service.get_user(user_id)
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )
    _hide_super_admin(target_user, current_user)

    if (current_user.role or "").lower() == "app_manager" and target_user.role in (
        "administrator",
        "app_manager",
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="App Managers are not authorized to manage Admin or App Manager accounts.",
        )

    if current_user.user_id == user_id and payload.status != "Active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate or suspend your own account.",
        )

    if payload.status != "Active" and target_user.role == "coordinator":
        pending = [
            c
            for c in complaint_service.list_all()
            if c.assigned_to == user_id
            and c.status not in ("Closed", "Closed (Auto Closed)")
        ]
        if len(pending) > 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot change Coordinator status. Coordinator has {len(pending)} active complaints. Transfer complaints first.",
            )

    if payload.status != "Active" and target_user.role == "administrator":
        active_admins = [
            u for u in auth_service.list_users("administrator") if u.status == "Active"
        ]
        if len(active_admins) <= 1 and target_user.user_id in [
            u.user_id for u in active_admins
        ]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="System must always contain at least one active Admin.",
            )

    try:
        old_status = target_user.status
        updated_user = auth_service.update_user_status(
            user_id, payload.status, current_user, remarks=payload.remarks
        )
        audit_service.log(
            current_user.user_id,
            "Update User Status",
            user_id,
            old_value={"status": old_status},
            new_value={"status": payload.status, "remarks": payload.remarks},
        )
        return user_to_response(updated_user)
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))


@router.get("/{user_id}/deletion-impact")
def get_user_deletion_impact(
    user_id: str,
    current_user=Depends(require_roles(Administrator.ROLE)),
    auth_service=Depends(get_auth_service),
):
    """Reports every existing reference to this user across the schema, so
    the Force Delete confirmation can show what will be preserved before the
    Administrator confirms. Read-only — performs no deletion."""
    target_user = auth_service.get_user(user_id)
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )
    _hide_super_admin(target_user, current_user)
    return auth_service.check_user_dependencies(user_id)


@router.delete("/{user_id}", status_code=status.HTTP_200_OK)
def delete_user(
    user_id: str,
    current_user=Depends(require_roles(Administrator.ROLE)),
    auth_service=Depends(get_auth_service),
    audit_service=Depends(get_audit_service),
):
    _hide_super_admin(auth_service.get_user(user_id), current_user)
    try:
        # Force Delete is always resolved to the safe soft-delete path below:
        # this app's schema has no ON DELETE CASCADE, so a physical DELETE
        # from `users` would silently orphan every complaint/notification/
        # audit_log/etc. that references this user_id. Checked and logged
        # here (never blind-deleted) so the audit trail shows what was
        # preserved, matching the FK-safety requirement.
        dependencies = auth_service.check_user_dependencies(user_id)

        deleted_user = auth_service.delete_user_account(user_id, current_user)
        audit_service.log(
            current_user.user_id,
            "Force Delete User (soft-delete, history preserved)",
            user_id,
            old_value=user_to_response(deleted_user),
            new_value={"preserved_references": dependencies["by_source"]},
        )
        return {
            "message": "User deleted. Historical records referencing this user were preserved.",
            "preserved_references": dependencies["by_source"],
        }
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as v_err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(v_err))

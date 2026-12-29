from fastapi import APIRouter, Depends, HTTPException, status

from api.dependencies import (
    get_audit_service,
    get_auth_service,
    get_department_service,
    get_location_service,
    get_complaint_service,
)
from api.schemas import (
    AssignDepartmentsToLocationRequest,
    AssignLocationAppManagerRequest,
    AssignLocationInChargeRequest,
    AssignLocationCoordinatorRequest,
    CreateLocationFromSpotRequest,
    LocationCreateRequest,
    LocationResponse,
    LocationTypeCreateRequest,
    LocationTypeGroupResponse,
    LocationUpdateRequest,
    model_to_dict,
)
from api.security import get_current_user, require_roles
from models.administrator import Administrator
from models.app_manager import AppManager

router = APIRouter(prefix="/locations", tags=["locations"])


@router.get("/in-charge/assignments")
def get_location_in_charge_assignments(
    current_user=Depends(get_current_user),
    auth_service=Depends(get_auth_service),
):
    return auth_service.get_location_in_charge_assignments()


@router.get("", response_model=list[LocationResponse])
def list_locations(
    include_archived: bool = False,
    current_user=Depends(get_current_user),
    location_service=Depends(get_location_service),
):
    locs = location_service.list_locations(
        include_archived=include_archived, user_role=current_user.role
    )
    role = (current_user.role or "").lower()
    if role == AppManager.ROLE.lower():
        locs = [
            l
            for l in locs
            if location_service.auth_service.is_app_manager_assigned(
                current_user.user_id, l.location_id
            )
        ]
    elif role == "location_in_charge":
        locs = [
            l
            for l in locs
            if location_service.auth_service.is_warden_assigned(
                current_user.user_id, l.location_id
            )
        ]
    elif role == "coordinator":
        # is_coordinator_assigned() checks one specific (location, department)
        # pair; a location-level list has no single department in context, so
        # check the coordinator's own assignments for any department match on
        # each location instead — same authorization data, no new mechanism.
        coord_assignments = location_service.auth_service.list_coordinator_assignments(
            coordinator_id=current_user.user_id
        )
        locs = [
            l
            for l in locs
            if any(
                location_service.auth_service.is_coordinator_assigned(
                    current_user.user_id, l.location_id, asgn["department_id"]
                )
                for asgn in coord_assignments
            )
        ]

    auth_service = location_service.auth_service
    app_managers = None
    enriched = []
    for loc in locs:
        d = location_service.enrich_location_dict(loc)
        mgr_id = getattr(loc, "app_manager_id", None)
        if not mgr_id:
            if app_managers is None:
                app_managers = auth_service.list_users(role="app_manager")
            for mgr in app_managers:
                if auth_service._manager_covers_location(
                    mgr, loc.location_id, loc.name
                ):
                    mgr_id = mgr.user_id
                    break
        d["app_manager_id"] = mgr_id
        enriched.append(d)

    return enriched


@router.get("/types", response_model=list[LocationTypeGroupResponse])
def list_location_types(
    include_archived: bool = False,
    current_user=Depends(get_current_user),
    location_service=Depends(get_location_service),
):
    groups = location_service.list_location_types(
        include_archived=include_archived, user_role=current_user.role
    )

    def _enrich_loc(loc, auth_service):
        d = model_to_dict(loc)
        d["app_manager_id"] = auth_service.get_location_app_manager_id(loc.location_id)
        return d

    return [
        {
            "type_id": g.get("type_id"),
            "type_name": g["type_name"],
            "description": g.get("description"),
            "locations": [
                _enrich_loc(l, location_service.auth_service) for l in g["locations"]
            ],
        }
        for g in groups
    ]


@router.post("/types", status_code=status.HTTP_201_CREATED)
def create_location_type(
    payload: LocationTypeCreateRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    location_service=Depends(get_location_service),
    department_service=Depends(get_department_service),
):
    try:
        lt = location_service.create_location_type(
            payload.name, description=payload.description
        )
        if payload.departments:
            for dept_item in payload.departments:
                try:
                    department_service.create_department(
                        dept_item.name,
                        dept_item.sla_days,
                        dept_item.complaint_types,
                        location_id=payload.name,
                    )
                except Exception:
                    pass
        return model_to_dict(lt)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    except Exception as error:
        if hasattr(error, "status_code"):
            raise error
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.get("/frequent-spots")
def get_frequent_spots(
    current_user=Depends(
        require_roles(
            Administrator.ROLE, AppManager.ROLE, "location_in_charge", "warden"
        )
    ),
    complaint_service=Depends(get_complaint_service),
    location_service=Depends(get_location_service),
):
    """Scan complaints in the last 30 days for exact_spot repeated >= 5 times."""
    db = complaint_service.repository
    query = """
        SELECT location_id, exact_spot, COUNT(*) as report_count
        FROM complaints
        WHERE exact_spot IS NOT NULL AND TRIM(exact_spot) != ''
          AND created_at >= datetime('now', '-30 days')
        GROUP BY location_id, exact_spot
        HAVING COUNT(*) >= 5
        ORDER BY report_count DESC;
    """
    with db.get_connection() as conn:
        rows = conn.execute(query).fetchall()

    locations = {
        l.location_id: l for l in location_service.list_locations(include_archived=True)
    }
    location_names = {l.name.lower() for l in locations.values()}

    results = []
    for r in rows:
        loc_id = r["location_id"]
        spot = r["exact_spot"].strip()
        cnt = r["report_count"]
        if spot.lower() in location_names:
            continue
        loc = locations.get(loc_id)
        results.append(
            {
                "location_id": loc_id,
                "location_name": loc.name if loc else loc_id,
                "exact_spot": spot,
                "count": cnt,
            }
        )
    return results


@router.post("/create-from-spot", status_code=status.HTTP_201_CREATED)
def create_location_from_spot(
    payload: CreateLocationFromSpotRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    location_service=Depends(get_location_service),
    auth_service=Depends(get_auth_service),
    audit_service=Depends(get_audit_service),
):
    """One-tap creates a child location inheriting parent's warden and coordinator mappings."""
    try:
        parent = location_service.get_location(payload.location_id)
    except ValueError:
        parent = None
    if not parent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Parent location not found."
        )

    child_name = payload.child_name or f"{parent.name} - {payload.exact_spot.strip()}"
    new_loc = location_service.create_location(
        name=child_name,
        location_type=parent.location_type,
    )

    # Inherit parent's warden (in_charge_id)
    if parent.in_charge_id:
        try:
            location_service.assign_in_charge(new_loc.location_id, parent.in_charge_id)
        except Exception:
            pass

    # Inherit parent's coordinator mappings
    parent_assignments = auth_service.list_coordinator_assignments(
        location_id=parent.location_id
    )
    for pa in parent_assignments:
        if pa.get("is_active", 1):
            try:
                auth_service.assign_coordinator_to_location_dept(
                    pa["coordinator_id"],
                    new_loc.location_id,
                    pa["department_id"],
                )
            except Exception:
                pass

    audit_service.log(
        current_user.user_id,
        "Create Location From Frequent Spot",
        new_loc.location_id,
        new_value={
            "parent_id": parent.location_id,
            "exact_spot": payload.exact_spot,
            "name": child_name,
        },
    )

    return model_to_dict(location_service.get_location(new_loc.location_id))


@router.get("/{location_id}", response_model=LocationResponse)
def get_location(
    location_id: str,
    current_user=Depends(get_current_user),
    location_service=Depends(get_location_service),
):
    role = (current_user.role or "").lower()
    if role == AppManager.ROLE.lower():
        if not location_service.auth_service.is_app_manager_assigned(
            current_user.user_id, location_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="App Manager cannot access locations outside assigned scope.",
            )
    elif role == "location_in_charge":
        if not location_service.auth_service.is_warden_assigned(
            current_user.user_id, location_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Warden cannot access unassigned locations.",
            )
    elif role == "coordinator":
        coord_assignments = location_service.auth_service.list_coordinator_assignments(
            coordinator_id=current_user.user_id
        )
        is_assigned = any(
            location_service.auth_service.is_coordinator_assigned(
                current_user.user_id, location_id, asgn["department_id"]
            )
            for asgn in coord_assignments
        )
        if not is_assigned:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Coordinator cannot access unassigned locations.",
            )
    try:
        location = location_service.get_location(location_id)
        d = location_service.enrich_location_dict(location)
        mgr_id = getattr(location, "app_manager_id", None)
        if not mgr_id:
            mgr_id = location_service.auth_service.get_location_app_manager_id(
                location.location_id
            )
        d["app_manager_id"] = mgr_id
        return d
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.post("", response_model=LocationResponse, status_code=status.HTTP_201_CREATED)
def create_location(
    payload: LocationCreateRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    location_service=Depends(get_location_service),
    department_service=Depends(get_department_service),
):
    try:
        location = location_service.create_location(
            payload.name,
            location_type=payload.location_type,
            public_complaint_access=payload.public_complaint_access,
            complaint_submission_policy=payload.complaint_submission_policy,
            department_ids=payload.department_ids,
            actor_user_id=current_user.user_id,
            actor_role=current_user.role,
        )
        # New locations are created unassigned; Admin assigns App Manager, Warden, and Coordinator as needed.

        # Create department records for this specific location if legacy payload.departments provided
        if payload.departments:
            for dept_item in payload.departments:
                try:
                    department_service.create_department(
                        dept_item.name,
                        dept_item.sla_days,
                        dept_item.complaint_types,
                        location_id=location.location_id,
                    )
                except Exception:
                    pass

        return location_service.enrich_location_dict(location)
    except Exception as error:
        if hasattr(error, "status_code"):
            raise error
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))


@router.post("/{location_id}/app-manager")
def assign_location_app_manager(
    location_id: str,
    payload: AssignLocationAppManagerRequest,
    current_user=Depends(require_roles(Administrator.ROLE)),
    auth_service=Depends(get_auth_service),
):
    loc = auth_service.get_location(location_id)
    if not loc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Location not found."
        )

    if not payload.app_manager_id or payload.app_manager_id.lower() == "unassigned":
        auth_service.unassign_location_app_manager(location_id)
        return {"message": "Location App Manager unassigned."}

    auth_service.assign_location_app_manager(location_id, payload.app_manager_id)
    return {"message": "Location App Manager assigned."}


@router.delete("/{location_id}/app-manager")
def unassign_location_app_manager(
    location_id: str,
    current_user=Depends(require_roles(Administrator.ROLE)),
    auth_service=Depends(get_auth_service),
):
    loc = auth_service.get_location(location_id)
    if not loc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Location not found."
        )
    auth_service.unassign_location_app_manager(location_id)
    return {"message": "Location App Manager unassigned."}


@router.post("/{location_id}/in-charge")
def assign_location_in_charge(
    location_id: str,
    payload: AssignLocationInChargeRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
    location_service=Depends(get_location_service),
):
    loc = auth_service.get_location(location_id)
    if not loc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Location not found."
        )

    if (current_user.role or "").lower() == AppManager.ROLE.lower():
        if not auth_service.is_app_manager_assigned(current_user.user_id, location_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="App Manager cannot assign a Warden outside their assigned scope.",
            )

    if loc.in_charge_id and loc.in_charge_id != payload.in_charge_id:
        if not payload.confirm_replacement:
            existing_user = auth_service.get_user(loc.in_charge_id)
            name = existing_user.name if existing_user else loc.in_charge_id
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Replace {name}? Location already has an in-charge. Please confirm replacement.",
            )

    try:
        location_service.update_location(location_id, in_charge_id=payload.in_charge_id)
        return {"message": "Location in-charge assigned."}
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.delete("/{location_id}/in-charge")
def unassign_location_in_charge(
    location_id: str,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
):
    if (current_user.role or "").lower() == AppManager.ROLE.lower():
        if not auth_service.is_app_manager_assigned(current_user.user_id, location_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="App Manager cannot unassign a Warden outside their assigned scope.",
            )
    try:
        auth_service.unassign_location_in_charge(location_id)
        return {"message": "Location in-charge unassigned."}
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.get("/coordinator/assignments")
def get_location_coordinator_assignments(
    current_user=Depends(get_current_user),
    auth_service=Depends(get_auth_service),
):
    return auth_service.get_location_coordinator_assignments()


@router.post("/{location_id}/coordinator")
def assign_location_coordinator(
    location_id: str,
    payload: AssignLocationCoordinatorRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
):
    loc = auth_service.get_location(location_id)
    if not loc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Location not found."
        )

    if loc.coordinator_id and loc.coordinator_id != payload.coordinator_id:
        if not payload.confirm_replacement:
            existing_user = auth_service.get_user(loc.coordinator_id)
            name = existing_user.name if existing_user else loc.coordinator_id
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Replace {name}? Location already has a coordinator. Please confirm replacement.",
            )

    try:
        auth_service.assign_location_coordinator(location_id, payload.coordinator_id)
        return {"message": "Location coordinator assigned."}
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.delete("/{location_id}/coordinator")
def unassign_location_coordinator(
    location_id: str,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
):
    try:
        auth_service.unassign_location_coordinator(location_id)
        return {"message": "Location coordinator unassigned."}
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.patch("/{location_id}", response_model=LocationResponse)
@router.put("/{location_id}", response_model=LocationResponse)
def update_location(
    location_id: str,
    payload: LocationUpdateRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    location_service=Depends(get_location_service),
    audit_service=Depends(get_audit_service),
):
    try:
        loc = location_service.get_location(location_id)
        old_value = loc.to_dict()

        if (current_user.role or "").lower() == AppManager.ROLE.lower():
            if not location_service.auth_service.is_app_manager_assigned(
                current_user.user_id, location_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="App Manager cannot update locations outside assigned scope.",
                )

        # Restore authorization enforcement:
        # If location was archived by an Administrator, only an Administrator can restore it.
        if payload.archived is False and loc.archived:
            archived_by_role = (getattr(loc, "archived_by_role", None) or "").lower()
            if (
                archived_by_role == Administrator.ROLE.lower()
                and (current_user.role or "").lower() != Administrator.ROLE.lower()
            ):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Only an Admin can restore a location archived by an Admin.",
                )

        if (
            payload.app_manager_id is not None
            and (current_user.role or "").lower() != Administrator.ROLE.lower()
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only an Admin can assign or unassign an App Manager.",
            )

        arch_role = current_user.role.lower() if payload.archived else None
        arch_user = current_user.user_id if payload.archived else None

        updated_loc = location_service.update_location(
            location_id,
            name=payload.name,
            location_type=payload.location_type,
            app_manager_id=payload.app_manager_id,
            in_charge_id=payload.in_charge_id,
            coordinator_id=payload.coordinator_id,
            archived=payload.archived,
            archived_by_role=arch_role,
            archived_by=arch_user,
            public_complaint_access=payload.public_complaint_access,
            complaint_submission_policy=payload.complaint_submission_policy,
            department_ids=payload.department_ids,
            actor_user_id=current_user.user_id,
            actor_role=current_user.role,
        )

        audit_service.log(
            current_user.user_id,
            "Update Location",
            location_id,
            old_value=old_value,
            new_value=updated_loc.to_dict(),
        )
        return location_service.enrich_location_dict(updated_loc)
    except PermissionError as error:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error))
    except ValueError as error:
        if "Cannot archive" in str(error):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)
            )
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    except Exception as error:
        if hasattr(error, "status_code"):
            raise error
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.get("/{location_id}/departments")
def get_location_departments(
    location_id: str,
    current_user=Depends(get_current_user),
    location_service=Depends(get_location_service),
):
    try:
        location = location_service.get_location(location_id)
        depts = location_service.list_location_departments(location_id)
        return {
            "location_id": location_id,
            "location_name": location.name,
            "departments": depts,
            "department_ids": [d["department_id"] for d in depts],
        }
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.put("/{location_id}/departments")
def assign_location_departments(
    location_id: str,
    payload: AssignDepartmentsToLocationRequest,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    location_service=Depends(get_location_service),
    audit_service=Depends(get_audit_service),
):
    try:
        loc = location_service.get_location(location_id)
        old_dept_ids = location_service.get_location_department_ids(location_id)
        updated_ids = location_service.assign_departments_to_location(
            location_id,
            payload.department_ids,
            actor_user_id=current_user.user_id,
            actor_role=current_user.role,
        )
        depts = location_service.list_location_departments(location_id)
        audit_service.log(
            current_user.user_id,
            "ASSIGN_LOCATION_DEPARTMENTS",
            location_id,
            old_value={"department_ids": old_dept_ids},
            new_value={"department_ids": updated_ids},
        )
        return {
            "location_id": location_id,
            "location_name": loc.name,
            "department_ids": updated_ids,
            "departments": depts,
        }
    except PermissionError as error:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error))
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))


@router.patch("/{location_id}/deactivate", response_model=LocationResponse)
def deactivate_location_endpoint(
    location_id: str,
    current_user=Depends(require_roles(Administrator.ROLE)),
    location_service=Depends(get_location_service),
    audit_service=Depends(get_audit_service),
):
    try:
        loc = location_service.get_location(location_id)
        old_val = model_to_dict(loc)
        deactivated_loc = location_service.deactivate_location(location_id)
        audit_service.log(
            current_user.user_id,
            "Deactivate Location",
            location_id,
            old_value=old_val,
            new_value=model_to_dict(deactivated_loc),
        )
        return model_to_dict(deactivated_loc)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))


@router.delete("/{location_id}", status_code=status.HTTP_200_OK)
def delete_location(
    location_id: str,
    current_user=Depends(require_roles(Administrator.ROLE)),
    location_service=Depends(get_location_service),
    audit_service=Depends(get_audit_service),
):
    try:
        loc = location_service.get_location(location_id)
        location_service.delete_location(location_id)
        audit_service.log(
            current_user.user_id,
            "Delete Location",
            location_id,
            old_value=loc.to_dict(),
            new_value=None,
        )
        return {"message": "Location deleted successfully."}
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))
    except Exception as error:
        if hasattr(error, "status_code"):
            raise error
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))

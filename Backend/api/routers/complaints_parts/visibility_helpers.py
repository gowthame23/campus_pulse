from fastapi import HTTPException, status


from utils.logger import get_logger

logger = get_logger(__name__)


def _visible_complaints(current_user, complaint_service, include_archived=False):
    u_role = (current_user.role or "").lower()
    if u_role == "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super Admin cannot access institutional operational data.",
        )

    all_complaints = complaint_service.list_all(include_archived=include_archived)

    if u_role == "administrator":
        return all_complaints

    # Pre-fetch locations and departments to avoid N+1 database connection cycles
    try:
        all_locs = complaint_service.auth_service.list_locations()
        loc_map = {l.location_id: l for l in all_locs}
    except Exception:
        all_locs = []
        loc_map = {}

    try:
        all_depts = complaint_service.auth_service.list_departments()
        dept_map = {d.department_id: d for d in all_depts}
    except Exception:
        dept_map = {}

    if u_role == "app_manager":
        assigned = list(getattr(current_user, "assigned_locations", None) or [])
        assigned_mgr_loc_ids = [
            l.location_id
            for l in all_locs
            if getattr(l, "app_manager_id", None) == current_user.user_id
        ]
        assigned.extend(assigned_mgr_loc_ids)
        user_loc_id = getattr(current_user, "location_id", None)
        visible = []
        for c in all_complaints:
            if (
                c.created_by == current_user.user_id
                or c.assigned_to == current_user.user_id
            ):
                visible.append(c)
                continue
            c_loc = loc_map.get(c.location_id)
            c_loc_id = c_loc.location_id if c_loc else c.location_id
            c_loc_name = c_loc.name if c_loc else c.location_id

            is_assigned = False
            for a in assigned:
                if a == c_loc_id or (c_loc_name and a.lower() == c_loc_name.lower()):
                    is_assigned = True
                    break
            if not is_assigned and user_loc_id:
                if user_loc_id == c_loc_id or (
                    c_loc_name and user_loc_id.lower() == c_loc_name.lower()
                ):
                    is_assigned = True
            if is_assigned:
                visible.append(c)
        return visible

    visible = []
    if u_role == "student":
        user_loc_id = getattr(current_user, "location_id", None)
        for c in all_complaints:
            if c.created_by == current_user.user_id:
                visible.append(c)
            elif c.visibility_type in ("Community", "Public", "public", "community"):
                loc_obj = loc_map.get(c.location_id)
                access = (
                    (
                        getattr(loc_obj, "complaint_submission_policy", None)
                        or getattr(loc_obj, "public_complaint_access", "everyone")
                    )
                    if loc_obj
                    else "everyone"
                )
                if access == "everyone" or c.location_id == user_loc_id:
                    visible.append(c)

    elif u_role == "employee":
        acting_team_ids = set()
        if hasattr(complaint_service, "team_service"):
            for t in complaint_service.team_service.list_teams(active_only=True):
                acting = complaint_service.team_service.get_acting_coordinator(t)
                if acting and acting.user_id == current_user.user_id:
                    acting_team_ids.add(t["team_id"])
        coord_assignments = (
            complaint_service.auth_service.list_coordinator_assignments(
                coordinator_id=current_user.user_id
            )
            or []
        )
        coord_dept_ids = {
            d.department_id
            for d in all_depts
            if current_user.user_id
            in (
                getattr(d, "coordinator_id", None),
                getattr(d, "coordinator_2_id", None),
            )
        }
        for c in all_complaints:
            if (
                c.assigned_to == current_user.user_id
                or c.created_by == current_user.user_id
                or (getattr(c, "team_id", None) and c.team_id in acting_team_ids)
                or (c.department_id and c.department_id in coord_dept_ids)
            ):
                visible.append(c)
                continue
            is_coord_match = False
            for asgn in coord_assignments:
                a_loc = asgn.get("location_id")
                a_dept = asgn.get("department_id")
                loc_match = a_loc in ("ALL", None) or a_loc == c.location_id
                dept_match = a_dept in ("ALL", None) or a_dept == c.department_id
                if loc_match and dept_match:
                    is_coord_match = True
                    break
            if is_coord_match:
                visible.append(c)

    elif u_role == "coordinator":
        user_teams = complaint_service.team_service.get_user_teams(current_user.user_id)
        coord_teams = [
            t
            for t in complaint_service.team_service.list_teams(active_only=True)
            if t.get("coordinator_id") == current_user.user_id
            or t.get("backup_coordinator_id") == current_user.user_id
        ]
        my_team_ids = {t["team_id"] for t in (user_teams + coord_teams)}

        assignments = (
            complaint_service.auth_service.list_coordinator_assignments(
                coordinator_id=current_user.user_id
            )
            or []
        )
        has_assignments = len(assignments) > 0
        coord_dept_obj = (
            dept_map.get(current_user.department_id)
            if current_user.department_id
            else None
        )
        coord_loc_id = coord_dept_obj.location_id if coord_dept_obj else None

        for c in all_complaints:
            if c.assigned_to == current_user.user_id:
                visible.append(c)
                continue
            if getattr(c, "team_id", None) and c.team_id in my_team_ids:
                visible.append(c)
                continue
            is_assigned = False
            c_loc = loc_map.get(c.location_id)
            c_loc_id = c_loc.location_id if c_loc else c.location_id
            c_loc_type = getattr(c_loc, "location_type", None) or (
                c_loc.infer_location_type(c_loc.name) if c_loc else c.location_id
            )

            c_dept = dept_map.get(c.department_id)
            c_dept_id = c_dept.department_id if c_dept else c.department_id

            for asgn in assignments:
                a_loc = asgn.get("location_id")
                a_dept = asgn.get("department_id")

                loc_match = (
                    a_loc in ("ALL", None)
                    or a_loc == c_loc_id
                    or a_loc == c_loc_type
                    or (c_loc and a_loc.lower() == c_loc.name.lower())
                )
                dept_match = (
                    a_dept in ("ALL", None)
                    or a_dept == c_dept_id
                    or (c_dept and a_dept.lower() == c_dept.name.lower())
                )
                if loc_match and dept_match:
                    is_assigned = True
                    break

            if is_assigned:
                visible.append(c)
            else:
                if not has_assignments:
                    is_match = False
                    if (
                        c_dept
                        and coord_dept_obj
                        and c_dept.department_id == coord_dept_obj.department_id
                    ):
                        if coord_loc_id and c_loc_id == coord_loc_id:
                            is_match = True

                    if is_match:
                        if c.visibility_type == "Private":
                            if (
                                not c.assigned_to
                                or c.assigned_to == current_user.user_id
                            ):
                                visible.append(c)
                        else:
                            visible.append(c)

    elif u_role == "location_in_charge":
        warden_loc_ids = {
            l.location_id
            for l in all_locs
            if getattr(l, "in_charge_id", None) == current_user.user_id
        }
        for c in all_complaints:
            if (
                c.created_by == current_user.user_id
                or c.assigned_to == current_user.user_id
            ):
                visible.append(c)
            elif c.location_id in warden_loc_ids:
                visible.append(c)
            elif complaint_service.auth_service.is_warden_assigned(
                current_user.user_id, c.location_id
            ):
                visible.append(c)

    return visible


def is_complaint_visible(complaint, current_user, complaint_service):
    u_role = (current_user.role or "").lower()
    if u_role == "super_admin":
        return False
    if u_role == "administrator":
        return True

    if u_role == "student":
        if complaint.created_by == current_user.user_id or (
            getattr(current_user, "email", None)
            and complaint.created_by == current_user.email
        ):
            return True
        if (complaint.visibility_type or "").capitalize() in ("Community", "Public"):
            user_loc_id = getattr(current_user, "location_id", None)
            if complaint.location_id == user_loc_id:
                return True
            loc_obj = complaint_service.auth_service.get_location(complaint.location_id)
            access = (
                (
                    getattr(loc_obj, "complaint_submission_policy", None)
                    or getattr(loc_obj, "public_complaint_access", "everyone")
                )
                if loc_obj
                else "everyone"
            )
            if access == "everyone":
                return True
        return False

    if u_role == "location_in_charge":
        if (
            complaint.created_by == current_user.user_id
            or complaint.assigned_to == current_user.user_id
        ):
            return True
        if complaint_service.auth_service.is_warden_assigned(
            current_user.user_id, complaint.location_id
        ):
            return True
        return False

    if u_role == "employee":
        if (
            complaint.assigned_to == current_user.user_id
            or complaint.created_by == current_user.user_id
        ):
            return True
        if complaint_service.auth_service.is_coordinator_assigned(
            current_user.user_id, complaint.location_id, complaint.department_id
        ):
            return True
        if (
            hasattr(complaint_service, "team_service")
            and complaint_service.team_service
        ):
            team_id = getattr(complaint, "team_id", None)
            team = (
                complaint_service.team_service.get_team(team_id)
                if team_id
                else complaint_service.team_service.get_team_for_location_department(
                    complaint.location_id, complaint.department_id
                )
            )
            if team:
                acting = complaint_service.team_service.get_acting_coordinator(team)
                if acting and acting.user_id == current_user.user_id:
                    return True
                if current_user.user_id in (
                    team.get("coordinator_id"),
                    team.get("backup_coordinator_id"),
                ):
                    return True
                if complaint_service.team_service.is_user_in_team(
                    team["team_id"], current_user.user_id
                ):
                    return True
        return False

    if u_role == "app_manager":
        if (
            complaint.created_by == current_user.user_id
            or complaint.assigned_to == current_user.user_id
        ):
            return True
        assigned = list(getattr(current_user, "assigned_locations", None) or [])
        loc = complaint_service.auth_service.get_location(complaint.location_id)
        if loc:
            if getattr(loc, "app_manager_id", None) == current_user.user_id:
                return True
            for a in assigned:
                if a == loc.location_id or (loc.name and a.lower() == loc.name.lower()):
                    return True
            user_loc_id = getattr(current_user, "location_id", None)
            if user_loc_id and (
                user_loc_id == loc.location_id
                or (loc.name and user_loc_id.lower() == loc.name.lower())
            ):
                return True
        return False

    if u_role == "coordinator":
        if complaint.assigned_to == current_user.user_id:
            return True
        if (
            hasattr(complaint_service, "team_service")
            and complaint_service.team_service
        ):
            team_id = getattr(complaint, "team_id", None)
            team = (
                complaint_service.team_service.get_team(team_id)
                if team_id
                else complaint_service.team_service.get_team_for_location_department(
                    complaint.location_id, complaint.department_id
                )
            )
            if team:
                acting = complaint_service.team_service.get_acting_coordinator(team)
                if acting and acting.user_id == current_user.user_id:
                    return True
                if current_user.user_id in (
                    team.get("coordinator_id"),
                    team.get("backup_coordinator_id"),
                ):
                    return True
                if complaint_service.team_service.is_user_in_team(
                    team["team_id"], current_user.user_id
                ):
                    return True

        assignments = (
            complaint_service.auth_service.list_coordinator_assignments(
                coordinator_id=current_user.user_id
            )
            or []
        )
        has_assignments = len(assignments) > 0
        loc = complaint_service.auth_service.get_location(complaint.location_id)
        c_loc_id = loc.location_id if loc else complaint.location_id
        c_loc_type = getattr(loc, "location_type", None) or (
            loc.infer_location_type(loc.name) if loc else complaint.location_id
        )
        dept = complaint_service.auth_service.get_department(complaint.department_id)
        c_dept_id = dept.department_id if dept else complaint.department_id

        for asgn in assignments:
            a_loc = asgn.get("location_id")
            a_dept = asgn.get("department_id")
            loc_match = (
                a_loc in ("ALL", None)
                or a_loc == c_loc_id
                or a_loc == c_loc_type
                or (loc and a_loc.lower() == loc.name.lower())
            )
            dept_match = (
                a_dept in ("ALL", None)
                or a_dept == c_dept_id
                or (dept and a_dept.lower() == dept.name.lower())
            )
            if loc_match and dept_match:
                return True

        if not has_assignments:
            coord_dept_obj = (
                complaint_service.auth_service.get_department(
                    current_user.department_id
                )
                if current_user.department_id
                else None
            )
            coord_loc_id = coord_dept_obj.location_id if coord_dept_obj else None
            is_match = False
            if (
                dept
                and coord_dept_obj
                and dept.department_id == coord_dept_obj.department_id
            ):
                if coord_loc_id and c_loc_id == coord_loc_id:
                    is_match = True
            if is_match:
                if complaint.visibility_type == "Private":
                    if (
                        not complaint.assigned_to
                        or complaint.assigned_to == current_user.user_id
                    ):
                        return True
                else:
                    return True
        return False

    return False


def _ensure_visible(complaint, current_user, complaint_service):
    u_role = (current_user.role or "").lower()
    if u_role == "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super Admin cannot access institutional operational data.",
        )
    if not is_complaint_visible(complaint, current_user, complaint_service):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Complaint is not visible to this user.",
        )

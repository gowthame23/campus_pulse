from services.team_service import TeamService

from api.schemas import (
    model_to_dict,
)
from utils.logger import get_logger

logger = get_logger(__name__)


def _broadcast_complaint_event(event_type: str, complaint, extra: dict = None):
    try:
        from utils.websocket_manager import manager

        payload = {
            "type": event_type,
            "event": event_type,
            "complaint_id": getattr(complaint, "complaint_id", str(complaint)),
            "status": getattr(complaint, "status", None),
            "location_id": getattr(complaint, "location_id", None),
            **(extra or {}),
        }
        manager.broadcast_sync(payload)
    except Exception as err:
        logger.debug(f"WS broadcast error: {err}")


def _build_format_caches(complaint_service):
    try:
        all_locs = complaint_service.auth_service.list_locations()
        loc_cache = {l.location_id: l for l in all_locs}
    except Exception:
        all_locs = []
        loc_cache = {}

    try:
        all_depts = complaint_service.auth_service.list_departments()
        dept_cache = {d.department_id: d for d in all_depts}
    except Exception:
        dept_cache = {}

    try:
        all_users = complaint_service.auth_service.list_users()
        user_cache = {u.user_id: u for u in all_users}
    except Exception:
        user_cache = {}

    team_cache = {}
    loc_dept_team_cache = {}
    if hasattr(complaint_service, "team_service"):
        try:
            teams = complaint_service.team_service.list_teams(active_only=False)
            for t in teams:
                team_cache[t["team_id"]] = t
                for lid in t.get("location_ids", []):
                    for did in t.get("department_ids", []):
                        if (lid, did) not in loc_dept_team_cache:
                            loc_dept_team_cache[(lid, did)] = t
        except Exception:
            pass

    coord_asgn_cache = {}
    try:
        assignments = (
            complaint_service.auth_service.list_coordinator_assignments() or []
        )
        for a in assignments:
            if a.get("is_active", 1):
                key = (a.get("location_id"), a.get("department_id"))
                if key not in coord_asgn_cache:
                    coord_asgn_cache[key] = a
    except Exception:
        pass

    affected_cache = complaint_service.get_affected_students_counts()

    leave_cache = {}
    if hasattr(complaint_service, "team_service") and complaint_service.team_service:
        try:
            leave_cache = (
                complaint_service.team_service.get_active_leave_department_map()
            )
        except Exception:
            pass

    return (
        loc_cache,
        dept_cache,
        affected_cache,
        user_cache,
        team_cache,
        loc_dept_team_cache,
        coord_asgn_cache,
        leave_cache,
    )


def _get_critical_emergency_contacts(
    complaint,
    complaint_service,
    loc=None,
    dept=None,
    user_cache=None,
    loc_dept_team_cache=None,
    coord_asgn_cache=None,
    leave_cache=None,
):
    priority_str = (getattr(complaint, "priority", "") or "").lower()
    if priority_str != "critical":
        return []

    contacts = []
    auth_service = complaint_service.auth_service
    if loc is None:
        loc = auth_service.get_location(complaint.location_id)
    if dept is None:
        dept = auth_service.get_department(complaint.department_id)

    # 1. Warden / Location In-Charge
    warden_id = getattr(loc, "in_charge_id", None) if loc else None
    if warden_id:
        warden_u = (
            user_cache.get(warden_id)
            if user_cache is not None
            else auth_service.get_user(warden_id)
        )
        if warden_u:
            phone = getattr(warden_u, "phone_number", None) or getattr(
                warden_u, "phone", None
            )
            contacts.append(
                {
                    "role": "Warden / Location In-Charge",
                    "name": warden_u.name,
                    "user_id": warden_u.user_id,
                    "phone": phone or "",
                    "phone_available": bool(phone and phone.strip()),
                    "location": getattr(loc, "name", complaint.location_id)
                    if loc
                    else complaint.location_id,
                }
            )

    # 2. Department Coordinator (matching location & dept)
    coord_u = None
    if coord_asgn_cache is not None:
        active_asgn = coord_asgn_cache.get(
            (complaint.location_id, complaint.department_id)
        ) or coord_asgn_cache.get(("ALL", complaint.department_id))
    else:
        assignments = (
            auth_service.list_coordinator_assignments(
                location_id=complaint.location_id, department_id=complaint.department_id
            )
            or []
        )
        active_asgn = next((a for a in assignments if a.get("is_active", 1)), None)

    if active_asgn:
        cid = active_asgn["coordinator_id"]
        coord_u = (
            user_cache.get(cid)
            if user_cache is not None
            else auth_service.get_user(cid)
        )

    if not coord_u and loc_dept_team_cache is not None:
        team = loc_dept_team_cache.get((complaint.location_id, complaint.department_id))
        if team and team.get("coordinator_id"):
            cid = team["coordinator_id"]
            coord_u = (
                user_cache.get(cid)
                if user_cache is not None
                else auth_service.get_user(cid)
            )
    elif not coord_u and hasattr(complaint_service, "team_service"):
        team = complaint_service.team_service.get_team_for_location_department(
            complaint.location_id, complaint.department_id
        )
        if team and team.get("coordinator_id"):
            cid = team["coordinator_id"]
            coord_u = (
                user_cache.get(cid)
                if user_cache is not None
                else auth_service.get_user(cid)
            )

    if not coord_u and dept:
        c1 = getattr(dept, "coordinator_id", None)
        c2 = getattr(dept, "coordinator_2_id", None)
        active_cid = None
        if (
            c1
            and hasattr(complaint_service, "team_service")
            and complaint_service.team_service
        ):
            if leave_cache is not None:
                c1_on_leave = TeamService.is_user_on_leave_cached(
                    leave_cache, c1, dept.department_id
                )
                c2_on_leave = (
                    TeamService.is_user_on_leave_cached(
                        leave_cache, c2, dept.department_id
                    )
                    if c2
                    else False
                )
            else:
                c1_on_leave = complaint_service.team_service.is_user_on_leave(
                    c1, department_id=dept.department_id
                )
                c2_on_leave = (
                    complaint_service.team_service.is_user_on_leave(
                        c2, department_id=dept.department_id
                    )
                    if c2
                    else False
                )
            if not c1_on_leave:
                active_cid = c1
            elif c2 and not c2_on_leave:
                active_cid = c2
        elif c1:
            active_cid = c1
        elif c2:
            active_cid = c2
        if active_cid:
            coord_u = (
                user_cache.get(active_cid)
                if user_cache is not None
                else auth_service.get_user(active_cid)
            )

    if coord_u:
        phone = getattr(coord_u, "phone_number", None) or getattr(
            coord_u, "phone", None
        )
        contacts.append(
            {
                "role": "Department Coordinator",
                "name": coord_u.name,
                "user_id": coord_u.user_id,
                "phone": phone or "",
                "phone_available": bool(phone and phone.strip()),
                "department": getattr(dept, "name", complaint.department_id)
                if dept
                else complaint.department_id,
            }
        )

    # 3. App Manager
    app_mgr_id = getattr(loc, "app_manager_id", None) if loc else None
    if not app_mgr_id and loc:
        app_mgr_id = auth_service.get_location_app_manager_id(loc.location_id)
    if not app_mgr_id:
        mgrs = (
            [u for u in user_cache.values() if u.role == "app_manager"]
            if user_cache
            else auth_service.list_users(role="app_manager")
        )
        for m in mgrs:
            if loc and auth_service._manager_covers_location(
                m, loc.location_id, loc.name
            ):
                app_mgr_id = m.user_id
                break
        if not app_mgr_id and mgrs:
            app_mgr_id = mgrs[0].user_id

    if app_mgr_id:
        app_mgr_u = (
            user_cache.get(app_mgr_id)
            if user_cache is not None
            else auth_service.get_user(app_mgr_id)
        )
        if app_mgr_u:
            phone = getattr(app_mgr_u, "phone_number", None) or getattr(
                app_mgr_u, "phone", None
            )
            contacts.append(
                {
                    "role": "App Manager",
                    "name": app_mgr_u.name,
                    "user_id": app_mgr_u.user_id,
                    "phone": phone or "",
                    "phone_available": bool(phone and phone.strip()),
                }
            )

    return contacts


def _format_complaint(
    complaint,
    complaint_service,
    loc_cache=None,
    dept_cache=None,
    affected_cache=None,
    user_cache=None,
    team_cache=None,
    loc_dept_team_cache=None,
    coord_asgn_cache=None,
    leave_cache=None,
):
    data = model_to_dict(complaint)
    if loc_cache is not None:
        loc = loc_cache.get(complaint.location_id)
    else:
        loc = complaint_service.auth_service.get_location(complaint.location_id)
    if loc:
        data["location_id"] = loc.location_id
        data["location_name"] = loc.name
        if getattr(loc, "in_charge_id", None):
            data["location_in_charge_id"] = loc.in_charge_id
            in_charge = (
                user_cache.get(loc.in_charge_id)
                if user_cache is not None
                else complaint_service.auth_service.get_user(loc.in_charge_id)
            )
            if in_charge:
                data["location_in_charge_name"] = in_charge.name

    if dept_cache is not None:
        dept = dept_cache.get(complaint.department_id)
    else:
        dept = complaint_service.auth_service.get_department(complaint.department_id)
    if dept:
        data["department_id"] = dept.department_id
        data["department_name"] = dept.name
        active_coord_id = None
        c1 = getattr(dept, "coordinator_id", None)
        c2 = getattr(dept, "coordinator_2_id", None)
        if (
            c1
            and hasattr(complaint_service, "team_service")
            and complaint_service.team_service
        ):
            if leave_cache is not None:
                c1_on_leave = TeamService.is_user_on_leave_cached(
                    leave_cache, c1, dept.department_id
                )
                c2_on_leave = (
                    TeamService.is_user_on_leave_cached(
                        leave_cache, c2, dept.department_id
                    )
                    if c2
                    else False
                )
            else:
                c1_on_leave = complaint_service.team_service.is_user_on_leave(
                    c1, department_id=dept.department_id
                )
                c2_on_leave = (
                    complaint_service.team_service.is_user_on_leave(
                        c2, department_id=dept.department_id
                    )
                    if c2
                    else False
                )
            if not c1_on_leave:
                active_coord_id = c1
            elif c2 and not c2_on_leave:
                active_coord_id = c2
        elif c1:
            active_coord_id = c1
        elif c2:
            active_coord_id = c2

        if active_coord_id:
            data["assigned_coordinator_id"] = active_coord_id
            coord = (
                user_cache.get(active_coord_id)
                if user_cache is not None
                else complaint_service.auth_service.get_user(active_coord_id)
            )
            if coord:
                data["assigned_coordinator_name"] = coord.name

    # Assigned Employee Visibility
    if complaint.assigned_to:
        emp_u = (
            user_cache.get(complaint.assigned_to)
            if user_cache is not None
            else complaint_service.auth_service.get_user(complaint.assigned_to)
        )
        emp_name = emp_u.name if emp_u else complaint.assigned_to
        data["assigned_employee_name"] = emp_name
        data["assigned_to_name"] = emp_name
    else:
        data["assigned_employee_name"] = "Awaiting assignment"
        data["assigned_to_name"] = "Awaiting assignment"

    # Team Visibility & Fallback Coordinator Resolution
    team = None
    if getattr(complaint, "team_id", None):
        team = (
            team_cache.get(complaint.team_id)
            if team_cache is not None
            else (
                complaint_service.team_service.get_team(complaint.team_id)
                if hasattr(complaint_service, "team_service")
                else None
            )
        )
    if not team:
        team = (
            loc_dept_team_cache.get((complaint.location_id, complaint.department_id))
            if loc_dept_team_cache is not None
            else (
                complaint_service.team_service.get_team_for_location_department(
                    complaint.location_id, complaint.department_id
                )
                if hasattr(complaint_service, "team_service")
                else None
            )
        )
    if team:
        data["team_id"] = team.get("team_id")
        data["team_name"] = team.get("name")
        if not data.get("assigned_coordinator_name"):
            coord_id = team.get("coordinator_id")
            if coord_id:
                coord_u = (
                    user_cache.get(coord_id)
                    if user_cache is not None
                    else complaint_service.auth_service.get_user(coord_id)
                )
                if coord_u:
                    data["assigned_coordinator_id"] = coord_id
                    data["assigned_coordinator_name"] = coord_u.name

    # Emergency Contacts for Critical Complaints
    data["emergency_contacts"] = _get_critical_emergency_contacts(
        complaint,
        complaint_service,
        loc=loc,
        dept=dept,
        user_cache=user_cache,
        loc_dept_team_cache=loc_dept_team_cache,
        coord_asgn_cache=coord_asgn_cache,
        leave_cache=leave_cache,
    )

    if affected_cache is not None:
        data["affected_count"] = affected_cache.get(complaint.complaint_id, 0)
    else:
        data["affected_count"] = complaint_service.get_affected_count(
            complaint.complaint_id
        )
    return data

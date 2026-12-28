from fastapi import APIRouter, Depends, HTTPException, Query, status


from api.dependencies import (
    get_complaint_service,
    get_team_service,
)
from api.schemas import ComplaintResponse
from api.security import get_current_user
from models.complaint import Complaint
from utils.logger import get_logger

logger = get_logger(__name__)


from api.routers.complaints_parts.formatting_helpers import (
    _build_format_caches,
    _format_complaint,
)
from api.routers.complaints_parts.visibility_helpers import (
    _visible_complaints,
)

router = APIRouter(prefix="/complaints", tags=["complaints"])


@router.get("", response_model=list[ComplaintResponse])
def list_complaints(
    status_filter: str | None = None,
    department_id: str | None = None,
    location_id: str | None = None,
    include_archived: bool = False,
    page: int | None = None,
    limit: int | None = None,
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
    complaints = _visible_complaints(current_user, complaint_service, include_archived)
    if status_filter:
        complaints = [item for item in complaints if item.status == status_filter]
    if department_id:
        complaints = [
            item for item in complaints if item.department_id == department_id
        ]
    if location_id:
        complaints = [item for item in complaints if item.location_id == location_id]
    if not include_archived:
        complaints = [item for item in complaints if not item.archived]

    if page is not None and limit is not None and page > 0 and limit > 0:
        start_idx = (page - 1) * limit
        complaints = complaints[start_idx : start_idx + limit]

    caches = _build_format_caches(complaint_service)
    return [
        _format_complaint(complaint, complaint_service, *caches)
        for complaint in complaints
    ]


@router.get("/paginated")
def list_complaints_paginated(
    status_filter: str | None = None,
    department_id: str | None = None,
    location_id: str | None = None,
    include_archived: bool = False,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
    from utils.pagination import paginate

    complaints = _visible_complaints(current_user, complaint_service, include_archived)
    if status_filter:
        complaints = [item for item in complaints if item.status == status_filter]
    if department_id:
        complaints = [
            item for item in complaints if item.department_id == department_id
        ]
    if location_id:
        complaints = [item for item in complaints if item.location_id == location_id]
    if not include_archived:
        complaints = [item for item in complaints if not item.archived]

    caches = _build_format_caches(complaint_service)
    formatted_items = [
        _format_complaint(c, complaint_service, *caches) for c in complaints
    ]
    return paginate(formatted_items, page=page, limit=limit)


@router.get("/workload")
def get_workload_summary(
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
    team_service=Depends(get_team_service),
):
    u_role = (current_user.role or "").lower()
    if u_role in ("student", "super_admin"):
        if u_role == "student":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Students are not authorized to view staff workload.",
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Super Admin cannot access institutional operational data.",
            )

    visible_complaints = _visible_complaints(current_user, complaint_service)

    RESOLVED_STATUSES = {
        Complaint.RESOLVED,
        Complaint.CLOSED,
        Complaint.AUTO_CLOSED,
        Complaint.WAITING_VERIFICATION,
    }

    total_count = len(visible_complaints)
    resolved_count = 0
    left_count = 0
    unassigned_count = 0
    assigned_count = 0

    unassigned_list = []
    for c in visible_complaints:
        is_resolved = c.status in RESOLVED_STATUSES or c.resolved_at is not None
        if is_resolved:
            resolved_count += 1
        else:
            left_count += 1
            if not c.assigned_to or str(c.assigned_to).strip() == "":
                unassigned_count += 1
                unassigned_list.append(c)

        if c.assigned_to and str(c.assigned_to).strip() != "":
            assigned_count += 1

    all_users = complaint_service.auth_service.list_users()
    all_locations = complaint_service.auth_service.list_locations()
    all_departments = complaint_service.auth_service.list_departments()

    loc_map = {l.location_id: l.name for l in all_locations}
    dept_map = {d.department_id: d.name for d in all_departments}
    users_by_id = {u.user_id: u for u in all_users}

    # 1. Department-level workload aggregation
    departments_data = []
    coord_map = {}
    with complaint_service.auth_service._connect() as conn:
        dept_staff_counts = {}
        for r in conn.execute(
            "SELECT department_id, COUNT(DISTINCT user_id) as cnt FROM employee_work_memberships GROUP BY department_id"
        ).fetchall():
            dept_staff_counts[r[0]] = r[1]

        for d in all_departments:
            if getattr(d, "coordinator_id", None):
                coord_map[d.coordinator_id] = {
                    "position": "Coordinator 1",
                    "department_id": d.department_id,
                    "department_name": d.name,
                }
            if getattr(d, "coordinator_2_id", None):
                coord_map[d.coordinator_2_id] = {
                    "position": "Coordinator 2",
                    "department_id": d.department_id,
                    "department_name": d.name,
                }

        for dept in all_departments:
            if getattr(dept, "archived", False):
                continue

            dept_complaints = [
                c for c in visible_complaints if c.department_id == dept.department_id
            ]
            d_total = len(dept_complaints)
            d_resolved = 0
            d_left = 0
            d_unassigned = 0
            d_assigned = 0

            for c in dept_complaints:
                is_res = c.status in RESOLVED_STATUSES or c.resolved_at is not None
                if is_res:
                    d_resolved += 1
                else:
                    d_left += 1
                    if not c.assigned_to or str(c.assigned_to).strip() == "":
                        d_unassigned += 1
                if c.assigned_to and str(c.assigned_to).strip() != "":
                    d_assigned += 1

            c1_id = getattr(dept, "coordinator_id", None)
            c2_id = getattr(dept, "coordinator_2_id", None)
            c1_user = users_by_id.get(c1_id) if c1_id else None
            c2_user = users_by_id.get(c2_id) if c2_id else None

            c1_leave = team_service.is_user_on_leave(c1_id) if c1_id else False
            c2_leave = team_service.is_user_on_leave(c2_id) if c2_id else False

            staff_cnt = dept_staff_counts.get(dept.department_id, 0)
            departments_data.append(
                {
                    "department_id": dept.department_id,
                    "name": dept.name,
                    "coordinator_1_id": c1_id,
                    "coordinator_1_name": c1_user.name if c1_user else "Not Assigned",
                    "coordinator_1_on_leave": c1_leave,
                    "coordinator_2_id": c2_id,
                    "coordinator_2_name": c2_user.name if c2_user else "Not Assigned",
                    "coordinator_2_on_leave": c2_leave,
                    "total": d_total,
                    "unassigned": d_unassigned,
                    "assigned": d_assigned,
                    "left": d_left,
                    "resolved": d_resolved,
                    "staff_count": staff_cnt,
                }
            )

    departments_data.sort(key=lambda d: (-d["total"], -d["staff_count"], d["name"]))

    # 2. Staff Workload lists
    app_managers = []
    wardens = []
    coordinators = []
    employees = []

    user_dept_names = {}
    with complaint_service.auth_service._connect() as conn:
        for r in conn.execute(
            "SELECT ewm.user_id, d.name FROM employee_work_memberships ewm JOIN departments d ON ewm.department_id = d.department_id"
        ).fetchall():
            uid, dname = r[0], r[1]
            if uid not in user_dept_names:
                user_dept_names[uid] = set()
            user_dept_names[uid].add(dname)

    for user in all_users:
        u_r = (user.role or "").lower()
        if u_r in ("student", "super_admin"):
            continue

        if u_role == "app_manager":
            assigned_locs = getattr(current_user, "assigned_locations", None) or []
            u_loc = getattr(user, "location_id", None)
            if u_r != "administrator":
                if (
                    u_loc
                    and u_loc not in assigned_locs
                    and u_loc != current_user.location_id
                ):
                    continue
        elif u_role == "location_in_charge":
            if (
                getattr(user, "location_id", None)
                != getattr(current_user, "location_id", None)
                and user.user_id != current_user.user_id
            ):
                continue
        elif u_role == "coordinator":
            if (
                getattr(user, "department_id", None)
                != getattr(current_user, "department_id", None)
                and user.user_id != current_user.user_id
            ):
                continue

        staff_assigned = 0
        staff_left = 0
        staff_resolved = 0

        for c in visible_complaints:
            if c.assigned_to == user.user_id:
                staff_assigned += 1
                if c.status in RESOLVED_STATUSES or c.resolved_at is not None:
                    staff_resolved += 1
                else:
                    staff_left += 1

        on_leave = team_service.is_user_on_leave(user.user_id)
        coord_info = coord_map.get(user.user_id)
        coord_pos_str = (
            f"{coord_info['position']} ({coord_info['department_name']})"
            if coord_info
            else None
        )

        user_depts = sorted(list(user_dept_names.get(user.user_id, [])))
        if coord_info and coord_info["department_name"] not in user_depts:
            user_depts.append(coord_info["department_name"])

        staff_data = {
            "user_id": user.user_id,
            "name": user.name,
            "email": user.email,
            "role": user.role,
            "location_id": getattr(user, "location_id", None),
            "location_name": loc_map.get(
                getattr(user, "location_id", None),
                getattr(user, "location_id", None) or "",
            ),
            "department_id": getattr(user, "department_id", None)
            or (coord_info["department_id"] if coord_info else None),
            "department_name": dept_map.get(
                getattr(user, "department_id", None),
                getattr(user, "department_id", None) or "",
            )
            or (coord_info["department_name"] if coord_info else ""),
            "department_names": user_depts,
            "coordinator_position": coord_pos_str,
            "on_leave": on_leave,
            "assigned": staff_assigned,
            "left": staff_left,
            "resolved": staff_resolved,
        }

        if u_r == "app_manager":
            app_managers.append(staff_data)
        elif u_r in ("location_in_charge", "warden"):
            wardens.append(staff_data)
        elif u_r == "coordinator" or coord_info is not None:
            coordinators.append(staff_data)

        if u_r == "employee":
            employees.append(staff_data)

    caches = _build_format_caches(complaint_service)
    formatted_unassigned = [
        _format_complaint(c, complaint_service, *caches) for c in unassigned_list
    ]

    return {
        "summary": {
            "total": total_count,
            "unassigned": unassigned_count,
            "assigned": assigned_count,
            "left": left_count,
            "resolved": resolved_count,
        },
        "departments": departments_data,
        "coordinators": coordinators,
        "employees": employees,
        "app_managers": app_managers,
        "wardens": wardens,
        "unassigned_complaints": formatted_unassigned,
    }


@router.get("/resolved")
def get_resolved_complaints(
    location_id: str | None = None,
    department_id: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    q: str | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=100),
    current_user=Depends(get_current_user),
    complaint_service=Depends(get_complaint_service),
):
    u_role = (current_user.role or "").lower()
    if u_role == "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super Admin cannot access institutional operational data.",
        )

    visible_complaints = _visible_complaints(current_user, complaint_service)
    RESOLVED_STATUSES = {
        Complaint.RESOLVED,
        Complaint.CLOSED,
        Complaint.AUTO_CLOSED,
        Complaint.WAITING_VERIFICATION,
    }

    resolved_complaints = [
        c
        for c in visible_complaints
        if c.status in RESOLVED_STATUSES or c.resolved_at is not None
    ]

    if location_id:
        resolved_complaints = [
            c for c in resolved_complaints if c.location_id == location_id
        ]
    if department_id:
        resolved_complaints = [
            c for c in resolved_complaints if c.department_id == department_id
        ]
    if category:
        resolved_complaints = [
            c
            for c in resolved_complaints
            if (getattr(c, "category", None) or c.complaint_type or "").lower()
            == category.lower()
        ]
    if priority:
        resolved_complaints = [
            c
            for c in resolved_complaints
            if (getattr(c, "priority", None) or "").lower() == priority.lower()
        ]

    def _parse_dt(val):
        if not val:
            return None
        from datetime import datetime

        v_str = str(val).strip()
        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f",
        ):
            try:
                return datetime.strptime(
                    v_str[:19] if "T" not in fmt and len(v_str) >= 19 else v_str, fmt
                )
            except ValueError:
                pass
        try:
            return datetime.fromisoformat(v_str)
        except Exception:
            return None

    if date_from:
        d_from = _parse_dt(date_from)
        if d_from:
            resolved_complaints = [
                c
                for c in resolved_complaints
                if _parse_dt(c.resolved_at or c.created_at)
                and _parse_dt(c.resolved_at or c.created_at) >= d_from
            ]

    if date_to:
        d_to = _parse_dt(date_to)
        if d_to:
            resolved_complaints = [
                c
                for c in resolved_complaints
                if _parse_dt(c.resolved_at or c.created_at)
                and _parse_dt(c.resolved_at or c.created_at) <= d_to
            ]

    if q and q.strip():
        search_term = q.strip().lower()
        resolved_complaints = [
            c
            for c in resolved_complaints
            if search_term in (getattr(c, "title", "") or "").lower()
            or search_term in (c.description or "").lower()
            or search_term in (c.complaint_id or "").lower()
            or search_term in (getattr(c, "resolution_notes", "") or "").lower()
        ]

    resolved_complaints.sort(
        key=lambda c: c.resolved_at or c.updated_at or c.created_at or "", reverse=True
    )

    total_count = len(resolved_complaints)
    start_idx = (page - 1) * limit
    paginated_items = resolved_complaints[start_idx : start_idx + limit]

    caches = _build_format_caches(complaint_service)
    formatted_items = [
        _format_complaint(c, complaint_service, *caches) for c in paginated_items
    ]

    return {
        "items": formatted_items,
        "total": total_count,
        "page": page,
        "limit": limit,
    }

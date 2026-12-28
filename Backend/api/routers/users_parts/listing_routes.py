from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from fastapi.responses import PlainTextResponse

from api.dependencies import (
    get_audit_service,
    get_auth_service,
)
from api.schemas import (
    UserActivityResponse,
    UserResponse,
    user_to_response,
)
from api.security import require_roles
from models.administrator import Administrator
from models.app_manager import AppManager
from utils.helper import csv_safe


router = APIRouter(prefix="/users", tags=["users"])

from api.routers.users_parts.helpers import _enrich_user_response


@router.get("", response_model=list[UserResponse])
def list_users(
    role: str | None = None,
    q: str | None = None,
    status_filter: str | None = None,
    department: str | None = None,
    location: str | None = None,
    location_id: str | None = None,
    program: str | None = None,
    hostel: str | None = None,
    block: str | None = None,
    year: str | None = None,
    section: str | None = None,
    designation: str | None = None,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
):
    filters = {
        "status": status_filter,
        "department": department,
        "location": location or location_id,
        "program": program,
        "hostel": hostel,
        "block": block,
        "year": year,
        "section": section,
        "designation": designation,
    }
    users = auth_service.list_users(role=role, search=q, filters=filters)

    all_locs = {l.location_id: l.name for l in auth_service.list_locations()}
    all_depts = {d.department_id: d.name for d in auth_service.list_departments()}

    return [
        _enrich_user_response(user, auth_service, all_locs, all_depts) for user in users
    ]


@router.get("/paginated")
def list_users_paginated(
    role: str | None = None,
    q: str | None = None,
    status_filter: str | None = None,
    department: str | None = None,
    location: str | None = None,
    location_id: str | None = None,
    program: str | None = None,
    hostel: str | None = None,
    block: str | None = None,
    year: str | None = None,
    section: str | None = None,
    designation: str | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
):
    from utils.pagination import paginate

    filters = {
        "status": status_filter,
        "department": department,
        "location": location or location_id,
        "program": program,
        "hostel": hostel,
        "block": block,
        "year": year,
        "section": section,
        "designation": designation,
    }
    users = auth_service.list_users(role=role, search=q, filters=filters)
    all_locs = {l.location_id: l.name for l in auth_service.list_locations()}
    all_depts = {d.department_id: d.name for d in auth_service.list_departments()}
    formatted = [
        _enrich_user_response(u, auth_service, all_locs, all_depts) for u in users
    ]
    return paginate(formatted, page=page, limit=limit)


@router.get("/recycle-bin", response_model=list[UserResponse])
def get_recycle_bin_users(
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
):
    users = auth_service.list_recycle_bin_users()
    all_locs = {l.location_id: l.name for l in auth_service.list_locations()}
    all_depts = {d.department_id: d.name for d in auth_service.list_departments()}

    res = []
    for user in users:
        d = user_to_response(user)
        if d.get("location_id") and d["location_id"] in all_locs:
            d["location_name"] = all_locs[d["location_id"]]
        if d.get("department_id") and d["department_id"] in all_depts:
            d["department_name"] = all_depts[d["department_id"]]
        res.append(d)
    return res


@router.post("/{user_id}/restore", response_model=UserResponse)
def restore_user(
    user_id: str,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
    audit_service=Depends(get_audit_service),
):
    try:
        restored = auth_service.restore_user_account(user_id, current_user)
        audit_service.log(
            current_user.user_id,
            "Restore User Account",
            user_id,
            old_value={"is_deleted": True},
            new_value={"is_deleted": False, "status": restored.status},
        )
        return user_to_response(restored)
    except PermissionError as p_err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(p_err))
    except ValueError as v_err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(v_err))


@router.get("/export")
def export_filtered_users(
    export_format: str = Query("csv", alias="format"),
    role: str | None = None,
    q: str | None = None,
    status_filter: str | None = None,
    department: str | None = None,
    location: str | None = None,
    location_id: str | None = None,
    program: str | None = None,
    year: str | None = None,
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
    audit_service=Depends(get_audit_service),
):
    from fastapi.responses import Response
    import csv
    import io

    filters = {
        "status": status_filter,
        "department": department,
        "location": location or location_id,
        "program": program,
        "year": year,
    }
    users = auth_service.list_users(role=role, search=q, filters=filters)
    all_locs = {l.location_id: l.name for l in auth_service.list_locations()}
    all_depts = {d.department_id: d.name for d in auth_service.list_departments()}

    export_rows = []
    for u in users:
        d = user_to_response(u)
        loc_name = all_locs.get(d.get("location_id"), d.get("location_id") or "")
        dept_name = all_depts.get(d.get("department_id"), d.get("department_id") or "")
        export_rows.append(
            {
                "User ID": csv_safe(d.get("user_id", "")),
                "Name": csv_safe(d.get("name", "")),
                "Email": csv_safe(d.get("email", "")),
                "Role": csv_safe(d.get("role", "")),
                "Status": csv_safe(d.get("status", "")),
                "Phone": csv_safe(d.get("phone_number", "")),
                "Roll Number": csv_safe(d.get("roll_number", "")),
                "Employee ID": csv_safe(d.get("employee_id", "")),
                "Program": csv_safe(d.get("program", "")),
                "Year": csv_safe(d.get("year", "")),
                "Department": csv_safe(dept_name),
                "Current Location": csv_safe(loc_name),
                "Hostel": csv_safe(d.get("hostel", "")),
                "Block": csv_safe(d.get("block", "")),
                "Room Number": csv_safe(d.get("room_number", "")),
            }
        )

    audit_service.log(
        current_user.user_id,
        "Export Users",
        f"Exported {len(export_rows)} users in {export_format.upper()} format",
        old_value=None,
        new_value={"count": len(export_rows), "format": export_format},
    )

    if export_format.lower() == "xlsx":
        try:
            import openpyxl

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Users Export"
            if export_rows:
                headers = list(export_rows[0].keys())
                ws.append(headers)
                for r in export_rows:
                    ws.append([csv_safe(r[h]) for h in headers])
            output = io.BytesIO()
            wb.save(output)
            output.seek(0)
            return Response(
                content=output.getvalue(),
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={
                    "Content-Disposition": "attachment; filename=campus_pulse_users_export.xlsx"
                },
            )
        except Exception:
            pass

    output = io.StringIO()
    if export_rows:
        writer = csv.DictWriter(output, fieldnames=list(export_rows[0].keys()))
        writer.writeheader()
        writer.writerows(export_rows)
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=campus_pulse_users_export.csv"
        },
    )


@router.get("/activities/all", response_model=list[UserActivityResponse])
def get_all_activities(
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    auth_service=Depends(get_auth_service),
):
    return auth_service.get_user_activities()


@router.get("/template", response_class=PlainTextResponse)
@router.get("/import/template", response_class=PlainTextResponse)
@router.get("/import/sample-template")
def get_csv_template(format: str = Query("csv")):
    headers = [
        "Name",
        "Email",
        "Roll Number",
        "Role",
        "Phone Number",
        "Department",
        "Program",
        "Year",
        "Current Location",
        "Hostel",
        "Block",
        "Room Number",
    ]
    sample_row = [
        "Rahul Kumar",
        "rahul.kumar@campus.edu",
        "S2026101",
        "student",
        "9876543210",
        "Computer Science",
        "B.Tech",
        "3",
        "Hostel Block A",
        "Hostel Block A",
        "Block B",
        "204",
    ]

    if format.lower() == "xlsx":
        try:
            import openpyxl
            import io
            from fastapi.responses import Response

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Student Import Template"
            ws.append(headers)
            ws.append(sample_row)
            output = io.BytesIO()
            wb.save(output)
            output.seek(0)
            return Response(
                content=output.getvalue(),
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={
                    "Content-Disposition": "attachment; filename=student_import_sample_template.xlsx"
                },
            )
        except Exception:
            pass

    return "Name,Email,Roll Number,Role,Phone Number,Department,Program,Year,Current Location,Hostel,Block,Room Number\nRahul Kumar,rahul.kumar@campus.edu,S2026101,student,9876543210,Computer Science,B.Tech,3,Hostel Block A,Hostel Block A,Block B,204\n"

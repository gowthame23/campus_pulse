from typing import Optional

from fastapi import APIRouter, Depends, Query, Response

from api.dependencies import get_analytics_service
from api.security import block_super_admin, get_current_user, require_roles
from models.administrator import Administrator
from models.app_manager import AppManager

router = APIRouter(
    prefix="/analytics", tags=["analytics"], dependencies=[Depends(block_super_admin)]
)


@router.get("/dashboard")
def get_dashboard_analytics(
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    return analytics_service.get_dashboard_summary(current_user)


@router.get("/complaints")
def get_complaint_analytics(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    location_id: Optional[str] = Query(None),
    building_id: Optional[str] = Query(None),
    category_id: Optional[str] = Query(None),
    coordinator_id: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    complaint_type: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "date_from": date_from,
        "date_to": date_to,
        "department_id": department_id,
        "location_id": location_id,
        "building_id": building_id,
        "category_id": category_id,
        "coordinator_id": coordinator_id,
        "priority": priority,
        "status": status,
        "complaint_type": complaint_type,
    }
    return analytics_service.get_complaint_analytics(filters, current_user)


@router.get("/sla")
def get_sla_analytics(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "date_from": date_from,
        "date_to": date_to,
        "department_id": department_id,
    }
    return analytics_service.get_sla_analytics(filters, current_user)


@router.get("/departments")
def get_department_analytics(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    analytics_service=Depends(get_analytics_service),
):
    filters = {"date_from": date_from, "date_to": date_to}
    return analytics_service.get_department_analytics(filters, current_user)


@router.get("/coordinators")
def get_coordinator_analytics(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    analytics_service=Depends(get_analytics_service),
):
    filters = {"date_from": date_from, "date_to": date_to}
    return analytics_service.get_coordinator_analytics(filters, current_user)


@router.get("/hostels")
def get_hostel_analytics(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    analytics_service=Depends(get_analytics_service),
):
    filters = {"date_from": date_from, "date_to": date_to}
    return analytics_service.get_hostel_analytics(filters, current_user)


@router.get("/users")
def get_user_analytics(
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    analytics_service=Depends(get_analytics_service),
):
    return analytics_service.get_user_analytics({}, current_user)


@router.get("/notifications")
def get_notification_analytics(
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    analytics_service=Depends(get_analytics_service),
):
    return analytics_service.get_notification_analytics({}, current_user)


@router.get("/time-series")
def get_time_series_analytics(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    location_id: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "date_from": date_from,
        "date_to": date_to,
        "department_id": department_id,
        "location_id": location_id,
    }
    return analytics_service.get_time_series_analytics(filters, current_user)


@router.get("/percentiles")
def get_resolution_percentiles(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "date_from": date_from,
        "date_to": date_to,
        "department_id": department_id,
    }
    return analytics_service.get_resolution_time_percentiles(filters, current_user)


@router.get("/sla-deep-dive")
def get_sla_deep_dive(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {"date_from": date_from, "date_to": date_to}
    return analytics_service.get_sla_breach_deep_dive(filters, current_user)


@router.get("/hotspots")
def get_hotspot_matrix(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {"date_from": date_from, "date_to": date_to}
    return analytics_service.get_hotspot_matrix(filters, current_user)


@router.get("/reopen-disputes")
def get_reopen_disputes(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {"date_from": date_from, "date_to": date_to}
    return analytics_service.get_reopen_and_dispute_analytics(filters, current_user)


@router.get("/coordinator-workload")
def get_coordinator_workload(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    analytics_service=Depends(get_analytics_service),
):
    filters = {"date_from": date_from, "date_to": date_to}
    return analytics_service.get_coordinator_workload_performance(filters, current_user)


@router.get("/lifecycle-funnel")
def get_lifecycle_funnel(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {"date_from": date_from, "date_to": date_to}
    return analytics_service.get_lifecycle_funnel(filters, current_user)


@router.get("/first-response-time")
def get_first_response_time(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    as_of: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "date_from": date_from,
        "date_to": date_to,
        "department_id": department_id,
    }
    return analytics_service.get_first_response_time(filters, current_user, as_of=as_of)


@router.get("/backlog-aging")
def get_backlog_aging(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    as_of: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "date_from": date_from,
        "date_to": date_to,
        "department_id": department_id,
    }
    return analytics_service.get_backlog_aging(filters, current_user, as_of=as_of)


@router.get("/escalation-rate")
def get_escalation_rate(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "date_from": date_from,
        "date_to": date_to,
        "department_id": department_id,
    }
    return analytics_service.get_escalation_rate(filters, current_user)


@router.get("/breach-weekday-workload")
def get_breach_weekday_workload(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    as_of: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "date_from": date_from,
        "date_to": date_to,
        "department_id": department_id,
    }
    return analytics_service.get_breach_by_weekday_and_workload(
        filters, current_user, as_of=as_of
    )


@router.get("/repeat-complaints")
def get_repeat_complaints(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    location_id: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {"date_from": date_from, "date_to": date_to, "location_id": location_id}
    return analytics_service.get_repeat_complaints(filters, current_user)


@router.get("/effort-cost")
def get_effort_cost(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "date_from": date_from,
        "date_to": date_to,
        "department_id": department_id,
    }
    return analytics_service.get_effort_cost_summary(filters, current_user)


@router.get("/volume-forecast")
def get_volume_forecast(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "date_from": date_from,
        "date_to": date_to,
        "department_id": department_id,
    }
    return analytics_service.get_volume_forecast(filters, current_user)


@router.get("/anomalies")
def get_anomalies(
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    department_id: Optional[str] = Query(None),
    current_user=Depends(require_roles(Administrator.ROLE, AppManager.ROLE)),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "date_from": date_from,
        "date_to": date_to,
        "department_id": department_id,
    }
    return analytics_service.get_anomaly_list(filters, current_user)


@router.get("/export")
def export_analytics_report(
    report_type: str = Query("complaints"),
    format: str = Query("csv"),
    department_id: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    analytics_service=Depends(get_analytics_service),
):
    filters = {
        "department_id": department_id,
        "date_from": date_from,
        "date_to": date_to,
    }
    content = analytics_service.export_report(
        report_type, fmt=format, filters=filters, user=current_user
    )
    filename = f"{report_type}_report.{format}"
    media_type = "text/csv" if format == "csv" else "application/pdf"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )

import json
import time




class SQLiteSlaConfigMixin:
    def get_department_sla_config(self, department_id: str):
        with self.get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM department_sla_configs WHERE department_id = ?",
                (department_id,),
            ).fetchone()
            if not row:
                return {
                    "config_id": f"SLA_{department_id}",
                    "department_id": department_id,
                    "normal_start_time": "10:00",
                    "normal_end_time": "16:00",
                    "normal_duration_hours": 72,
                    "medium_start_time": "10:00",
                    "medium_end_time": "16:00",
                    "medium_duration_hours": 48,
                    "high_start_time": "10:00",
                    "high_end_time": "18:00",
                    "high_duration_hours": 24,
                    "critical_start_time": "00:00",
                    "critical_end_time": "23:59",
                    "critical_duration_hours": 4,
                    "app_manager_escalation_hours": 24,
                    "admin_escalation_hours": 48,
                    "updated_at": None,
                    "updated_by": None,
                }
            return dict(row)

    def save_department_sla_config(self, config_data: dict) -> dict:
        dept_id = config_data["department_id"]
        config_id = config_data.get("config_id") or f"SLA_{dept_id}"
        from datetime import datetime, timezone

        now_ts = config_data.get("updated_at") or datetime.now(timezone.utc).isoformat()
        with self.get_connection() as conn:
            conn.execute(
                """
                INSERT INTO department_sla_configs (
                    config_id, department_id,
                    normal_start_time, normal_end_time, normal_duration_hours,
                    medium_start_time, medium_end_time, medium_duration_hours,
                    high_start_time, high_end_time, high_duration_hours,
                    critical_start_time, critical_end_time, critical_duration_hours,
                    app_manager_escalation_hours, admin_escalation_hours,
                    updated_at, updated_by
                ) VALUES (
                    ?, ?,
                    ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?,
                    ?, ?,
                    ?, ?
                )
                ON CONFLICT(department_id) DO UPDATE SET
                    normal_start_time=excluded.normal_start_time,
                    normal_end_time=excluded.normal_end_time,
                    normal_duration_hours=excluded.normal_duration_hours,
                    medium_start_time=excluded.medium_start_time,
                    medium_end_time=excluded.medium_end_time,
                    medium_duration_hours=excluded.medium_duration_hours,
                    high_start_time=excluded.high_start_time,
                    high_end_time=excluded.high_end_time,
                    high_duration_hours=excluded.high_duration_hours,
                    critical_start_time=excluded.critical_start_time,
                    critical_end_time=excluded.critical_end_time,
                    critical_duration_hours=excluded.critical_duration_hours,
                    app_manager_escalation_hours=excluded.app_manager_escalation_hours,
                    admin_escalation_hours=excluded.admin_escalation_hours,
                    updated_at=excluded.updated_at,
                    updated_by=excluded.updated_by
                """,
                (
                    config_id,
                    dept_id,
                    config_data.get("normal_start_time", "10:00"),
                    config_data.get("normal_end_time", "16:00"),
                    int(config_data.get("normal_duration_hours", 72)),
                    config_data.get("medium_start_time", "10:00"),
                    config_data.get("medium_end_time", "16:00"),
                    int(config_data.get("medium_duration_hours", 48)),
                    config_data.get("high_start_time", "10:00"),
                    config_data.get("high_end_time", "18:00"),
                    int(config_data.get("high_duration_hours", 24)),
                    config_data.get("critical_start_time", "00:00"),
                    config_data.get("critical_end_time", "23:59"),
                    int(config_data.get("critical_duration_hours", 4)),
                    int(config_data.get("app_manager_escalation_hours", 24)),
                    int(config_data.get("admin_escalation_hours", 48)),
                    now_ts,
                    config_data.get("updated_by", "system"),
                ),
            )
            # Log audit trail
            conn.execute(
                """
                INSERT INTO sla_config_audit_logs (
                    audit_id, department_id, changed_by, changed_at, changes_json
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    f"AUD_{config_id}_{int(time.time())}",
                    dept_id,
                    config_data.get("updated_by", "system"),
                    now_ts,
                    json.dumps(config_data),
                ),
            )
        return self.get_department_sla_config(dept_id)

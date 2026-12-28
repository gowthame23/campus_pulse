from datetime import datetime



class FunnelInsightsAnalyticsMixin:
    def get_hotspot_matrix(self, filters, user=None, as_of=None):
        """Cross-tabulation matrices: Location x Category and Hour x Weekday."""
        where_clause, params = self._build_complaint_where(filters, user)
        with self._connect() as conn:
            loc_cat_rows = conn.execute(
                f"""
                SELECT location_id, category, COUNT(*) as cnt
                FROM complaints
                WHERE {where_clause} AND location_id IS NOT NULL AND category IS NOT NULL
                GROUP BY location_id, category
            """,
                params,
            ).fetchall()

            loc_cat = {}
            for r in loc_cat_rows:
                loc_cat.setdefault(r["location_id"], {})[r["category"]] = r["cnt"]

            time_rows = conn.execute(
                f"""
                SELECT 
                    strftime('%w', created_at) as weekday_num,
                    strftime('%H', created_at) as hour_num,
                    COUNT(*) as cnt
                FROM complaints
                WHERE {where_clause} AND created_at IS NOT NULL
                GROUP BY weekday_num, hour_num
            """,
                params,
            ).fetchall()

            hour_weekday = {}
            weekday_names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
            for r in time_rows:
                w_idx = int(r["weekday_num"])
                w_name = weekday_names[w_idx]
                h = int(r["hour_num"])
                hour_weekday.setdefault(w_name, {})[h] = r["cnt"]

            return {
                "location_category_matrix": loc_cat,
                "hour_weekday_matrix": hour_weekday,
            }

    def get_reopen_and_dispute_analytics(self, filters, user=None, as_of=None):
        """Calculates reopen rates, dispute rates, and repeat-offender locations."""
        where_clause, params = self._build_complaint_where(filters, user)
        with self._connect() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause}", params
            ).fetchone()[0]
            reopened = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause} AND reopen_count > 0",
                params,
            ).fetchone()[0]
            escalated = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause} AND escalated = 1",
                params,
            ).fetchone()[0]

            repeat_locations = conn.execute(
                f"""
                SELECT 
                    location_id,
                    COUNT(*) as total_complaints,
                    SUM(reopen_count) as total_reopens,
                    ROUND(AVG(reopen_count), 2) as avg_reopens_per_complaint,
                    SUM(CASE WHEN reopen_count > 1 THEN 1 ELSE 0 END) as multi_reopened_complaints
                FROM complaints
                WHERE {where_clause} AND location_id IS NOT NULL
                GROUP BY location_id
                HAVING total_reopens > 0
                ORDER BY total_reopens DESC, total_complaints DESC
                LIMIT 10
            """,
                params,
            ).fetchall()

            return {
                "overall": {
                    "total_complaints": total,
                    "reopened_complaints": reopened,
                    "reopen_rate_pct": round((reopened / total) * 100.0, 2)
                    if total > 0
                    else 0.0,
                    "escalated_complaints": escalated,
                    "escalation_rate_pct": round((escalated / total) * 100.0, 2)
                    if total > 0
                    else 0.0,
                },
                "repeat_offender_locations": [
                    {
                        "location_id": r["location_id"],
                        "total_complaints": r["total_complaints"],
                        "total_reopens": r["total_reopens"],
                        "avg_reopens": r["avg_reopens_per_complaint"],
                        "multi_reopened": r["multi_reopened_complaints"],
                    }
                    for r in repeat_locations
                ],
            }

    def get_coordinator_workload_performance(self, filters, user=None, as_of=None):
        """Correlates concurrent coordinator workload against resolution time & SLA breach rate.
        Enforces strict C1: SLA deadline only, excludes NULL deadlines from denominator."""
        where_clause, params = self._build_complaint_where(filters, user)
        now_str = as_of or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT 
                    assigned_to,
                    COUNT(*) as total_handled,
                    SUM(CASE WHEN status IN ('Assigned', 'In Progress') THEN 1 ELSE 0 END) as active_workload,
                    SUM(CASE WHEN status IN ('Closed', 'Closed (Auto Closed)', 'Resolved') THEN 1 ELSE 0 END) as resolved_count,
                    SUM(CASE WHEN sla_deadline IS NULL THEN 1 ELSE 0 END) as sla_not_applicable,
                    SUM(CASE WHEN (
                        sla_deadline IS NOT NULL AND (
                            (status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND ? > sla_deadline)
                            OR (status IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND resolved_at > sla_deadline)
                        )
                    ) THEN 1 ELSE 0 END) as breaches,
                    ROUND(AVG(CASE WHEN resolved_at IS NOT NULL AND resolved_at >= created_at THEN (julianday(resolved_at) - julianday(created_at)) * 24.0 ELSE NULL END), 1) as avg_res_hours
                FROM complaints
                WHERE {where_clause} AND assigned_to IS NOT NULL
                GROUP BY assigned_to
            """,
                [now_str] + params,
            ).fetchall()

            result = []
            for r in rows:
                handled = r["total_handled"]
                breaches = r["breaches"]
                not_app = r["sla_not_applicable"]
                applicable = handled - not_app
                breach_rate = (
                    round((breaches / applicable) * 100.0, 1) if applicable > 0 else 0.0
                )
                result.append(
                    {
                        "coordinator_id": r["assigned_to"],
                        "total_handled": handled,
                        "active_workload": r["active_workload"],
                        "resolved_count": r["resolved_count"],
                        "sla_not_applicable": not_app,
                        "breaches": breaches,
                        "breach_rate_pct": breach_rate,
                        "avg_resolution_hours": r["avg_res_hours"] or 0.0,
                    }
                )
            return result

    def get_lifecycle_funnel(self, filters, user=None, as_of=None):
        """Funnel conversion: Raised -> Going On -> Fixed -> Closed with drop-offs and median time between stages."""
        where_clause, params = self._build_complaint_where(filters, user)
        with self._connect() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause}", params
            ).fetchone()[0]
            stage_going_on = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause} AND status NOT IN ('Submitted', 'Pending', 'Rejected', 'Cancelled')",
                params,
            ).fetchone()[0]
            stage_fixed = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause} AND status IN ('Resolved', 'Waiting for Verification', 'Pending Warden Verification', 'Closed', 'Closed (Auto Closed)')",
                params,
            ).fetchone()[0]
            stage_closed = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause} AND status IN ('Closed', 'Closed (Auto Closed)')",
                params,
            ).fetchone()[0]

            # Median durations between stages (hours) via SQL window functions
            dur_1_2 = conn.execute(
                f"""
                WITH ranked AS (
                    SELECT 
                        (julianday(COALESCE(updated_at, created_at)) - julianday(created_at)) * 24.0 as d_hours,
                        ROW_NUMBER() OVER (ORDER BY (julianday(COALESCE(updated_at, created_at)) - julianday(created_at)) * 24.0) as rn,
                        COUNT(*) OVER () as total_cnt
                    FROM complaints
                    WHERE {where_clause} AND status NOT IN ('Submitted', 'Pending', 'Rejected', 'Cancelled')
                )
                SELECT ROUND(MAX(CASE WHEN rn = CAST(0.50 * total_cnt + 0.5 AS INT) THEN d_hours END), 1) as median_hours
                FROM ranked
            """,
                params,
            ).fetchone()[0]

            dur_2_3 = conn.execute(
                f"""
                WITH ranked AS (
                    SELECT 
                        (julianday(resolved_at) - julianday(created_at)) * 24.0 as d_hours,
                        ROW_NUMBER() OVER (ORDER BY (julianday(resolved_at) - julianday(created_at)) * 24.0) as rn,
                        COUNT(*) OVER () as total_cnt
                    FROM complaints
                    WHERE {where_clause} AND resolved_at IS NOT NULL AND resolved_at >= created_at
                )
                SELECT ROUND(MAX(CASE WHEN rn = CAST(0.50 * total_cnt + 0.5 AS INT) THEN d_hours END), 1) as median_hours
                FROM ranked
            """,
                params,
            ).fetchone()[0]

            dur_3_4 = conn.execute(
                f"""
                WITH ranked AS (
                    SELECT 
                        (julianday(COALESCE(updated_at, resolved_at)) - julianday(resolved_at)) * 24.0 as d_hours,
                        ROW_NUMBER() OVER (ORDER BY (julianday(COALESCE(updated_at, resolved_at)) - julianday(resolved_at)) * 24.0) as rn,
                        COUNT(*) OVER () as total_cnt
                    FROM complaints
                    WHERE {where_clause} AND status IN ('Closed', 'Closed (Auto Closed)') AND resolved_at IS NOT NULL
                )
                SELECT ROUND(MAX(CASE WHEN rn = CAST(0.50 * total_cnt + 0.5 AS INT) THEN d_hours END), 1) as median_hours
                FROM ranked
            """,
                params,
            ).fetchone()[0]

            drop_1_2 = max(0, total - stage_going_on)
            drop_2_3 = max(0, stage_going_on - stage_fixed)
            drop_3_4 = max(0, stage_fixed - stage_closed)

            return {
                "stages": [
                    {
                        "stage": "1. Raised",
                        "count": total,
                        "conversion_pct": 100.0,
                        "drop_off_count": 0,
                        "median_stage_hours": 0.0,
                    },
                    {
                        "stage": "2. Going On",
                        "count": stage_going_on,
                        "conversion_pct": round((stage_going_on / total) * 100.0, 1)
                        if total > 0
                        else 0.0,
                        "drop_off_count": drop_1_2,
                        "median_stage_hours": dur_1_2 or 0.0,
                    },
                    {
                        "stage": "3. Fixed",
                        "count": stage_fixed,
                        "conversion_pct": round((stage_fixed / total) * 100.0, 1)
                        if total > 0
                        else 0.0,
                        "drop_off_count": drop_2_3,
                        "median_stage_hours": dur_2_3 or 0.0,
                    },
                    {
                        "stage": "4. Closed",
                        "count": stage_closed,
                        "conversion_pct": round((stage_closed / total) * 100.0, 1)
                        if total > 0
                        else 0.0,
                        "drop_off_count": drop_3_4,
                        "median_stage_hours": dur_3_4 or 0.0,
                    },
                ]
            }

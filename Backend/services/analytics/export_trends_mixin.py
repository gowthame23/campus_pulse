import csv
import io
from datetime import datetime

from utils.helper import csv_safe, now_string


class ExportTrendsAnalyticsMixin:
    def export_report(self, report_type, fmt="csv", filters=None, user=None):
        filters = filters or {}
        output = io.StringIO()
        raw_writer = csv.writer(output)

        class SafeWriter:
            def writerow(self, row):
                raw_writer.writerow([csv_safe(cell) for cell in row])

        writer = SafeWriter()

        if report_type == "complaints":
            analytics = self.get_complaint_analytics(filters, user)
            writer.writerow(["Complaint Metric", "Value"])
            writer.writerow(["Total Complaints", analytics["total_complaints"]])
            writer.writerow(
                ["Average Resolution (Hours)", analytics["average_resolution_hours"]]
            )
            writer.writerow(["Reopened Complaints", analytics["reopened_count"]])
            writer.writerow(["Community Complaints", analytics["community_total"]])
            writer.writerow([])
            writer.writerow(["Status", "Count"])
            for s, c in analytics["by_status"].items():
                writer.writerow([s, c])

        elif report_type == "department":
            depts = self.get_department_analytics(filters, user)
            writer.writerow(
                [
                    "Department Name",
                    "Assigned",
                    "Completed",
                    "Pending",
                    "SLA Breaches",
                    "Reopened",
                    "Avg Res Hours",
                    "SLA Compliance %",
                ]
            )
            for d in depts:
                writer.writerow(
                    [
                        d["department_name"],
                        d["assigned_complaints"],
                        d["completed_complaints"],
                        d["pending_complaints"],
                        d["sla_breaches"],
                        d["reopened_complaints"],
                        d["average_resolution_hours"],
                        d["sla_compliance_pct"],
                    ]
                )

        elif report_type == "coordinator":
            coords = self.get_coordinator_analytics(filters, user)
            writer.writerow(
                [
                    "Coordinator Name",
                    "Assigned",
                    "Resolved",
                    "Pending",
                    "Reopened",
                    "Escalations",
                    "SLA Breaches",
                    "Avg Res Hours",
                    "Ranking",
                ]
            )
            for c in coords:
                writer.writerow(
                    [
                        c["coordinator_name"],
                        c["assigned"],
                        c["resolved"],
                        c["pending"],
                        c["reopened"],
                        c["escalations"],
                        c["sla_breaches"],
                        c["average_resolution_hours"],
                        c["ranking"],
                    ]
                )

        elif report_type == "hostel":
            hostels = self.get_hostel_analytics(filters, user)
            writer.writerow(
                [
                    "Hostel Name",
                    "Total Complaints",
                    "Critical",
                    "Resolved",
                    "Pending",
                    "Most Common Category",
                    "Capacity",
                    "Occupied Rooms",
                ]
            )
            for h in hostels:
                writer.writerow(
                    [
                        h["hostel_name"],
                        h["total_complaints"],
                        h["critical_complaints"],
                        h["resolved"],
                        h["pending"],
                        h["most_common_category"],
                        h["capacity"],
                        h["occupied_rooms"],
                    ]
                )

        elif report_type == "sla":
            sla = self.get_sla_analytics(filters, user)
            writer.writerow(["SLA Metric", "Value"])
            writer.writerow(["On Time", sla["on_time"]])
            writer.writerow(["Due Today", sla["due_today"]])
            writer.writerow(["Overdue Breaches", sla["overdue"]])
            writer.writerow(["SLA Achievement %", sla["sla_achievement_pct"]])

        else:
            writer.writerow(["Report", "Generated At"])
            writer.writerow([report_type, now_string()])

        output.seek(0)
        return output.getvalue().encode("utf-8")

    # 10. Advanced analytics (step c engine)
    def get_time_series_analytics(self, filters, user=None):
        """Calculates daily, weekly, and monthly complaint volume,
        7-day rolling moving average, and Week-over-Week (WoW) percent change
        using SQLite recursive CTE for continuous calendar-day zero filling."""
        where_clause, params = self._build_complaint_where(filters, user)
        with self._connect() as conn:
            # Query date range bounds
            bounds = conn.execute(
                f"SELECT MIN(substr(created_at, 1, 10)), MAX(substr(created_at, 1, 10)) FROM complaints WHERE {where_clause} AND created_at IS NOT NULL",
                params,
            ).fetchone()
            start_date, end_date = (
                bounds[0] if bounds else None,
                bounds[1] if bounds else None,
            )

            if not start_date or not end_date:
                return {"daily_volume": [], "weekly_volume": []}

            # Continuous calendar-day 7-day MA via SQL recursive CTE
            daily_rows = conn.execute(
                f"""
                WITH RECURSIVE calendar(cal_date) AS (
                    SELECT date(?)
                    UNION ALL
                    SELECT date(cal_date, '+1 day')
                    FROM calendar
                    WHERE cal_date < date(?)
                ),
                daily_counts AS (
                    SELECT 
                        c.cal_date,
                        COUNT(comp.complaint_id) as count
                    FROM calendar c
                    LEFT JOIN complaints comp 
                        ON substr(comp.created_at, 1, 10) = c.cal_date 
                       AND {where_clause}
                    GROUP BY c.cal_date
                )
                SELECT 
                    cal_date as date,
                    count,
                    ROUND(AVG(count) OVER (ORDER BY cal_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) as ma_7day
                FROM daily_counts
                ORDER BY cal_date ASC
            """,
                [start_date, end_date] + params,
            ).fetchall()

            daily_data = [
                {"date": r["date"], "count": r["count"], "ma_7day": r["ma_7day"]}
                for r in daily_rows
            ]

            # Weekly volume with ISO weeks and SQL LAG() for WoW %
            weekly_rows = conn.execute(
                f"""
                WITH weekly_counts AS (
                    SELECT 
                        strftime('%Y-W%W', created_at) as week_num,
                        COUNT(*) as count
                    FROM complaints
                    WHERE {where_clause} AND created_at IS NOT NULL
                    GROUP BY week_num
                )
                SELECT 
                    week_num as week,
                    count,
                    COALESCE(
                        ROUND(((count - LAG(count, 1) OVER (ORDER BY week_num)) * 100.0) / 
                              NULLIF(LAG(count, 1) OVER (ORDER BY week_num), 0), 2),
                        0.0
                    ) as wow_change_pct
                FROM weekly_counts
                ORDER BY week_num ASC
            """,
                params,
            ).fetchall()

            weekly_data = [
                {
                    "week": r["week"],
                    "count": r["count"],
                    "wow_change_pct": r["wow_change_pct"],
                }
                for r in weekly_rows
            ]

            return {"daily_volume": daily_data, "weekly_volume": weekly_data}

    def get_resolution_time_percentiles(self, filters, user=None, as_of=None):
        """Calculates Mean, Median (p50), p90, and p95 resolution time (hours)
        sliced by priority, department, and category using SQL window functions."""
        where_clause, params = self._build_complaint_where(filters, user)
        with self._connect() as conn:
            cnt = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause} AND resolved_at IS NOT NULL AND resolved_at >= created_at",
                params,
            ).fetchone()[0]

            empty_metric = {
                "mean": 0.0,
                "median": 0.0,
                "p90": 0.0,
                "p95": 0.0,
                "count": 0,
            }
            if cnt == 0:
                return {
                    "overall": empty_metric,
                    "by_priority": {},
                    "by_department": {},
                    "by_category": {},
                }

            # Overall SQL percentiles
            ov_row = conn.execute(
                f"""
                WITH ranked AS (
                    SELECT 
                        (julianday(resolved_at) - julianday(created_at)) * 24.0 as res_hours,
                        ROW_NUMBER() OVER (ORDER BY (julianday(resolved_at) - julianday(created_at)) * 24.0) as rn,
                        COUNT(*) OVER () as total_cnt,
                        AVG((julianday(resolved_at) - julianday(created_at)) * 24.0) OVER () as avg_res
                    FROM complaints
                    WHERE {where_clause} AND resolved_at IS NOT NULL AND resolved_at >= created_at
                )
                SELECT 
                    MAX(total_cnt) as count,
                    ROUND(MAX(avg_res), 1) as mean,
                    ROUND(MAX(CASE WHEN rn = CAST(0.50 * total_cnt + 0.5 AS INT) THEN res_hours END), 1) as median,
                    ROUND(MAX(CASE WHEN rn = CAST(0.90 * total_cnt + 0.5 AS INT) THEN res_hours END), 1) as p90,
                    ROUND(MAX(CASE WHEN rn = CAST(0.95 * total_cnt + 0.5 AS INT) THEN res_hours END), 1) as p95
                FROM ranked
            """,
                params,
            ).fetchone()

            overall = {
                "count": ov_row["count"] or 0,
                "mean": ov_row["mean"] or 0.0,
                "median": ov_row["median"] or 0.0,
                "p90": ov_row["p90"] or 0.0,
                "p95": ov_row["p95"] or 0.0,
            }

            def _group_percentiles(column_expr):
                rows = conn.execute(
                    f"""
                    WITH ranked AS (
                        SELECT 
                            COALESCE({column_expr}, 'Unassigned') as grp,
                            (julianday(resolved_at) - julianday(created_at)) * 24.0 as res_hours,
                            ROW_NUMBER() OVER (PARTITION BY COALESCE({column_expr}, 'Unassigned') ORDER BY (julianday(resolved_at) - julianday(created_at)) * 24.0) as rn,
                            COUNT(*) OVER (PARTITION BY COALESCE({column_expr}, 'Unassigned')) as total_cnt,
                            AVG((julianday(resolved_at) - julianday(created_at)) * 24.0) OVER (PARTITION BY COALESCE({column_expr}, 'Unassigned')) as avg_res
                        FROM complaints
                        WHERE {where_clause} AND resolved_at IS NOT NULL AND resolved_at >= created_at
                    )
                    SELECT 
                        grp,
                        MAX(total_cnt) as count,
                        ROUND(MAX(avg_res), 1) as mean,
                        ROUND(MAX(CASE WHEN rn = CAST(0.50 * total_cnt + 0.5 AS INT) THEN res_hours END), 1) as median,
                        ROUND(MAX(CASE WHEN rn = CAST(0.90 * total_cnt + 0.5 AS INT) THEN res_hours END), 1) as p90,
                        ROUND(MAX(CASE WHEN rn = CAST(0.95 * total_cnt + 0.5 AS INT) THEN res_hours END), 1) as p95
                    FROM ranked
                    GROUP BY grp
                """,
                    params,
                ).fetchall()
                return {
                    r["grp"]: {
                        "count": r["count"],
                        "mean": r["mean"] or 0.0,
                        "median": r["median"] or 0.0,
                        "p90": r["p90"] or 0.0,
                        "p95": r["p95"] or 0.0,
                    }
                    for r in rows
                }

            return {
                "overall": overall,
                "by_priority": _group_percentiles("priority"),
                "by_department": _group_percentiles("department_id"),
                "by_category": _group_percentiles("category"),
            }

    def get_sla_breach_deep_dive(self, filters, user=None, as_of=None):
        """Analyzes breach rate (%) by category, location, hour of day, and weekday."""
        where_clause, params = self._build_complaint_where(filters, user)
        as_of_str = as_of or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self._connect() as conn:
            # Breach rate by category
            cat_rows = conn.execute(
                f"""
                SELECT 
                    category,
                    COUNT(*) as total,
                    SUM(CASE WHEN (
                        sla_deadline IS NOT NULL AND (
                            (status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND ? > sla_deadline)
                            OR (status IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND resolved_at > sla_deadline)
                        )
                    ) THEN 1 ELSE 0 END) as breaches
                FROM complaints
                WHERE {where_clause} AND category IS NOT NULL
                GROUP BY category
            """,
                [as_of_str] + params,
            ).fetchall()

            by_category = [
                {
                    "category": r["category"],
                    "total": r["total"],
                    "breaches": r["breaches"],
                    "breach_rate_pct": round((r["breaches"] / r["total"]) * 100.0, 1)
                    if r["total"] > 0
                    else 0.0,
                }
                for r in cat_rows
            ]

            # Breach rate by location
            loc_rows = conn.execute(
                f"""
                SELECT 
                    location_id,
                    COUNT(*) as total,
                    SUM(CASE WHEN (
                        sla_deadline IS NOT NULL AND (
                            (status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND ? > sla_deadline)
                            OR (status IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND resolved_at > sla_deadline)
                        )
                    ) THEN 1 ELSE 0 END) as breaches
                FROM complaints
                WHERE {where_clause} AND location_id IS NOT NULL
                GROUP BY location_id
            """,
                [as_of_str] + params,
            ).fetchall()

            by_location = [
                {
                    "location_id": r["location_id"],
                    "total": r["total"],
                    "breaches": r["breaches"],
                    "breach_rate_pct": round((r["breaches"] / r["total"]) * 100.0, 1)
                    if r["total"] > 0
                    else 0.0,
                }
                for r in loc_rows
            ]

            # Breach rate by hour of day
            hour_rows = conn.execute(
                f"""
                SELECT 
                    CAST(strftime('%H', created_at) AS INT) as hour_of_day,
                    COUNT(*) as total,
                    SUM(CASE WHEN (
                        sla_deadline IS NOT NULL AND (
                            (status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND ? > sla_deadline)
                            OR (status IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND resolved_at > sla_deadline)
                        )
                    ) THEN 1 ELSE 0 END) as breaches
                FROM complaints
                WHERE {where_clause} AND created_at IS NOT NULL
                GROUP BY hour_of_day
                ORDER BY hour_of_day ASC
            """,
                [as_of_str] + params,
            ).fetchall()

            by_hour = [
                {
                    "hour": r["hour_of_day"],
                    "total": r["total"],
                    "breaches": r["breaches"],
                    "breach_rate_pct": round((r["breaches"] / r["total"]) * 100.0, 1)
                    if r["total"] > 0
                    else 0.0,
                }
                for r in hour_rows
            ]

            # Breach rate by weekday
            weekday_rows = conn.execute(
                f"""
                SELECT 
                    CAST(strftime('%w', created_at) AS INT) as weekday_num,
                    COUNT(*) as total,
                    SUM(CASE WHEN (
                        sla_deadline IS NOT NULL AND (
                            (status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND ? > sla_deadline)
                            OR (status IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND resolved_at > sla_deadline)
                        )
                    ) THEN 1 ELSE 0 END) as breaches
                FROM complaints
                WHERE {where_clause} AND created_at IS NOT NULL
                GROUP BY weekday_num
                ORDER BY weekday_num ASC
            """,
                [as_of_str] + params,
            ).fetchall()

            day_names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
            by_weekday = [
                {
                    "weekday": day_names[r["weekday_num"]],
                    "weekday_num": r["weekday_num"],
                    "total": r["total"],
                    "breaches": r["breaches"],
                    "breach_rate_pct": round((r["breaches"] / r["total"]) * 100.0, 1)
                    if r["total"] > 0
                    else 0.0,
                }
                for r in weekday_rows
            ]

            return {
                "by_category": by_category,
                "by_location": by_location,
                "by_hour_of_day": by_hour,
                "by_weekday": by_weekday,
            }

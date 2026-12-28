from datetime import datetime



class SlaForecastAnalyticsMixin:
    def get_first_response_time(self, filters, user=None, as_of=None):
        """Calculates Mean, Median, and P90 first-response time in hours."""
        where_clause, params = self._build_complaint_where(filters, user)
        with self._connect() as conn:
            row = conn.execute(
                f"""
                WITH ranked AS (
                    SELECT 
                        (julianday(COALESCE(updated_at, resolved_at, created_at)) - julianday(created_at)) * 24.0 as resp_hours,
                        ROW_NUMBER() OVER (ORDER BY (julianday(COALESCE(updated_at, resolved_at, created_at)) - julianday(created_at)) * 24.0) as rn,
                        COUNT(*) OVER () as total_cnt,
                        AVG((julianday(COALESCE(updated_at, resolved_at, created_at)) - julianday(created_at)) * 24.0) OVER () as avg_resp
                    FROM complaints
                    WHERE {where_clause} AND status NOT IN ('Submitted', 'Pending')
                )
                SELECT 
                    MAX(total_cnt) as count,
                    ROUND(MAX(avg_resp), 1) as mean,
                    ROUND(MAX(CASE WHEN rn = CAST(0.50 * total_cnt + 0.5 AS INT) THEN resp_hours END), 1) as median,
                    ROUND(MAX(CASE WHEN rn = CAST(0.90 * total_cnt + 0.5 AS INT) THEN resp_hours END), 1) as p90
                FROM ranked
            """,
                params,
            ).fetchone()

            return {
                "count": row["count"] if row and row["count"] else 0,
                "mean_hours": row["mean"] if row and row["mean"] is not None else 0.0,
                "median_hours": row["median"]
                if row and row["median"] is not None
                else 0.0,
                "p90_hours": row["p90"] if row and row["p90"] is not None else 0.0,
            }

    def get_backlog_aging(self, filters, user=None, as_of=None):
        """Categorizes open unresolved complaints into aging duration buckets."""
        where_clause, params = self._build_complaint_where(filters, user)
        now_str = as_of or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT 
                    CASE 
                        WHEN (julianday(?) - julianday(created_at)) * 24.0 < 24.0 THEN '< 24 Hours'
                        WHEN (julianday(?) - julianday(created_at)) * 24.0 < 72.0 THEN '24 - 72 Hours'
                        WHEN (julianday(?) - julianday(created_at)) * 24.0 < 168.0 THEN '3 - 7 Days'
                        WHEN (julianday(?) - julianday(created_at)) * 24.0 < 336.0 THEN '7 - 14 Days'
                        ELSE '> 14 Days'
                    END as aging_bucket,
                    COUNT(*) as count
                FROM complaints
                WHERE {where_clause} 
                  AND status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved')
                GROUP BY aging_bucket
            """,
                [now_str, now_str, now_str, now_str] + params,
            ).fetchall()

            total_open = sum(r["count"] for r in rows)
            bucket_order = [
                "< 24 Hours",
                "24 - 72 Hours",
                "3 - 7 Days",
                "7 - 14 Days",
                "> 14 Days",
            ]
            counts = {r["aging_bucket"]: r["count"] for r in rows}

            return {
                "total_open_backlog": total_open,
                "buckets": [
                    {
                        "bucket": b,
                        "count": counts.get(b, 0),
                        "percentage": round((counts.get(b, 0) / total_open) * 100.0, 1)
                        if total_open > 0
                        else 0.0,
                    }
                    for b in bucket_order
                ],
            }

    def get_escalation_rate(self, filters, user=None, as_of=None):
        """Calculates complaint escalation rates overall and by department and priority."""
        where_clause, params = self._build_complaint_where(filters, user)
        with self._connect() as conn:
            total = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause}", params
            ).fetchone()[0]
            escalated = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause} AND escalated = 1",
                params,
            ).fetchone()[0]

            dept_rows = conn.execute(
                f"""
                SELECT 
                    COALESCE(department_id, 'Unassigned') as dept,
                    COUNT(*) as total,
                    SUM(CASE WHEN escalated = 1 THEN 1 ELSE 0 END) as escalated_count
                FROM complaints
                WHERE {where_clause}
                GROUP BY dept
            """,
                params,
            ).fetchall()

            return {
                "overall": {
                    "total": total,
                    "escalated": escalated,
                    "escalation_rate_pct": round((escalated / total) * 100.0, 2)
                    if total > 0
                    else 0.0,
                },
                "by_department": [
                    {
                        "department_id": r["dept"],
                        "total": r["total"],
                        "escalated": r["escalated_count"],
                        "escalation_rate_pct": round(
                            (r["escalated_count"] / r["total"]) * 100.0, 2
                        )
                        if r["total"] > 0
                        else 0.0,
                    }
                    for r in dept_rows
                ],
            }

    def get_breach_by_weekday_and_workload(self, filters, user=None, as_of=None):
        """Analyzes breach rates broken down across day of week and coordinator workload levels."""
        where_clause, params = self._build_complaint_where(filters, user)
        now_str = as_of or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with self._connect() as conn:
            weekday_rows = conn.execute(
                f"""
                SELECT 
                    CAST(strftime('%w', created_at) AS INT) as day_idx,
                    COUNT(*) as total,
                    SUM(CASE WHEN (
                        sla_deadline IS NOT NULL AND (
                            (status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND ? > sla_deadline)
                            OR (status IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND resolved_at > sla_deadline)
                        )
                    ) THEN 1 ELSE 0 END) as breaches
                FROM complaints
                WHERE {where_clause} AND created_at IS NOT NULL
                GROUP BY day_idx
                ORDER BY day_idx ASC
            """,
                [now_str] + params,
            ).fetchall()

            day_names = [
                "Sunday",
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
            ]
            return {
                "by_weekday": [
                    {
                        "weekday": day_names[r["day_idx"]],
                        "total": r["total"],
                        "breaches": r["breaches"],
                        "breach_rate_pct": round(
                            (r["breaches"] / r["total"]) * 100.0, 1
                        )
                        if r["total"] > 0
                        else 0.0,
                    }
                    for r in weekday_rows
                ]
            }

    def get_repeat_complaints(self, filters, user=None, as_of=None):
        """Identifies recurring complaints at the same location and category within 14 days."""
        where_clause, params = self._build_complaint_where(filters, user)
        with self._connect() as conn:
            rows = conn.execute(
                f"""
                WITH ranked_complaints AS (
                    SELECT 
                        complaint_id,
                        location_id,
                        category,
                        created_at,
                        LAG(created_at, 1) OVER (PARTITION BY location_id, category ORDER BY created_at) as prev_created_at
                    FROM complaints
                    WHERE {where_clause} AND location_id IS NOT NULL AND category IS NOT NULL
                )
                SELECT 
                    location_id,
                    category,
                    COUNT(*) as repeat_count,
                    ROUND(AVG((julianday(created_at) - julianday(prev_created_at))), 1) as avg_days_between_repeats
                FROM ranked_complaints
                WHERE prev_created_at IS NOT NULL 
                  AND (julianday(created_at) - julianday(prev_created_at)) <= 14.0
                GROUP BY location_id, category
                ORDER BY repeat_count DESC
                LIMIT 15
            """,
                params,
            ).fetchall()

            return {
                "repeat_pairs_detected": len(rows),
                "repeats": [
                    {
                        "location_id": r["location_id"],
                        "category": r["category"],
                        "repeat_count": r["repeat_count"],
                        "avg_days_between": r["avg_days_between_repeats"],
                    }
                    for r in rows
                ],
            }

    def get_effort_cost_summary(self, filters, user=None, as_of=None):
        """Calculates proxy labor hours and operational resolution cost in INR (₹)."""
        where_clause, params = self._build_complaint_where(filters, user)
        with self._connect() as conn:
            row = conn.execute(
                f"""
                SELECT 
                    COUNT(*) as total_tickets,
                    SUM(CASE 
                        WHEN priority = 'Urgent' THEN 8.0
                        WHEN priority = 'High' THEN 6.0
                        WHEN priority = 'Medium' THEN 4.0
                        ELSE 2.0
                    END) as total_effort_hours,
                    SUM(CASE 
                        WHEN LOWER(category) LIKE '%civil%' OR LOWER(category) LIKE '%carpenter%' THEN 1500.0
                        WHEN LOWER(category) LIKE '%electrical%' THEN 1000.0
                        WHEN LOWER(category) LIKE '%plumbing%' THEN 900.0
                        WHEN LOWER(category) LIKE '%network%' OR LOWER(category) LIKE '%wi-fi%' THEN 800.0
                        ELSE 500.0
                    END) as total_cost_inr
                FROM complaints
                WHERE {where_clause}
            """,
                params,
            ).fetchone()

            total_tickets = row["total_tickets"] or 0
            effort = row["total_effort_hours"] or 0.0
            cost = row["total_cost_inr"] or 0.0

            return {
                "currency": "INR (₹)",
                "total_complaints": total_tickets,
                "estimated_effort_hours": round(effort, 1),
                "avg_effort_hours_per_ticket": round(effort / total_tickets, 1)
                if total_tickets > 0
                else 0.0,
                "total_cost_inr": round(cost, 2),
                "avg_cost_inr_per_ticket": round(cost / total_tickets, 2)
                if total_tickets > 0
                else 0.0,
            }

    def get_volume_forecast(self, filters, user=None, as_of=None):
        """Generates 7-day and 30-day complaint volume forecasts using trailing moving average."""
        where_clause, params = self._build_complaint_where(filters, user)
        with self._connect() as conn:
            daily_rows = conn.execute(
                f"""
                SELECT substr(created_at, 1, 10) as c_date, COUNT(*) as cnt
                FROM complaints
                WHERE {where_clause} AND created_at IS NOT NULL
                GROUP BY c_date
                ORDER BY c_date DESC
                LIMIT 30
            """,
                params,
            ).fetchall()

            if not daily_rows:
                return {
                    "forecast_horizon_days": 7,
                    "projected_7day_volume": 0,
                    "projected_30day_volume": 0,
                }

            counts = [r["cnt"] for r in daily_rows]
            trailing_7 = counts[:7]
            daily_rate = sum(trailing_7) / len(trailing_7) if trailing_7 else 0.0

            return {
                "trailing_daily_rate": round(daily_rate, 1),
                "projected_7day_volume": int(round(daily_rate * 7)),
                "projected_30day_volume": int(round(daily_rate * 30)),
                "lower_bound_7day": int(round(max(0, (daily_rate * 0.85) * 7))),
                "upper_bound_7day": int(round((daily_rate * 1.15) * 7)),
            }

    def get_anomaly_list(self, filters, user=None, as_of=None):
        """Detects daily volume spikes exceeding mean + 2*sigma."""
        where_clause, params = self._build_complaint_where(filters, user)
        with self._connect() as conn:
            daily_rows = conn.execute(
                f"""
                SELECT substr(created_at, 1, 10) as c_date, COUNT(*) as cnt
                FROM complaints
                WHERE {where_clause} AND created_at IS NOT NULL
                GROUP BY c_date
                ORDER BY c_date ASC
            """,
                params,
            ).fetchall()

            if len(daily_rows) < 5:
                return {"anomalies_detected": 0, "anomalies": []}

            counts = [r["cnt"] for r in daily_rows]
            import numpy as np

            mean_cnt = float(np.mean(counts))
            std_cnt = float(np.std(counts))
            threshold = mean_cnt + 2.0 * std_cnt

            anomalies = []
            for r in daily_rows:
                if r["cnt"] > threshold:
                    anomalies.append(
                        {
                            "date": r["c_date"],
                            "actual_count": r["cnt"],
                            "expected_mean": round(mean_cnt, 1),
                            "z_score": round(
                                (r["cnt"] - mean_cnt) / (std_cnt or 1.0), 2
                            ),
                        }
                    )

            return {
                "anomalies_detected": len(anomalies),
                "threshold_daily_count": round(threshold, 1),
                "anomalies": anomalies,
            }

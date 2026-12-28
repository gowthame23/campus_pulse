from datetime import datetime


class CoreAnalyticsMixin:
    def get_dashboard_summary(self, user, as_of=None):
        role = (user.role or "").lower()
        now_str = as_of[:10] if as_of else datetime.now().strftime("%Y-%m-%d")
        today_start = f"{now_str} 00:00:00"

        with self._connect() as conn:
            if role == "student":
                my_complaints = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE created_by = ?",
                    (user.user_id,),
                ).fetchone()[0]
                pending = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE created_by = ? AND status IN ('Pending', 'Submitted', 'Assigned', 'In Progress')",
                    (user.user_id,),
                ).fetchone()[0]
                resolved = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE created_by = ? AND status IN ('Closed', 'Closed (Auto Closed)')",
                    (user.user_id,),
                ).fetchone()[0]
                waiting_verification = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE created_by = ? AND status = 'Waiting for Verification'",
                    (user.user_id,),
                ).fetchone()[0]
                loc_id = getattr(user, "location_id", "") or ""
                community_issues = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE visibility_type = 'Community' AND location_id = ?",
                    (loc_id,),
                ).fetchone()[0]
                unread_notifs = conn.execute(
                    "SELECT COUNT(*) FROM notifications WHERE (LOWER(receiver_id) = LOWER(?) OR LOWER(receiver_id) = 'student') AND is_read = 0 AND (is_deleted = 0 OR is_deleted IS NULL)",
                    (user.user_id,),
                ).fetchone()[0]

                return {
                    "role": "student",
                    "metrics": {
                        "my_complaints": my_complaints,
                        "pending": pending,
                        "resolved": resolved,
                        "waiting_verification": waiting_verification,
                        "community_issues": community_issues,
                        "unread_notifications": unread_notifs,
                    },
                }

            elif role == "coordinator":
                assigned = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE assigned_to = ?",
                    (user.user_id,),
                ).fetchone()[0]
                pending = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE assigned_to = ? AND status IN ('Assigned', 'Pending', 'Submitted')",
                    (user.user_id,),
                ).fetchone()[0]
                in_progress = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE assigned_to = ? AND status = 'In Progress'",
                    (user.user_id,),
                ).fetchone()[0]
                waiting_verification = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE assigned_to = ? AND status = 'Waiting for Verification'",
                    (user.user_id,),
                ).fetchone()[0]
                resolved_today = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE assigned_to = ? AND resolved_at >= ?",
                    (user.user_id, today_start),
                ).fetchone()[0]
                reopened = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE assigned_to = ? AND reopen_count > 0",
                    (user.user_id,),
                ).fetchone()[0]
                escalated = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE assigned_to = ? AND escalated = 1",
                    (user.user_id,),
                ).fetchone()[0]

                # Calculate avg resolution time in hours directly in SQL
                res_row = conn.execute(
                    "SELECT ROUND(AVG((julianday(resolved_at) - julianday(created_at)) * 24.0), 1) FROM complaints WHERE assigned_to = ? AND resolved_at IS NOT NULL AND resolved_at >= created_at",
                    (user.user_id,),
                ).fetchone()
                avg_res_hours = (
                    res_row[0] if res_row and res_row[0] is not None else 0.0
                )

                return {
                    "role": "coordinator",
                    "metrics": {
                        "assigned_complaints": assigned,
                        "pending": pending,
                        "in_progress": in_progress,
                        "waiting_verification": waiting_verification,
                        "resolved_today": resolved_today,
                        "reopened": reopened,
                        "escalated": escalated,
                        "overdue_sla": conn.execute(
                            "SELECT COUNT(*) FROM complaints WHERE assigned_to = ? AND status NOT IN ('Closed', 'Closed (Auto Closed)') AND sla_deadline IS NOT NULL AND sla_deadline < ?",
                            (user.user_id, now_str),
                        ).fetchone()[0],
                        "avg_resolution_hours": avg_res_hours,
                    },
                }

            elif role == "location_in_charge":
                assigned = self._get_warden_locations(user.user_id)
                if assigned:
                    placeholders = ",".join(["?"] * len(assigned))
                    loc_clause = f" AND location_id IN ({placeholders})"
                    loc_params = assigned
                else:
                    loc_clause = " AND 1 = 0"
                    loc_params = []

                hostel_complaints = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE 1=1" + loc_clause, loc_params
                ).fetchone()[0]
                pending = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE status IN ('Pending', 'Submitted', 'Assigned', 'In Progress')"
                    + loc_clause,
                    loc_params,
                ).fetchone()[0]
                critical = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE priority = 'Critical'"
                    + loc_clause,
                    loc_params,
                ).fetchone()[0]
                escalated = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE escalated = 1" + loc_clause,
                    loc_params,
                ).fetchone()[0]
                reopened = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE reopen_count > 0"
                    + loc_clause,
                    loc_params,
                ).fetchone()[0]
                sla_breaches = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE sla_deadline IS NOT NULL AND sla_deadline < ?"
                    + loc_clause,
                    [now_str] + loc_params,
                ).fetchone()[0]

                return {
                    "role": "location_in_charge",
                    "metrics": {
                        "hostel_complaints": hostel_complaints,
                        "pending": pending,
                        "critical": critical,
                        "escalated": escalated,
                        "reopened": reopened,
                        "sla_breaches": sla_breaches,
                    },
                }

            elif role == "app_manager":
                assigned = self._get_app_manager_locations(user.user_id)
                if assigned:
                    placeholders = ",".join(["?"] * len(assigned))
                    loc_clause = f" AND location_id IN ({placeholders})"
                else:
                    loc_clause = " AND 1 = 0"

                total_complaints = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE 1=1" + loc_clause, assigned
                ).fetchone()[0]
                active_complaints = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE status NOT IN ('Closed', 'Closed (Auto Closed)')"
                    + loc_clause,
                    assigned,
                ).fetchone()[0]
                closed_today = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE status IN ('Closed', 'Closed (Auto Closed)') AND updated_at >= ?"
                    + loc_clause,
                    [today_start] + assigned,
                ).fetchone()[0]
                critical = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE priority = 'Critical' AND status NOT IN ('Closed', 'Closed (Auto Closed)')"
                    + loc_clause,
                    assigned,
                ).fetchone()[0]
                sla_breaches = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE status NOT IN ('Closed', 'Closed (Auto Closed)') AND sla_deadline IS NOT NULL AND sla_deadline < ?"
                    + loc_clause,
                    [now_str] + assigned,
                ).fetchone()[0]
                total_users = conn.execute(
                    "SELECT COUNT(*) FROM users WHERE (is_deleted = 0 OR is_deleted IS NULL)"
                ).fetchone()[0]
                students_count = conn.execute(
                    "SELECT COUNT(*) FROM users WHERE role = 'student' AND (is_deleted = 0 OR is_deleted IS NULL)"
                ).fetchone()[0]
                staff_count = conn.execute(
                    "SELECT COUNT(*) FROM users WHERE role != 'student' AND (is_deleted = 0 OR is_deleted IS NULL)"
                ).fetchone()[0]

                return {
                    "role": role,
                    "metrics": {
                        "total_complaints": total_complaints,
                        "active_complaints": active_complaints,
                        "closed_today": closed_today,
                        "critical_complaints": critical,
                        "sla_breaches": sla_breaches,
                        "total_users": total_users,
                        "students_count": students_count,
                        "staff_count": staff_count,
                        "departments_count": conn.execute(
                            "SELECT COUNT(*) FROM departments"
                        ).fetchone()[0],
                        "locations_count": conn.execute(
                            "SELECT COUNT(*) FROM locations"
                        ).fetchone()[0],
                    },
                }

            else:  # Administrator — global, unscoped
                total_complaints = conn.execute(
                    "SELECT COUNT(*) FROM complaints"
                ).fetchone()[0]
                active_complaints = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE status NOT IN ('Closed', 'Closed (Auto Closed)')"
                ).fetchone()[0]
                closed_today = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE status IN ('Closed', 'Closed (Auto Closed)') AND updated_at >= ?",
                    (today_start,),
                ).fetchone()[0]
                critical = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE priority = 'Critical' AND status NOT IN ('Closed', 'Closed (Auto Closed)')"
                ).fetchone()[0]
                sla_breaches = conn.execute(
                    "SELECT COUNT(*) FROM complaints WHERE status NOT IN ('Closed', 'Closed (Auto Closed)') AND sla_deadline IS NOT NULL AND sla_deadline < ?",
                    (now_str,),
                ).fetchone()[0]
                total_users = conn.execute(
                    "SELECT COUNT(*) FROM users WHERE (is_deleted = 0 OR is_deleted IS NULL)"
                ).fetchone()[0]
                students_count = conn.execute(
                    "SELECT COUNT(*) FROM users WHERE role = 'student' AND (is_deleted = 0 OR is_deleted IS NULL)"
                ).fetchone()[0]
                staff_count = conn.execute(
                    "SELECT COUNT(*) FROM users WHERE role != 'student' AND (is_deleted = 0 OR is_deleted IS NULL)"
                ).fetchone()[0]

                return {
                    "role": role,
                    "metrics": {
                        "total_complaints": total_complaints,
                        "active_complaints": active_complaints,
                        "closed_today": closed_today,
                        "critical_complaints": critical,
                        "sla_breaches": sla_breaches,
                        "total_users": total_users,
                        "students_count": students_count,
                        "staff_count": staff_count,
                        "departments_count": conn.execute(
                            "SELECT COUNT(*) FROM departments"
                        ).fetchone()[0],
                        "coordinators_count": conn.execute(
                            "SELECT COUNT(*) FROM users WHERE role = 'coordinator'"
                        ).fetchone()[0],
                        "system_health": "100% Operational",
                    },
                }

    # 2. Complaint analytics
    def get_complaint_analytics(self, filters, user=None):
        where_clause, params = self._build_complaint_where(filters, user)

        with self._connect() as conn:
            # Group by Status
            rows = conn.execute(
                f"SELECT status, COUNT(*) as cnt FROM complaints WHERE {where_clause} GROUP BY status",
                params,
            ).fetchall()
            by_status = {r["status"]: r["cnt"] for r in rows}

            # Group by Priority
            rows = conn.execute(
                f"SELECT priority, COUNT(*) as cnt FROM complaints WHERE {where_clause} GROUP BY priority",
                params,
            ).fetchall()
            by_priority = {r["priority"]: r["cnt"] for r in rows}

            # Group by Department
            rows = conn.execute(
                f"SELECT department_id, COUNT(*) as cnt FROM complaints WHERE {where_clause} GROUP BY department_id",
                params,
            ).fetchall()
            by_department = {r["department_id"]: r["cnt"] for r in rows}

            # Group by Location / Hostel
            rows = conn.execute(
                f"SELECT location_id, COUNT(*) as cnt FROM complaints WHERE {where_clause} GROUP BY location_id",
                params,
            ).fetchall()
            by_location = {r["location_id"]: r["cnt"] for r in rows}

            # Group by Category
            rows = conn.execute(
                f"SELECT category, COUNT(*) as cnt FROM complaints WHERE {where_clause} AND category IS NOT NULL GROUP BY category",
                params,
            ).fetchall()
            by_category = {r["category"]: r["cnt"] for r in rows}

            # Resolution Metrics via SQL julianday
            res_row = conn.execute(
                f"""SELECT ROUND(AVG((julianday(resolved_at) - julianday(created_at)) * 24.0), 1) 
                    FROM complaints 
                    WHERE {where_clause} AND resolved_at IS NOT NULL AND resolved_at >= created_at""",
                params,
            ).fetchone()
            avg_res_hours = res_row[0] if res_row and res_row[0] is not None else 0.0

            # Reopen Analysis
            reopened_count = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause} AND reopen_count > 0",
                params,
            ).fetchone()[0]
            max_reopen_rows = conn.execute(
                f"SELECT MAX(reopen_count) FROM complaints WHERE {where_clause}", params
            ).fetchone()[0]

            # Community Complaint Analytics
            community_total = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause} AND visibility_type = 'Community'",
                params,
            ).fetchone()[0]

            return {
                "total_complaints": sum(by_status.values()),
                "by_status": by_status,
                "by_priority": by_priority,
                "by_department": by_department,
                "by_location": by_location,
                "by_category": by_category,
                "average_resolution_hours": avg_res_hours,
                "reopened_count": reopened_count,
                "max_reopens": max_reopen_rows or 0,
                "community_total": community_total,
            }

    # 3. SLA analytics
    def get_sla_analytics(self, filters, user=None, as_of=None):
        where_clause, params = self._build_complaint_where(filters, user)
        as_of_str = as_of or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        today = as_of_str[:10]

        with self._connect() as conn:
            # Resolved on time per C1
            on_time = conn.execute(
                f"""SELECT COUNT(*) FROM complaints 
                    WHERE {where_clause} 
                      AND sla_deadline IS NOT NULL 
                      AND status IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') 
                      AND resolved_at <= sla_deadline""",
                params,
            ).fetchone()[0]

            due_today = conn.execute(
                f"""SELECT COUNT(*) FROM complaints 
                    WHERE {where_clause} 
                      AND sla_deadline IS NOT NULL 
                      AND date(sla_deadline) = date(?) 
                      AND status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved')""",
                params + [today],
            ).fetchone()[0]

            # Breached: resolved past deadline, or open and as_of past deadline per C1
            overdue = conn.execute(
                f"""SELECT COUNT(*) FROM complaints 
                    WHERE {where_clause} 
                      AND sla_deadline IS NOT NULL 
                      AND (
                          (status IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND resolved_at > sla_deadline)
                          OR (status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND ? > sla_deadline)
                      )""",
                params + [as_of_str],
            ).fetchone()[0]

            # Open and not yet due = at risk per C1
            at_risk = conn.execute(
                f"""SELECT COUNT(*) FROM complaints 
                    WHERE {where_clause} 
                      AND sla_deadline IS NOT NULL 
                      AND status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') 
                      AND ? <= sla_deadline""",
                params + [as_of_str],
            ).fetchone()[0]

            # Tickets with NULL sla_deadline = SLA not applicable per C1
            sla_not_applicable = conn.execute(
                f"SELECT COUNT(*) FROM complaints WHERE {where_clause} AND sla_deadline IS NULL",
                params,
            ).fetchone()[0]

            total_evaluated = on_time + overdue
            sla_achievement_pct = (
                round((on_time / total_evaluated) * 100, 1)
                if total_evaluated > 0
                else 100.0
            )

            # Department-wise SLA breaches
            dept_breaches = {}
            rows = conn.execute(
                f"""SELECT department_id, COUNT(*) as cnt FROM complaints 
                    WHERE {where_clause} 
                      AND sla_deadline IS NOT NULL 
                      AND (
                          (status IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND resolved_at > sla_deadline)
                          OR (status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND ? > sla_deadline)
                      )
                    GROUP BY department_id""",
                params + [as_of_str],
            ).fetchall()
            for r in rows:
                did = r["department_id"] or "Unassigned"
                dept_breaches[did] = r["cnt"]

            return {
                "on_time": on_time,
                "due_today": due_today,
                "overdue": overdue,
                "at_risk": at_risk,
                "sla_not_applicable": sla_not_applicable,
                "total_breaches": overdue,
                "sla_achievement_pct": sla_achievement_pct,
                "department_breaches": dept_breaches,
            }

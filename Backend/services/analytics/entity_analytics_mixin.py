from datetime import datetime


class EntityAnalyticsMixin:
    def get_department_analytics(self, filters, user=None, as_of=None):
        where_clause, params = self._build_complaint_where(filters, user)
        now_str = as_of or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        dept_filter = filters.get("department_id") if filters else None

        with self._connect() as conn:
            if dept_filter:
                depts = conn.execute(
                    "SELECT * FROM departments WHERE department_id = ?", (dept_filter,)
                ).fetchall()
            else:
                depts = conn.execute("SELECT * FROM departments").fetchall()

            # Single aggregated query with filters and role-scoping applied
            stats_rows = conn.execute(
                f"""
                SELECT 
                    department_id,
                    COUNT(*) as assigned,
                    SUM(CASE WHEN status IN ('Closed', 'Closed (Auto Closed)', 'Resolved') THEN 1 ELSE 0 END) as completed,
                    SUM(CASE WHEN status IN ('Pending', 'Submitted', 'Assigned', 'In Progress') THEN 1 ELSE 0 END) as pending,
                    SUM(CASE WHEN (
                        (status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND sla_deadline IS NOT NULL AND sla_deadline < ?)
                        OR (status IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND sla_deadline IS NOT NULL AND resolved_at > sla_deadline)
                    ) THEN 1 ELSE 0 END) as breaches,
                    SUM(CASE WHEN reopen_count > 0 THEN 1 ELSE 0 END) as reopened,
                    ROUND(AVG(CASE WHEN resolved_at IS NOT NULL AND resolved_at >= created_at THEN (julianday(resolved_at) - julianday(created_at)) * 24.0 ELSE NULL END), 1) as avg_res_hours
                FROM complaints
                WHERE {where_clause} AND department_id IS NOT NULL
                GROUP BY department_id
            """,
                [now_str] + params,
            ).fetchall()
            dept_stats = {r["department_id"]: r for r in stats_rows}

            result = []
            for d in depts:
                did = d["department_id"]
                st = dept_stats.get(did)
                assigned = st["assigned"] if st else 0
                completed = st["completed"] if st else 0
                pending = st["pending"] if st else 0
                breaches = st["breaches"] if st else 0
                reopened = st["reopened"] if st else 0
                avg_res_hours = (
                    st["avg_res_hours"]
                    if (st and st["avg_res_hours"] is not None)
                    else 0.0
                )

                result.append(
                    {
                        "department_id": did,
                        "department_name": d["name"],
                        "assigned_complaints": assigned,
                        "completed_complaints": completed,
                        "pending_complaints": pending,
                        "sla_breaches": breaches,
                        "reopened_complaints": reopened,
                        "average_resolution_hours": avg_res_hours,
                        "sla_compliance_pct": (
                            round(((assigned - breaches) / assigned * 100), 1)
                            if assigned > 0
                            else 100.0
                        ),
                    }
                )

            return result

    # 5. Coordinator performance analytics
    def get_coordinator_analytics(self, filters, user=None, as_of=None):
        where_clause, params = self._build_complaint_where(filters, user)
        now_str = as_of or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        coord_filter = filters.get("coordinator_id") if filters else None

        with self._connect() as conn:
            if coord_filter:
                coords = conn.execute(
                    "SELECT * FROM users WHERE role = 'coordinator' AND user_id = ? AND (is_deleted = 0 OR is_deleted IS NULL)",
                    (coord_filter,),
                ).fetchall()
            else:
                coords = conn.execute(
                    "SELECT * FROM users WHERE role = 'coordinator' AND (is_deleted = 0 OR is_deleted IS NULL)"
                ).fetchall()

            # Single aggregated query with filters and role-scoping applied
            stats_rows = conn.execute(
                f"""
                SELECT 
                    assigned_to,
                    COUNT(*) as assigned,
                    SUM(CASE WHEN status IN ('Closed', 'Closed (Auto Closed)', 'Resolved') THEN 1 ELSE 0 END) as resolved,
                    SUM(CASE WHEN status IN ('Pending', 'Submitted', 'Assigned', 'In Progress') THEN 1 ELSE 0 END) as pending,
                    SUM(CASE WHEN reopen_count > 0 THEN 1 ELSE 0 END) as reopened,
                    SUM(CASE WHEN escalated = 1 THEN 1 ELSE 0 END) as escalated,
                    SUM(CASE WHEN (
                        (status NOT IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND sla_deadline IS NOT NULL AND sla_deadline < ?)
                        OR (status IN ('Closed', 'Closed (Auto Closed)', 'Resolved', 'Waiting for Verification') AND sla_deadline IS NOT NULL AND resolved_at > sla_deadline)
                    ) THEN 1 ELSE 0 END) as breaches,
                    ROUND(AVG(CASE WHEN resolved_at IS NOT NULL AND resolved_at >= created_at THEN (julianday(resolved_at) - julianday(created_at)) * 24.0 ELSE NULL END), 1) as avg_res_hours
                FROM complaints
                WHERE {where_clause} AND assigned_to IS NOT NULL
                GROUP BY assigned_to
            """,
                [now_str] + params,
            ).fetchall()
            coord_stats = {r["assigned_to"]: r for r in stats_rows}

            result = []
            for c in coords:
                cid = c["user_id"]
                st = coord_stats.get(cid)
                assigned = st["assigned"] if st else 0
                resolved = st["resolved"] if st else 0
                pending = st["pending"] if st else 0
                reopened = st["reopened"] if st else 0
                escalated = st["escalated"] if st else 0
                breaches = st["breaches"] if st else 0
                avg_res = (
                    st["avg_res_hours"]
                    if (st and st["avg_res_hours"] is not None)
                    else 0.0
                )

                ranking = (
                    "Best Performer"
                    if (resolved >= 5 and breaches == 0 and avg_res < 48.0)
                    else (
                        "Needs Improvement"
                        if (breaches > 2 or avg_res > 72.0)
                        else "Satisfactory"
                    )
                )

                result.append(
                    {
                        "coordinator_id": cid,
                        "coordinator_name": c["name"],
                        "assigned": assigned,
                        "resolved": resolved,
                        "pending": pending,
                        "reopened": reopened,
                        "escalations": escalated,
                        "sla_breaches": breaches,
                        "average_resolution_hours": avg_res,
                        "ranking": ranking,
                    }
                )

            return result

    # 6. Hostel analytics
    def get_hostel_analytics(self, filters, user=None):
        where_clause, params = self._build_complaint_where(filters, user)

        with self._connect() as conn:
            hostels = conn.execute("SELECT * FROM hostels").fetchall()
            # Align with locations table when hostels has 0 rows
            if not hostels:
                loc_cols = {
                    col["name"]
                    for col in conn.execute("PRAGMA table_info(locations)").fetchall()
                }
                type_col = (
                    "location_type"
                    if "location_type" in loc_cols
                    else ("type" if "type" in loc_cols else None)
                )
                del_col = (
                    "archived"
                    if "archived" in loc_cols
                    else ("is_deleted" if "is_deleted" in loc_cols else None)
                )
                del_filter = (
                    f"({del_col} = 0 OR {del_col} IS NULL)" if del_col else "1=1"
                )
                type_filter = (
                    f"LOWER(COALESCE({type_col}, '')) LIKE '%hostel%'"
                    if type_col
                    else "1=1"
                )

                loc_rows = conn.execute(
                    f"SELECT location_id, name FROM locations WHERE {del_filter} AND {type_filter}"
                ).fetchall()
                if not loc_rows:
                    loc_rows = conn.execute(
                        f"SELECT location_id, name FROM locations WHERE {del_filter}"
                    ).fetchall()
                hostels = [
                    {
                        "hostel_id": r["location_id"],
                        "building_id": r["location_id"],
                        "hostel_name": r["name"],
                        "capacity": None,
                        "occupied_rooms": None,
                    }
                    for r in loc_rows
                ]

            # Single aggregated query with filters applied
            stats_rows = conn.execute(
                f"""
                SELECT 
                    location_id,
                    COUNT(*) as total,
                    SUM(CASE WHEN priority = 'Critical' THEN 1 ELSE 0 END) as critical,
                    SUM(CASE WHEN status IN ('Closed', 'Closed (Auto Closed)', 'Resolved') THEN 1 ELSE 0 END) as resolved,
                    SUM(CASE WHEN status IN ('Pending', 'Submitted', 'Assigned', 'In Progress') THEN 1 ELSE 0 END) as pending
                FROM complaints
                WHERE {where_clause} AND location_id IS NOT NULL
                GROUP BY location_id
            """,
                params,
            ).fetchall()
            loc_stats = {r["location_id"]: r for r in stats_rows}

            # Most common categories with filters applied
            cat_rows = conn.execute(
                f"""
                SELECT location_id, category, COUNT(*) as cnt
                FROM complaints
                WHERE {where_clause} AND location_id IS NOT NULL AND category IS NOT NULL
                GROUP BY location_id, category
                ORDER BY location_id, cnt DESC
            """,
                params,
            ).fetchall()
            top_cats = {}
            for r in cat_rows:
                lid = r["location_id"]
                if lid not in top_cats:
                    top_cats[lid] = r["category"]

            result = []
            for h in hostels:
                hid = h["building_id"] or h["hostel_id"]
                hname = h["hostel_name"]
                st = loc_stats.get(hid)
                total = st["total"] if st else 0
                critical = st["critical"] if st else 0
                resolved = st["resolved"] if st else 0
                pending = st["pending"] if st else 0
                top_cat = top_cats.get(hid, "General")

                cap = (
                    h["capacity"]
                    if ("capacity" in h.keys() and h["capacity"] is not None)
                    else None
                )
                occ = (
                    h["occupied_rooms"]
                    if (
                        "occupied_rooms" in h.keys() and h["occupied_rooms"] is not None
                    )
                    else None
                )

                result.append(
                    {
                        "hostel_id": h["hostel_id"],
                        "building_id": hid,
                        "hostel_name": hname,
                        "total_complaints": total,
                        "critical_complaints": critical,
                        "resolved": resolved,
                        "pending": pending,
                        "most_common_category": top_cat,
                        "capacity": cap,
                        "occupied_rooms": occ,
                    }
                )

            return result

    # 7. User analytics
    def get_user_analytics(self, filters, user=None, as_of=None):
        with self._connect() as conn:
            total_students = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'student' AND (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]
            active_students = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'student' AND status = 'Active' AND (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]
            inactive_students = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'student' AND status != 'Active' AND (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]

            coordinators = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'coordinator' AND (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]
            wardens = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'location_in_charge' AND (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]
            app_managers = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'app_manager' AND (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]
            administrators = conn.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'administrator' AND (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]

            today = as_of[:10] if as_of else datetime.now().strftime("%Y-%m-%d")
            daily_logins = conn.execute(
                "SELECT COUNT(*) FROM user_activities WHERE action = 'User Login' AND timestamp >= ?",
                (f"{today} 00:00:00",),
            ).fetchone()[0]
            failed_logins = conn.execute(
                "SELECT COUNT(*) FROM user_activities WHERE action = 'Failed Login Attempt'",
                (),
            ).fetchone()[0]

            return {
                "students": {
                    "total": total_students,
                    "active": active_students,
                    "inactive": inactive_students,
                },
                "staff": {
                    "coordinators": coordinators,
                    "wardens": wardens,
                    "app_managers": app_managers,
                    "administrators": administrators,
                },
                "activity": {
                    "daily_logins": daily_logins,
                    "failed_login_attempts": failed_logins,
                },
            }

    # 8. Notification analytics
    def get_notification_analytics(self, filters, user=None):
        with self._connect() as conn:
            total = conn.execute(
                "SELECT COUNT(*) FROM notifications WHERE (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]
            delivered = conn.execute(
                "SELECT COUNT(*) FROM notifications WHERE delivery_status = 'Delivered' AND (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]
            pending = conn.execute(
                "SELECT COUNT(*) FROM notifications WHERE delivery_status = 'Pending' AND (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]
            read_cnt = conn.execute(
                "SELECT COUNT(*) FROM notifications WHERE is_read = 1 AND (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]
            unread_cnt = conn.execute(
                "SELECT COUNT(*) FROM notifications WHERE is_read = 0 AND (is_deleted = 0 OR is_deleted IS NULL)"
            ).fetchone()[0]

            by_module = {}
            for r in conn.execute(
                "SELECT module, COUNT(*) as cnt FROM notifications WHERE (is_deleted = 0 OR is_deleted IS NULL) GROUP BY module"
            ).fetchall():
                by_module[r["module"] or "Complaint"] = r["cnt"]

            by_priority = {}
            for r in conn.execute(
                "SELECT priority, COUNT(*) as cnt FROM notifications WHERE (is_deleted = 0 OR is_deleted IS NULL) GROUP BY priority"
            ).fetchall():
                by_priority[r["priority"] or "Medium"] = r["cnt"]

            return {
                "total_generated": total,
                "delivered": delivered,
                "pending": pending,
                "read": read_cnt,
                "unread": unread_cnt,
                "by_module": by_module,
                "by_priority": by_priority,
            }

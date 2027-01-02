



class SQLitePersistenceMixin:
    def _is_empty(self):
        table_names = []
        if "users" in self.default_data:
            table_names.extend(["users", "departments", "locations"])
        if "complaints" in self.default_data:
            table_names.append("complaints")
        with self._connect() as connection:
            for table_name in table_names:
                count = connection.execute(
                    f"SELECT COUNT(*) AS count FROM {table_name}"
                ).fetchone()["count"]
                if count:
                    return False
        return True

    def load(self):
        data = {}
        with self._connect() as connection:
            if "users" in self.default_data:
                data["users"] = [
                    self._row_to_user(row)
                    for row in connection.execute(
                        "SELECT * FROM users ORDER BY created_at"
                    )
                ]
                data["departments"] = [
                    self._row_to_department(row)
                    for row in connection.execute(
                        "SELECT * FROM departments ORDER BY name"
                    )
                ]
                data["locations"] = [
                    self._row_to_location(row)
                    for row in connection.execute(
                        "SELECT * FROM locations ORDER BY name"
                    )
                ]
            data["location_types"] = []
            try:
                rows = connection.execute("SELECT * FROM location_types").fetchall()
                for r in rows:
                    data["location_types"].append(
                        {
                            "type_id": r["type_id"],
                            "name": r["name"],
                            "description": r["description"]
                            if "description" in r.keys()
                            else None,
                        }
                    )
            except Exception:
                pass
            if "complaints" in self.default_data:
                data["complaints"] = [
                    self._row_to_complaint(row)
                    for row in connection.execute(
                        "SELECT * FROM complaints ORDER BY created_at"
                    )
                ]

            # Export comments and highlights
            data["comments"] = []
            try:
                rows = connection.execute("SELECT * FROM comments").fetchall()
                for r in rows:
                    data["comments"].append(
                        {
                            "comment_id": r["comment_id"],
                            "complaint_id": r["complaint_id"],
                            "user_id": r["user_id"],
                            "message": r["message"],
                            "created_at": r["created_at"],
                            "is_internal": (
                                bool(r["is_internal"])
                                if "is_internal" in r.keys()
                                else False
                            ),
                        }
                    )
            except Exception:
                pass

            data["highlights"] = []
            try:
                rows = connection.execute("SELECT * FROM highlights").fetchall()
                for r in rows:
                    data["highlights"].append(
                        {
                            "highlight_id": r["highlight_id"],
                            "title": r["title"],
                            "description": r["description"],
                            "target_location": r["target_location"],
                            "priority": r["priority"],
                            "created_by": r["created_by"],
                            "created_at": r["created_at"],
                            "expiry_date": r["expiry_date"],
                        }
                    )
            except Exception:
                pass

            data["system_settings"] = []
            try:
                rows = connection.execute("SELECT * FROM system_settings").fetchall()
                for r in rows:
                    row_dict = dict(r)
                    data["system_settings"].append(
                        {
                            "setting_id": row_dict.get("setting_id"),
                            "key": row_dict.get("setting_key"),
                            "setting_key": row_dict.get("setting_key"),
                            "value": row_dict.get("setting_value"),
                            "setting_value": row_dict.get("setting_value"),
                            "setting_type": row_dict.get("setting_type", "String"),
                            "category": row_dict.get("category", "General"),
                            "description": row_dict.get("description"),
                            "is_editable": row_dict.get("is_editable", 1),
                            "requires_restart": row_dict.get("requires_restart", 0),
                        }
                    )
            except Exception:
                pass

            data["attachments"] = []
            try:
                rows = connection.execute("SELECT * FROM attachments").fetchall()
                for r in rows:
                    data["attachments"].append(
                        {
                            "attachment_id": r["attachment_id"],
                            "complaint_id": r["complaint_id"],
                            "uploaded_by": r["uploaded_by"],
                            "uploader_role": r["uploader_role"],
                            "category": r["category"],
                            "original_filename": r["original_filename"],
                            "stored_filename": r["stored_filename"],
                            "file_path": r["file_path"],
                            "file_size": r["file_size"],
                            "uploaded_at": r["uploaded_at"],
                        }
                    )
            except Exception:
                pass

            data["affected_students"] = []
            try:
                rows = connection.execute("SELECT * FROM affected_students").fetchall()
                for r in rows:
                    data["affected_students"].append(
                        {
                            "complaint_id": r["complaint_id"],
                            "student_id": r["student_id"],
                        }
                    )
            except Exception:
                pass
        return data

    def save(self, data):
        with self._connect() as connection:
            connection.execute("PRAGMA foreign_keys = OFF")
            if "users" in data:
                connection.execute("DELETE FROM users")
                connection.executemany(
                    """
                    INSERT INTO users (
                        user_id, name, email, password, role, first_login, active,
                        department_id, location_id, created_at, phone_number, status,
                        profile_photo, updated_at, last_login, last_logout, created_by,
                        is_deleted, deleted_at, deleted_by, photo_skip_streak, force_next_warden_check, language
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [self._user_to_values(item) for item in data.get("users", [])],
                )
            if "departments" in data:
                connection.execute("DELETE FROM departments")
                connection.executemany(
                    """
                    INSERT INTO departments (
                        department_id, name, sla_days, complaint_types, coordinator_id, coordinator_2_id, active, archived, location_id, description
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        self._department_to_values(item)
                        for item in data.get("departments", [])
                    ],
                )
            if "locations" in data:
                connection.execute("DELETE FROM locations")
                connection.executemany(
                    """
                    INSERT INTO locations (location_id, name, in_charge_id, coordinator_id, active, archived, location_type, app_manager_id, public_complaint_access, complaint_submission_policy)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        self._location_to_values(item)
                        for item in data.get("locations", [])
                    ],
                )
            if "complaints" in data:
                connection.execute("DELETE FROM complaints")
                connection.executemany(
                    """
                    INSERT INTO complaints (
                        complaint_id, created_by, creator_role, location_id, department_id,
                        complaint_type, description, status, assigned_to, created_at, updated_at,
                        resolved_at, verification_due_at, reopen_count, auto_closed, escalated,
                        admin_notified, resolution_notes, verification_reports, history, archived,
                        priority, category, visibility_type, attachment_url, title,
                        sla_deadline, assigned_at, started_at, auto_assigned, blocked_reason,
                        blocked_until, blocked_at, sla_reminders_sent, escalation_level,
                        warden_escalation_level, team_location_id, team_department_id,
                        is_urgent, urgent_reason, fixed_at, fixed_by, warden_verified_at,
                        warden_verified_by, warden_verdict, warden_notes, student_stage_at,
                        closed_at, closed_by, requires_warden_check, is_spot_check,
                        auto_close_reminded, admin_review_reason, admin_decision,
                        admin_decided_by, admin_decided_at, deletion_requested,
                        deletion_requested_by, deletion_requested_name, deletion_requested_role,
                        deletion_reason, deletion_requested_at,
                        wrong_location_corrected_at, wrong_location_corrections,
                        last_progress_code, photo_skipped, photo_skip_reason,
                        reopen_notes, resolution_proof_url, affected_upgraded,
                        exact_spot, awaiting_assign_since, assigned_by,
                        assign_escalation_level, marked_by, team_id,
                        returned_reason, assignee_on_leave_flag, assignee_removed_flag,
                        is_emergency, emergency_category, reached, reached_at,
                        acknowledged_by, acknowledged_at, emergency_outcome, emergency_realert_sent,
                        is_deleted, deleted_at, deleted_by,
                        cancellation_requested, cancellation_requested_by, cancellation_reason,
                        cancellation_requested_at, cancellation_decided_by, cancellation_decided_at,
                        cancellation_decision_note, previous_status
                    ) VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, ?, ?
                    )
                    """,
                    [
                        self._complaint_to_values(item)
                        for item in data.get("complaints", [])
                    ],
                )
            if "comments" in data:
                connection.execute("DELETE FROM comments")
                connection.executemany(
                    """
                    INSERT INTO comments (comment_id, complaint_id, user_id, message, created_at, is_internal)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            c["comment_id"],
                            c["complaint_id"],
                            c["user_id"],
                            c["message"],
                            c["created_at"],
                            int(c.get("is_internal", False)),
                        )
                        for c in data.get("comments", [])
                    ],
                )
            if "highlights" in data:
                connection.execute("DELETE FROM highlights")
                connection.executemany(
                    """
                    INSERT INTO highlights (highlight_id, title, description, target_location, priority, created_by, created_at, expiry_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            h["highlight_id"],
                            h["title"],
                            h["description"],
                            h["target_location"],
                            h["priority"],
                            h["created_by"],
                            h["created_at"],
                            h["expiry_date"],
                        )
                        for h in data.get("highlights", [])
                    ],
                )
            if "system_settings" in data:
                connection.execute("DELETE FROM system_settings")
                settings_rows = []
                for s in data.get("system_settings", []):
                    s_key = s.get("setting_key") or s["key"]
                    s_val = (
                        s["setting_value"]
                        if "setting_value" in s
                        else s.get("value", "")
                    )
                    settings_rows.append(
                        (
                            s.get("setting_id") or f"SET_{s_key}",
                            s_key,
                            str(s_val),
                            s.get("setting_type") or "String",
                            s.get("category") or "General",
                            s.get("description"),
                            int(s.get("is_editable", 1)),
                            int(s.get("requires_restart", 0)),
                        )
                    )
                connection.executemany(
                    """
                    INSERT INTO system_settings (
                        setting_id, setting_key, setting_value, setting_type,
                        category, description, is_editable, requires_restart,
                        created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))
                    """,
                    settings_rows,
                )
            if "attachments" in data:
                connection.execute("DELETE FROM attachments")
                connection.executemany(
                    """
                    INSERT INTO attachments (attachment_id, complaint_id, uploaded_by, uploader_role, category, original_filename, stored_filename, file_path, file_size, uploaded_at, source, sha256, exif_taken_at, kind, flags)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            a["attachment_id"],
                            a["complaint_id"],
                            a["uploaded_by"],
                            a["uploader_role"],
                            a["category"],
                            a["original_filename"],
                            a["stored_filename"],
                            a["file_path"],
                            a["file_size"],
                            a["uploaded_at"],
                            a.get("source", "gallery"),
                            a.get("sha256"),
                            a.get("exif_taken_at"),
                            a.get("kind", "attachment"),
                            a.get("flags"),
                        )
                        for a in data.get("attachments", [])
                    ],
                )
            if "affected_students" in data:
                connection.execute("DELETE FROM affected_students")
                connection.executemany(
                    """
                    INSERT INTO affected_students (complaint_id, student_id)
                    VALUES (?, ?)
                    """,
                    [
                        (a["complaint_id"], a["student_id"])
                        for a in data.get("affected_students", [])
                    ],
                )

    def get_complaint(self, complaint_id):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM complaints WHERE complaint_id = ?",
                (complaint_id,),
            ).fetchone()
            if not row:
                return None
            return self._row_to_complaint(row)

    def get_all_complaints(self, exclude_deleted=True):
        query = "SELECT * FROM complaints"
        if exclude_deleted:
            query += " WHERE is_deleted = 0 OR is_deleted IS NULL"
        query += " ORDER BY created_at"
        with self._connect() as connection:
            return [self._row_to_complaint(row) for row in connection.execute(query)]

    def save_single_complaint(self, item):
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO complaints (
                    complaint_id, created_by, creator_role, location_id, department_id,
                    complaint_type, description, status, assigned_to, created_at, updated_at,
                    resolved_at, verification_due_at, reopen_count, auto_closed, escalated,
                    admin_notified, resolution_notes, verification_reports, history, archived,
                    priority, category, visibility_type, attachment_url, title,
                    sla_deadline, assigned_at, started_at, auto_assigned, blocked_reason,
                    blocked_until, blocked_at, sla_reminders_sent, escalation_level,
                    warden_escalation_level, team_location_id, team_department_id,
                    is_urgent, urgent_reason, fixed_at, fixed_by, warden_verified_at,
                    warden_verified_by, warden_verdict, warden_notes, student_stage_at,
                    closed_at, closed_by, requires_warden_check, is_spot_check,
                    auto_close_reminded, admin_review_reason, admin_decision,
                    admin_decided_by, admin_decided_at, deletion_requested,
                    deletion_requested_by, deletion_requested_name, deletion_requested_role,
                    deletion_reason, deletion_requested_at,
                    wrong_location_corrected_at, wrong_location_corrections,
                    last_progress_code, photo_skipped, photo_skip_reason,
                    reopen_notes, resolution_proof_url, affected_upgraded,
                    exact_spot, awaiting_assign_since, assigned_by,
                    assign_escalation_level, marked_by, team_id,
                    returned_reason, assignee_on_leave_flag, assignee_removed_flag,
                    is_emergency, emergency_category, reached, reached_at,
                    acknowledged_by, acknowledged_at, emergency_outcome, emergency_realert_sent,
                    is_deleted, deleted_at, deleted_by,
                    cancellation_requested, cancellation_requested_by, cancellation_reason,
                    cancellation_requested_at, cancellation_decided_by, cancellation_decided_at,
                    cancellation_decision_note, previous_status
                ) VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?, ?, ?, ?, ?, ?
                )
                ON CONFLICT(complaint_id) DO UPDATE SET
                    created_by=excluded.created_by,
                    creator_role=excluded.creator_role,
                    location_id=excluded.location_id,
                    department_id=excluded.department_id,
                    complaint_type=excluded.complaint_type,
                    description=excluded.description,
                    status=excluded.status,
                    assigned_to=excluded.assigned_to,
                    created_at=excluded.created_at,
                    updated_at=excluded.updated_at,
                    resolved_at=excluded.resolved_at,
                    verification_due_at=excluded.verification_due_at,
                    reopen_count=excluded.reopen_count,
                    auto_closed=excluded.auto_closed,
                    escalated=excluded.escalated,
                    admin_notified=excluded.admin_notified,
                    resolution_notes=excluded.resolution_notes,
                    verification_reports=excluded.verification_reports,
                    history=excluded.history,
                    archived=excluded.archived,
                    priority=excluded.priority,
                    category=excluded.category,
                    visibility_type=excluded.visibility_type,
                    attachment_url=excluded.attachment_url,
                    title=excluded.title,
                    sla_deadline=excluded.sla_deadline,
                    assigned_at=excluded.assigned_at,
                    started_at=excluded.started_at,
                    auto_assigned=excluded.auto_assigned,
                    blocked_reason=excluded.blocked_reason,
                    blocked_until=excluded.blocked_until,
                    blocked_at=excluded.blocked_at,
                    sla_reminders_sent=excluded.sla_reminders_sent,
                    escalation_level=excluded.escalation_level,
                    warden_escalation_level=excluded.warden_escalation_level,
                    team_location_id=excluded.team_location_id,
                    team_department_id=excluded.team_department_id,
                    is_urgent=excluded.is_urgent,
                    urgent_reason=excluded.urgent_reason,
                    fixed_at=excluded.fixed_at,
                    fixed_by=excluded.fixed_by,
                    warden_verified_at=excluded.warden_verified_at,
                    warden_verified_by=excluded.warden_verified_by,
                    warden_verdict=excluded.warden_verdict,
                    warden_notes=excluded.warden_notes,
                    student_stage_at=excluded.student_stage_at,
                    closed_at=excluded.closed_at,
                    closed_by=excluded.closed_by,
                    requires_warden_check=excluded.requires_warden_check,
                    is_spot_check=excluded.is_spot_check,
                    auto_close_reminded=excluded.auto_close_reminded,
                    admin_review_reason=excluded.admin_review_reason,
                    admin_decision=excluded.admin_decision,
                    admin_decided_by=excluded.admin_decided_by,
                    admin_decided_at=excluded.admin_decided_at,
                    deletion_requested=excluded.deletion_requested,
                    deletion_requested_by=excluded.deletion_requested_by,
                    deletion_requested_name=excluded.deletion_requested_name,
                    deletion_requested_role=excluded.deletion_requested_role,
                    deletion_reason=excluded.deletion_reason,
                    deletion_requested_at=excluded.deletion_requested_at,
                    wrong_location_corrected_at=excluded.wrong_location_corrected_at,
                    wrong_location_corrections=excluded.wrong_location_corrections,
                    last_progress_code=excluded.last_progress_code,
                    photo_skipped=excluded.photo_skipped,
                    photo_skip_reason=excluded.photo_skip_reason,
                    reopen_notes=excluded.reopen_notes,
                    resolution_proof_url=excluded.resolution_proof_url,
                    affected_upgraded=excluded.affected_upgraded,
                    exact_spot=excluded.exact_spot,
                    awaiting_assign_since=excluded.awaiting_assign_since,
                    assigned_by=excluded.assigned_by,
                    assign_escalation_level=excluded.assign_escalation_level,
                    marked_by=excluded.marked_by,
                    team_id=excluded.team_id,
                    returned_reason=excluded.returned_reason,
                    assignee_on_leave_flag=excluded.assignee_on_leave_flag,
                    assignee_removed_flag=excluded.assignee_removed_flag,
                    is_emergency=excluded.is_emergency,
                    emergency_category=excluded.emergency_category,
                    reached=excluded.reached,
                    reached_at=excluded.reached_at,
                    acknowledged_by=excluded.acknowledged_by,
                    acknowledged_at=excluded.acknowledged_at,
                    emergency_outcome=excluded.emergency_outcome,
                    emergency_realert_sent=excluded.emergency_realert_sent,
                    is_deleted=excluded.is_deleted,
                    deleted_at=excluded.deleted_at,
                    deleted_by=excluded.deleted_by,
                    cancellation_requested=excluded.cancellation_requested,
                    cancellation_requested_by=excluded.cancellation_requested_by,
                    cancellation_reason=excluded.cancellation_reason,
                    cancellation_requested_at=excluded.cancellation_requested_at,
                    cancellation_decided_by=excluded.cancellation_decided_by,
                    cancellation_decided_at=excluded.cancellation_decided_at,
                    cancellation_decision_note=excluded.cancellation_decision_note,
                    previous_status=excluded.previous_status
                """,
                self._complaint_to_values(item),
            )

import json




class SQLiteMappersMixin:
    def _user_to_values(self, item):
        return (
            item["user_id"],
            item["name"],
            item["email"],
            item["password"],
            item["role"],
            int(item.get("first_login", False)),
            int(item.get("active", True)),
            item.get("department_id"),
            item.get("location_id"),
            item["created_at"],
            item.get("phone_number"),
            item.get("status", "Active"),
            item.get("profile_photo"),
            item.get("updated_at"),
            item.get("last_login"),
            item.get("last_logout"),
            item.get("created_by", "system"),
            int(item.get("is_deleted", False)),
            item.get("deleted_at"),
            item.get("deleted_by"),
            int(item.get("photo_skip_streak", 0) or 0),
            int(item.get("force_next_warden_check", 0) or 0),
            item.get("language", "en"),
        )

    def _department_to_values(self, item):
        return (
            item["department_id"],
            item["name"],
            int(item.get("sla_days", 3)),
            json.dumps(item.get("complaint_types", [])),
            item.get("coordinator_id"),
            item.get("coordinator_2_id"),
            int(item.get("active", True)),
            int(item.get("archived", False)),
            item.get("location_id"),
            item.get("description"),
        )

    def _location_to_values(self, item):
        policy = item.get("complaint_submission_policy") or item.get(
            "public_complaint_access", "everyone"
        )
        return (
            item["location_id"],
            item["name"],
            item.get("in_charge_id"),
            item.get("coordinator_id"),
            int(item.get("active", True)),
            int(item.get("archived", False)),
            item.get("location_type"),
            item.get("app_manager_id"),
            policy,
            policy,
        )

    def _complaint_to_values(self, item):
        return (
            item["complaint_id"],
            item["created_by"],
            item["creator_role"],
            item["location_id"],
            item["department_id"],
            item["complaint_type"],
            item["description"],
            item["status"],
            item.get("assigned_to"),
            item["created_at"],
            item["updated_at"],
            item.get("resolved_at"),
            item.get("verification_due_at"),
            int(item.get("reopen_count", 0)),
            int(item.get("auto_closed", False)),
            int(item.get("escalated", False)),
            int(item.get("admin_notified", False)),
            (
                item.get("resolution_notes")
                if item.get("resolution_notes") is not None
                else ""
            ),
            json.dumps(item.get("verification_reports", [])),
            json.dumps(item.get("history", [])),
            int(item.get("archived", False)),
            item.get("priority", "Medium"),
            item.get("category", item.get("complaint_type", "General")),
            item.get("visibility_type", "Private"),
            item.get("attachment_url"),
            item.get("title", ""),
            item.get("sla_deadline"),
            item.get("assigned_at"),
            item.get("started_at"),
            int(bool(item.get("auto_assigned", False))),
            item.get("blocked_reason"),
            item.get("blocked_until"),
            item.get("blocked_at"),
            int(item.get("sla_reminders_sent", 0)),
            int(item.get("escalation_level", 0)),
            int(item.get("warden_escalation_level", 0)),
            item.get("team_location_id"),
            item.get("team_department_id"),
            int(bool(item.get("is_urgent", False))),
            item.get("urgent_reason"),
            item.get("fixed_at"),
            item.get("fixed_by"),
            item.get("warden_verified_at"),
            item.get("warden_verified_by"),
            item.get("warden_verdict"),
            item.get("warden_notes"),
            item.get("student_stage_at"),
            item.get("closed_at"),
            item.get("closed_by"),
            int(bool(item.get("requires_warden_check", False))),
            int(bool(item.get("is_spot_check", False))),
            int(bool(item.get("auto_close_reminded", False))),
            item.get("admin_review_reason"),
            item.get("admin_decision"),
            item.get("admin_decided_by"),
            item.get("admin_decided_at"),
            int(bool(item.get("deletion_requested", False))),
            item.get("deletion_requested_by"),
            item.get("deletion_requested_name"),
            item.get("deletion_requested_role"),
            item.get("deletion_reason"),
            item.get("deletion_requested_at"),
            item.get("wrong_location_corrected_at"),
            int(item.get("wrong_location_corrections", 0) or 0),
            item.get("last_progress_code"),
            int(bool(item.get("photo_skipped", False))),
            item.get("photo_skip_reason"),
            item.get("reopen_notes"),
            item.get("resolution_proof_url"),
            int(bool(item.get("affected_upgraded", False))),
            item.get("exact_spot"),
            item.get("awaiting_assign_since"),
            item.get("assigned_by"),
            int(item.get("assign_escalation_level", 0) or 0),
            item.get("marked_by"),
            item.get("team_id"),
            item.get("returned_reason"),
            int(bool(item.get("assignee_on_leave_flag", False))),
            int(bool(item.get("assignee_removed_flag", False))),
            int(bool(item.get("is_emergency", False))),
            item.get("emergency_category"),
            item.get("reached"),
            item.get("reached_at"),
            item.get("acknowledged_by"),
            item.get("acknowledged_at"),
            item.get("emergency_outcome"),
            int(bool(item.get("emergency_realert_sent", False))),
            int(bool(item.get("is_deleted", False))),
            item.get("deleted_at"),
            item.get("deleted_by"),
            int(bool(item.get("cancellation_requested", False))),
            item.get("cancellation_requested_by"),
            item.get("cancellation_reason"),
            item.get("cancellation_requested_at"),
            item.get("cancellation_decided_by"),
            item.get("cancellation_decided_at"),
            item.get("cancellation_decision_note"),
            item.get("previous_status"),
        )

    def _row_to_user(self, row):
        return {
            "user_id": row["user_id"],
            "name": row["name"],
            "email": row["email"],
            "password": row["password"],
            "role": row["role"],
            "first_login": bool(row["first_login"]),
            "active": bool(row["active"]),
            "department_id": row["department_id"],
            "location_id": row["location_id"],
            "created_at": row["created_at"],
            "phone_number": row["phone_number"]
            if "phone_number" in row.keys()
            else None,
            "status": row["status"] if "status" in row.keys() else "Active",
            "profile_photo": row["profile_photo"]
            if "profile_photo" in row.keys()
            else None,
            "updated_at": row["updated_at"] if "updated_at" in row.keys() else None,
            "last_login": row["last_login"] if "last_login" in row.keys() else None,
            "last_logout": row["last_logout"] if "last_logout" in row.keys() else None,
            "created_by": row["created_by"] if "created_by" in row.keys() else "system",
            "is_deleted": bool(row["is_deleted"])
            if "is_deleted" in row.keys()
            else False,
            "deleted_at": row["deleted_at"] if "deleted_at" in row.keys() else None,
            "deleted_by": row["deleted_by"] if "deleted_by" in row.keys() else None,
            "photo_skip_streak": int(row["photo_skip_streak"])
            if "photo_skip_streak" in row.keys()
            and row["photo_skip_streak"] is not None
            else 0,
            "force_next_warden_check": int(row["force_next_warden_check"])
            if "force_next_warden_check" in row.keys()
            and row["force_next_warden_check"] is not None
            else 0,
            "language": row["language"]
            if "language" in row.keys() and row["language"]
            else "en",
        }

    def _row_to_department(self, row):
        return {
            "department_id": row["department_id"],
            "name": row["name"],
            "sla_days": row["sla_days"],
            "complaint_types": json.loads(row["complaint_types"]),
            "coordinator_id": row["coordinator_id"],
            "coordinator_2_id": row["coordinator_2_id"]
            if "coordinator_2_id" in row.keys()
            else None,
            "active": bool(row["active"]) if "active" in row.keys() else True,
            "archived": bool(row["archived"]) if "archived" in row.keys() else False,
            "location_id": row["location_id"] if "location_id" in row.keys() else None,
            "description": row["description"] if "description" in row.keys() else None,
        }

    def _row_to_location(self, row):
        return {
            "location_id": row["location_id"],
            "name": row["name"],
            "location_type": row["location_type"]
            if "location_type" in row.keys()
            else None,
            "in_charge_id": row["in_charge_id"],
            "coordinator_id": row["coordinator_id"]
            if "coordinator_id" in row.keys()
            else None,
            "app_manager_id": row["app_manager_id"]
            if "app_manager_id" in row.keys()
            else None,
            "active": bool(row["active"]) if "active" in row.keys() else True,
            "archived": bool(row["archived"]) if "archived" in row.keys() else False,
            "parent_id": row["parent_id"] if "parent_id" in row.keys() else None,
            "public_complaint_access": row["public_complaint_access"]
            if "public_complaint_access" in row.keys()
            else None,
            "complaint_submission_policy": row["complaint_submission_policy"]
            if "complaint_submission_policy" in row.keys()
            else (
                row["public_complaint_access"]
                if "public_complaint_access" in row.keys()
                else None
            ),
        }

    def _row_to_complaint(self, row):
        return {
            "complaint_id": row["complaint_id"],
            "created_by": row["created_by"],
            "creator_role": row["creator_role"],
            "location_id": row["location_id"],
            "department_id": row["department_id"],
            "complaint_type": row["complaint_type"],
            "description": row["description"],
            "status": row["status"],
            "assigned_to": row["assigned_to"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "resolved_at": row["resolved_at"],
            "verification_due_at": row["verification_due_at"],
            "reopen_count": row["reopen_count"],
            "auto_closed": bool(row["auto_closed"]),
            "escalated": bool(row["escalated"]),
            "admin_notified": bool(row["admin_notified"]),
            "resolution_notes": row["resolution_notes"],
            "verification_reports": json.loads(row["verification_reports"]),
            "history": json.loads(row["history"]),
            "archived": bool(row["archived"]) if "archived" in row.keys() else False,
            "priority": row["priority"] if "priority" in row.keys() else "Medium",
            "category": (
                row["category"]
                if ("category" in row.keys() and row["category"] is not None)
                else (
                    row["complaint_type"]
                    if "complaint_type" in row.keys()
                    else "General"
                )
            ),
            "visibility_type": (
                row["visibility_type"] if "visibility_type" in row.keys() else "Private"
            ),
            "attachment_url": (
                row["attachment_url"] if "attachment_url" in row.keys() else None
            ),
            "title": (
                row["title"]
                if ("title" in row.keys() and row["title"] is not None)
                else ""
            ),
            "sla_deadline": row["sla_deadline"]
            if "sla_deadline" in row.keys()
            else None,
            "assigned_at": row["assigned_at"] if "assigned_at" in row.keys() else None,
            "started_at": row["started_at"] if "started_at" in row.keys() else None,
            "auto_assigned": bool(row["auto_assigned"])
            if "auto_assigned" in row.keys() and row["auto_assigned"] is not None
            else False,
            "blocked_reason": row["blocked_reason"]
            if "blocked_reason" in row.keys()
            else None,
            "blocked_until": row["blocked_until"]
            if "blocked_until" in row.keys()
            else None,
            "blocked_at": row["blocked_at"] if "blocked_at" in row.keys() else None,
            "sla_reminders_sent": row["sla_reminders_sent"]
            if "sla_reminders_sent" in row.keys()
            and row["sla_reminders_sent"] is not None
            else 0,
            "escalation_level": row["escalation_level"]
            if "escalation_level" in row.keys() and row["escalation_level"] is not None
            else 0,
            "warden_escalation_level": row["warden_escalation_level"]
            if "warden_escalation_level" in row.keys()
            and row["warden_escalation_level"] is not None
            else 0,
            "team_location_id": row["team_location_id"]
            if "team_location_id" in row.keys()
            else None,
            "team_department_id": row["team_department_id"]
            if "team_department_id" in row.keys()
            else None,
            "is_urgent": bool(row["is_urgent"])
            if "is_urgent" in row.keys() and row["is_urgent"] is not None
            else False,
            "urgent_reason": row["urgent_reason"]
            if "urgent_reason" in row.keys()
            else None,
            "fixed_at": row["fixed_at"] if "fixed_at" in row.keys() else None,
            "fixed_by": row["fixed_by"] if "fixed_by" in row.keys() else None,
            "warden_verified_at": row["warden_verified_at"]
            if "warden_verified_at" in row.keys()
            else None,
            "warden_verified_by": row["warden_verified_by"]
            if "warden_verified_by" in row.keys()
            else None,
            "warden_verdict": row["warden_verdict"]
            if "warden_verdict" in row.keys()
            else None,
            "warden_notes": row["warden_notes"]
            if "warden_notes" in row.keys()
            else None,
            "student_stage_at": row["student_stage_at"]
            if "student_stage_at" in row.keys()
            else None,
            "closed_at": row["closed_at"] if "closed_at" in row.keys() else None,
            "closed_by": row["closed_by"] if "closed_by" in row.keys() else None,
            "requires_warden_check": bool(row["requires_warden_check"])
            if "requires_warden_check" in row.keys()
            and row["requires_warden_check"] is not None
            else False,
            "is_spot_check": bool(row["is_spot_check"])
            if "is_spot_check" in row.keys() and row["is_spot_check"] is not None
            else False,
            "auto_close_reminded": bool(row["auto_close_reminded"])
            if "auto_close_reminded" in row.keys()
            and row["auto_close_reminded"] is not None
            else False,
            "admin_review_reason": row["admin_review_reason"]
            if "admin_review_reason" in row.keys()
            else None,
            "admin_decision": row["admin_decision"]
            if "admin_decision" in row.keys()
            else None,
            "admin_decided_by": row["admin_decided_by"]
            if "admin_decided_by" in row.keys()
            else None,
            "admin_decided_at": row["admin_decided_at"]
            if "admin_decided_at" in row.keys()
            else None,
            "deletion_requested": bool(row["deletion_requested"])
            if "deletion_requested" in row.keys()
            and row["deletion_requested"] is not None
            else False,
            "deletion_requested_by": row["deletion_requested_by"]
            if "deletion_requested_by" in row.keys()
            else None,
            "deletion_requested_name": row["deletion_requested_name"]
            if "deletion_requested_name" in row.keys()
            else None,
            "deletion_requested_role": row["deletion_requested_role"]
            if "deletion_requested_role" in row.keys()
            else None,
            "deletion_reason": row["deletion_reason"]
            if "deletion_reason" in row.keys()
            else None,
            "deletion_requested_at": row["deletion_requested_at"]
            if "deletion_requested_at" in row.keys()
            else None,
            "wrong_location_corrected_at": row["wrong_location_corrected_at"]
            if "wrong_location_corrected_at" in row.keys()
            else None,
            "wrong_location_corrections": int(row["wrong_location_corrections"])
            if "wrong_location_corrections" in row.keys()
            and row["wrong_location_corrections"] is not None
            else 0,
            "last_progress_code": row["last_progress_code"]
            if "last_progress_code" in row.keys()
            else None,
            "photo_skipped": bool(row["photo_skipped"])
            if "photo_skipped" in row.keys() and row["photo_skipped"] is not None
            else False,
            "photo_skip_reason": row["photo_skip_reason"]
            if "photo_skip_reason" in row.keys()
            else None,
            "reopen_notes": row["reopen_notes"]
            if "reopen_notes" in row.keys()
            else None,
            "resolution_proof_url": row["resolution_proof_url"]
            if "resolution_proof_url" in row.keys()
            else None,
            "affected_upgraded": bool(row["affected_upgraded"])
            if "affected_upgraded" in row.keys()
            and row["affected_upgraded"] is not None
            else False,
            "exact_spot": row["exact_spot"] if "exact_spot" in row.keys() else None,
            "awaiting_assign_since": row["awaiting_assign_since"]
            if "awaiting_assign_since" in row.keys()
            else None,
            "assigned_by": row["assigned_by"] if "assigned_by" in row.keys() else None,
            "assign_escalation_level": row["assign_escalation_level"]
            if "assign_escalation_level" in row.keys()
            and row["assign_escalation_level"] is not None
            else 0,
            "marked_by": row["marked_by"] if "marked_by" in row.keys() else None,
            "team_id": row["team_id"] if "team_id" in row.keys() else None,
            "returned_reason": row["returned_reason"]
            if "returned_reason" in row.keys()
            else None,
            "assignee_on_leave_flag": bool(row["assignee_on_leave_flag"])
            if "assignee_on_leave_flag" in row.keys()
            and row["assignee_on_leave_flag"] is not None
            else False,
            "assignee_removed_flag": bool(row["assignee_removed_flag"])
            if "assignee_removed_flag" in row.keys()
            and row["assignee_removed_flag"] is not None
            else False,
            "is_emergency": bool(row["is_emergency"])
            if "is_emergency" in row.keys() and row["is_emergency"] is not None
            else False,
            "emergency_category": row["emergency_category"]
            if "emergency_category" in row.keys()
            else None,
            "reached": row["reached"] if "reached" in row.keys() else None,
            "reached_at": row["reached_at"] if "reached_at" in row.keys() else None,
            "acknowledged_by": row["acknowledged_by"]
            if "acknowledged_by" in row.keys()
            else None,
            "acknowledged_at": row["acknowledged_at"]
            if "acknowledged_at" in row.keys()
            else None,
            "emergency_outcome": row["emergency_outcome"]
            if "emergency_outcome" in row.keys()
            else None,
            "emergency_realert_sent": bool(row["emergency_realert_sent"])
            if "emergency_realert_sent" in row.keys()
            and row["emergency_realert_sent"] is not None
            else False,
            "is_deleted": bool(row["is_deleted"])
            if "is_deleted" in row.keys() and row["is_deleted"] is not None
            else False,
            "deleted_at": row["deleted_at"] if "deleted_at" in row.keys() else None,
            "deleted_by": row["deleted_by"] if "deleted_by" in row.keys() else None,
            "cancellation_requested": bool(row["cancellation_requested"])
            if "cancellation_requested" in row.keys()
            and row["cancellation_requested"] is not None
            else False,
            "cancellation_requested_by": row["cancellation_requested_by"]
            if "cancellation_requested_by" in row.keys()
            else None,
            "cancellation_reason": row["cancellation_reason"]
            if "cancellation_reason" in row.keys()
            else None,
            "cancellation_requested_at": row["cancellation_requested_at"]
            if "cancellation_requested_at" in row.keys()
            else None,
            "cancellation_decided_by": row["cancellation_decided_by"]
            if "cancellation_decided_by" in row.keys()
            else None,
            "cancellation_decided_at": row["cancellation_decided_at"]
            if "cancellation_decided_at" in row.keys()
            else None,
            "cancellation_decision_note": row["cancellation_decision_note"]
            if "cancellation_decision_note" in row.keys()
            else None,
            "previous_status": row["previous_status"]
            if "previous_status" in row.keys()
            else None,
        }

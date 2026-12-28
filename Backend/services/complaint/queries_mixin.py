from storage import db_engine
import logging
from datetime import timedelta

from core.constants import (
    AFFECTED_PRIORITY_THRESHOLD,
    get_sla_hours,
    normalize_priority,
)
from models.complaint import Complaint
from utils.helper import now, parse_date

logger = logging.getLogger(__name__)


class ComplaintQueriesMixin:
    def _load_complaints(self, exclude_deleted=False):
        if hasattr(self.repository, "get_all_complaints"):
            return [
                Complaint.from_dict(item)
                for item in self.repository.get_all_complaints(
                    exclude_deleted=exclude_deleted
                )
            ]
        return [
            Complaint.from_dict(item)
            for item in self.repository.load().get("complaints", [])
        ]

    def _save_complaints(self, complaints):
        self.repository.save(
            {"complaints": [complaint.to_dict() for complaint in complaints]}
        )

    def get_affected_students_counts(self):
        try:
            with self._db_conn() as conn:
                rows = conn.execute(
                    "SELECT complaint_id, COUNT(*) as count FROM affected_students GROUP BY complaint_id"
                ).fetchall()
                return {r["complaint_id"]: r["count"] for r in rows}
        except Exception:
            return {}

    def _enrich_sla(self, complaint, dept_cache=None):
        if dept_cache is not None:
            if complaint.department_id not in dept_cache:
                dept_cache[complaint.department_id] = self.auth_service.get_department(
                    complaint.department_id
                )
            dept = dept_cache[complaint.department_id]
        else:
            dept = self.auth_service.get_department(complaint.department_id)

        is_other = (
            complaint.location_id == "LOC_OTHER"
            or complaint.department_id
            in ("DEPT_OTHER", "DEPT_OTHER_GENERAL", "DEPT_HOSTEL_OTHER")
            or (dept and (dept.name or "").lower() in ("other", "other / not sure"))
        )
        if is_other or not dept:
            complaint.due_date = None
            complaint.sla_status = "Under Review" if is_other else "🟢 On Time"
            return

        created_dt = parse_date(complaint.created_at)
        if not created_dt:
            complaint.due_date = None
            complaint.sla_status = "🟢 On Time"
            return

        due_dt = created_dt + timedelta(days=dept.sla_days)
        complaint.due_date = due_dt.strftime("%Y-%m-%d %H:%M:%S")

        current_time = now()
        if (
            complaint.status in (Complaint.CLOSED, Complaint.AUTO_CLOSED)
            or complaint.resolved_at
        ):
            end_dt = parse_date(complaint.resolved_at or complaint.updated_at)
            if end_dt and end_dt <= due_dt:
                complaint.sla_status = "🟢 On Time"
            else:
                complaint.sla_status = "🔴 Overdue"
        else:
            if current_time > due_dt:
                complaint.sla_status = "🔴 Overdue"
            elif current_time.date() == due_dt.date():
                complaint.sla_status = "🟡 Due Today"
            else:
                complaint.sla_status = "🟢 On Time"

    def list_all(self, include_archived=False):
        complaints = self._load_complaints(exclude_deleted=True)
        dept_cache = {}
        for c in complaints:
            self._enrich_sla(c, dept_cache)
        if not include_archived:
            return [
                c
                for c in complaints
                if not c.archived and not getattr(c, "is_deleted", False)
            ]
        return [c for c in complaints if not getattr(c, "is_deleted", False)]

    def get_complaint(self, complaint_id, include_archived=False):
        raw = self.repository.get_complaint(complaint_id)
        if not raw:
            return None
        c = Complaint.from_dict(raw)
        self._enrich_sla(c)
        if not include_archived and c.archived:
            return None
        return c

    def save_complaint(self, complaint):
        self.repository.save_single_complaint(complaint.to_dict())

    def complaints_for_student(self, student_id):
        return [
            item
            for item in self.list_all(include_archived=True)
            if item.created_by == student_id
        ]

    def complaints_for_department(self, department_id):
        return [
            item
            for item in self.list_all(include_archived=True)
            if item.department_id == department_id
        ]

    def complaints_for_location(self, location_id):
        return [
            item
            for item in self.list_all(include_archived=True)
            if item.location_id == location_id
        ]

    def unassigned_complaints(self):
        return [
            item
            for item in self.list_all(include_archived=True)
            if not item.assigned_to
        ]

    def delete_complaint(self, complaint_id):
        # 1. Clean up notifications referencing this complaint
        self.notification_service.delete_complaint_notifications(complaint_id)
        # 2. Clear affected student records
        self.clear_affected_records(complaint_id)
        # 3. SQLite transaction to delete complaint
        with self.repository._connect() as connection:
            connection.execute("BEGIN TRANSACTION")
            try:
                connection.execute(
                    "DELETE FROM complaints WHERE complaint_id = ?", (complaint_id,)
                )
                connection.execute("COMMIT")
            except Exception as e:
                connection.execute("ROLLBACK")
                raise e

    def _db_conn(self):
        import sqlite3

        conn = db_engine.connect(self.repository.path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_affected_count(self, complaint_id):
        with self._db_conn() as conn:
            row = conn.execute(
                "SELECT COUNT(*) as count FROM affected_students WHERE complaint_id = ?",
                (complaint_id,),
            ).fetchone()
            return row["count"] if row else 0

    def is_student_affected(self, complaint_id, student_id):
        with self._db_conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM affected_students WHERE complaint_id = ? AND student_id = ?",
                (complaint_id, student_id),
            ).fetchone()
            return row is not None

    def get_duplicate_complaints(self, location_id, department_id, issue_id=None):
        active_complaints = [
            c
            for c in self.list_all(include_archived=False)
            if c.location_id == location_id
            and c.department_id == department_id
            and c.status not in (Complaint.CLOSED, Complaint.AUTO_CLOSED)
        ]
        if issue_id:
            active_complaints = [
                c
                for c in active_complaints
                if getattr(c, "issue_id", None) == issue_id or c.category == issue_id
            ]

        result = []
        for c in active_complaints:
            d = c.to_dict()
            d["affected_count"] = self.get_affected_count(c.complaint_id)
            result.append(d)
        return result

    def add_affected_student(self, complaint_id, student_id, room_note=None):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")
        if complaint.status in (Complaint.CLOSED, Complaint.AUTO_CLOSED):
            raise ValueError("Complaint is closed.")

        if self.is_student_affected(complaint_id, student_id):
            raise ValueError(
                "You have already marked yourself as affected by this issue."
            )

        with self._db_conn() as conn:
            conn.execute(
                "INSERT INTO affected_students (complaint_id, student_id) VALUES (?, ?)",
                (complaint_id, student_id),
            )

        note_str = f" ({room_note})" if room_note else ""
        complaint.add_history(
            f"Student {student_id} marked themselves as affected{note_str}."
        )

        new_count = self.get_affected_count(complaint_id)
        if new_count >= AFFECTED_PRIORITY_THRESHOLD:
            priority_ladder = {"Low": "Medium", "Medium": "High", "High": "Critical"}
            current_p = normalize_priority(complaint.priority)
            if current_p in priority_ladder and not getattr(
                complaint, "affected_upgraded", False
            ):
                next_p = priority_ladder[current_p]
                complaint.priority = next_p
                complaint.affected_upgraded = True
                created_dt = parse_date(complaint.created_at) or now()
                sla_hrs = get_sla_hours(next_p, category=complaint.category)
                complaint.sla_deadline = (
                    created_dt + timedelta(hours=sla_hrs)
                ).isoformat()
                complaint.add_history(
                    f"Priority automatically raised from {current_p} to {next_p} due to {new_count} affected students reaching threshold ({AFFECTED_PRIORITY_THRESHOLD})."
                )

                loc = self.auth_service.get_location(complaint.location_id)
                warden_id = getattr(loc, "in_charge_id", None)
                if warden_id:
                    self.notification_service.notify(
                        warden_id,
                        f"Complaint {complaint_id} priority raised to {next_p} due to {new_count} affected students.",
                        complaint_id=complaint_id,
                        title="Complaint Priority Raised",
                    )

        self.save_complaint(complaint)
        return complaint

    def remove_affected_student(self, complaint_id, student_id):
        complaint = self.get_complaint(complaint_id)
        if not complaint:
            raise ValueError("Complaint not found.")
        with self._db_conn() as conn:
            conn.execute(
                "DELETE FROM affected_students WHERE complaint_id = ? AND student_id = ?",
                (complaint_id, student_id),
            )
        complaint.add_history(f"Student {student_id} removed themselves as affected.")
        self.save_complaint(complaint)
        return complaint

    def get_affected_student_ids(self, complaint_id):
        with self._db_conn() as conn:
            rows = conn.execute(
                "SELECT student_id FROM affected_students WHERE complaint_id = ?",
                (complaint_id,),
            ).fetchall()
            return [r["student_id"] for r in rows]

    def clear_affected_records(self, complaint_id):
        with self._db_conn() as conn:
            conn.execute(
                "DELETE FROM affected_students WHERE complaint_id = ?", (complaint_id,)
            )

    def get_active_app_manager(self):
        """Returns the user_id of the first active App Manager, or a fallback."""
        with self._db_conn() as conn:
            row = conn.execute(
                "SELECT user_id FROM users WHERE role = 'app_manager' AND active = 1 LIMIT 1"
            ).fetchone()
            return row["user_id"] if row else "USR_APP_MANAGER"

    def is_coordinator_in_scope(self, user, complaint) -> bool:
        """Verify whether a user has authority over a complaint based on role, location, and department."""
        if not user or not complaint:
            return False
        role = (getattr(user, "role", "") or "").lower()
        if role in ("administrator", "app_manager"):
            if role == "administrator":
                return True
            # App manager covers assigned locations
            return self.auth_service.is_app_manager_assigned(
                user.user_id, complaint.location_id
            )

        if role in ("coordinator", "employee"):
            # 1. Directly assigned
            if complaint.assigned_to == user.user_id:
                return True
            # 2. Campus-wide Department Coordinator 1 or Coordinator 2
            dept = self.auth_service.get_department(complaint.department_id)
            if dept:
                if getattr(dept, "coordinator_id", None) == user.user_id:
                    return True
                if getattr(dept, "coordinator_2_id", None) == user.user_id:
                    return True
            # 3. Member/lead of the complaint's team
            if getattr(complaint, "team_id", None) and hasattr(self, "team_service"):
                team = self.team_service.get_team(complaint.team_id)
                if team:
                    if user.user_id in (
                        team.get("coordinator_id"),
                        team.get("backup_coordinator_id"),
                    ):
                        return True
                    if self.team_service.is_user_in_team(team["team_id"], user.user_id):
                        return True
            # 4. Team mapped to location & department
            if hasattr(self, "team_service"):
                loc_dept_team = self.team_service.get_team_for_location_department(
                    complaint.location_id, complaint.department_id
                )
                if loc_dept_team:
                    if user.user_id in (
                        loc_dept_team.get("coordinator_id"),
                        loc_dept_team.get("backup_coordinator_id"),
                    ):
                        return True
                    if self.team_service.is_user_in_team(
                        loc_dept_team["team_id"], user.user_id
                    ):
                        return True
            # 5. Coordinator assignment for location & department
            assignments = (
                self.auth_service.list_coordinator_assignments(
                    coordinator_id=user.user_id
                )
                or []
            )
            loc = self.auth_service.get_location(complaint.location_id)
            c_loc_id = loc.location_id if loc else complaint.location_id
            c_loc_type = getattr(loc, "location_type", None) or (
                loc.infer_location_type(loc.name) if loc else complaint.location_id
            )
            c_dept_id = dept.department_id if dept else complaint.department_id

            for asgn in assignments:
                a_loc = asgn.get("location_id")
                a_dept = asgn.get("department_id")
                loc_match = (
                    a_loc in ("ALL", None)
                    or a_loc == c_loc_id
                    or a_loc == c_loc_type
                    or (loc and a_loc.lower() == loc.name.lower())
                )
                dept_match = (
                    a_dept in ("ALL", None)
                    or a_dept == c_dept_id
                    or (dept and a_dept.lower() == dept.name.lower())
                )
                if loc_match and dept_match:
                    return True

        return False

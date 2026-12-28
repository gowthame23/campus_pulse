import json
from datetime import timedelta

from core.constants import (
    get_sla_hours,
)
from utils.helper import generate_id, now, now_string
from utils.logger import get_logger

logger = get_logger(__name__)


class EmergencyCallFlowMixin:
    def get_call_list(self, user, category_id_or_name: str, location_id: str = None):
        """Generates sorted, deduplicated, day/night filtered emergency call list."""
        # Resolve student location
        loc_id = location_id or getattr(user, "location_id", None)
        if (
            not loc_id
            and self.auth_service
            and hasattr(self.auth_service, "get_student_profile")
        ):
            prof = self.auth_service.get_student_profile(user.user_id)
            if prof:
                loc_id = prof.get("location_id")
        loc_obj = (
            self.auth_service.get_location(loc_id)
            if (loc_id and self.auth_service)
            else None
        )

        # 1. Campus Security
        sec_name = "Campus Security"
        sec_phone = "+91 98765 43210"
        if self.config_service:
            try:
                sec_name = (
                    self.config_service.get_value("campus_security_name") or sec_name
                )
                sec_phone = (
                    self.config_service.get_value("campus_security_phone") or sec_phone
                )
            except Exception:
                pass
        security_row = {
            "name": sec_name,
            "role": "Security Desk",
            "phone": sec_phone,
            "is_security": True,
        }

        # 2. Your Warden
        warden_row = None
        if loc_obj and getattr(loc_obj, "in_charge_id", None) and self.auth_service:
            warden_user = self.auth_service.get_user(loc_obj.in_charge_id)
            if warden_user:
                w_phone = getattr(warden_user, "phone_number", None) or getattr(
                    warden_user, "phone", ""
                )
                if w_phone:
                    warden_row = {
                        "name": warden_user.name,
                        "role": f"Your Warden – {loc_obj.name}",
                        "phone": w_phone,
                        "user_id": warden_user.user_id,
                    }

        # 3. App Manager (final fallback).
        # Priority:
        #   a. Location's assigned App Manager
        #   b. System setting "app_manager_phone"
        #   c. First active App Manager user with a phone number
        am_row = None
        am_phone, am_name = "", "App Manager"
        if loc_obj and getattr(loc_obj, "app_manager_id", None) and self.auth_service:
            try:
                am_user = self.auth_service.get_user(loc_obj.app_manager_id)
                if am_user:
                    ph = getattr(am_user, "phone_number", None) or getattr(
                        am_user, "phone", ""
                    )
                    if ph:
                        am_phone, am_name = ph, am_user.name
            except Exception as e:
                logger.warning(f"Location App Manager lookup failed: {e}")

        if not am_phone and self.config_service:
            try:
                if hasattr(self.config_service, "get_setting"):
                    am_phone = (
                        self.config_service.get_setting("app_manager_phone") or ""
                    )
                elif hasattr(self.config_service, "get_value"):
                    am_phone = self.config_service.get_value("app_manager_phone") or ""
            except Exception:
                pass
        if not am_phone and self.auth_service:
            try:
                for u in self.auth_service.list_users():
                    if (getattr(u, "role", "") or "").lower() == "app_manager":
                        ph = getattr(u, "phone_number", None) or getattr(u, "phone", "")
                        if ph:
                            am_phone, am_name = ph, u.name
                            break
            except Exception as e:
                logger.warning(f"App Manager lookup failed: {e}")
        if am_phone:
            am_row = {
                "name": am_name,
                "role": "App Manager",
                "phone": am_phone,
                "is_app_manager": True,
            }

        # Fixed call chain for every emergency category: Security -> Warden -> App Manager.
        # Coordinators and department contacts are intentionally NOT listed.
        # stage 1 (Security + Warden) is shown immediately; stage 2 (App Manager) is only
        # revealed by the client after both stage-1 contacts did not respond.
        # There is no automatic escalation: the caller decides when to move to the next contact.
        chain = []
        if security_row and security_row.get("phone"):
            chain.append({**security_row, "stage": 1})
        if warden_row:
            chain.append({**warden_row, "stage": 1})
        if am_row:
            chain.append({**am_row, "stage": 2})

        deduped = []
        seen_phones = set()
        for item in chain:
            clean_phone = item["phone"].replace(" ", "").replace("-", "").lower()
            if clean_phone not in seen_phones:
                seen_phones.add(clean_phone)
                deduped.append(item)

        return deduped

    def create_emergency(self, user, category_id_or_name: str, location_id: str = None):
        """Auto-creates Critical emergency complaint immediately upon category selection."""
        # Check lockout
        status = self.get_student_status(user.user_id)
        if status["is_locked"]:
            raise PermissionError(
                f"Emergency shortcut paused until {status['locked_until']}"
            )

        category = self.get_category(category_id_or_name)
        cat_name = category["name"] if category else category_id_or_name
        dept_id = category.get("department_id") if category else None

        # Resolve student location
        loc_id = location_id or getattr(user, "location_id", None)
        if (
            not loc_id
            and self.auth_service
            and hasattr(self.auth_service, "get_student_profile")
        ):
            prof = self.auth_service.get_student_profile(user.user_id)
            if prof:
                loc_id = prof.get("location_id")
        if not loc_id and self.auth_service:
            locs = self.auth_service.list_locations()
            if locs:
                loc_id = locs[0].location_id

        loc_obj = (
            self.auth_service.get_location(loc_id)
            if (loc_id and self.auth_service)
            else None
        )
        loc_name = loc_obj.name if loc_obj else "Campus"

        # Check frequent submissions (> 2 in 24 hours -> alert warden)
        warden_id = getattr(loc_obj, "in_charge_id", None) if loc_obj else None
        with self._connect() as conn:
            cnt_24h = conn.execute(
                """
                SELECT COUNT(*) FROM complaints
                WHERE created_by = ? AND is_emergency = 1
                  AND datetime(created_at) >= datetime('now', '-24 hours')
                """,
                (user.user_id,),
            ).fetchone()[0]

            if cnt_24h >= 2 and warden_id and self.notification_service:
                self.notification_service.notify(
                    warden_id,
                    f"Student {user.name} has submitted {cnt_24h + 1} emergencies in the last 24 hours.",
                    title="⚠️ Multiple Emergency Reports",
                    notification_type="alert",
                )

        # Auto-create complaint
        cid = generate_id("CMP")
        now_ts = now_string()
        now_dt = now()
        sla_hours = get_sla_hours("Critical", category=cat_name)
        sla_deadline = (now_dt + timedelta(hours=sla_hours)).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        # Resolve department if missing
        if not dept_id:
            dept_id = "DEPT_OTHER"

        # Team routing
        team = None
        acting_coord = None
        if self.team_service:
            team = self.team_service.get_team_for_location_department(loc_id, dept_id)
            if team:
                acting_coord = self.team_service.get_acting_coordinator(team)

        team_id = team["team_id"] if team else None

        # Build complaint dict
        initial_history = [
            {
                "at": now_ts,
                "message": f"🚨 Emergency complaint created by {user.name}.",
            },
        ]
        if team:
            initial_history.append(
                {"at": now_ts, "message": f"Routed to team '{team['name']}'."}
            )

        complaint_dict = {
            "complaint_id": cid,
            "created_by": user.user_id,
            "creator_role": user.role,
            "location_id": loc_id,
            "department_id": dept_id,
            "complaint_type": "Emergency",
            "description": f"Emergency: {cat_name}",
            "status": "Submitted",
            "assigned_to": None,
            "created_at": now_ts,
            "updated_at": now_ts,
            "resolved_at": None,
            "verification_due_at": None,
            "reopen_count": 0,
            "auto_closed": False,
            "escalated": False,
            "admin_notified": False,
            "resolution_notes": "",
            "verification_reports": [],
            "history": initial_history,
            "archived": False,
            "priority": "Critical",
            "category": cat_name,
            "visibility_type": "Private",
            "title": f"🚨 Emergency: {cat_name}",
            "sla_deadline": sla_deadline,
            "assigned_at": None,
            "started_at": None,
            "auto_assigned": False,
            "is_urgent": True,
            "urgent_reason": "Emergency report",
            "awaiting_assign_since": now_ts,
            "team_id": team_id,
            "is_emergency": True,
            "emergency_category": cat_name,
            "reached": None,
            "reached_at": None,
            "acknowledged_by": None,
            "acknowledged_at": None,
            "emergency_outcome": None,
            "emergency_realert_sent": False,
        }

        # Save to database
        if self.complaint_service:
            from models.complaint import Complaint

            c_model = Complaint.from_dict(complaint_dict)
            self.complaint_service.save_complaint(c_model)
        else:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO complaints (
                        complaint_id, created_by, creator_role, location_id, department_id,
                        complaint_type, description, status, created_at, updated_at,
                        priority, category, visibility_type, title, sla_deadline, is_urgent,
                        awaiting_assign_since, team_id, is_emergency, emergency_category,
                        history, verification_reports, resolution_notes
                    ) VALUES (
                        ?, ?, ?, ?, ?, ?, ?, 'Submitted', ?, ?, 'Critical', ?, 'Private', ?, ?, 1,
                        ?, ?, 1, ?, ?, '[]', ''
                    )
                    """,
                    (
                        cid,
                        user.user_id,
                        user.role,
                        loc_id,
                        dept_id,
                        "Emergency",
                        f"Emergency: {cat_name}",
                        now_ts,
                        now_ts,
                        cat_name,
                        f"🚨 Emergency: {cat_name}",
                        sla_deadline,
                        now_ts,
                        team_id,
                        cat_name,
                        json.dumps(initial_history),
                    ),
                )
                conn.commit()

        # Send urgent alerts (push + in-app)
        alert_msg = f"🚨 EMERGENCY: {cat_name} at {loc_name} — reported by {user.name}"
        alerted_users = set()

        # 1. Acting coordinator
        if acting_coord:
            alerted_users.add(acting_coord.user_id)

        # 2. Department emergency contacts who are registered app users
        with self._connect() as conn:
            cnt_rows = conn.execute(
                "SELECT user_id FROM emergency_contacts WHERE department_id = ? AND active = 1 AND user_id IS NOT NULL",
                (dept_id,),
            ).fetchall()
            for r in cnt_rows:
                if r["user_id"]:
                    alerted_users.add(r["user_id"])

        # 3. Location Warden
        if warden_id:
            alerted_users.add(warden_id)

        # 4. App Managers
        if self.auth_service:
            for u in self.auth_service.list_users():
                if (getattr(u, "role", "") or "").lower() == "app_manager":
                    alerted_users.add(u.user_id)

        # Dispatch notifications
        if self.notification_service:
            for uid in alerted_users:
                try:
                    self.notification_service.publish(
                        receiver_id=uid,
                        title="🚨 URGENT EMERGENCY",
                        message=alert_msg,
                        module="Complaint",
                        notification_type="alert",
                        reference_type="Complaint",
                        reference_id=cid,
                        priority="Critical",
                    )
                except Exception as err:
                    logger.warning(f"Failed to alert {uid} of emergency: {err}")

        return complaint_dict

import json
from datetime import timedelta

from core.constants import (
    CATEGORY_PRIORITY_MAP,
    EMERGENCY_OUTCOME_MISTAKE,
    EMERGENCY_OUTCOME_MISUSE,
    EMERGENCY_OUTCOME_REAL,
    EMERGENCY_STRIKE_LOCKOUT_DAYS,
    get_sla_hours,
    normalize_priority,
)
from utils.helper import generate_id, now, now_string, parse_date
from utils.logger import get_logger

logger = get_logger(__name__)


class EmergencyOutcomeMixin:
    def record_reached(self, complaint_id: str, reached: bool, user):
        """Records whether caller reached someone. If 'No answer', immediately re-alerts."""
        now_ts = now_string()
        reached_val = 1 if reached else 0
        reached_at_val = now_ts if reached else None

        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM complaints WHERE complaint_id = ?", (complaint_id,)
            ).fetchone()
            if not row:
                raise ValueError(f"Complaint {complaint_id} not found")
            c = dict(row)

            # Update history
            hist = []
            try:
                hist = json.loads(c.get("history") or "[]")
            except Exception:
                pass
            note = (
                "Caller reported: Reached staff directly."
                if reached
                else "Caller reported: No answer on emergency call!"
            )
            hist.append({"at": now_ts, "message": note})

            conn.execute(
                """
                UPDATE complaints
                SET reached = ?, reached_at = ?, history = ?, updated_at = ?
                WHERE complaint_id = ?
                """,
                (reached_val, reached_at_val, json.dumps(hist), now_ts, complaint_id),
            )
            conn.commit()

        # If not reached ("No answer"), immediately re-alert staff
        if not reached and self.notification_service:
            cat_name = c.get("emergency_category") or "Emergency"
            loc_id = c.get("location_id")
            loc_obj = (
                self.auth_service.get_location(loc_id)
                if (loc_id and self.auth_service)
                else None
            )
            loc_name = loc_obj.name if loc_obj else "Campus"
            realert_msg = f"🚨 EMERGENCY UNANSWERED: {cat_name} at {loc_name} — caller reported No Answer! Immediate response required."

            # Find recipients
            recipients = set()
            if loc_obj and getattr(loc_obj, "in_charge_id", None):
                recipients.add(loc_obj.in_charge_id)
            if self.auth_service:
                for u in self.auth_service.list_users():
                    if (getattr(u, "role", "") or "").lower() == "app_manager":
                        recipients.add(u.user_id)

            for uid in recipients:
                try:
                    self.notification_service.publish(
                        receiver_id=uid,
                        title="🚨 EMERGENCY UNANSWERED",
                        message=realert_msg,
                        module="Complaint",
                        notification_type="alert",
                        reference_type="Complaint",
                        reference_id=complaint_id,
                        priority="Critical",
                    )
                except Exception as e:
                    logger.warning(f"Failed to re-alert {uid}: {e}")

        return {"complaint_id": complaint_id, "reached": reached}

    def acknowledge_emergency(self, complaint_id: str, user):
        """Staff member clicks 'I'm on it'."""
        now_ts = now_string()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM complaints WHERE complaint_id = ?", (complaint_id,)
            ).fetchone()
            if not row:
                raise ValueError(f"Complaint {complaint_id} not found")
            c = dict(row)

            hist = []
            try:
                hist = json.loads(c.get("history") or "[]")
            except Exception:
                pass
            time_part = now_ts[11:16]
            hist.append(
                {"at": now_ts, "message": f"{user.name} is on it at {time_part}."}
            )

            conn.execute(
                """
                UPDATE complaints
                SET acknowledged_by = ?, acknowledged_at = ?, history = ?, updated_at = ?
                WHERE complaint_id = ?
                """,
                (user.user_id, now_ts, json.dumps(hist), now_ts, complaint_id),
            )
            conn.commit()

        # Notify student (submitter)
        if self.notification_service and c.get("created_by"):
            try:
                self.notification_service.notify(
                    c["created_by"],
                    f"{user.name} is on it for your emergency.",
                    complaint_id=complaint_id,
                    title="Staff is on it",
                    notification_type="info",
                )
            except Exception as e:
                logger.warning(f"Failed to notify student: {e}")

        return {
            "complaint_id": complaint_id,
            "acknowledged_by": user.user_id,
            "acknowledged_by_name": user.name,
            "acknowledged_at": now_ts,
        }

    def mark_outcome(self, complaint_id: str, outcome: str, user):
        """Warden or Coordinator marks outcome ('real', 'mistake', 'misuse')."""
        valid_outcomes = (
            EMERGENCY_OUTCOME_REAL,
            EMERGENCY_OUTCOME_MISTAKE,
            EMERGENCY_OUTCOME_MISUSE,
        )
        clean_outcome = str(outcome).strip().lower()
        if clean_outcome not in valid_outcomes:
            raise ValueError(
                f"Invalid outcome '{outcome}'. Must be one of {valid_outcomes}."
            )

        now_ts = now_string()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM complaints WHERE complaint_id = ?", (complaint_id,)
            ).fetchone()
            if not row:
                raise ValueError(f"Complaint {complaint_id} not found")
            c = dict(row)

            student_id = c["created_by"]
            hist = []
            try:
                hist = json.loads(c.get("history") or "[]")
            except Exception:
                pass
            outcome_label = (
                "Real emergency"
                if clean_outcome == "real"
                else ("Genuine mistake" if clean_outcome == "mistake" else "Misuse")
            )
            hist.append(
                {
                    "at": now_ts,
                    "message": f"Emergency outcome marked as '{outcome_label}' by {user.name}.",
                }
            )

            if clean_outcome == EMERGENCY_OUTCOME_MISUSE:
                # Misuse -> is_emergency cleared (0), priority reset to normal priority, deadline recalculated
                cat_key = (
                    (c.get("emergency_category") or c.get("category") or "")
                    .strip()
                    .lower()
                )
                normal_priority = CATEGORY_PRIORITY_MAP.get(cat_key, "Medium")
                normal_priority = normalize_priority(normal_priority)

                created_dt = parse_date(c["created_at"]) or now()
                sla_hours = get_sla_hours(normal_priority, category=cat_key)
                new_deadline = (created_dt + timedelta(hours=sla_hours)).strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

                conn.execute(
                    """
                    UPDATE complaints
                    SET emergency_outcome = ?, is_emergency = 0, priority = ?, sla_deadline = ?,
                        history = ?, updated_at = ?
                    WHERE complaint_id = ?
                    """,
                    (
                        clean_outcome,
                        normal_priority,
                        new_deadline,
                        json.dumps(hist),
                        now_ts,
                        complaint_id,
                    ),
                )

                # Record misuse strike
                sid = generate_id("STRK")
                conn.execute(
                    """
                    INSERT INTO emergency_strikes (strike_id, user_id, complaint_id, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (sid, student_id, complaint_id, now_ts),
                )

                # Count strikes in last 90 days
                cnt_strikes = conn.execute(
                    """
                    SELECT COUNT(*) FROM emergency_strikes
                    WHERE user_id = ? AND datetime(created_at) >= datetime('now', '-90 days')
                    """,
                    (student_id,),
                ).fetchone()[0]
            else:
                # "real" or "mistake"
                conn.execute(
                    """
                    UPDATE complaints
                    SET emergency_outcome = ?, history = ?, updated_at = ?
                    WHERE complaint_id = ?
                    """,
                    (clean_outcome, json.dumps(hist), now_ts, complaint_id),
                )
            conn.commit()

        # Send notifications after database transaction has committed
        if clean_outcome == EMERGENCY_OUTCOME_MISUSE and self.notification_service:
            if cnt_strikes == 1:
                self.notification_service.notify(
                    student_id,
                    "Warning: You received a strike for reporting an emergency that was marked as Misuse.",
                    complaint_id=complaint_id,
                    title="⚠️ Emergency Misuse Warning",
                    notification_type="alert",
                )
            elif cnt_strikes == 2:
                self.notification_service.notify(
                    student_id,
                    "Warning: You received a 2nd strike for emergency misuse.",
                    complaint_id=complaint_id,
                    title="⚠️ Emergency Misuse 2nd Strike",
                    notification_type="alert",
                )
                loc_id = c.get("location_id")
                loc_obj = (
                    self.auth_service.get_location(loc_id)
                    if (loc_id and self.auth_service)
                    else None
                )
                if loc_obj and getattr(loc_obj, "in_charge_id", None):
                    self.notification_service.notify(
                        loc_obj.in_charge_id,
                        f"Student {student_id} received a 2nd emergency misuse strike.",
                        complaint_id=complaint_id,
                        title="Student Misuse Strike Alert",
                        notification_type="alert",
                    )
            elif cnt_strikes >= 3:
                pause_date = (
                    now() + timedelta(days=EMERGENCY_STRIKE_LOCKOUT_DAYS)
                ).strftime("%Y-%m-%d")
                self.notification_service.notify(
                    student_id,
                    f"Emergency shortcut paused until {pause_date} due to 3 misuse strikes within 90 days.",
                    complaint_id=complaint_id,
                    title="🚨 Emergency Shortcut Paused",
                    notification_type="alert",
                )

        return {"complaint_id": complaint_id, "outcome": clean_outcome}

    def get_stats(self):
        """Returns emergency statistics per location and per team."""
        with self._connect() as conn:
            # 1. Location stats
            loc_rows = conn.execute(
                """
                SELECT
                    location_id,
                    COUNT(*) as total_emergencies,
                    SUM(CASE WHEN reached = 1 THEN 1 ELSE 0 END) as reached_count,
                    SUM(CASE WHEN emergency_outcome = 'real' THEN 1 ELSE 0 END) as real_count,
                    SUM(CASE WHEN emergency_outcome = 'mistake' THEN 1 ELSE 0 END) as mistake_count,
                    SUM(CASE WHEN emergency_outcome = 'misuse' THEN 1 ELSE 0 END) as misuse_count
                FROM complaints
                WHERE is_emergency = 1 OR emergency_outcome IS NOT NULL
                GROUP BY location_id
                """
            ).fetchall()

            location_stats = []
            for r in loc_rows:
                loc_dict = dict(r)
                lid = loc_dict["location_id"]
                loc_obj = (
                    self.auth_service.get_location(lid) if self.auth_service else None
                )
                loc_dict["location_name"] = loc_obj.name if loc_obj else lid

                # Calculate avg time to acknowledge
                ack_rows = conn.execute(
                    """
                    SELECT created_at, acknowledged_at
                    FROM complaints
                    WHERE location_id = ? AND (is_emergency = 1 OR emergency_outcome IS NOT NULL) AND acknowledged_at IS NOT NULL
                    """,
                    (lid,),
                ).fetchall()
                durations = []
                for ar in ack_rows:
                    c_dt = parse_date(ar["created_at"])
                    a_dt = parse_date(ar["acknowledged_at"])
                    if c_dt and a_dt:
                        diff_sec = (a_dt - c_dt).total_seconds()
                        if diff_sec >= 0:
                            durations.append(diff_sec)
                avg_ack = (
                    round(sum(durations) / len(durations) / 60, 1)
                    if durations
                    else None
                )
                loc_dict["avg_acknowledge_minutes"] = avg_ack

                total = loc_dict["total_emergencies"] or 1
                loc_dict["reached_percentage"] = round(
                    (loc_dict["reached_count"] / total) * 100, 1
                )
                location_stats.append(loc_dict)

            # 2. Team stats
            team_rows = conn.execute(
                """
                SELECT
                    team_id,
                    COUNT(*) as total_emergencies,
                    SUM(CASE WHEN reached = 1 THEN 1 ELSE 0 END) as reached_count,
                    SUM(CASE WHEN emergency_outcome = 'real' THEN 1 ELSE 0 END) as real_count,
                    SUM(CASE WHEN emergency_outcome = 'mistake' THEN 1 ELSE 0 END) as mistake_count,
                    SUM(CASE WHEN emergency_outcome = 'misuse' THEN 1 ELSE 0 END) as misuse_count
                FROM complaints
                WHERE (is_emergency = 1 OR emergency_outcome IS NOT NULL) AND team_id IS NOT NULL
                GROUP BY team_id
                """
            ).fetchall()

            team_stats = []
            for r in team_rows:
                td = dict(r)
                tid = td["team_id"]
                team = self.team_service.get_team(tid) if self.team_service else None
                td["team_name"] = team["name"] if team else tid

                ack_rows = conn.execute(
                    """
                    SELECT created_at, acknowledged_at
                    FROM complaints
                    WHERE team_id = ? AND (is_emergency = 1 OR emergency_outcome IS NOT NULL) AND acknowledged_at IS NOT NULL
                    """,
                    (tid,),
                ).fetchall()
                durations = []
                for ar in ack_rows:
                    c_dt = parse_date(ar["created_at"])
                    a_dt = parse_date(ar["acknowledged_at"])
                    if c_dt and a_dt:
                        diff_sec = (a_dt - c_dt).total_seconds()
                        if diff_sec >= 0:
                            durations.append(diff_sec)
                avg_ack = (
                    round(sum(durations) / len(durations) / 60, 1)
                    if durations
                    else None
                )
                td["avg_acknowledge_minutes"] = avg_ack

                total = td["total_emergencies"] or 1
                td["reached_percentage"] = round((td["reached_count"] / total) * 100, 1)
                team_stats.append(td)

            return {
                "by_location": location_stats,
                "by_team": team_stats,
            }

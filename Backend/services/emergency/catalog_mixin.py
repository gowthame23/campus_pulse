import sqlite3
from storage import db_engine
from datetime import timedelta

from core.constants import (
    EMERGENCY_STRIKE_LOCKOUT_DAYS,
    EMERGENCY_STRIKE_THRESHOLD,
)
from utils.helper import generate_id, now, now_string, parse_date
from utils.logger import get_logger

logger = get_logger(__name__)


class EmergencyCatalogMixin:
    def _connect(self) -> sqlite3.Connection:
        conn = db_engine.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def get_categories(self, active_only: bool = True):
        with self._connect() as conn:
            query = "SELECT * FROM emergency_categories"
            if active_only:
                query += " WHERE is_active = 1"
            query += " ORDER BY sort_order ASC, name ASC"
            rows = conn.execute(query).fetchall()

            categories = []
            for r in rows:
                c = dict(r)
                dept_name = None
                if c.get("department_id") and self.auth_service:
                    dept = self.auth_service.get_department(c["department_id"])
                    dept_name = dept.name if dept else None
                c["department_name"] = dept_name
                categories.append(c)
            return categories

    def get_category(self, category_id_or_name: str):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM emergency_categories WHERE category_id = ? OR LOWER(name) = LOWER(?) LIMIT 1",
                (category_id_or_name, category_id_or_name),
            ).fetchone()
            if row:
                c = dict(row)
                if c.get("department_id") and self.auth_service:
                    dept = self.auth_service.get_department(c["department_id"])
                    c["department_name"] = dept.name if dept else None
                return c
            return None

    def create_category(
        self,
        name: str,
        department_id: str = None,
        sort_order: int = 0,
        is_active: bool = True,
    ):
        clean_name = name.strip()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT category_id FROM emergency_categories WHERE LOWER(name) = LOWER(?) LIMIT 1",
                (clean_name,),
            ).fetchone()
            if existing:
                cid = existing["category_id"]
                conn.execute(
                    """
                    UPDATE emergency_categories
                    SET department_id = COALESCE(?, department_id),
                        sort_order = CASE WHEN ? != 0 THEN ? ELSE sort_order END,
                        is_active = ?
                    WHERE category_id = ?
                    """,
                    (
                        department_id or None,
                        sort_order,
                        sort_order,
                        int(is_active),
                        cid,
                    ),
                )
                conn.commit()
                return self.get_category(cid)

            cid = generate_id("EMCAT")
            now_ts = now_string()
            conn.execute(
                """
                INSERT INTO emergency_categories (category_id, name, department_id, is_active, sort_order, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    clean_name,
                    department_id or None,
                    int(is_active),
                    sort_order,
                    now_ts,
                ),
            )
            conn.commit()
        return self.get_category(cid)

    def update_category(
        self,
        category_id: str,
        name: str = None,
        department_id: str = None,
        sort_order: int = None,
        is_active: bool = None,
    ):
        existing = self.get_category(category_id)
        if not existing:
            raise ValueError(f"Category {category_id} not found")
        u_name = name.strip() if name is not None else existing["name"]
        u_dept = (
            department_id
            if department_id is not None
            else existing.get("department_id")
        )
        u_sort = sort_order if sort_order is not None else existing.get("sort_order", 0)
        u_act = (
            int(is_active) if is_active is not None else existing.get("is_active", 1)
        )
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE emergency_categories
                SET name = ?, department_id = ?, sort_order = ?, is_active = ?
                WHERE category_id = ?
                """,
                (u_name, u_dept, u_sort, u_act, category_id),
            )
            conn.commit()
        return self.get_category(category_id)

    def delete_category(self, category_id: str):
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM emergency_categories WHERE category_id = ?", (category_id,)
            )
            conn.commit()
        return True

    def get_contacts(self, department_id: str = None, active_only: bool = True):
        with self._connect() as conn:
            query = "SELECT * FROM emergency_contacts WHERE 1=1"
            params = []
            if department_id:
                query += " AND department_id = ?"
                params.append(department_id)
            if active_only:
                query += " AND active = 1"
            query += " ORDER BY sort_order ASC, name ASC"
            rows = conn.execute(query, params).fetchall()

            contacts = []
            for r in rows:
                c = dict(r)
                if c.get("department_id") and self.auth_service:
                    dept = self.auth_service.get_department(c["department_id"])
                    c["department_name"] = dept.name if dept else None
                if c.get("location_id") and self.auth_service:
                    loc = self.auth_service.get_location(c["location_id"])
                    c["location_name"] = loc.name if loc else None
                contacts.append(c)
            return contacts

    def create_contact(
        self,
        name: str,
        phone: str,
        department_id: str = None,
        location_id: str = None,
        user_id: str = None,
        sort_order: int = 0,
        active: bool = True,
        night_only: bool = False,
        day_only: bool = False,
    ):
        cid = generate_id("EMCNT")
        now_ts = now_string()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO emergency_contacts (
                    contact_id, department_id, location_id, user_id, name, phone,
                    sort_order, active, night_only, day_only, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    department_id or None,
                    location_id or None,
                    user_id or None,
                    name.strip(),
                    phone.strip(),
                    sort_order,
                    int(active),
                    int(night_only),
                    int(day_only),
                    now_ts,
                ),
            )
            conn.commit()
        return cid

    def update_contact(
        self,
        contact_id: str,
        name: str = None,
        phone: str = None,
        department_id: str = None,
        location_id: str = None,
        user_id: str = None,
        sort_order: int = None,
        active: bool = None,
        night_only: bool = None,
        day_only: bool = None,
    ):
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM emergency_contacts WHERE contact_id = ?", (contact_id,)
            ).fetchone()
            if not row:
                raise ValueError(f"Contact {contact_id} not found")
            c = dict(row)
            u_name = name.strip() if name is not None else c["name"]
            u_phone = phone.strip() if phone is not None else c["phone"]
            u_dept = department_id if department_id is not None else c["department_id"]
            u_loc = location_id if location_id is not None else c["location_id"]
            u_usr = user_id if user_id is not None else c["user_id"]
            u_sort = sort_order if sort_order is not None else c["sort_order"]
            u_act = int(active) if active is not None else c["active"]
            u_night = int(night_only) if night_only is not None else c["night_only"]
            u_day = int(day_only) if day_only is not None else c["day_only"]

            conn.execute(
                """
                UPDATE emergency_contacts
                SET name = ?, phone = ?, department_id = ?, location_id = ?, user_id = ?,
                    sort_order = ?, active = ?, night_only = ?, day_only = ?
                WHERE contact_id = ?
                """,
                (
                    u_name,
                    u_phone,
                    u_dept,
                    u_loc,
                    u_usr,
                    u_sort,
                    u_act,
                    u_night,
                    u_day,
                    contact_id,
                ),
            )
            conn.commit()
        return True

    def delete_contact(self, contact_id: str):
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM emergency_contacts WHERE contact_id = ?", (contact_id,)
            )
            conn.commit()
        return True

    def get_student_status(self, user_id: str):
        """Check if student's emergency shortcut is paused due to 3 misuse strikes within 90 days."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT strike_id, complaint_id, created_at
                FROM emergency_strikes
                WHERE user_id = ?
                  AND datetime(created_at) >= datetime('now', '-90 days')
                ORDER BY created_at ASC
                """,
                (user_id,),
            ).fetchall()

            strikes = [dict(r) for r in rows]
            is_locked = False
            locked_until = None

            if len(strikes) >= EMERGENCY_STRIKE_THRESHOLD:
                # 3rd strike triggers 30-day lockout from that 3rd strike
                third_strike = strikes[EMERGENCY_STRIKE_THRESHOLD - 1]
                t_dt = parse_date(third_strike["created_at"])
                if t_dt:
                    pause_end = t_dt + timedelta(days=EMERGENCY_STRIKE_LOCKOUT_DAYS)
                    if now() < pause_end:
                        is_locked = True
                        locked_until = pause_end.strftime("%Y-%m-%d %H:%M:%S")

            recent_row = conn.execute(
                """
                SELECT complaint_id, is_emergency, emergency_category, reached, created_at
                FROM complaints
                WHERE created_by = ? AND is_emergency = 1
                ORDER BY created_at DESC LIMIT 1
                """,
                (user_id,),
            ).fetchone()

            active_emergency_id = None
            if recent_row:
                active_emergency_id = recent_row["complaint_id"]

            return {
                "user_id": user_id,
                "is_locked": is_locked,
                "locked_until": locked_until,
                "strikes_count": len(strikes),
                "active_emergency_id": active_emergency_id,
            }

    def _is_night_time(self) -> bool:
        """Determines if current time is within configured night hours window."""
        start_str = "20:00"
        end_str = "08:00"
        if self.config_service:
            try:
                start_str = (
                    self.config_service.get_value("night_hours_start") or "20:00"
                )
                end_str = self.config_service.get_value("night_hours_end") or "08:00"
            except Exception:
                pass

        cur_time_str = now().strftime("%H:%M")
        if start_str > end_str:
            # e.g. 20:00 to 08:00
            return cur_time_str >= start_str or cur_time_str < end_str
        else:
            return start_str <= cur_time_str < end_str

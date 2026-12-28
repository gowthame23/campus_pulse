from models.user import User


from utils.helper import now_string

from utils.logger import get_logger


logger = get_logger(__name__)


class AuthUserDeletionMixin:
    def check_user_dependencies(self, user_id):
        """Counts every existing reference to this user across the schema, so

        a caller can decide whether a physical delete would orphan historical

        records. Never used to perform the delete itself — reporting only."""

        checks = [
            ("complaints_created", "complaints", "created_by"),
            ("complaints_assigned", "complaints", "assigned_to"),
            ("notifications_received", "notifications", "receiver_id"),
            ("notifications_sent", "notifications", "sender_id"),
            ("audit_logs_performed", "audit_logs", "performed_by"),
            ("audit_logs_target", "audit_logs", "target_user"),
            ("coordinator_assignments", "coordinator_assignments", "coordinator_id"),
            ("location_in_charge_of", "locations", "in_charge_id"),
            ("location_coordinator_of", "locations", "coordinator_id"),
            ("department_coordinator_of", "departments", "coordinator_id"),
            ("comments", "comments", "user_id"),
            ("attachments_uploaded", "attachments", "uploaded_by"),
            ("login_history", "login_history", "user_id"),
            ("user_activities", "user_activities", "user_id"),
            ("feedback_submitted", "feedback", "submitted_by"),
            ("announcements_created", "announcements", "created_by"),
            ("lost_found_reported", "lost_found_items", "reported_by"),
        ]

        results = {}

        with self._connect() as conn:
            for label, table, column in checks:
                try:
                    row = conn.execute(
                        f"SELECT COUNT(*) FROM {table} WHERE {column} = ?", (user_id,)
                    ).fetchone()

                    count = row[0] if row else 0

                except Exception:
                    count = 0

                if count:
                    results[label] = count

        total = sum(results.values())

        return {
            "user_id": user_id,
            "total_references": total,
            "has_dependencies": total > 0,
            "by_source": results,
        }

    def delete_user_account(self, user_id, performer):

        if performer.user_id == user_id:
            raise ValueError("You cannot delete your own account.")

        user = self.get_user(user_id)

        if not user:
            raise ValueError("User not found.")

        p_role = (performer.role or "").lower()

        if p_role == "app_manager":
            if user.role in ("administrator", "app_manager"):
                raise PermissionError(
                    "App Managers cannot delete Admin or App Manager accounts."
                )

        elif p_role != "administrator":
            raise PermissionError("Your role is not authorized to delete accounts.")

        if user.active:
            raise ValueError(
                "Cannot delete an active user. Please deactivate/disable the user account first."
            )

        user.is_deleted = True

        user.active = False

        user.deleted_at = now_string()

        user.deleted_by = performer.user_id

        user.status = User.STATUS_ARCHIVED

        user.assigned_locations = []

        if not user.email.startswith("deleted_"):
            user.email = f"deleted_{user.user_id}_{user.email}"

        # Deactivate all active coordinator assignments for deleted user

        with self._connect() as conn:
            conn.execute(
                "UPDATE coordinator_assignments SET status = 'Inactive' WHERE coordinator_id = ?",
                (user_id,),
            )

            conn.commit()

        locs = [
            l
            for l in self.list_locations()
            if l.in_charge_id == user_id
            or getattr(l, "app_manager_id", None) == user_id
        ]

        for loc in locs:
            if loc.in_charge_id == user_id:
                loc.in_charge_id = None

            if getattr(loc, "app_manager_id", None) == user_id:
                loc.app_manager_id = None

            self.save_location(loc)

        self.save_user(user)

        # Invalidate active sessions for deleted user immediately

        try:
            from api.security import invalidate_user_sessions

            invalidate_user_sessions(user_id)

        except Exception:
            pass

        self.log_activity(
            user_id,
            "User Soft Delete",
            performer.user_id,
            f"Soft deleted by {performer.name}",
        )

        return user

    def list_recycle_bin_users(self):
        """Returns soft-deleted users deleted within the 30-day restoration window."""

        query = f"""

            SELECT {self._USER_COLUMNS}

            FROM users u

            LEFT JOIN student_profiles sp ON u.user_id = sp.user_id

            LEFT JOIN staff_profiles st ON u.user_id = st.user_id

            WHERE u.is_deleted = 1

            ORDER BY u.deleted_at DESC

        """

        import time

        from datetime import datetime

        now_ts = time.time()

        thirty_days_sec = 30 * 86400

        valid_recycle_users = []

        with self._connect() as conn:
            rows = conn.execute(query).fetchall()

            for r in rows:
                u = self._user_from_joined_row(r)

                if u.deleted_at:
                    try:
                        clean_ts = u.deleted_at.replace("T", " ")[:19]

                        del_dt = datetime.strptime(clean_ts, "%Y-%m-%d %H:%M:%S")

                        del_ts = del_dt.timestamp()

                    except Exception:
                        del_ts = now_ts

                    if (now_ts - del_ts) <= thirty_days_sec:
                        valid_recycle_users.append(u)

                else:
                    valid_recycle_users.append(u)

        return valid_recycle_users

    def restore_user_account(self, user_id, performer):
        """Restores a soft-deleted user if within the 30-day window."""

        p_role = (performer.role or "").lower()

        if p_role not in ("administrator", "admin", "app_manager"):
            raise PermissionError("Your role is not authorized to restore users.")

        with self._connect() as conn:
            row = conn.execute(
                f"""

                SELECT {self._USER_COLUMNS}

                FROM users u

                LEFT JOIN student_profiles sp ON u.user_id = sp.user_id

                LEFT JOIN staff_profiles st ON u.user_id = st.user_id

                WHERE u.user_id = ?

                """,
                (user_id,),
            ).fetchone()

        if not row:
            raise ValueError("User not found.")

        user = self._user_from_joined_row(row)

        if not user.is_deleted:
            raise ValueError("User is not deleted.")

        # Role Hierarchy Enforcement on Restore:

        # App Managers cannot restore Administrator, Super Admin, or App Manager accounts.

        target_role = (user.role or "").lower()

        if p_role == "app_manager" and target_role in (
            "administrator",
            "super_admin",
            "app_manager",
        ):
            raise PermissionError(
                "App Managers are not authorized to restore Administrator or App Manager accounts."
            )

        import time

        from datetime import datetime

        now_ts = time.time()

        thirty_days_sec = 30 * 86400

        if user.deleted_at:
            try:
                clean_ts = user.deleted_at.replace("T", " ")[:19]

                del_dt = datetime.strptime(clean_ts, "%Y-%m-%d %H:%M:%S")

                del_ts = del_dt.timestamp()

                if (now_ts - del_ts) > thirty_days_sec:
                    raise ValueError(
                        "Restoration period of 30 days has expired for this deleted user."
                    )

            except ValueError:
                raise

            except Exception:
                pass

        user.is_deleted = False

        user.active = True

        user.status = User.STATUS_ACTIVE

        user.deleted_at = None

        user.deleted_by = None

        if user.email.startswith(f"deleted_{user.user_id}_"):
            user.email = user.email.replace(f"deleted_{user.user_id}_", "", 1)

        self.save_user(user)

        self.log_activity(
            user_id,
            "User Restored",
            performer.user_id,
            f"Account restored from Recycle Bin by {performer.name}",
        )

        return user

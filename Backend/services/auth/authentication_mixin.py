from models.user import User


from utils.helper import now_string

from utils.logger import get_logger

from utils.passwords import (
    hash_password,
    is_password_hash,
    needs_rehash,
    validate_password_complexity,
    verify_password,
)


logger = get_logger(__name__)
from services.auth.constants import _DUMMY_PASSWORD_HASH


class AuthAuthenticationMixin:
    def _login_attempts_conn(self):

        conn = self._connect()

        conn.execute(
            """

            CREATE TABLE IF NOT EXISTS login_attempts (

                identity TEXT NOT NULL,

                ip TEXT NOT NULL DEFAULT 'unknown',

                failed_count INTEGER NOT NULL DEFAULT 0,

                locked_until REAL,

                updated_at TEXT NOT NULL,

                PRIMARY KEY (identity, ip)

            )

            """
        )

        # Migrate any pre-existing table from the old (identity-only PK, no

        # `ip` column) schema. Lockout state is short-lived/non-critical, so

        # a clean rebuild (rather than a data-preserving ALTER) is safe here.

        cols = {
            row[1]
            for row in conn.execute("PRAGMA table_info(login_attempts)").fetchall()
        }

        if "ip" not in cols:
            with conn:
                conn.execute("ALTER TABLE login_attempts RENAME TO login_attempts_old")

                conn.execute(
                    """

                    CREATE TABLE login_attempts (

                        identity TEXT NOT NULL,

                        ip TEXT NOT NULL DEFAULT 'unknown',

                        failed_count INTEGER NOT NULL DEFAULT 0,

                        locked_until REAL,

                        updated_at TEXT NOT NULL,

                        PRIMARY KEY (identity, ip)

                    )

                    """
                )

                conn.execute("DROP TABLE login_attempts_old")

        return conn

    @staticmethod
    def _norm_ip(ip):

        # Keyed per (identity, ip) so an attacker who doesn't control the

        # victim's IP can only lock out login attempts *from their own IP*,

        # never the victim's real account/IP -- it can no longer be used to

        # remotely deny a legitimate user access to their own account.

        return (ip or "unknown").strip() or "unknown"

    def _check_login_lockout(self, identity, ip=None):

        import time

        ip = self._norm_ip(ip)

        with self._login_attempts_conn() as conn:
            row = conn.execute(
                "SELECT locked_until FROM login_attempts WHERE identity = ? AND ip = ?",
                (identity, ip),
            ).fetchone()

            if row and row["locked_until"] and time.time() < row["locked_until"]:
                wait_seconds = int(row["locked_until"] - time.time())

                raise PermissionError(
                    f"Too many failed login attempts. Try again in {wait_seconds} seconds."
                )

    def _register_login_failure(self, identity, ip=None):
        """Records a failed login attempt. Returns True iff this call just

        triggered a fresh lockout -- _check_login_lockout() blocks any further

        calls while a lockout is active, so this can only be True on the

        attempt that newly locks the account, letting callers fire exactly

        one alert per lockout."""

        import time

        ip = self._norm_ip(ip)

        now_ts = time.time()

        with self._login_attempts_conn() as conn:
            row = conn.execute(
                "SELECT failed_count FROM login_attempts WHERE identity = ? AND ip = ?",
                (identity, ip),
            ).fetchone()

            failed_count = (row["failed_count"] if row else 0) + 1

            locked_until = None

            if failed_count >= self._LOCKOUT_THRESHOLD:
                # Progressive but capped: each additional block of failures past

                # the threshold doubles the lockout, up to the 15-minute cap, so

                # it always expires and can never lock a legitimate user out

                # indefinitely.

                breaches = (
                    failed_count - self._LOCKOUT_THRESHOLD
                ) // self._LOCKOUT_THRESHOLD

                duration = min(
                    self._LOCKOUT_BASE_SECONDS * (2**breaches),
                    self._LOCKOUT_MAX_SECONDS,
                )

                locked_until = now_ts + duration

            conn.execute(
                """

                INSERT INTO login_attempts (identity, ip, failed_count, locked_until, updated_at)

                VALUES (?, ?, ?, ?, ?)

                ON CONFLICT(identity, ip) DO UPDATE SET

                    failed_count = excluded.failed_count,

                    locked_until = excluded.locked_until,

                    updated_at = excluded.updated_at

                """,
                (identity, ip, failed_count, locked_until, now_string()),
            )

        return locked_until is not None

    def _send_login_lockout_alert(self, user, ip=None):

        try:
            from utils.email import send_login_alert_email

            send_login_alert_email(user.email, user.name, ip or "unknown")

        except Exception as e:
            logger.warning(
                f"Failed to dispatch login-lockout alert for {user.email}: {e}"
            )

    def _clear_login_failures(self, identity, ip=None):

        with self._login_attempts_conn() as conn:
            if ip is None:
                # Successful login/password change clears every IP's failure

                # count for this identity -- clearing is not attacker-triggerable

                # on its own, so this stays safe while letting a legitimate user

                # who just proved their password recover from any stray lockouts.

                conn.execute(
                    "DELETE FROM login_attempts WHERE identity = ?", (identity,)
                )

            else:
                conn.execute(
                    "DELETE FROM login_attempts WHERE identity = ? AND ip = ?",
                    (identity, self._norm_ip(ip)),
                )

    def authenticate(self, identity_or_email, password, ip=None):

        if not identity_or_email or not str(identity_or_email).strip():
            raise ValueError("Username is required.")

        if not password or not str(password).strip():
            raise ValueError("Password is required.")

        identity = str(identity_or_email).strip().lower()

        self._check_login_lockout(identity, ip=ip)

        user = self.get_user_by_identity(identity_or_email)

        if not user or user.is_deleted:
            verify_password(password, _DUMMY_PASSWORD_HASH)

            self._register_login_failure(identity, ip=ip)

            raise ValueError("Invalid credentials.")

        if not user.check_password(password):
            just_locked = self._register_login_failure(identity, ip=ip)

            if just_locked:
                self._send_login_lockout_alert(user, ip)

            raise ValueError("Invalid credentials.")

        if (
            user.status
            in (User.STATUS_INACTIVE, User.STATUS_SUSPENDED, User.STATUS_ARCHIVED)
            or not user.active
        ):
            raise PermissionError("Your account has been deactivated.")

        self._clear_login_failures(identity)

        if not is_password_hash(user.password) or needs_rehash(user.password):
            user.password = hash_password(password)

        user.last_login = now_string()

        self.save_user(user)

        self.log_activity(user.user_id, "User Login", user.user_id, "Successful login")

        return user

    def logout_user(self, user_id):

        user = self.get_user(user_id)

        if user:
            user.last_logout = now_string()

            self.save_user(user)

            self.log_activity(user_id, "User Logout", user_id, "Logged out")

    def change_password(self, user_id, new_password, old_password=None):

        user = (
            self.get_user(user_id)
            or self.get_user_by_email(user_id)
            or self.get_user_by_identity(user_id)
        )

        if not user:
            raise ValueError("User not found.")

        if old_password and not user.check_password(old_password):
            raise ValueError("Old password is incorrect.")

        if old_password and old_password == new_password:
            raise ValueError("New password cannot be equal to old password.")

        if not validate_password_complexity(new_password):
            raise ValueError(
                "Password must contain at least 8 characters, an uppercase letter, a lowercase letter, a number, and a special character."
            )

        user.change_password(new_password)

        user.first_login = False

        self.save_user(user)

        # Verify database persistence immediately in a fresh database query

        persisted = self.get_user(user.user_id)

        if not persisted or not persisted.check_password(new_password):
            raise RuntimeError(
                "Database update failed: password change could not be verified in database."
            )

        # Clear login lockout/failures for this account

        clean_email = user.email.strip().lower()

        self._clear_login_failures(clean_email)

        try:
            from middleware.rate_limiter import record_login_attempt

            record_login_attempt(
                "127.0.0.1", clean_email, success=True, db_path=self.db_path
            )

        except Exception:
            pass

        self.log_activity(
            user.user_id, "Password Change", user.user_id, "User changed password"
        )

        self.notification_service.notify(
            user.user_id, "Your password was updated successfully."
        )

        return persisted

    def reset_password(self, email, new_password):

        user = self.get_user_by_email(email)

        if not user:
            raise ValueError("Email verification failed.")

        if not validate_password_complexity(new_password):
            raise ValueError(
                "Password must contain at least 8 characters, an uppercase letter, a lowercase letter, a number, and a special character."
            )

        user.password = hash_password(new_password)

        user.first_login = False

        user.updated_at = now_string()

        self.save_user(user)

        # Verify database persistence immediately in a fresh database query

        persisted = self.get_user(user.user_id)

        if not persisted or not persisted.check_password(new_password):
            raise RuntimeError(
                "Database update failed: password reset could not be verified in database."
            )

        # A successful, verified reset is proof of ownership: clear any

        # brute-force lockout so the legitimate owner can log in right away.

        clean_email = user.email.strip().lower()

        self._clear_login_failures(clean_email)

        try:
            from middleware.rate_limiter import record_login_attempt

            record_login_attempt(
                "127.0.0.1", clean_email, success=True, db_path=self.db_path
            )

        except Exception:
            pass

        self.log_activity(
            user.user_id, "Password Reset", "system", "OTP Reset completed"
        )

        self.notification_service.notify(
            user.user_id, "Your password reset completed successfully."
        )

        return persisted

import hashlib


from models.user import User


from utils.helper import generate_id, now_string

from utils.logger import get_logger


logger = get_logger(__name__)


class AuthActivationMixin:
    def generate_activation_token(self, user_id, email):

        import secrets, time

        token = secrets.token_urlsafe(32)

        token_id = generate_id("ACT")

        now_ts = now_string()

        exp_ts = time.time() + (7 * 24 * 3600)  # 7 days expiry

        with self._connect() as conn:
            conn.execute("""

                CREATE TABLE IF NOT EXISTS activation_tokens (

                    token_id TEXT PRIMARY KEY,

                    user_id TEXT NOT NULL,

                    email TEXT NOT NULL,

                    token TEXT NOT NULL UNIQUE,

                    expires_at TEXT NOT NULL,

                    used INTEGER DEFAULT 0,

                    created_at TEXT NOT NULL

                )

            """)

            # Stored hashed, like session tokens and password-reset codes, so a

            # database/backup leak cannot be used to activate a pending account.

            conn.execute(
                "INSERT INTO activation_tokens (token_id, user_id, email, token, expires_at, used, created_at) VALUES (?, ?, ?, ?, ?, 0, ?)",
                (
                    token_id,
                    user_id,
                    email.strip().lower(),
                    self._hash_activation_token(token),
                    str(exp_ts),
                    now_ts,
                ),
            )

        return token

    def _hash_activation_token(self, token):

        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def verify_activation_token(self, token):

        import time

        with self._connect() as conn:
            conn.execute("""

                CREATE TABLE IF NOT EXISTS activation_tokens (

                    token_id TEXT PRIMARY KEY,

                    user_id TEXT NOT NULL,

                    email TEXT NOT NULL,

                    token TEXT NOT NULL UNIQUE,

                    expires_at TEXT NOT NULL,

                    used INTEGER DEFAULT 0,

                    created_at TEXT NOT NULL

                )

            """)

            row = conn.execute(
                "SELECT * FROM activation_tokens WHERE token = ? AND used = 0",
                (self._hash_activation_token(token),),
            ).fetchone()

            if not row:
                raise ValueError("Invalid or expired activation link.")

            rec = dict(row)

            if time.time() > float(rec["expires_at"]):
                raise ValueError("Activation link has expired.")

            user = self.get_user(rec["user_id"])

            if not user:
                raise ValueError("Associated user account not found.")

            return {
                "user_id": user.user_id,
                "name": user.name,
                "email": user.email,
                "role": user.role,
                "valid": True,
            }

    def complete_activation(self, token, new_password):

        from utils.passwords import validate_password_complexity, hash_password

        data = self.verify_activation_token(token)

        if not validate_password_complexity(new_password):
            raise ValueError(
                "Password does not meet complexity requirements (min 8 chars, mixed case, number, symbol)."
            )

        user = self.get_user(data["user_id"])

        user.password = hash_password(new_password)

        user.first_login = False

        user.status = User.STATUS_ACTIVE

        user.active = True

        user.updated_at = now_string()

        self.save_user(user)

        self._clear_login_failures(user.email.strip().lower())

        with self._connect() as conn:
            conn.execute(
                "UPDATE activation_tokens SET used = 1 WHERE token = ?",
                (self._hash_activation_token(token),),
            )

        return user

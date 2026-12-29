import hashlib
import sqlite3
from storage import db_engine
import time
from secrets import token_urlsafe
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.dependencies import (
    DEFAULT_INSTITUTION_ID,
    get_auth_service,
    get_db_path,
    resolve_institution_id,
)
from utils.helper import now_string
from utils.logger import get_logger

logger = get_logger(__name__)
bearer_scheme = HTTPBearer(auto_error=False)


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _get_db_conn():
    conn = db_engine.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_sessions (
            session_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            device_name TEXT,
            device_type TEXT,
            browser TEXT,
            operating_system TEXT,
            ip_address TEXT,
            country TEXT,
            city TEXT,
            login_time TEXT NOT NULL,
            last_activity TEXT NOT NULL,
            expires_at TEXT,
            refresh_token_hash TEXT,
            status TEXT NOT NULL DEFAULT 'Active',
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_user_sessions_user ON user_sessions(user_id)"
    )
    _ensure_session_institution_column(conn)
    return conn


_SESSION_COLUMN_READY = set()


def _ensure_session_institution_column(conn):
    """Older databases have no institution_id on user_sessions; add it once."""
    key = get_db_path()
    if key in _SESSION_COLUMN_READY:
        return
    from storage.migrations import _get_existing_columns

    if "institution_id" not in _get_existing_columns(conn, "user_sessions"):
        conn.execute("ALTER TABLE user_sessions ADD COLUMN institution_id TEXT")
        conn.commit()
    _SESSION_COLUMN_READY.add(key)


SESSION_LIFETIME = 604800  # 7 days (604,800 seconds) -- idle/sliding renewal window
# Hard ceiling on a session's total lifetime from creation, independent of how
# often it is used. Without this, the sliding renewal below would let a
# session (and therefore a stolen token) stay valid forever as long as it's
# used once every few days.
ABSOLUTE_MAX_LIFETIME = 30 * 86400  # 30 days


def _parse_user_agent(ua: str):
    """Best-effort device/browser/OS extraction from a User-Agent header.
    No external dependency; good enough for the sessions/devices list to show
    genuine info instead of a hardcoded placeholder."""
    ua = ua or ""
    ua_l = ua.lower()

    if "windows" in ua_l:
        os_name = "Windows"
    elif "mac os" in ua_l or "macintosh" in ua_l:
        os_name = "macOS"
    elif "android" in ua_l:
        os_name = "Android"
    elif "iphone" in ua_l or "ipad" in ua_l or "ios" in ua_l:
        os_name = "iOS"
    elif "linux" in ua_l:
        os_name = "Linux"
    else:
        os_name = "Unknown"

    if "edg/" in ua_l:
        browser = "Edge"
    elif "chrome/" in ua_l and "chromium" not in ua_l:
        browser = "Chrome"
    elif "firefox/" in ua_l:
        browser = "Firefox"
    elif "safari/" in ua_l and "chrome/" not in ua_l:
        browser = "Safari"
    else:
        browser = "Unknown"

    device_type = (
        "Mobile"
        if ("mobile" in ua_l or "android" in ua_l or "iphone" in ua_l)
        else "Desktop"
    )
    device_name = f"{browser} on {os_name}"
    return device_name, device_type, browser, os_name


TRUSTED_PROXY_IPS = {"127.0.0.1", "::1", "localhost", "testclient"}


def _is_trusted_proxy(ip: str) -> bool:
    if not ip or ip in TRUSTED_PROXY_IPS:
        return True
    import ipaddress

    try:
        addr = ipaddress.ip_address(ip)
        return addr.is_private or addr.is_loopback
    except ValueError:
        return False


def _client_ip(request: Optional[Request]):
    if not request:
        return "unknown"
    client_host = request.client.host if request.client else "unknown"
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded and _is_trusted_proxy(client_host):
        return forwarded.split(",")[0].strip()
    return client_host


def create_session(
    user, request: Optional[Request] = None, institution_id: Optional[str] = None
):
    """Start a session. The college it belongs to is fixed here, at login, and
    every later request on this session works only in that college."""
    token = token_urlsafe(32)
    if institution_id is None:
        institution_id = (
            resolve_institution_id(request) if request else DEFAULT_INSTITUTION_ID
        )
    created_ts = time.time()
    expires_ts = created_ts + SESSION_LIFETIME

    ip_address = _client_ip(request)
    device_name, device_type, browser, os_name = _parse_user_agent(
        request.headers.get("user-agent") if request else None
    )

    conn = _get_db_conn()
    try:
        with conn:
            conn.execute(
                "DELETE FROM user_sessions WHERE status != 'Active' OR CAST(expires_at AS REAL) < ?",
                (created_ts,),
            )
            conn.execute(
                """
                INSERT INTO user_sessions
                (session_id, user_id, device_name, device_type, browser, operating_system, ip_address, country, city, login_time, last_activity, expires_at, status, created_at, institution_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, ?, ?, ?, 'Active', ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    user_id = excluded.user_id, device_name = excluded.device_name,
                    device_type = excluded.device_type, browser = excluded.browser,
                    operating_system = excluded.operating_system, ip_address = excluded.ip_address,
                    country = NULL, city = NULL, login_time = excluded.login_time,
                    last_activity = excluded.last_activity, expires_at = excluded.expires_at,
                    status = 'Active', created_at = excluded.created_at,
                    institution_id = excluded.institution_id
                """,
                (
                    hash_token(token),
                    user.user_id,
                    device_name,
                    device_type,
                    browser,
                    os_name,
                    ip_address,
                    now_string(),
                    now_string(),
                    str(expires_ts),
                    now_string(),
                    institution_id,
                ),
            )
            conn.commit()
    except Exception as err:
        logger.warning(f"Failed to persist session token to DB: {err}")
    finally:
        conn.close()

    return token


def delete_session(token):
    if not token:
        return
    conn = _get_db_conn()
    try:
        with conn:
            conn.execute(
                "UPDATE user_sessions SET status = 'Revoked' WHERE session_id = ?",
                (hash_token(token),),
            )
            conn.commit()
    except Exception:
        pass
    finally:
        conn.close()


def invalidate_user_sessions(user_id: str):
    conn = _get_db_conn()
    try:
        with conn:
            conn.execute(
                "UPDATE user_sessions SET status = 'Revoked' WHERE user_id = ?",
                (user_id,),
            )
            conn.commit()
    except Exception:
        pass
    finally:
        conn.close()


def session_institution(token: Optional[str]) -> Optional[str]:
    """The college an active session was opened in, or None for no session.
    Sessions from before this column existed belong to the default college."""
    if not token:
        return None
    conn = _get_db_conn()
    try:
        row = conn.execute(
            "SELECT institution_id FROM user_sessions WHERE session_id = ? AND status = 'Active'",
            (hash_token(token),),
        ).fetchone()
    except Exception as err:
        logger.warning(f"Session institution lookup failed: {err}")
        return None
    finally:
        conn.close()
    if not row:
        return None
    return (dict(row).get("institution_id") or DEFAULT_INSTITUTION_ID).upper()


def _lookup_session(token: str):
    if not token:
        return None

    conn = _get_db_conn()
    try:
        row = conn.execute(
            "SELECT user_id, expires_at, status, created_at, login_time FROM user_sessions WHERE session_id = ? AND status = 'Active'",
            (hash_token(token),),
        ).fetchone()
        if row:
            r_dict = dict(row)
            try:
                exp_time = float(r_dict["expires_at"])
            except (ValueError, TypeError):
                exp_time = time.time() + SESSION_LIFETIME

            now_ts = time.time()
            if now_ts < exp_time:
                # Sliding session extension: if less than 3 days remaining, extend by full SESSION_LIFETIME
                if (exp_time - now_ts) < (3 * 86400):
                    new_exp = now_ts + SESSION_LIFETIME
                    try:
                        conn.execute(
                            "UPDATE user_sessions SET expires_at = ?, last_activity = ? WHERE session_id = ?",
                            (str(new_exp), now_string(), hash_token(token)),
                        )
                        conn.commit()
                        exp_time = new_exp
                    except Exception:
                        pass
                # Use stored created_at / login_time if present to maintain genuine session creation timestamp
                created_raw = r_dict.get("created_at") or r_dict.get("login_time")
                try:
                    from utils.helper import parse_date

                    parsed_dt = (
                        parse_date(created_raw)
                        if isinstance(created_raw, str)
                        else None
                    )
                    created_ts = (
                        parsed_dt.timestamp() if parsed_dt else float(created_raw)
                    )
                except Exception:
                    created_ts = exp_time - SESSION_LIFETIME
                return {
                    "user_id": r_dict["user_id"],
                    "created_at": created_ts,
                    "expires_at": exp_time,
                }
    except Exception as err:
        logger.warning(f"DB session lookup failed: {err}")
    finally:
        conn.close()

    return None


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    auth_service=Depends(get_auth_service),
):
    token = None
    if credentials and credentials.credentials:
        token = credentials.credentials
    elif request.cookies.get("session_token"):
        token = request.cookies.get("session_token")

    if not token:
        logger.warning(
            f"Authentication Failed - Token missing. Path: {request.url.path} | Method: {request.method} | IP: {request.client.host if request.client else 'unknown'}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token."
        )

    session = _lookup_session(token)
    if not session:
        logger.warning(
            f"Authentication Failed - Token invalid/revoked. Path: {request.url.path} | Method: {request.method}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token."
        )

    if time.time() - session["created_at"] > ABSOLUTE_MAX_LIFETIME:
        delete_session(token)
        logger.warning(
            f"Authentication Failed - Session expired. User ID: {session['user_id']} | Path: {request.url.path}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session has expired. Please login again.",
        )

    user = auth_service.get_user(session["user_id"])
    if not user or user.is_deleted:
        logger.warning(
            f"Authentication Failed - User not found: ID={session['user_id']} | Path: {request.url.path}"
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials."
        )

    if user.status in ("Inactive", "Suspended", "Archived") or not user.active:
        logger.warning(
            f"Authentication Failed - User account deactivated: ID={session['user_id']} | Status={user.status} | Path: {request.url.path}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated.",
        )

    # The college comes from the session (fixed at login), never from a header
    # sent now: otherwise anyone logged in could point their requests at
    # another college that happens to reuse their user id. The session
    # middleware has already refused a header that disagrees with the session.
    inst_id = (
        getattr(request.state, "institution_id", None) or DEFAULT_INSTITUTION_ID
    ).upper()
    request.state.institution_id = inst_id
    if not hasattr(user, "institution_id") or not user.institution_id:
        user.institution_id = inst_id

    if inst_id and (user.role or "").lower() != "super_admin":
        from services.tenant_service import get_tenant_service

        if not get_tenant_service().is_institution_active(inst_id):
            logger.warning(
                f"Authentication Blocked - Institution '{inst_id}' is Inactive: User={user.user_id} | Path: {request.url.path}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This institution is currently inactive. Contact your platform administrator.",
            )

    if user.first_login and request.url.path not in (
        "/auth/change-password",
        "/auth/logout",
        "/auth/me",
    ):
        logger.warning(
            f"Authorization Failed - Rejected by first-login policy. User ID: {user.user_id} | Path: {request.url.path}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Temporary password detected. You must change your password to continue.",
        )

    # Stash on request.state so the request-logging middleware can read it
    # instead of re-doing this same session/user lookup a second time.
    request.state.user = user
    return user


ROLE_ALIASES = {
    "admin": "administrator",
    "manager": "app_manager",
    "warden": "location_in_charge",
}


def canonical_role(role_name: str) -> str:
    r = (role_name or "").strip().lower()
    return ROLE_ALIASES.get(r, r)


def require_roles(*roles):
    canonical_allowed = {canonical_role(r) for r in roles}

    def dependency(request: Request, current_user=Depends(get_current_user)):
        user_role = canonical_role(current_user.role)
        if user_role not in canonical_allowed:
            logger.warning(
                f"403 Forbidden - Reason: Role '{current_user.role}' attempted '{request.method} {request.url.path}', "
                f"Required: {roles} | User ID: {current_user.user_id}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions.",
            )
        return current_user

    return dependency


def require_super_admin():
    return require_roles("super_admin")


def block_super_admin(current_user=Depends(get_current_user)):
    if (current_user.role or "").lower() == "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super Admin cannot access institutional operational data.",
        )
    return current_user


def require_feature(feature_key: str):
    """Enforces that the current institution's subscription package has `feature_key` enabled."""

    def dependency(request: Request, current_user=Depends(get_current_user)):
        if (current_user.role or "").lower() == "super_admin":
            return current_user
        # Read authoritative institution_id established during authentication, never raw client header
        inst_id = (
            getattr(current_user, "institution_id", None)
            or getattr(request.state, "institution_id", None)
            or "INST_ABC"
        )
        inst_id = str(inst_id).strip().upper()
        from services.tenant_service import get_tenant_service

        tenant_svc = get_tenant_service()
        if not tenant_svc.is_feature_enabled(inst_id, feature_key):
            logger.warning(
                f"403 Forbidden - Feature '{feature_key}' not enabled for institute '{inst_id}' | User: {current_user.user_id}"
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"The '{feature_key}' module is not enabled for your institute subscription package.",
            )
        return current_user

    return dependency


def create_ws_ticket(
    user_id: str, db_path: str = None, institution_id: Optional[str] = None
) -> str:
    """Generate a single-use random ticket valid for 60 seconds, stored hashed.
    The ticket remembers the user's college, so the live connection opened
    with it only ever hears that college's events."""
    import uuid

    from storage.migrations import _get_existing_columns

    ticket = f"WST-{uuid.uuid4().hex}"
    ticket_hash = hashlib.sha256(ticket.encode("utf-8")).hexdigest()
    now_ts = time.time()
    expires_at = now_ts + 60.0
    institution_id = (institution_id or DEFAULT_INSTITUTION_ID).upper()

    target_db = db_path or get_db_path()
    try:
        with db_engine.connect(target_db, timeout=5.0) as conn:
            conn.row_factory = sqlite3.Row
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ws_tickets (
                    ticket_hash TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    institution_id TEXT
                );
                """
            )
            if "institution_id" not in _get_existing_columns(conn, "ws_tickets"):
                conn.execute("ALTER TABLE ws_tickets ADD COLUMN institution_id TEXT")
            conn.execute(
                "INSERT INTO ws_tickets (ticket_hash, user_id, created_at, expires_at, institution_id) VALUES (?, ?, ?, ?, ?)",
                (ticket_hash, user_id, now_ts, expires_at, institution_id),
            )
            conn.commit()
    except Exception as err:
        logger.error(f"Failed to create WS ticket: {err}")
    return ticket


def _ws_user_in_college(user_id, institution_id):
    """The user as stored in their own college's database, or None if they
    can't use live updates (deleted, inactive, still on first login)."""
    from api.dependencies import institution_and_db, services_for_institution

    college = institution_and_db(institution_id)[0]
    user = services_for_institution(college)["auth"].get_user(user_id)
    if (
        not user
        or user.is_deleted
        or not user.active
        or getattr(user, "first_login", False)
        or user.status in ("Inactive", "Suspended", "Archived")
    ):
        return None
    user.institution_id = college
    return user


def consume_ws_ticket(ticket: str, db_path: str = None):
    """Consume a single-use ticket. Deletes the ticket immediately and returns
    the user (with .institution_id set) if it was valid and not expired."""
    if not ticket or not isinstance(ticket, str):
        return None
    ticket_hash = hashlib.sha256(ticket.encode("utf-8")).hexdigest()
    now_ts = time.time()
    target_db = db_path or get_db_path()

    try:
        with db_engine.connect(target_db, timeout=5.0) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM ws_tickets WHERE ticket_hash = ?",
                (ticket_hash,),
            )
            row = cursor.fetchone()
            if row:
                row = dict(row)
                # Immediate consumption (single-use)
                conn.execute(
                    "DELETE FROM ws_tickets WHERE ticket_hash = ?", (ticket_hash,)
                )
                conn.commit()
                if now_ts <= float(row["expires_at"]):
                    return _ws_user_in_college(
                        row["user_id"],
                        row.get("institution_id") or DEFAULT_INSTITUTION_ID,
                    )
    except Exception as err:
        logger.error(f"Error consuming WS ticket: {err}")
    return None


def get_ws_user(token: Optional[str] = None, ticket: Optional[str] = None):
    if ticket:
        return consume_ws_ticket(ticket)
    if token:
        if token.startswith("WST-"):
            return consume_ws_ticket(token)
        session = _lookup_session(token)
        if not session:
            return None
        return _ws_user_in_college(session["user_id"], session_institution(token))
    return None

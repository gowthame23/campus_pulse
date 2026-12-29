from storage import db_engine
import os
import re
from pathlib import Path

# Ensure environment variables from Backend/.env are loaded immediately if dotenv is available
try:
    from dotenv import load_dotenv

    _env_path = Path(__file__).resolve().parent.parent / ".env"
    if _env_path.exists():
        load_dotenv(dotenv_path=_env_path)
    else:
        load_dotenv()
except ImportError:
    pass

import asyncio
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from api.dependencies import get_complaint_service, get_config_service
from middleware.rate_limiter import rate_limit_middleware
from services.scheduler_service import create_scheduler
from utils.logger import get_logger
from utils.websocket_manager import manager as ws_manager

logger = get_logger(__name__)

scheduler = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global scheduler
    # 0. Check and apply pending safe database restore before opening DB connections
    from services.backup_service import apply_pending_restore

    apply_pending_restore()

    # Register the running event loop so WebSocket pushes triggered from
    # sync route handlers (which run in a threadpool) can reach it.
    ws_manager.set_loop(asyncio.get_running_loop())
    # Startup: Start background scheduler
    logger.info("Initializing background scheduler...")
    complaint_svc = get_complaint_service()
    config_svc = get_config_service()
    scheduler = create_scheduler(complaint_svc, config_svc)
    run_scheduler = os.getenv("RUN_SCHEDULER", "true").lower() in ("true", "1", "yes")
    if run_scheduler:
        scheduler.start()
    else:
        logger.info("Background scheduler disabled via RUN_SCHEDULER env var.")
    yield
    # Shutdown: Stop scheduler gracefully
    if scheduler:
        scheduler.stop()


app = FastAPI(
    title="Campus Pulse API",
    description="REST backend for Campus Pulse complaint management.",
    version="1.0.0",
    lifespan=lifespan,
)

env_type = os.getenv("ENVIRONMENT", "development").lower()
cors_env = os.getenv("CORS_ORIGINS")
reload_env = os.getenv("RELOAD", "false").lower()
if env_type == "production" and reload_env in ("true", "1", "yes"):
    raise RuntimeError(
        "RELOAD must not be enabled when ENVIRONMENT=production. "
        "Auto-reload in production is unsafe."
    )

# Local and private-LAN dev servers (any port). Only used outside production.
_DEV_ORIGIN_REGEX = r"^http://(localhost|127\.0\.0\.1|10\.\d+\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+|192\.168\.\d+\.\d+)(:\d+)?$"

cors_origins = [o.strip() for o in (cors_env or "").split(",") if o.strip()]
if not cors_origins:
    cors_origins = [
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "https://campuspulse-frontend-wlws.onrender.com",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    # Only ever matches localhost/private-LAN dev ports. Any other allowed
    # origin (production or preview deploys) must be listed explicitly in
    # cors_origins / CORS_ORIGINS -- do NOT widen this to a wildcard like
    # `campuspulse*.vercel.app`: Vercel project names aren't reserved to you,
    # so anyone can register `campuspulse-anything.vercel.app` for free, and
    # with allow_credentials=True that page could ride a logged-in user's
    # session cookie straight into this API. (This exact wildcard was added
    # back once already to work around an email-delivery bug that had
    # nothing to do with CORS -- if a new preview/production domain needs
    # access, add it to CORS_ORIGINS by name instead of widening this regex.)
    # Production: no private-network origins. Anyone on the same network (e.g.
    # campus Wi-Fi) could otherwise host a page on a 10.x / 192.168.x address
    # and make credentialed requests with a visitor's session.
    allow_origin_regex=None if env_type == "production" else _DEV_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept",
        "X-Institute-ID",
        "X-Tenant-ID",
        "X-Requested-With",
        "Origin",
    ],
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "img-src 'self' data: https: blob:; "
        "style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; "
        "connect-src 'self' ws: wss: https:; "
        "frame-ancestors 'none'; "
        "object-src 'none';"
    )
    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=(self)"
    )
    # HSTS only makes sense once the connection is actually HTTPS -- forcing
    # it during local HTTP development would make browsers refuse to connect
    # over plain http:// afterward. request.url.scheme reflects Starlette's
    # own view of the connection; x-forwarded-proto covers the common case of
    # running behind a reverse proxy that terminates TLS.
    is_https = (
        request.url.scheme == "https"
        or request.headers.get("x-forwarded-proto") == "https"
    )
    if is_https:
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
    return response


# Register rate limiter middleware for sensitive auth routes
app.middleware("http")(rate_limit_middleware)


@app.middleware("http")
async def bind_college_to_session(request: Request, call_next):
    """A logged-in request always works in the college its session was opened
    in. This runs before any route code, so every database lookup for the
    request (including the user lookup in get_current_user) uses that college.
    A header naming a different college is refused instead of being followed.
    Logging in starts a new session, so the login route is left alone: an old
    cookie in the browser must not decide which college the new login is for.
    """
    from fastapi.concurrency import run_in_threadpool
    from fastapi.responses import JSONResponse
    from api.dependencies import normalize_institution_id
    from api.security import session_institution

    auth = request.headers.get("authorization") or ""
    token = auth[7:].strip() if auth.lower().startswith("bearer ") else None
    token = token or request.cookies.get("session_token")
    if token and request.url.path.rstrip("/") != "/auth/login":
        session_inst = await run_in_threadpool(session_institution, token)
        if session_inst:
            asked = normalize_institution_id(
                request.headers.get("X-Institute-ID")
                or request.headers.get("X-Tenant-ID")
            )
            if asked and asked != session_inst:
                return JSONResponse(
                    status_code=400,
                    content={
                        "detail": "This session belongs to a different institution."
                    },
                )
            request.state.institution_id = session_inst
    # Live updates sent while handling this request go only to this college.
    from utils.websocket_manager import current_college

    current_college.set(
        getattr(request.state, "institution_id", None)
        or normalize_institution_id(
            request.headers.get("X-Institute-ID") or request.headers.get("X-Tenant-ID")
        )
        or "INST_ABC"
    )
    return await call_next(request)


@app.middleware("http")
async def log_request_middleware(request: Request, call_next):
    start_time = time.time()

    response = await call_next(request)

    # Routes that authenticate via get_current_user() already looked up the
    # session and user for their own auth check; it stashes the result on
    # request.state.user so we can reuse it here for the log line instead of
    # re-querying the session/user tables a second time on every request.
    user = getattr(request.state, "user", None)
    user_id = user.user_id if user else "anonymous"
    user_role = user.role if user else "anonymous"

    process_time = (time.time() - start_time) * 1000

    logger.info(
        f"Method: {request.method} | Path: {request.url.path} | "
        f"Status: {response.status_code} | Time: {process_time:.2f}ms | "
        f"User: {user_id} | Role: {user_role} | "
        f"IP: {request.client.host if request.client else 'unknown'}"
    )
    return response


@app.get("/", tags=["root"])
def root_index():
    return {
        "message": "Campus Pulse API is running",
        "docs": "http://127.0.0.1:8000/docs",
        "redoc": "http://127.0.0.1:8000/redoc",
        "health": "http://127.0.0.1:8000/health",
    }


# HEAD is allowed so uptime monitors (e.g. UptimeRobot free plan) can ping without a body.
@app.api_route("/api/health", methods=["GET", "HEAD"], tags=["health"])
@app.api_route("/health", methods=["GET", "HEAD"], tags=["health"])
def health_check():
    db_path = os.environ.get("DATABASE_PATH", "storage/campus_pulse.db")
    db_reachable = False
    scheduler_last_run = None
    try:
        with db_engine.connect(db_path, timeout=3.0) as conn:
            conn.execute("SELECT 1").fetchone()
            db_reachable = True
            try:
                row = conn.execute(
                    "SELECT expires_at FROM scheduler_lock LIMIT 1"
                ).fetchone()
                if row and row[0]:
                    scheduler_last_run = str(row[0])
            except Exception:
                pass
    except Exception:
        db_reachable = False

    if not scheduler_last_run and scheduler:
        scheduler_last_run = getattr(scheduler, "last_run", None)

    return {
        "status": "ok" if db_reachable else "degraded",
        "database": "reachable" if db_reachable else "unreachable",
        "scheduler_last_run": scheduler_last_run,
        "version": "1.0.0",
    }


from api.security import create_ws_ticket, get_current_user
from fastapi import Depends


@app.post("/api/ws-ticket", tags=["auth"])
def api_websocket_ticket(current_user=Depends(get_current_user)):
    ticket = create_ws_ticket(current_user.user_id)
    return {"ticket": ticket, "expires_in": 60}


import traceback

from fastapi.responses import JSONResponse


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Skip logging common HTTPExceptions to keep logs clean
    if hasattr(exc, "status_code") and exc.status_code < 500:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": str(exc.detail) if hasattr(exc, "detail") else str(exc)},
        )

    user_id = "unknown"
    if hasattr(request.state, "user"):
        user_id = getattr(request.state.user, "user_id", "unknown")

    # Sanitize exception message to avoid credential leaks in log files
    raw_msg = f"{type(exc).__name__}: {str(exc)}"
    sanitized_msg = re.sub(r"://([^:]+):([^@]+)@", r"://:***@", raw_msg)
    sanitized_msg = re.sub(
        r"(?i)(password|token|secret)\s*[:=]\s*\S+", r"\1=***", sanitized_msg
    )
    logger.error(
        f"Time: - | User: {user_id} | Route: {request.url.path} | Exception: {sanitized_msg}\nStack Trace:\n{''.join(traceback.format_tb(exc.__traceback__))}"
    )

    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error"},
    )


from api.routers import (
    analytics,
    announcements,
    attachments,
    audit,
    auth,
    backups,
    chat,
    complaints,
    dashboard,
    departments,
    emergency,
    feedback,
    issues,
    leaves,
    locations,
    lost_found,
    notifications,
    platform,
    push,
    reports,
    safety_reports,
    search,
    settings,
    setup,
    supervisor,
    teams,
    users,
)

app.include_router(setup.router)
app.include_router(emergency.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(departments.router)
app.include_router(locations.router)
app.include_router(issues.router)
app.include_router(complaints.router)
app.include_router(dashboard.router)
app.include_router(notifications.router)
app.include_router(settings.router)
app.include_router(attachments.router)
app.include_router(analytics.router)
app.include_router(audit.router)
app.include_router(lost_found.router)
app.include_router(announcements.router)
app.include_router(feedback.router)
app.include_router(safety_reports.router)
app.include_router(reports.router)
app.include_router(search.router)
app.include_router(backups.router)
app.include_router(chat.router)
app.include_router(supervisor.router)
app.include_router(push.router)
app.include_router(teams.router)
app.include_router(leaves.router)

app.include_router(platform.router)

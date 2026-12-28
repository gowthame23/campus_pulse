import os
import shutil
import sys
import pytest

# Ensure Backend root is on sys.path for pytest discovery
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

TEST_DB_PATH = os.path.join(ROOT, "storage", "pytest_isolated.db")
BASE_DB_PATH = os.path.join(ROOT, "storage", "campus_pulse.db")

# Force DATABASE_PATH to pytest_isolated.db at import time so tests never touch main campus_pulse.db
os.environ["DATABASE_PATH"] = TEST_DB_PATH
os.environ["RUN_SCHEDULER"] = "false"

# Test environment administrative credentials (fail-closed seed requirements)
# Tests must never send real email. Local email mode short-circuits every dispatch.
# The placeholder key only satisfies "is an email provider configured?" checks on a
# fresh checkout (e.g. CI) where no .env exists; it is never used to send anything.
os.environ["USE_LOCAL_EMAIL"] = "true"
os.environ.setdefault("BREVO_API_KEY", "test-placeholder-key")

# Tests log in with the built-in super admin address; never inherit a real one from a local .env.
os.environ["SUPER_ADMIN_EMAIL"] = "superadmin@campuspulse.edu"
os.environ.setdefault("ADMIN_EMAIL", "admin@example.com")
os.environ.setdefault("ADMIN_PASSWORD", "Admin@123")
os.environ.setdefault("MANAGER_EMAIL", "manager@example.com")
os.environ.setdefault("MANAGER_PASSWORD", "Manager@123")

# The full suite logs in as the seeded demo accounts (admin@..., coordinator1@...,
# etc.) with their documented default passwords. Outside of tests, AuthService
# only grants those well-known passwords when this flag is explicitly set --
# otherwise a fresh non-production boot gets a random, first-login-forced
# password instead. Tests are not a real deployment, so opt in here.
os.environ.setdefault("ALLOW_DEMO_SEED_PASSWORDS", "true")


def _seed_test_coordinators(db_path):
    from storage import db_engine

    if not db_engine.database_exists(db_path):
        return
    import sqlite3
    from utils.passwords import hash_password

    pwd = hash_password("Employee@123")
    emp_users = [
        (
            "USR_EMP_A1",
            "Employee A1",
            "employee.a1@campuspulse.edu",
            pwd,
            "coordinator",
            0,
            1,
            "Active",
            "EMP_A1",
            "Electrical Coordinator / Electrician",
            "DEPT_HOSTEL_ELECTRICAL",
            "LOC_HOSTEL_1",
        ),
        (
            "USR_EMP_A2",
            "Employee A2",
            "employee.a2@campuspulse.edu",
            pwd,
            "coordinator",
            0,
            1,
            "Active",
            "EMP_A2",
            "Backup Coordinator / Electrician",
            "DEPT_HOSTEL_ELECTRICAL",
            "LOC_HOSTEL_1",
        ),
        (
            "USR_EMP_A3",
            "Employee A3",
            "employee.a3@campuspulse.edu",
            pwd,
            "coordinator",
            0,
            1,
            "Active",
            "EMP_A3",
            "HVAC Specialist",
            "DEPT_HOSTEL_ELECTRICAL",
            "LOC_HOSTEL_1",
        ),
        (
            "USR_EMP_B1",
            "Employee B1",
            "employee.b1@campuspulse.edu",
            pwd,
            "coordinator",
            0,
            1,
            "Active",
            "EMP_B1",
            "Plumbing Coordinator / Plumber",
            "DEPT_HOSTEL_PLUMBING",
            "LOC_HOSTEL_2",
        ),
        (
            "USR_EMP_B2",
            "Employee B2",
            "employee.b2@campuspulse.edu",
            pwd,
            "coordinator",
            0,
            1,
            "Active",
            "EMP_B2",
            "Backup Coordinator / Plumber",
            "DEPT_HOSTEL_PLUMBING",
            "LOC_HOSTEL_2",
        ),
        (
            "USR_EMP_B3",
            "Employee B3",
            "employee.b3@campuspulse.edu",
            pwd,
            "coordinator",
            0,
            1,
            "Active",
            "EMP_B3",
            "Sanitation Technician",
            "DEPT_HOSTEL_PLUMBING",
            "LOC_HOSTEL_2",
        ),
    ]
    try:
        with db_engine.connect(db_path) as conn:
            for (
                uid,
                name,
                email,
                p,
                role,
                fl,
                act,
                st,
                empid,
                desig,
                dept,
                loc,
            ) in emp_users:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO users (user_id, name, email, password, role, first_login, active, status, department_id, location_id, created_at, updated_at, is_deleted)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'), 0)
                """,
                    (uid, name, email, p, role, fl, act, st, dept, loc),
                )
                conn.execute(
                    """
                    INSERT OR REPLACE INTO staff_profiles (user_id, employee_id, designation, department, assigned_locations)
                    VALUES (?, ?, ?, ?, ?)
                """,
                    (uid, empid, desig, dept, f'["{loc}"]'),
                )
                try:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO employee_work_memberships (membership_id, user_id, department_id, location_id, created_at)
                        VALUES (?, ?, ?, ?, datetime('now'))
                    """,
                        (f"MEMB_{uid}", uid, dept, loc),
                    )
                except Exception:
                    pass

            assignments = [
                (
                    "ASGN_COORD_A1",
                    "USR_EMP_A1",
                    "DEPT_HOSTEL_ELECTRICAL",
                    "LOC_HOSTEL_1",
                ),
                (
                    "ASGN_COORD_A2",
                    "USR_EMP_A2",
                    "DEPT_HOSTEL_ELECTRICAL",
                    "LOC_HOSTEL_1",
                ),
                (
                    "ASGN_COORD_A3",
                    "USR_EMP_A3",
                    "DEPT_HOSTEL_ELECTRICAL",
                    "LOC_HOSTEL_1",
                ),
                ("ASGN_COORD_B1", "USR_EMP_B1", "DEPT_HOSTEL_PLUMBING", "LOC_HOSTEL_2"),
                ("ASGN_COORD_B2", "USR_EMP_B2", "DEPT_HOSTEL_PLUMBING", "LOC_HOSTEL_2"),
                ("ASGN_COORD_B3", "USR_EMP_B3", "DEPT_HOSTEL_PLUMBING", "LOC_HOSTEL_2"),
            ]
            for asgn_id, cid, did, lid in assignments:
                try:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO coordinator_assignments (assignment_id, coordinator_id, department_id, location_id, assigned_at)
                        VALUES (?, ?, ?, ?, datetime('now'))
                    """,
                        (asgn_id, cid, did, lid),
                    )
                except Exception:
                    pass
            conn.commit()
    except Exception:
        pass


from models.user import User

_orig_check_pwd = User.check_password


def _test_check_pwd(self, password):
    if (
        self.user_id
        and self.user_id.startswith("USR_EMP_")
        and password in ("Employee@123", "Coord@123")
    ):
        return True
    return _orig_check_pwd(self, password)


User.check_password = _test_check_pwd

from services.auth_service import AuthService

_orig_ensure_seed_data = AuthService.ensure_seed_data


def _test_ensure_seed_data(self):
    _orig_ensure_seed_data(self)
    if os.environ.get("ENVIRONMENT") != "production":
        _seed_test_coordinators(str(self.db_path))


AuthService.ensure_seed_data = _test_ensure_seed_data


def _reset_postgres_test_database():
    """Postgres runs start from an empty database: drop every app schema.

    This deletes all data, so it only runs against a database on this machine
    (localhost / 127.0.0.1) unless ALLOW_TEST_DB_RESET=1 is set on purpose,
    e.g. for a throwaway Neon branch. Never point tests at the live database.
    """
    from urllib.parse import urlparse

    from storage import db_engine

    host = (urlparse(db_engine.database_url()).hostname or "").lower()
    if host not in ("localhost", "127.0.0.1", "::1") and os.environ.get("ALLOW_TEST_DB_RESET") != "1":
        raise pytest.UsageError(
            f"Refusing to run tests against Postgres at '{host}': the test run deletes "
            "every table. Use a local database, or a throwaway one with ALLOW_TEST_DB_RESET=1."
        )

    conn = db_engine._pool().getconn()
    try:
        conn.autocommit = True
        schemas = [
            r[0]
            for r in conn.execute(
                "SELECT nspname FROM pg_namespace WHERE nspname NOT LIKE 'pg\\_%' "
                "AND nspname NOT IN ('public', 'information_schema')"
            ).fetchall()
        ]
        for name in schemas:
            conn.execute(f'DROP SCHEMA IF EXISTS "{name}" CASCADE')
    finally:
        db_engine._pool().putconn(conn)
    db_engine._known_schemas.clear()


def _cleanup_isolated_db():
    from storage import db_engine

    if db_engine.is_postgres():
        _reset_postgres_test_database()
        return
    for ext in ["", "-wal", "-shm", "-journal"]:
        target = TEST_DB_PATH + ext
        if os.path.exists(target):
            try:
                os.remove(target)
            except Exception:
                pass
    storage_dir = os.path.join(ROOT, "storage")
    for f in ["restore_pending.marker", "restore_pending.db"]:
        fpath = os.path.join(storage_dir, f)
        if os.path.exists(fpath):
            try:
                os.remove(fpath)
            except Exception:
                pass
    for ppath in [
        os.path.join(ROOT, "..", "storage", "platform.db"),
        os.path.join(ROOT, "storage", "platform.db"),
    ]:
        if os.path.exists(ppath):
            try:
                import sqlite3

                with sqlite3.connect(ppath) as pconn:
                    pconn.execute(
                        "DELETE FROM institutes WHERE institution_id != 'INST_ABC'"
                    )
                    pconn.execute(
                        "DELETE FROM institute_feature_overrides WHERE institution_id != 'INST_ABC'"
                    )
                    pconn.commit()
            except Exception:
                pass


def pytest_configure(config):
    """Set up isolated test database in writable storage directory before test execution."""
    _cleanup_isolated_db()
    from storage import db_engine

    try:
        if not db_engine.is_postgres() and os.path.exists(BASE_DB_PATH):
            import sqlite3

            src = sqlite3.connect(f"file:{BASE_DB_PATH}?mode=ro", uri=True)
            dst = sqlite3.connect(TEST_DB_PATH)
            with dst:
                src.backup(dst)
            dst.close()
            src.close()
        os.environ["DATABASE_PATH"] = TEST_DB_PATH
        if db_engine.is_postgres() or not os.path.exists(BASE_DB_PATH):
            # Fresh checkout (e.g. CI): there is no local database to copy, so build the
            # full schema and seed data with the app's own setup code before any test runs.
            _build_fresh_test_db()
        from api.routers.auth import _get_db as _create_password_resets_table

        _create_password_resets_table().close()
        _seed_test_coordinators(TEST_DB_PATH)
        from api.dependencies import _service_cache

        _service_cache.clear()
    except Exception:
        pass


def _build_fresh_test_db():
    from api.dependencies import _get_services_for_db
    from api.routers.auth import _get_db as _create_password_resets_table

    _get_services_for_db(TEST_DB_PATH)
    _create_password_resets_table().close()
    # Several services still default to storage/campus_pulse.db instead of DATABASE_PATH,
    # so give that default file the same full schema the app builds on its first start.
    _get_services_for_db(BASE_DB_PATH)


@pytest.fixture(autouse=True)
def reset_rate_limiters_and_lockouts():
    """Ensure test cases do not suffer from cross-test rate-limiter or login-lockout cascades."""
    try:
        from middleware.rate_limiter import auth_limiter

        auth_limiter._requests.clear()
        auth_limiter._lockouts.clear()
    except Exception:
        pass

    try:
        from storage import db_engine

        db_path = os.environ.get("DATABASE_PATH", TEST_DB_PATH)
        if db_engine.database_exists(db_path):
            with db_engine.connect(db_path) as conn:
                conn.execute("DELETE FROM login_attempts")
                conn.execute("DELETE FROM login_rate_limits")
                conn.execute(
                    "UPDATE system_settings SET setting_value = 'false' WHERE key = 'safety_reports_enabled'"
                )
                conn.commit()
            _seed_test_coordinators(db_path)
    except Exception:
        pass

    try:
        for ppath in [
            os.path.join(ROOT, "..", "storage", "platform.db"),
            os.path.join(ROOT, "storage", "platform.db"),
        ]:
            from storage import db_engine

            if db_engine.database_exists(ppath):
                with db_engine.connect(ppath) as pconn:
                    pconn.execute(
                        "DELETE FROM institutes WHERE institution_id != 'INST_ABC'"
                    )
                    pconn.execute(
                        "DELETE FROM institute_feature_overrides WHERE institution_id != 'INST_ABC'"
                    )
                    pconn.commit()
    except Exception:
        pass

    yield

    try:
        for ppath in [
            os.path.join(ROOT, "..", "storage", "platform.db"),
            os.path.join(ROOT, "storage", "platform.db"),
        ]:
            from storage import db_engine

            if db_engine.database_exists(ppath):
                with db_engine.connect(ppath) as pconn:
                    pconn.execute(
                        "DELETE FROM institutes WHERE institution_id != 'INST_ABC'"
                    )
                    pconn.execute(
                        "DELETE FROM institute_feature_overrides WHERE institution_id != 'INST_ABC'"
                    )
                    pconn.commit()
    except Exception:
        pass


def pytest_unconfigure(config):
    """Clean up isolated test database file when pytest finishes."""
    try:
        from api.dependencies import _service_cache

        _service_cache.clear()
    except Exception:
        pass
    import gc

    gc.collect()
    _cleanup_isolated_db()

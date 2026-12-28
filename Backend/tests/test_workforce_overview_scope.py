"""GET /teams/employees-overview (the coordinator Workforce tab).

Coordinators only see the members of the teams they run, as coordinator or backup
coordinator (the same rule as the coordinator password reset). Administrators and
App Managers still see every active employee and coordinator. Other roles get 403.
"""

from storage import db_engine
import os
import sqlite3
import uuid

import pytest
from fastapi.testclient import TestClient

from api.dependencies import get_team_service
from api.main import app
from middleware.rate_limiter import auth_limiter
from utils.passwords import hash_password

client = TestClient(app)

OVERVIEW_URL = "/teams/employees-overview"
PASSWORD = "Workforce@123"
DEPARTMENT_ID = "DEPT_HOSTEL_ELECTRICAL"
LOCATION_ID = "LOC_HOSTEL_1"


def _db_path():
    return os.environ.get("DATABASE_PATH", "storage/campus_pulse.db")


def _login(username, password=PASSWORD):
    auth_limiter._requests.clear()
    auth_limiter._lockouts.clear()
    res = client.post("/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, f"Login failed for {username}: {res.text}"
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _overview_ids(headers):
    res = client.get(OVERVIEW_URL, headers=headers)
    assert res.status_code == 200, res.text
    return {emp["user_id"] for emp in res.json()}


@pytest.fixture
def two_teams():
    """Team A: run by coord_a, members emp_a1 and emp_a2.
    Team B: run by coord_b with backup coord_b_backup, member emp_b1.
    emp_none is an active employee on no team."""
    suffix = uuid.uuid4().hex[:8]
    roles = {
        "coord_a": "coordinator",
        "coord_b": "coordinator",
        "coord_b_backup": "coordinator",
        "emp_a1": "employee",
        "emp_a2": "employee",
        "emp_b1": "employee",
        "emp_none": "employee",
    }
    users = {
        key: {
            "user_id": f"USR_WF_{key.upper()}_{suffix}",
            "email": f"wf_{key}_{suffix}@probe.edu",
            "role": role,
        }
        for key, role in roles.items()
    }
    team_a = f"TEAM_WF_A_{suffix}"
    team_b = f"TEAM_WF_B_{suffix}"
    password_hash = hash_password(PASSWORD)

    with db_engine.connect(_db_path()) as conn:
        for key, user in users.items():
            conn.execute(
                """
                INSERT INTO users (user_id, name, email, password, role, first_login, active, status,
                                   department_id, location_id, created_at, updated_at, is_deleted)
                VALUES (?, ?, ?, ?, ?, 0, 1, 'Active', ?, ?, datetime('now'), datetime('now'), 0)
                """,
                (
                    user["user_id"],
                    f"Workforce {key}",
                    user["email"],
                    password_hash,
                    user["role"],
                    DEPARTMENT_ID,
                    LOCATION_ID,
                ),
            )
        conn.execute(
            "INSERT INTO teams (team_id, name, department_id, coordinator_id, backup_coordinator_id, active, created_at) "
            "VALUES (?, ?, ?, ?, NULL, 1, datetime('now'))",
            (team_a, f"Workforce Team A {suffix}", DEPARTMENT_ID, users["coord_a"]["user_id"]),
        )
        conn.execute(
            "INSERT INTO teams (team_id, name, department_id, coordinator_id, backup_coordinator_id, active, created_at) "
            "VALUES (?, ?, ?, ?, ?, 1, datetime('now'))",
            (
                team_b,
                f"Workforce Team B {suffix}",
                DEPARTMENT_ID,
                users["coord_b"]["user_id"],
                users["coord_b_backup"]["user_id"],
            ),
        )
        for team_id, member in (
            (team_a, "emp_a1"),
            (team_a, "emp_a2"),
            (team_b, "emp_b1"),
        ):
            conn.execute(
                "INSERT INTO team_members (team_id, user_id) VALUES (?, ?)",
                (team_id, users[member]["user_id"]),
            )
        conn.commit()

    yield users

    with db_engine.connect(_db_path()) as conn:
        conn.execute("DELETE FROM team_members WHERE team_id IN (?, ?)", (team_a, team_b))
        conn.execute("DELETE FROM teams WHERE team_id IN (?, ?)", (team_a, team_b))
        user_ids = [u["user_id"] for u in users.values()]
        placeholders = ",".join("?" * len(user_ids))
        conn.execute(
            f"DELETE FROM user_sessions WHERE user_id IN ({placeholders})", user_ids
        )
        conn.execute(f"DELETE FROM users WHERE user_id IN ({placeholders})", user_ids)
        conn.commit()


def test_coordinator_sees_only_their_own_team(two_teams):
    users = two_teams
    ids = _overview_ids(_login(users["coord_a"]["email"]))
    assert ids == {users["emp_a1"]["user_id"], users["emp_a2"]["user_id"]}


def test_coordinator_sees_nothing_from_other_teams(two_teams):
    users = two_teams
    ids_a = _overview_ids(_login(users["coord_a"]["email"]))
    for outsider in ("emp_b1", "emp_none", "coord_b", "coord_b_backup"):
        assert users[outsider]["user_id"] not in ids_a

    # Team B's coordinator and its backup coordinator both see only team B.
    team_b_only = {users["emp_b1"]["user_id"]}
    assert _overview_ids(_login(users["coord_b"]["email"])) == team_b_only
    assert _overview_ids(_login(users["coord_b_backup"]["email"])) == team_b_only


def test_admin_and_app_manager_results_unchanged(two_teams):
    users = two_teams
    with db_engine.connect(_db_path()) as conn:
        roles = dict(
            conn.execute(
                "SELECT user_id, role FROM users WHERE user_id IN ('USR_ADMIN', 'USR_MANAGER')"
            ).fetchall()
        )
        everyone = {
            row[0]
            for row in conn.execute(
                "SELECT user_id FROM users WHERE role IN ('employee', 'coordinator') "
                "AND active = 1 AND (is_deleted = 0 OR is_deleted IS NULL)"
            )
        }
    assert roles == {"USR_ADMIN": "administrator", "USR_MANAGER": "app_manager"}

    # The unfiltered service result is what Administrators and App Managers got before.
    expected = get_team_service().list_employees_overview(caller_user=None)
    for username, password in (
        ("admin@example.com", "Admin@123"),
        ("manager@example.com", "Manager@123"),
    ):
        res = client.get(OVERVIEW_URL, headers=_login(username, password))
        assert res.status_code == 200, res.text
        data = res.json()
        assert data == expected
        assert {emp["user_id"] for emp in data} == everyone
        assert all(u["user_id"] in everyone for u in users.values())


def test_other_roles_still_forbidden(two_teams):
    users = two_teams
    with db_engine.connect(_db_path()) as conn:
        roles = dict(
            conn.execute(
                "SELECT user_id, role FROM users WHERE user_id IN ('USR_STUDENT', 'USR_WARDEN')"
            ).fetchall()
        )
    assert roles == {"USR_STUDENT": "student", "USR_WARDEN": "location_in_charge"}

    for username, password in (
        ("student@example.com", "Student@123"),
        ("warden@example.com", "Warden@123"),
        ("superadmin@campuspulse.edu", "Superadmin@123"),
    ):
        res = client.get(OVERVIEW_URL, headers=_login(username, password))
        assert res.status_code == 403, f"{username}: {res.status_code} {res.text}"


def test_worker_account_running_no_team_sees_nothing(two_teams):
    # Accounts stored with the deprecated "employee" role are loaded as Coordinators,
    # so the coordinator rule applies: a worker who runs no team sees an empty list.
    users = two_teams
    assert _overview_ids(_login(users["emp_a1"]["email"])) == set()

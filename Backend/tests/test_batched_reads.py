"""List endpoints load related rows in batches, not once per row.

Before: list_teams ran 3 extra queries per team (locations, members,
coordinator leave), get_user_teams 2 per team, and the chat inbox 2 per
conversation (last message, unread count). The values are unchanged; these
tests check the values and that the number of queries on the service's own
connection does not grow with the number of rows.
"""

from storage import db_engine
import sqlite3
import uuid
from datetime import date, timedelta

import pytest

from api.dependencies import get_chat_service, get_team_service
from api.main import app  # noqa: F401  (builds and seeds the test database)
from utils.db import get_db_path

TODAY = date.today()


def _count_selects(service):
    """Patch service._connect so every SELECT on its connections is counted."""
    original = service._connect
    counter = {"selects": 0}

    def counting_connect():
        conn = original()
        conn.set_trace_callback(
            lambda sql: counter.__setitem__(
                "selects",
                counter["selects"] + (sql.lstrip().upper().startswith("SELECT")),
            )
        )
        return conn

    service._connect = counting_connect
    return counter, lambda: setattr(service, "_connect", original)


@pytest.fixture
def teams_fixture():
    """n teams, each with 2 locations, 2 members and a coordinator; the first
    team's coordinator is on leave today."""
    suffix = uuid.uuid4().hex[:8]
    created = []

    def make(n):
        with db_engine.connect(get_db_path()) as conn:
            for i in range(n):
                tid = f"TEAM_BATCH_{suffix}_{len(created)}"
                coord = f"USR_BATCH_C_{suffix}_{len(created)}"
                conn.execute(
                    "INSERT INTO teams (team_id, name, department_id, coordinator_id, active, created_at) "
                    "VALUES (?, ?, 'DEPT_BATCH', ?, 1, datetime('now'))",
                    (tid, f"zz batch {suffix} {len(created)}", coord),
                )
                for loc in ("LOC_B1", "LOC_B2"):
                    conn.execute(
                        "INSERT INTO team_locations (team_id, location_id) VALUES (?, ?)",
                        (tid, f"{loc}_{tid}"),
                    )
                for m in ("M1", "M2", "SHARED"):
                    uid = f"USR_BATCH_{m}_{suffix}" if m == "SHARED" else f"USR_BATCH_{m}_{tid}"
                    conn.execute(
                        "INSERT INTO team_members (team_id, user_id) VALUES (?, ?)",
                        (tid, uid),
                    )
                if not created:
                    for k, (start, end) in enumerate(
                        [(-3, -1), (-1, 2), (0, 5)]  # past leave + two current ones
                    ):
                        conn.execute(
                            "INSERT INTO user_leaves (leave_id, user_id, from_date, to_date, reason, set_by, created_at) "
                            "VALUES (?, ?, ?, ?, 'test', 'test', datetime('now'))",
                            (
                                f"LV_{tid}_{k}",
                                coord,
                                (TODAY + timedelta(days=start)).isoformat(),
                                (TODAY + timedelta(days=end)).isoformat(),
                            ),
                        )
                created.append((tid, coord))
        return created

    yield make, suffix

    with db_engine.connect(get_db_path()) as conn:
        for tid, coord in created:
            conn.execute("DELETE FROM team_locations WHERE team_id = ?", (tid,))
            conn.execute("DELETE FROM team_members WHERE team_id = ?", (tid,))
            conn.execute("DELETE FROM teams WHERE team_id = ?", (tid,))
            conn.execute("DELETE FROM user_leaves WHERE user_id = ?", (coord,))


def _batch_teams(teams, suffix):
    return [t for t in teams if t["team_id"].startswith(f"TEAM_BATCH_{suffix}")]


def test_list_teams_values(teams_fixture):
    make, suffix = teams_fixture
    created = make(3)
    teams = _batch_teams(get_team_service().list_teams(), suffix)
    assert [t["team_id"] for t in teams] == [tid for tid, _ in created]

    first = teams[0]
    assert sorted(first["location_ids"]) == sorted(
        [f"LOC_B1_{first['team_id']}", f"LOC_B2_{first['team_id']}"]
    )
    assert sorted(first["member_ids"]) == sorted(
        [
            f"USR_BATCH_M1_{first['team_id']}",
            f"USR_BATCH_M2_{first['team_id']}",
            f"USR_BATCH_SHARED_{suffix}",
        ]
    )
    # on leave: the current leave that ends last
    assert first["coordinator_on_leave"] is True
    assert first["coordinator_leave_until"] == (TODAY + timedelta(days=5)).isoformat()
    assert teams[1]["coordinator_on_leave"] is False
    assert teams[1]["coordinator_leave_until"] is None


def test_list_teams_query_count_does_not_grow(teams_fixture):
    make, suffix = teams_fixture
    svc = get_team_service()

    make(2)
    counter, restore = _count_selects(svc)
    try:
        svc.list_teams()
        small = counter["selects"]
        make(6)
        counter["selects"] = 0
        svc.list_teams()
        large = counter["selects"]
    finally:
        restore()
    assert large == small, f"{small} queries for fewer teams, {large} for 6 more"


def test_get_user_teams_values_and_queries(teams_fixture):
    make, suffix = teams_fixture
    created = make(4)
    svc = get_team_service()
    counter, restore = _count_selects(svc)
    try:
        teams = svc.get_user_teams(f"USR_BATCH_SHARED_{suffix}")
    finally:
        restore()
    assert sorted(t["team_id"] for t in teams) == sorted(tid for tid, _ in created)
    for t in teams:
        assert len(t["location_ids"]) == 2
        assert len(t["member_ids"]) == 3
    assert counter["selects"] <= 3


@pytest.fixture
def chats():
    suffix = uuid.uuid4().hex[:8]
    me = f"USR_CHAT_ME_{suffix}"
    convs = []

    def make(n):
        with db_engine.connect(get_db_path()) as conn:
            for _ in range(n):
                other = f"USR_CHAT_O{len(convs)}_{suffix}"
                cid = f"dm:{me}:{other}"
                for k, (sender, read, text) in enumerate(
                    [(other, 1, "hi"), (other, 0, "are you there"), (me, 0, "yes")]
                ):
                    conn.execute(
                        "INSERT INTO chat_messages (message_id, conversation_id, sender_id, content, created_at, is_read) "
                        "VALUES (?, ?, ?, ?, ?, ?)",
                        (
                            f"MSG_{cid}_{k}",
                            cid,
                            sender,
                            f"{text} {len(convs)}",
                            f"2026-12-0{len(convs) + 1}T10:0{k}:00",
                            read,
                        ),
                    )
                convs.append(cid)
        return convs

    yield make, me

    with db_engine.connect(get_db_path()) as conn:
        for cid in convs:
            conn.execute("DELETE FROM chat_messages WHERE conversation_id = ?", (cid,))


def test_chat_inbox_values_and_queries(chats):
    make, me = chats
    svc = get_chat_service()

    make(2)
    counter, restore = _count_selects(svc)
    try:
        svc.list_conversations(me)
        small = counter["selects"]
        convs = make(5)
        counter["selects"] = 0
        inbox = svc.list_conversations(me)
        large = counter["selects"]
    finally:
        restore()

    assert [c["conversation_id"] for c in inbox] == list(reversed(convs))
    newest = inbox[0]
    assert newest["last_message"] == "yes 6"
    assert newest["last_sender"] == me
    assert newest["last_at"] == "2026-12-07T10:02:00"
    assert newest["unread_count"] == 1  # only the other person's unread message
    assert large == small, f"{small} queries for 2 chats, {large} for 7"

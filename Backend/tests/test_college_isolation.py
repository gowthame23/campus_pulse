"""One college's users must never reach another college's data.

Every new college reuses the same seeded user ids (USR_ADMIN, USR_STUDENT, ...),
so the college has to come from the session, fixed at login. Before this was
fixed, sending another college's code in X-Institute-ID was enough to read and
write that college's records.
"""

import os
import sys
import uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from fastapi.testclient import TestClient

from api.main import app
from middleware.rate_limiter import auth_limiter

client = TestClient(app)


def _reset_limiter():
    auth_limiter._requests.clear()
    auth_limiter._lockouts.clear()


def _login(username, password, college=None):
    _reset_limiter()
    headers = {"X-Institute-ID": college} if college else {}
    res = client.post(
        "/auth/login",
        json={"username": username, "password": password},
        headers=headers,
    )
    return res


def _bearer(token, college=None):
    headers = {"Authorization": f"Bearer {token}"}
    if college:
        headers["X-Institute-ID"] = college
    return headers


def _new_college():
    sa = _login("superadmin@campuspulse.edu", "Superadmin@123")
    assert sa.status_code == 200
    code = f"ISO{uuid.uuid4().hex[:5].upper()}"
    admin_email = f"admin_{code.lower()}@iso.edu"
    res = client.post(
        "/platform/institutions",
        json={
            "name": f"Isolation College {code}",
            "code": code,
            "admin_name": "Isolation Admin",
            "admin_email": admin_email,
            "admin_password": "IsoAdmin@12345",
        },
        headers=_bearer(sa.json()["access_token"]),
    )
    assert res.status_code == 201, res.text
    return res.json()["institution_id"], admin_email


def test_other_college_header_is_refused_and_data_stays_apart():
    college, other_admin_email = _new_college()

    other = _login(other_admin_email, "IsoAdmin@12345", college)
    assert other.status_code == 200
    other_token = other.json()["access_token"]
    secret = f"ISO SECRET {uuid.uuid4().hex[:6]}"
    made = client.post(
        "/departments",
        json={"name": secret, "sla_days": 3},
        headers=_bearer(other_token, college),
    )
    # A first-login admin must change the password first; either way the
    # department must never be visible from the default college below.
    if made.status_code == 403:
        changed = client.post(
            "/auth/change-password",
            json={
                "current_password": "IsoAdmin@12345",
                "new_password": "IsoAdmin@67890",
                "old_password": "IsoAdmin@12345",
                "confirm_password": "IsoAdmin@67890",
            },
            headers=_bearer(other_token),
        )
        assert changed.status_code in (200, 204), changed.text
        other_token = _login(other_admin_email, "IsoAdmin@67890", college).json()[
            "access_token"
        ]
        made = client.post(
            "/departments",
            json={"name": secret, "sla_days": 3},
            headers=_bearer(other_token),
        )
    assert made.status_code == 201, made.text

    admin = _login("admin@example.com", "Admin@123")
    assert admin.status_code == 200
    admin_token = admin.json()["access_token"]

    # Pointing a default-college session at the other college is refused.
    peek = client.get("/departments", headers=_bearer(admin_token, college))
    assert peek.status_code == 400
    plant = client.post(
        "/departments",
        json={"name": "PLANTED", "sla_days": 3},
        headers=_bearer(admin_token, college),
    )
    assert plant.status_code == 400

    # Without the header the admin sees only their own college.
    own = client.get("/departments", headers=_bearer(admin_token))
    assert own.status_code == 200
    assert secret not in own.text

    # The other college's session stays in its college even with no header.
    theirs = client.get("/departments", headers=_bearer(other_token))
    assert secret in theirs.text
    assert "PLANTED" not in theirs.text


def test_new_college_admin_is_not_copied_into_the_default_college():
    _college, other_admin_email = _new_college()
    res = _login(other_admin_email, "IsoAdmin@12345")
    assert res.status_code == 401


class _FakeSocket:
    def __init__(self):
        self.sent = []

    async def accept(self):
        pass

    async def send_json(self, message):
        self.sent.append(message)


def test_live_updates_stay_inside_one_college():
    """Two colleges both have a USR_ADMIN. A push in one must not reach the other."""
    import asyncio

    from starlette.concurrency import run_in_threadpool

    from utils.websocket_manager import ConnectionManager, current_college

    hub = ConnectionManager()
    ours, theirs = _FakeSocket(), _FakeSocket()

    async def scenario():
        await hub.connect(ours, "USR_ADMIN", "INST_ABC")
        await hub.connect(theirs, "USR_ADMIN", "INST_OTHER")
        await hub.broadcast_to_target("USR_ADMIN", {"n": 1}, "INST_OTHER")
        token = current_college.set("INST_ABC")
        try:
            await hub.broadcast_all({"n": 2})
            # Sync route code runs in a worker thread; it must still see the
            # college the request middleware set.
            seen = await run_in_threadpool(current_college.get)
        finally:
            current_college.reset(token)
        return seen

    seen = asyncio.run(scenario())
    assert seen == "INST_ABC"
    assert ours.sent == [{"n": 2}]
    assert theirs.sent == [{"n": 1}]
    assert hub.is_online("USR_ADMIN", "INST_OTHER")
    assert not hub.is_online("USR_NOBODY", "INST_ABC")


def test_live_update_ticket_keeps_the_users_college():
    from api.security import consume_ws_ticket

    college, other_admin_email = _new_college()
    login = _login(other_admin_email, "IsoAdmin@12345", college)
    token = login.json()["access_token"]
    # First login: set a real password so the account may use live updates.
    changed = client.post(
        "/auth/change-password",
        json={
            "current_password": "IsoAdmin@12345",
            "new_password": "IsoAdmin@67890",
            "old_password": "IsoAdmin@12345",
            "confirm_password": "IsoAdmin@67890",
        },
        headers=_bearer(token),
    )
    assert changed.status_code in (200, 204), changed.text
    token = _login(other_admin_email, "IsoAdmin@67890", college).json()["access_token"]

    ticket = client.post("/auth/ws-ticket", headers=_bearer(token)).json()["ticket"]
    user = consume_ws_ticket(ticket)
    assert user is not None
    assert user.institution_id == college
    assert user.email == other_admin_email

    admin = _login("admin@example.com", "Admin@123").json()["access_token"]
    ticket = client.post("/auth/ws-ticket", headers=_bearer(admin)).json()["ticket"]
    assert consume_ws_ticket(ticket).institution_id == "INST_ABC"


def test_new_college_has_no_copies_of_the_public_demo_logins():
    college, _admin = _new_college()
    for email, password in (
        ("student1@campuspulse.edu", "Student@123"),
        ("coordinator1@campuspulse.edu", "Coord@123"),
        ("superadmin@campuspulse.edu", "Superadmin@123"),
    ):
        res = _login(email, password, college)
        assert res.status_code == 401, (email, res.status_code)

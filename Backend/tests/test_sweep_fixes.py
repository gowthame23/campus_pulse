"""Bugs found by sending every route odd input and other people's ids.

Each test here used to fail in one of three ways: a server error (500), an
"OK" reply for something that was not done, or a student reading a staff-only
announcement by its id.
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


def _token(username, password):
    auth_limiter._requests.clear()
    auth_limiter._lockouts.clear()
    res = client.post("/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_student_cannot_open_an_announcement_they_cannot_list():
    admin = _token("admin@example.com", "Admin@123")
    student = _token("student1@campuspulse.edu", "Student@123")
    title = f"Not yet {uuid.uuid4().hex[:6]}"
    made = client.post(
        "/announcements",
        json={
            "title": title,
            "content": "Only staff should see this before it goes out.",
            "publish_at": "2099-01-01 09:00:00",
        },
        headers=admin,
    )
    assert made.status_code in (200, 201), made.text
    ann_id = made.json()["announcement_id"]

    assert title not in client.get("/announcements", headers=student).text
    for method, path in (
        ("get", f"/announcements/{ann_id}"),
        ("get", f"/announcements/{ann_id}/attachments"),
        ("post", f"/announcements/{ann_id}/read"),
        ("put", f"/announcements/{ann_id}/acknowledge"),
    ):
        res = getattr(client, method)(path, headers=student)
        assert res.status_code == 404, (path, res.status_code)

    # Staff still see it.
    assert client.get(f"/announcements/{ann_id}", headers=admin).status_code == 200


def test_reading_an_unknown_announcement_is_not_found():
    student = _token("student1@campuspulse.edu", "Student@123")
    res = client.post("/announcements/ANN-DOES-NOT-EXIST/read", headers=student)
    assert res.status_code == 404


def test_deleting_someone_elses_saved_search_says_not_found():
    student = _token("student1@campuspulse.edu", "Student@123")
    res = client.delete("/search/saved/SS-NOT-MINE", headers=student)
    assert res.status_code == 404


def test_lost_found_report_with_a_place_filter_works():
    admin = _token("admin@example.com", "Admin@123")
    res = client.get("/reports/lost-found?location_id=LOC_HOSTEL_1", headers=admin)
    assert res.status_code == 200, res.text


def test_odd_input_gets_a_clear_refusal_not_a_server_error():
    admin = _token("admin@example.com", "Admin@123")
    res = client.post(
        "/platform/support",
        json={"title": "Help", "description": "Something broke", "priority": None},
        headers=admin,
    )
    assert res.status_code == 422
    res = client.post(
        "/locations/create-from-spot",
        json={"location_id": "LOC-NOT-THERE", "spot_name": "Room 1"},
        headers=admin,
    )
    assert res.status_code in (404, 422)

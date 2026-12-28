import pytest
import sys
import os
import uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from fastapi.testclient import TestClient
from api.main import app
from api.dependencies import db_path, notification_service
from middleware.rate_limiter import auth_limiter

client = TestClient(app)


def _reset_limiter():
    auth_limiter._requests.clear()
    auth_limiter._lockouts.clear()


def _get_student_headers():
    _reset_limiter()
    login_res = client.post(
        "/auth/login",
        json={"username": "student@example.com", "password": "Student@123"},
    )
    token = login_res.json()["access_token"]
    user_id = login_res.json().get("user", {}).get("user_id") or "USR_STUDENT_EX"
    return {"Authorization": f"Bearer {token}"}, user_id


def test_workflow_7_publish_and_structured_payload():
    _, user_id = _get_student_headers()
    # Publish notification to student
    notif = notification_service.publish(
        receiver_id=user_id,
        title="Test Notification Title",
        message="Test notification message content.",
        module="Complaint",
        notification_type="complaint_updated",
        reference_type="Complaint",
        reference_id="CP-2026-TEST",
        priority="High",
    )
    assert notif is not None
    assert "payload" in notif
    assert notif["payload"]["type"] == "complaint_updated"
    assert notif["payload"]["reference_id"] == "CP-2026-TEST"


def test_workflow_7_notification_endpoints():
    std_headers, user_id = _get_student_headers()

    # 1. Publish fresh notification
    ref_id = f"REF-{uuid.uuid4().hex[:6]}"
    notif = notification_service.publish(
        receiver_id=user_id,
        title="Complaint Resolved Notification",
        message="Your complaint has been resolved.",
        module="Complaint",
        notification_type="complaint_resolved",
        reference_type="Complaint",
        reference_id=ref_id,
        priority="Medium",
    )
    nid = notif["notification_id"]

    # 2. Get unread count
    cnt_res = client.get("/notifications/unread-count", headers=std_headers)
    assert cnt_res.status_code == 200
    assert cnt_res.json()["unread_count"] >= 1

    # 3. List notifications
    list_res = client.get("/notifications", headers=std_headers)
    assert list_res.status_code == 200
    data = list_res.json()
    assert any(n["notification_id"] == nid for n in data)

    # Verify structured payload present in list item
    target_notif = next(n for n in data if n["notification_id"] == nid)
    assert "payload" in target_notif
    assert target_notif["payload"]["type"] == "complaint_resolved"

    # 4. Mark single notification as read
    read_res = client.patch(f"/notifications/{nid}/read", headers=std_headers)
    assert read_res.status_code == 200

    # 5. Mark all as read
    all_read = client.post("/notifications/mark-all-read", headers=std_headers)
    assert all_read.status_code == 200

    # 6. Delete single notification
    del_res = client.delete(f"/notifications/{nid}", headers=std_headers)
    assert del_res.status_code == 200


def test_role_wide_notification_can_be_marked_read():
    # A notification sent to the whole "student" role is listed for a student,
    # so the student must also be able to mark it read (this used to return 404).
    std_headers, _ = _get_student_headers()
    notif = notification_service.publish(
        receiver_id="student",
        title="Water off tomorrow",
        message="Hostel water supply is off from 9 to 11.",
        module="Announcement",
        notification_type="announcement",
        reference_type="Announcement",
        reference_id=f"ANN-{uuid.uuid4().hex[:6]}",
        priority="Low",
    )
    nid = notif["notification_id"]
    listed = client.get("/notifications", headers=std_headers).json()
    assert any(n["notification_id"] == nid for n in listed)
    res = client.put(f"/notifications/{nid}/read", headers=std_headers)
    assert res.status_code == 200


def test_cannot_mark_someone_elses_notification_read():
    std_headers, _ = _get_student_headers()
    notif = notification_service.publish(
        receiver_id="USR_SOMEONE_ELSE",
        title="Private",
        message="Not for this student.",
        module="Complaint",
        notification_type="complaint_updated",
        reference_type="Complaint",
        reference_id=f"CP-{uuid.uuid4().hex[:6]}",
        priority="Low",
    )
    res = client.put(f"/notifications/{notif['notification_id']}/read", headers=std_headers)
    assert res.status_code == 404

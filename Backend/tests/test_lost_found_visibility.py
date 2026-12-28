"""Lost & found visibility is deny-by-default.

Before: the scope check ended with `return True`, so roles it didn't list
(employee, super_admin, unknown roles) could open any private item, and the
item list showed every private item to all non-student roles.

Now:
- admins (administrator / super_admin) see everything;
- location staff see private items only in their assigned locations;
- everyone else (student, employee, unknown) sees Public items and own reports.
"""

from storage import db_engine
import os
import sys
from types import SimpleNamespace

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from services.lost_found.items_query_mixin import LostFoundItemsQueryMixin  # noqa: E402


class _StubAuth:
    """Location assignments: warden W1 -> LOC_A, manager M1 -> LOC_A, coordinator C1 -> LOC_A."""

    def is_warden_assigned(self, user_id, loc):
        return user_id == "W1" and loc == "LOC_A"

    def is_app_manager_assigned(self, user_id, loc):
        return user_id == "M1" and loc == "LOC_A"

    def list_coordinator_assignments(self, coordinator_id):
        return [{"location_id": "LOC_A"}] if coordinator_id == "C1" else []


class _Svc(LostFoundItemsQueryMixin):
    def __init__(self):
        self.auth_service = _StubAuth()


svc = _Svc()

PRIVATE_A = {"item_id": "I1", "visibility": "Private", "location_id": "LOC_A", "reported_by": "S9"}
PRIVATE_B = {"item_id": "I2", "visibility": "Private", "location_id": "LOC_B", "reported_by": "S9"}
PUBLIC_B = {"item_id": "I3", "visibility": "Public", "location_id": "LOC_B", "reported_by": "S9"}


def test_admins_see_private_items_everywhere():
    for role in ("Administrator", "super_admin", "admin"):
        assert svc.can_view_item(PRIVATE_B, role, "X")


def test_employee_and_unknown_roles_no_longer_see_private_items():
    for role in ("employee", "student", "made_up_role", "", None):
        assert not svc.staff_scope_allows(PRIVATE_A, role, "E1")
        assert not svc.can_view_item(PRIVATE_A, role, "E1")


def test_everyone_sees_public_items_and_own_reports():
    for role in ("employee", "student", "coordinator", "location_in_charge"):
        assert svc.can_view_item(PUBLIC_B, role, "U1")
    own = dict(PRIVATE_B, reported_by="E1")
    assert svc.can_view_item(own, "employee", "E1")


def test_location_staff_only_see_private_items_in_their_locations():
    assert svc.can_view_item(PRIVATE_A, "location_in_charge", "W1")
    assert not svc.can_view_item(PRIVATE_B, "location_in_charge", "W1")
    assert svc.can_view_item(PRIVATE_A, "app_manager", "M1")
    assert not svc.can_view_item(PRIVATE_B, "app_manager", "M1")
    assert svc.can_view_item(PRIVATE_A, "coordinator", "C1")
    assert not svc.can_view_item(PRIVATE_B, "coordinator", "C1")


def test_list_filters_private_items_for_location_staff(tmp_path):
    """list_items applies the same rule as the detail view."""
    import sqlite3

    db = tmp_path / "lf.db"
    conn = db_engine.connect(db)
    conn.execute(
        "CREATE TABLE users (user_id TEXT, name TEXT)"
    )
    conn.execute(
        """CREATE TABLE lost_found_items (item_id TEXT, title TEXT, description TEXT,
        brand TEXT, color TEXT, serial_number TEXT, report_type TEXT, category TEXT,
        status TEXT, building_id TEXT, location_id TEXT, visibility TEXT,
        reported_by TEXT, is_hidden INTEGER, is_deleted INTEGER, created_at TEXT)"""
    )
    rows = [
        ("I1", "LOC_A", "Private"),
        ("I2", "LOC_B", "Private"),
        ("I3", "LOC_B", "Public"),
    ]
    for item_id, loc, vis in rows:
        conn.execute(
            "INSERT INTO lost_found_items (item_id, title, location_id, building_id, visibility,"
            " reported_by, is_hidden, is_deleted, created_at, status)"
            " VALUES (?, 't', ?, ?, ?, 'S9', 0, 0, '2026-01-01', 'Open')",
            (item_id, loc, loc, vis),
        )
    conn.commit()
    conn.close()

    class _DbSvc(_Svc):
        def __init__(self):
            super().__init__()
            self.db_path = str(db)

        def _row_to_dict(self, row):
            return dict(row) if row else None

    s = _DbSvc()

    def ids(role, uid):
        user = SimpleNamespace(role=role, user_id=uid)
        return sorted(i["item_id"] for i in s.list_items(user=user))

    assert ids("administrator", "A1") == ["I1", "I2", "I3"]
    assert ids("location_in_charge", "W1") == ["I1", "I3"]
    assert ids("employee", "E1") == ["I3"]
    assert ids("student", "S1") == ["I3"]

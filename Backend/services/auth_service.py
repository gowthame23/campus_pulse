import sqlite3
from storage import db_engine
from pathlib import Path

from services.auth.activation_mixin import AuthActivationMixin
from services.auth.authentication_mixin import AuthAuthenticationMixin
from services.auth.constants import _DUMMY_PASSWORD_HASH, DEMO_ACCOUNTS, is_demo_mode
from services.auth.coordinator_crud_mixin import AuthCoordinatorCrudMixin
from services.auth.coordinator_lookup_mixin import AuthCoordinatorLookupMixin
from services.auth.directory_mixin import AuthDirectoryMixin
from services.auth.location_role_assignments_mixin import (
    AuthLocationRoleAssignmentsMixin,
)
from services.auth.seed_mixin import AuthSeedMixin
from services.auth.user_assignments_mixin import AuthUserAssignmentsMixin
from services.auth.user_crud_mixin import AuthUserCrudMixin
from services.auth.user_deletion_mixin import AuthUserDeletionMixin
from services.auth.user_profile_status_mixin import AuthUserProfileStatusMixin
from services.auth.user_queries_mixin import AuthUserQueriesMixin
from storage.sqlite_repository import SQLiteRepository

__all__ = ["AuthService", "DEMO_ACCOUNTS", "is_demo_mode", "_DUMMY_PASSWORD_HASH"]


class AuthService(
    AuthSeedMixin,
    AuthUserQueriesMixin,
    AuthUserCrudMixin,
    AuthUserProfileStatusMixin,
    AuthUserDeletionMixin,
    AuthAuthenticationMixin,
    AuthDirectoryMixin,
    AuthActivationMixin,
    AuthCoordinatorCrudMixin,
    AuthCoordinatorLookupMixin,
    AuthLocationRoleAssignmentsMixin,
    AuthUserAssignmentsMixin,
):
    EMAIL_REGEX = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    _USER_COLUMNS = """
        u.*,
        sp.roll_number, sp.department as student_dept, sp.program, sp.year, sp.section, sp.hostel, sp.block, sp.room_number,
        st.employee_id, st.designation, st.department as staff_dept, st.assigned_locations, st.assigned_categories
    """
    _LOCKOUT_THRESHOLD = 5
    _LOCKOUT_BASE_SECONDS = 60  # first lock: 1 minute
    _LOCKOUT_MAX_SECONDS = 900  # capped at 15 minutes, never indefinite

    def __init__(self, db_path=None, notification_service=None):

        if db_path is None:
            from utils.db import get_db_path

            db_path = get_db_path()

        elif not Path(db_path).is_absolute():
            from utils.db import BACKEND_DIR

            db_path = str((BACKEND_DIR / db_path).resolve())

        self.db_path = Path(db_path)

        self.repository = SQLiteRepository(str(self.db_path), self._default_data())

        if not notification_service:
            from services.notification_service import NotificationService

            self.notification_service = NotificationService(db_path=db_path)

        else:
            self.notification_service = notification_service

        self.ensure_seed_data()

    def _connect(self):

        conn = db_engine.connect(self.db_path)

        conn.row_factory = sqlite3.Row

        return conn

    def _default_data(self):

        return {"users": [], "departments": [], "locations": []}

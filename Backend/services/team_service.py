from pathlib import Path

from services.team.leaves_mixin import TeamLeavesMixin
from services.team.memberships_mixin import TeamMembershipsMixin
from services.team.team_crud_mixin import TeamCrudMixin
from services.team.team_queries_mixin import TeamQueriesMixin
from utils.db import get_db_connection


class TeamService(
    TeamLeavesMixin,
    TeamQueriesMixin,
    TeamCrudMixin,
    TeamMembershipsMixin,
):
    def __init__(
        self,
        db_path: str = "storage/campus_pulse.db",
        auth_service=None,
        notification_service=None,
    ):
        self.db_path = Path(db_path)
        self.auth_service = auth_service
        self.notification_service = notification_service

    def _connect(self):
        return get_db_connection(str(self.db_path))

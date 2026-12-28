from pathlib import Path

from services.emergency.call_flow_mixin import EmergencyCallFlowMixin
from services.emergency.catalog_mixin import EmergencyCatalogMixin
from services.emergency.outcome_mixin import EmergencyOutcomeMixin


class EmergencyService(
    EmergencyCatalogMixin, EmergencyCallFlowMixin, EmergencyOutcomeMixin
):
    def __init__(
        self,
        db_path="storage/campus_pulse.db",
        auth_service=None,
        team_service=None,
        notification_service=None,
        config_service=None,
        complaint_service=None,
    ):
        self.db_path = Path(db_path)
        self.auth_service = auth_service
        self.team_service = team_service
        self.notification_service = notification_service
        self.config_service = config_service
        self.complaint_service = complaint_service

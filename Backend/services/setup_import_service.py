from services.setup_import.checklist_mixin import SetupChecklistMixin
from services.setup_import.execution_mixin import SetupExecutionMixin
from services.setup_import.helpers import generate_worker_temp_password, normalize_phone
from services.setup_import.templates_parser_mixin import SetupTemplatesParserMixin
from services.setup_import.validation_mixin import SetupValidationMixin


class SetupImportService(
    SetupTemplatesParserMixin,
    SetupValidationMixin,
    SetupExecutionMixin,
    SetupChecklistMixin,
):
    def __init__(
        self, auth_service, team_service, emergency_service, complaint_service
    ):
        self.auth_service = auth_service
        self.team_service = team_service
        self.emergency_service = emergency_service
        self.complaint_service = complaint_service


__all__ = [
    "SetupImportService",
    "normalize_phone",
    "generate_worker_temp_password",
]

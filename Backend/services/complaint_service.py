from services.complaint.assignment_mixin import ComplaintAssignmentMixin
from services.complaint.cancellation_escalation_mixin import (
    ComplaintCancellationEscalationMixin,
)
from services.complaint.create_mixin import ComplaintCreateMixin
from services.complaint.exceptions import ComplaintConflictError
from services.complaint.progress_and_routing_mixin import (
    ComplaintProgressAndRoutingMixin,
)
from services.complaint.queries_mixin import ComplaintQueriesMixin
from services.complaint.resolution_mixin import ComplaintResolutionMixin
from services.complaint.routing_rules_mixin import ComplaintRoutingRulesMixin
from services.complaint.stats_mixin import ComplaintStatsMixin
from services.complaint.verification_reopen_mixin import (
    ComplaintVerificationReopenMixin,
)
from storage.sqlite_repository import SQLiteRepository


__all__ = ["ComplaintConflictError", "ComplaintService"]


class ComplaintService(
    ComplaintQueriesMixin,
    ComplaintCreateMixin,
    ComplaintAssignmentMixin,
    ComplaintResolutionMixin,
    ComplaintVerificationReopenMixin,
    ComplaintStatsMixin,
    ComplaintRoutingRulesMixin,
    ComplaintProgressAndRoutingMixin,
    ComplaintCancellationEscalationMixin,
):
    def __init__(
        self,
        auth_service,
        notification_service,
        db_path="storage/campus_pulse.db",
        team_service=None,
        department_service=None,
    ):
        self.auth_service = auth_service
        self.notification_service = notification_service
        self.department_service = department_service
        self.repository = SQLiteRepository(db_path, {"complaints": []})
        from services.config_service import ConfigService

        self.config_service = ConfigService(db_path)
        from services.attachment_service import AttachmentService

        self.attachment_service = AttachmentService(db_path)
        if team_service is not None:
            self.team_service = team_service
        else:
            from services.team_service import TeamService

            self.team_service = TeamService(
                db_path=db_path,
                auth_service=auth_service,
                notification_service=notification_service,
            )

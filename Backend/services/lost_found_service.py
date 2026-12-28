from pathlib import Path

from services.lost_found.items_mutation_mixin import LostFoundItemsMutationMixin
from services.lost_found.items_query_mixin import LostFoundItemsQueryMixin
from services.lost_found.media_claims_mixin import LostFoundMediaClaimsMixin

_PHOTO_MAX_BYTES = 5 * 1024 * 1024  # 5 MB, matches the frontend's existing limit
_PHOTO_SIGNATURES = {
    "jpeg": (b"\xff\xd8\xff",),
    "png": (b"\x89PNG",),
    "gif": (b"GIF87a", b"GIF89a"),
    "webp": (b"RIFF",),
}


class LostFoundService(
    LostFoundItemsQueryMixin, LostFoundItemsMutationMixin, LostFoundMediaClaimsMixin
):
    REPORT_TYPES = ("Lost", "Found")
    CATEGORIES = (
        "Electronics",
        "Documents",
        "Wallet",
        "Keys",
        "Jewelry",
        "Clothing",
        "Books",
        "Bags",
        "Sports Equipment",
        "Other",
    )
    ITEM_STATUSES = (
        "Reported",
        "Under Review",
        "Matched",
        "Claim Submitted",
        "Verification Pending",
        "Ready for Return",
        "Returned",
        "Closed",
        "Rejected",
        "Archived",
    )
    VISIBILITIES = ("Public", "Private")
    IMAGE_TYPES = (
        "Overview",
        "Serial Number",
        "Proof of Ownership",
        "Additional Evidence",
    )

    def __init__(
        self,
        notification_service=None,
        audit_service=None,
        db_path="storage/campus_pulse.db",
        auth_service=None,
    ):
        self.db_path = Path(db_path)
        self.storage_dir = (self.db_path.parent / "lost_found_photos").resolve()
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.notification_service = notification_service
        self.audit_service = audit_service
        self.auth_service = auth_service

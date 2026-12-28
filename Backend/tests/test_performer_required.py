"""Write methods must be told who is acting.

Before: update_item / delete_item / delete_image / mark_returned and the
announcement update/delete methods defaulted performer_id to "system", and
"system" skips the ownership check. A caller that forgot the argument got an
unchecked write. moderate_item also defaulted user_role to "Administrator".

Now performer_id (and moderate_item's user_role) are required keyword
arguments, so forgetting them fails loudly instead of skipping the check.
"""

import inspect
import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from services.announcement_service import AnnouncementService  # noqa: E402
from services.lost_found.items_mutation_mixin import LostFoundItemsMutationMixin  # noqa: E402
from services.lost_found.media_claims_mixin import LostFoundMediaClaimsMixin  # noqa: E402

METHODS = [
    (LostFoundItemsMutationMixin, "update_item"),
    (LostFoundItemsMutationMixin, "delete_item"),
    (LostFoundItemsMutationMixin, "moderate_item"),
    (LostFoundMediaClaimsMixin, "delete_image"),
    (LostFoundMediaClaimsMixin, "mark_returned"),
    (AnnouncementService, "update_announcement"),
    (AnnouncementService, "delete_announcement"),
]


@pytest.mark.parametrize("cls,name", METHODS)
def test_performer_id_has_no_default(cls, name):
    param = inspect.signature(getattr(cls, name)).parameters["performer_id"]
    assert param.default is inspect.Parameter.empty
    assert param.kind is inspect.Parameter.KEYWORD_ONLY


def test_moderate_item_does_not_assume_admin():
    param = inspect.signature(LostFoundItemsMutationMixin.moderate_item).parameters["user_role"]
    assert param.default is inspect.Parameter.empty


class _Moderation(LostFoundItemsMutationMixin):
    def get_item(self, item_id):
        return None  # stop right after the role check


def test_moderate_item_role_check():
    svc = _Moderation()
    with pytest.raises(TypeError):
        svc.delete_item("I1")  # no performer -> error, not an unchecked delete
    with pytest.raises(PermissionError):
        svc.moderate_item("I1", performer_id="USR1", user_role="student", reason="spam")
    # super_admin passes the role check (it used to be refused) and reaches the lookup
    for role in ("super_admin", "Administrator", "app_manager"):
        with pytest.raises(ValueError, match="Item not found"):
            svc.moderate_item("I1", performer_id="USR1", user_role=role, reason="spam")

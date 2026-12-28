from fastapi import APIRouter

from api.routers.users_parts.crud_routes import router as crud_router
from api.routers.users_parts.helpers import _enrich_user_response, _hide_super_admin
from api.routers.users_parts.listing_routes import router as listing_router
from api.routers.users_parts.operations_routes import router as operations_router

router = APIRouter()
router.include_router(listing_router)
router.include_router(crud_router)
router.include_router(operations_router)

__all__ = ["router", "_hide_super_admin", "_enrich_user_response"]

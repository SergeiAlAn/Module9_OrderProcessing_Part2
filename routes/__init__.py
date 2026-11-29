from fastapi import APIRouter

from .admin_config import router as admin_config_router
from .lead import router as lead_router
from .lead_behavior import router as lead_behavior_router


def build_api_router() -> APIRouter:
    api = APIRouter(prefix="/api")
    api.include_router(lead_router)
    api.include_router(lead_behavior_router)
    api.include_router(admin_config_router)
    return api

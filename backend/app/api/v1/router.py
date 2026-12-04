from fastapi import APIRouter

from app.api.v1 import (
    activities,
    auth,
    automations,
    dashboard,
    dependencias,
    estatus,
    notifications,
    personal,
    profile,
    settings,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(dependencias.router)
api_router.include_router(personal.router)
api_router.include_router(estatus.router)
api_router.include_router(dashboard.router)
api_router.include_router(notifications.router)
api_router.include_router(automations.router)
api_router.include_router(activities.router)
api_router.include_router(profile.router)
api_router.include_router(settings.router)

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import Profile
from app.services.analytics_service import build_dashboard_analytics
from app.services.rbac_service import ensure_dependencia_access, get_accessible_dependencia_ids

router = APIRouter(prefix="/dashboard", tags=["Panel de Control y Estadísticas 3D"])


@router.get("/analytics")
async def get_dashboard_analytics(
    dependencia_id: str | None = Query(default=None),
    categoria: str | None = Query(default=None),
    estatus: str | None = Query(default=None),
    days: int = Query(default=14, ge=3, le=90),
    user: Profile = Depends(require_permission("dashboard:view")),
    db: AsyncSession = Depends(get_db),
):
    accessible = await get_accessible_dependencia_ids(db, user)
    if dependencia_id:
        await ensure_dependencia_access(db, user, dependencia_id)

    return await build_dashboard_analytics(
        db,
        accessible_dep_ids=accessible,
        dependencia_id=dependencia_id,
        categoria_filter=categoria,
        estatus_filter=estatus,
        days_history=days,
    )

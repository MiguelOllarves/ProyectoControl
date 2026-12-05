from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user, require_permission
from app.core.database import get_db
from app.core.security import has_permission
from app.models.entities import AuditLog, Profile, SystemSetting
from app.schemas.domain import AuditConfigUpdate, AuditLogOut
from app.services.audit_service import log_activity
from app.services.rbac_service import get_accessible_dependencia_ids

router = APIRouter(prefix="/activities", tags=["Actividades Recientes y Auditoría"])


@router.get("", response_model=list[AuditLogOut])
async def list_activities(
    modulo: str | None = Query(default=None),
    severidad: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    solo_mias: bool = Query(default=False),
    limit: int = Query(default=30, ge=1, le=100),
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(AuditLog)
    if user.direccion_id:
        stmt = stmt.where(AuditLog.direccion_id == user.direccion_id)

    if solo_mias or not has_permission(user.role, "activities:view", user.custom_permissions or []):
        stmt = stmt.where(AuditLog.actor_id == user.id)
    elif user.role != "super_admin":
        accessible = await get_accessible_dependencia_ids(db, user)
        stmt = stmt.where((AuditLog.dependencia_id.in_(accessible)) | (AuditLog.actor_id == user.id))

    if modulo:
        stmt = stmt.where(AuditLog.modulo == modulo)
    if severidad:
        stmt = stmt.where(AuditLog.severidad == severidad)

    rows = list((await db.execute(stmt.order_by(desc(AuditLog.created_at)).limit(limit))).scalars().all())
    if search:
        q = search.strip().lower()
        rows = [
            r
            for r in rows
            if q in r.descripcion.lower() or q in r.actor_nombre.lower() or q in r.modulo.lower()
        ]

    return [
        AuditLogOut(
            id=r.id,
            actor_id=r.actor_id,
            actor_nombre=r.actor_nombre,
            actor_role=r.actor_role,
            dependencia_id=r.dependencia_id,
            modulo=r.modulo,
            accion=r.accion,
            entidad=r.entidad,
            entidad_id=r.entidad_id,
            descripcion=r.descripcion,
            metadata=r.metadata_json or {},
            severidad=r.severidad,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/config")
async def get_audit_config(
    _: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    setting = (await db.execute(select(SystemSetting).where(SystemSetting.clave == "auditoria_config"))).scalar_one_or_none()
    if not setting:
        return {
            "habilitada": True,
            "dias_retencion": 180,
            "eventos_activos": ["auth", "personal_crud", "pase_lista", "bulk_import", "estatus_crud", "dependencia_crud", "automation_run", "settings_update", "profile_update"],
        }
    return setting.valor


@router.put("/config")
async def update_audit_config(
    payload: AuditConfigUpdate,
    request: Request,
    user: Profile = Depends(require_permission("activities:configure")),
    db: AsyncSession = Depends(get_db),
):
    setting = (await db.execute(select(SystemSetting).where(SystemSetting.clave == "auditoria_config"))).scalar_one_or_none()
    new_val = payload.model_dump()
    if setting:
        setting.valor = new_val
        setting.updated_by = user.id
    else:
        db.add(
            SystemSetting(
                clave="auditoria_config",
                valor=new_val,
                descripcion="Configuración de actividades recientes y auditoría",
                categoria="auditoria",
                updated_by=user.id,
            )
        )
    await log_activity(
        db,
        modulo="settings_update",
        accion="update",
        entidad="auditoria_config",
        descripcion="Configuración de actividades recientes actualizada",
        actor=user,
        metadata=new_val,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return new_val

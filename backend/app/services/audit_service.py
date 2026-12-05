from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import AuditLog, Profile, SystemSetting


async def is_audit_event_enabled(db: AsyncSession, modulo: str) -> bool:
    setting = (await db.execute(select(SystemSetting).where(SystemSetting.clave == "auditoria_config"))).scalar_one_or_none()
    if not setting or not isinstance(setting.valor, dict):
        return True
    if not setting.valor.get("habilitada", True):
        return False
    eventos = setting.valor.get("eventos_activos")
    if isinstance(eventos, list) and eventos and modulo not in eventos and "all" not in eventos:
        return False
    return True


async def log_activity(
    db: AsyncSession,
    *,
    modulo: str,
    accion: str,
    entidad: str,
    descripcion: str,
    actor: Profile | None = None,
    dependencia_id: str | None = None,
    entidad_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    severidad: str = "info",
    ip_address: str | None = None,
) -> AuditLog | None:
    if not await is_audit_event_enabled(db, modulo):
        return None

    entry = AuditLog(
        direccion_id=actor.direccion_id if actor else None,
        actor_id=actor.id if actor else None,
        actor_nombre=actor.apellidos_nombres if actor else "Sistema Automático",
        actor_role=actor.role if actor else "sistema",
        dependencia_id=dependencia_id or (actor.dependencia_id if actor else None),
        modulo=modulo,
        accion=accion,
        entidad=entidad,
        entidad_id=str(entidad_id) if entidad_id is not None else None,
        descripcion=descripcion,
        metadata_json=metadata or {},
        ip_address=ip_address,
        severidad=severidad,
    )
    db.add(entry)
    return entry

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user, serialize_profile
from app.core.database import get_db
from app.core.exceptions import bad_request, conflict
from app.core.security import hash_password, verify_password
from app.models.entities import AuditLog, Profile, PushSubscription
from app.schemas.domain import AuditLogOut, ChangePasswordRequest, ProfileOut, ProfileUpdateRequest
from app.services.audit_service import log_activity

router = APIRouter(prefix="/profile", tags=["Perfil de Usuario"])


@router.get("", response_model=ProfileOut)
async def get_profile(user: Profile = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await serialize_profile(db, user)


@router.put("", response_model=ProfileOut)
async def update_profile(
    payload: ProfileUpdateRequest,
    request: Request,
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise bad_request("No se enviaron cambios para el perfil")

    if "cedula" in updates and updates["cedula"] and updates["cedula"] != user.cedula:
        dup = (await db.execute(select(Profile).where(Profile.cedula == updates["cedula"], Profile.id != user.id))).scalar_one_or_none()
        if dup:
            raise conflict("Esa cédula ya está asignada a otra cuenta")

    for k, v in updates.items():
        setattr(user, k, v)

    await log_activity(
        db,
        modulo="profile_update",
        accion="update",
        entidad="profile",
        entidad_id=user.id,
        descripcion=f"Perfil actualizado por {user.apellidos_nombres}",
        actor=user,
        metadata={"campos": list(updates.keys())},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(user)
    return await serialize_profile(db, user)


@router.post("/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user.password_hash and not verify_password(payload.current_password, user.password_hash):
        raise bad_request("La contraseña actual no es correcta")
    if payload.current_password == payload.new_password:
        raise bad_request("La nueva contraseña debe ser diferente a la actual")

    user.password_hash = hash_password(payload.new_password)
    await log_activity(
        db,
        modulo="auth",
        accion="password_change",
        entidad="profile",
        entidad_id=user.id,
        descripcion="Contraseña actualizada desde el perfil de usuario",
        actor=user,
        severidad="warning",
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "Contraseña actualizada satisfactoriamente"}


@router.get("/summary")
async def get_profile_summary(
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    recent = (
        await db.execute(
            select(AuditLog).where(AuditLog.actor_id == user.id).order_by(desc(AuditLog.created_at)).limit(10)
        )
    ).scalars().all()
    devices = (
        await db.execute(
            select(PushSubscription).where(PushSubscription.user_id == user.id, PushSubscription.activa.is_(True))
        )
    ).scalars().all()

    return {
        "profile": await serialize_profile(db, user),
        "dispositivos_push": [
            {"id": d.id, "label": d.device_label or "Navegador", "created_at": d.created_at, "last_used_at": d.last_used_at}
            for d in devices
        ],
        "actividad_reciente": [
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
            for r in recent
        ],
    }

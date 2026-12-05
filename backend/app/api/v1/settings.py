from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user, require_permission, serialize_profile
from app.core.constants import DEFAULT_PUSH_EVENTOS, DEFAULT_WIDGETS_VISIBLES, ROLE_LABELS, ROLE_PERMISSIONS
from app.core.database import get_db
from app.core.exceptions import bad_request, conflict, not_found
from app.core.security import hash_password
from app.models.entities import Departamento, Dependencia, Profile, SystemSetting, UserPreference
from app.schemas.domain import (
    AdminUserCreateRequest,
    AdminUserUpdateRequest,
    ProfileOut,
    SystemSettingUpdate,
    UserPreferencesOut,
    UserPreferencesUpdate,
)
from app.services.audit_service import log_activity
from app.services.rbac_service import get_accessible_dependencia_ids

router = APIRouter(prefix="/settings", tags=["Configuraciones, Preferencias y Usuarios"])


@router.get("/preferences", response_model=UserPreferencesOut)
async def get_user_preferences(
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    pref = (await db.execute(select(UserPreference).where(UserPreference.user_id == user.id))).scalar_one_or_none()
    if not pref:
        pref = UserPreference(
            user_id=user.id,
            widgets_visibles=dict(DEFAULT_WIDGETS_VISIBLES),
            push_eventos=dict(DEFAULT_PUSH_EVENTOS),
        )
        db.add(pref)
        await db.commit()
        await db.refresh(pref)
    return UserPreferencesOut.model_validate(pref)


@router.put("/preferences", response_model=UserPreferencesOut)
async def update_user_preferences(
    payload: UserPreferencesUpdate,
    user: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    pref = (await db.execute(select(UserPreference).where(UserPreference.user_id == user.id))).scalar_one_or_none()
    if not pref:
        pref = UserPreference(
            user_id=user.id,
            widgets_visibles=dict(DEFAULT_WIDGETS_VISIBLES),
            push_eventos=dict(DEFAULT_PUSH_EVENTOS),
        )
        db.add(pref)

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        if k == "widgets_visibles" and isinstance(v, dict):
            pref.widgets_visibles = {**dict(pref.widgets_visibles or DEFAULT_WIDGETS_VISIBLES), **v}
        elif k == "push_eventos" and isinstance(v, dict):
            pref.push_eventos = {**dict(pref.push_eventos or DEFAULT_PUSH_EVENTOS), **v}
        else:
            setattr(pref, k, v)

    await db.commit()
    await db.refresh(pref)
    return UserPreferencesOut.model_validate(pref)


@router.get("/system")
async def get_system_settings(
    _: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.execute(select(SystemSetting).order_by(SystemSetting.categoria, SystemSetting.clave))).scalars().all()
    return {
        "settings": [
            {
                "clave": r.clave,
                "valor": r.valor,
                "descripcion": r.descripcion,
                "categoria": r.categoria,
                "updated_at": r.updated_at,
            }
            for r in rows
        ],
        "roles_matrix": [
            {"role": role, "label": ROLE_LABELS[role], "permissions": sorted(perms)}
            for role, perms in ROLE_PERMISSIONS.items()
        ],
    }


@router.put("/system/{clave}")
async def update_system_setting(
    clave: str,
    payload: SystemSettingUpdate,
    request: Request,
    user: Profile = Depends(require_permission("settings:system_manage")),
    db: AsyncSession = Depends(get_db),
):
    row = (await db.execute(select(SystemSetting).where(SystemSetting.clave == clave))).scalar_one_or_none()
    if not row:
        row = SystemSetting(clave=clave, valor=payload.valor, descripcion=payload.descripcion, updated_by=user.id)
        db.add(row)
    else:
        row.valor = payload.valor
        if payload.descripcion is not None:
            row.descripcion = payload.descripcion
        row.updated_by = user.id

    await log_activity(
        db,
        modulo="settings_update",
        accion="update",
        entidad="system_setting",
        entidad_id=clave,
        descripcion=f"Configuración del sistema '{clave}' actualizada",
        actor=user,
        metadata=payload.valor,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"clave": row.clave, "valor": row.valor, "descripcion": row.descripcion}


@router.get("/users", response_model=list[ProfileOut])
async def list_users(
    user: Profile = Depends(require_permission("users:view")),
    db: AsyncSession = Depends(get_db),
):
    accessible = await get_accessible_dependencia_ids(db, user)
    stmt = select(Profile).order_by(Profile.role, Profile.apellidos_nombres)
    if user.direccion_id:
        stmt = stmt.where(Profile.direccion_id == user.direccion_id)
    if user.role != "super_admin":
        stmt = stmt.where(Profile.dependencia_id.in_(accessible))
    users = (await db.execute(stmt)).scalars().all()
    return [await serialize_profile(db, u) for u in users]


@router.post("/users", response_model=ProfileOut, status_code=status.HTTP_201_CREATED)
async def admin_create_user(
    payload: AdminUserCreateRequest,
    request: Request,
    user: Profile = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
):
    email = payload.email.lower().strip()
    dup = (await db.execute(select(Profile).where(Profile.email == email))).scalar_one_or_none()
    if dup:
        raise conflict("Ya existe un usuario con ese correo electrónico")

    dep_id = payload.dependencia_id or user.dependencia_id
    if dep_id:
        dep = (
            await db.execute(
                select(Dependencia).where(Dependencia.id == dep_id, Dependencia.direccion_id == user.direccion_id)
            )
        ).scalar_one_or_none()
        if not dep:
            raise bad_request("La dependencia no pertenece a tu Dirección")

    if payload.departamento_id:
        depto = (
            await db.execute(
                select(Departamento).where(
                    Departamento.id == payload.departamento_id, Departamento.direccion_id == user.direccion_id
                )
            )
        ).scalar_one_or_none()
        if not depto:
            raise bad_request("El departamento no pertenece a tu Dirección")

    new_user = Profile(
        email=email,
        password_hash=hash_password(payload.password),
        cedula=payload.cedula,
        apellidos_nombres=payload.apellidos_nombres,
        grado=payload.grado.strip().upper() if payload.grado else None,
        cargo=payload.cargo,
        role=payload.role,
        direccion_id=user.direccion_id,
        dependencia_id=dep_id,
        departamento_id=payload.departamento_id,
        custom_permissions=payload.custom_permissions,
        activo=True,
    )
    db.add(new_user)
    await db.flush()
    db.add(UserPreference(user_id=new_user.id, widgets_visibles=dict(DEFAULT_WIDGETS_VISIBLES), push_eventos=dict(DEFAULT_PUSH_EVENTOS)))

    await log_activity(
        db,
        modulo="settings_update",
        accion="create_user",
        entidad="profile",
        entidad_id=new_user.id,
        descripcion=f"Usuario operativo creado en la Dirección: {new_user.apellidos_nombres} ({new_user.role})",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(new_user)
    return await serialize_profile(db, new_user)


@router.put("/users/{target_user_id}", response_model=ProfileOut)
async def admin_update_user(
    target_user_id: str,
    payload: AdminUserUpdateRequest,
    request: Request,
    user: Profile = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Profile).where(Profile.id == target_user_id)
    if user.direccion_id:
        stmt = stmt.where(Profile.direccion_id == user.direccion_id)
    target = (await db.execute(stmt)).scalar_one_or_none()
    if not target:
        raise not_found("Usuario no encontrado en tu Dirección")

    updates = payload.model_dump(exclude_unset=True)
    if target.id == user.id and updates.get("activo") is False:
        raise bad_request("No puedes desactivar tu propia cuenta administradora")

    if "dependencia_id" in updates and updates["dependencia_id"]:
        dep = (
            await db.execute(
                select(Dependencia).where(
                    Dependencia.id == updates["dependencia_id"], Dependencia.direccion_id == user.direccion_id
                )
            )
        ).scalar_one_or_none()
        if not dep:
            raise bad_request("La dependencia especificada no pertenece a tu Dirección")

    for k, v in updates.items():
        setattr(target, k, v)

    await log_activity(
        db,
        modulo="settings_update",
        accion="update_user_role",
        entidad="profile",
        entidad_id=target.id,
        descripcion=f"Rol/permisos actualizados para {target.apellidos_nombres}: rol={target.role}, activo={target.activo}",
        actor=user,
        dependencia_id=target.dependencia_id,
        metadata=updates,
        severidad="warning",
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(target)
    return await serialize_profile(db, target)

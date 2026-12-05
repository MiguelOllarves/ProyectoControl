from __future__ import annotations

from collections.abc import Callable

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ROLE_LABELS
from app.core.database import get_db
from app.core.exceptions import forbidden, unauthorized
from app.core.security import decode_access_token, get_permissions_for_role, has_permission
from app.models.entities import Profile
from app.schemas.domain import ProfileOut
from app.services.rbac_service import get_accessible_dependencia_ids

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Profile:
    if not credentials or not credentials.credentials:
        raise unauthorized("Token de autenticación requerido")
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        raise unauthorized("Tu sesión ha expirado. Inicia sesión nuevamente.") from exc
    except jwt.PyJWTError as exc:
        raise unauthorized("Token inválido o malformado") from exc

    user_id = payload.get("sub")
    if not user_id:
        raise unauthorized("Token sin identificador de usuario")

    user = (await db.execute(select(Profile).where(Profile.id == str(user_id)))).scalar_one_or_none()
    if not user or not user.activo:
        raise unauthorized("Usuario inactivo o no encontrado")
    return user


def require_permission(permission: str) -> Callable:
    async def _checker(user: Profile = Depends(get_current_user)) -> Profile:
        if not has_permission(user.role, permission, user.custom_permissions or []):
            raise forbidden(f"Permiso insuficiente ({permission}) para tu perfil")
        return user

    return _checker


def require_any_permission(*permissions: str) -> Callable:
    async def _checker(user: Profile = Depends(get_current_user)) -> Profile:
        custom = user.custom_permissions or []
        if not any(has_permission(user.role, p, custom) for p in permissions):
            raise forbidden("No posees los permisos requeridos para esta operación")
        return user

    return _checker


async def serialize_profile(db: AsyncSession, user: Profile) -> ProfileOut:
    accessible = await get_accessible_dependencia_ids(db, user)
    custom = list(user.custom_permissions or [])
    return ProfileOut(
        id=user.id,
        email=user.email,
        cedula=user.cedula,
        apellidos_nombres=user.apellidos_nombres,
        grado=user.grado,
        cargo=user.cargo,
        telefono=user.telefono,
        avatar_url=user.avatar_url,
        role=user.role,
        role_label=ROLE_LABELS.get(user.role, user.role),
        direccion_id=user.direccion_id,
        direccion_nombre=user.direccion.nombre if user.direccion else None,
        direccion_siglas=user.direccion.siglas if user.direccion else None,
        dependencia_id=user.dependencia_id,
        dependencia_nombre=user.dependencia.nombre if user.dependencia else None,
        dependencia_siglas=user.dependencia.siglas if user.dependencia else None,
        departamento_id=user.departamento_id,
        departamento_nombre=user.departamento.nombre if user.departamento else None,
        custom_permissions=custom,
        activo=user.activo,
        ultimo_acceso=user.ultimo_acceso,
        created_at=user.created_at,
        permissions=get_permissions_for_role(user.role, custom),
        accessible_dependencias=accessible,
    )


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"

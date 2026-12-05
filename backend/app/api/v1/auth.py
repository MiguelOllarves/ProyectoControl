from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user, serialize_profile
from app.core.config import get_settings
from app.core.constants import DEFAULT_PUSH_EVENTOS, DEFAULT_WIDGETS_VISIBLES
from app.core.database import get_db
from app.core.exceptions import bad_request, conflict, unauthorized
from app.core.security import create_access_token, hash_password, verify_password
from app.models.entities import Dependencia, Direccion, Profile, UserPreference
from app.schemas.domain import AuthResponse, ForgotPasswordRequest, LoginRequest, ProfileOut, RegisterRequest
from app.services.audit_service import log_activity

router = APIRouter(prefix="/auth", tags=["Autenticación"])


@router.get("/public-dependencias")
async def list_public_dependencias(db: AsyncSession = Depends(get_db)):
    """Listado ligero de dependencias activas para el selector de registro."""
    deps = list(
        (await db.execute(select(Dependencia).where(Dependencia.activa.is_(True)).order_by(Dependencia.nivel, Dependencia.nombre)))
        .scalars()
        .all()
    )
    return [
        {
            "id": d.id,
            "direccion_id": d.direccion_id,
            "codigo": d.codigo,
            "nombre": d.nombre,
            "siglas": d.siglas,
            "nivel": d.nivel,
        }
        for d in deps
    ]


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    settings = get_settings()
    email = payload.email.lower().strip()

    if settings.AUTH_PROVIDER == "supabase" and settings.SUPABASE_URL and settings.SUPABASE_ANON_KEY:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/token?grant_type=password",
                headers={"apikey": settings.SUPABASE_ANON_KEY, "Content-Type": "application/json"},
                json={"email": email, "password": payload.password},
            )
            if resp.status_code != 200:
                raise unauthorized("Credenciales inválidas en Supabase Auth")
            sb_data = resp.json()
            sb_user = sb_data.get("user", {})
            user = (await db.execute(select(Profile).where(Profile.id == sb_user.get("id")))).scalar_one_or_none()
            if not user:
                default_dep = (await db.execute(select(Dependencia).order_by(Dependencia.nivel))).scalars().first()
                user = Profile(
                    id=sb_user["id"],
                    email=email,
                    apellidos_nombres=(sb_user.get("user_metadata", {}).get("apellidos_nombres") or email.split("@")[0]).upper(),
                    role=sb_user.get("user_metadata", {}).get("role", "consulta"),
                    direccion_id=default_dep.direccion_id if default_dep else None,
                    dependencia_id=default_dep.id if default_dep else None,
                )
                db.add(user)
                await db.flush()
            user.ultimo_acceso = datetime.now(timezone.utc)
            await log_activity(
                db,
                modulo="auth",
                accion="login",
                entidad="profile",
                entidad_id=user.id,
                descripcion=f"Inicio de sesión vía Supabase Auth ({user.email})",
                actor=user,
                ip_address=get_client_ip(request),
            )
            await db.commit()
            await db.refresh(user)
            return AuthResponse(
                access_token=sb_data["access_token"],
                expires_in=int(sb_data.get("expires_in", 3600)),
                user=await serialize_profile(db, user),
            )

    user = (await db.execute(select(Profile).where(Profile.email == email))).scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise unauthorized("Correo o contraseña incorrectos")
    if not user.activo:
        raise unauthorized("Tu cuenta está desactivada. Contacta al administrador.")

    user.ultimo_acceso = datetime.now(timezone.utc)
    token, expires_in = create_access_token(user.id, user.email, user.role, user.dependencia_id, user.direccion_id)

    await log_activity(
        db,
        modulo="auth",
        accion="login",
        entidad="profile",
        entidad_id=user.id,
        descripcion=f"Inicio de sesión exitoso ({user.email})",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(user)
    return AuthResponse(access_token=token, expires_in=expires_in, user=await serialize_profile(db, user))


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    email = payload.email.lower().strip()

    existing_email = (await db.execute(select(Profile).where(Profile.email == email))).scalar_one_or_none()
    if existing_email:
        raise conflict("Este correo electrónico ya está registrado")

    existing_ced = (await db.execute(select(Profile).where(Profile.cedula == payload.cedula))).scalar_one_or_none()
    if existing_ced:
        raise conflict("Esta cédula ya pertenece a otro usuario registrado")

    direccion_id: str | None = None
    dep: Dependencia | None = None
    assigned_role = "consulta"

    if payload.crear_nueva_direccion:
        # MULTI-TENANT PURO: crea una Dirección/Unidad completamente aislada y vacía
        siglas = re.sub(r"[^A-Z0-9-]", "", (payload.nueva_direccion_siglas or "").strip().upper())
        raw_code = (payload.nueva_direccion_codigo or siglas or "DIR").strip().upper()
        base_code = re.sub(r"[^A-Z0-9-]", "-", raw_code)[:32]
        code_candidate = base_code
        existing_dir = (await db.execute(select(Direccion).where(Direccion.codigo == code_candidate))).scalar_one_or_none()
        if existing_dir:
            code_candidate = f"{base_code[:24]}-{uuid.uuid4().hex[:6].upper()}"

        new_dir = Direccion(
            codigo=code_candidate,
            nombre=(payload.nueva_direccion_nombre or "").strip(),
            siglas=siglas or code_candidate[:12],
            guarnicion=(payload.nueva_direccion_guarnicion or "Fuerte Tiuna, Caracas").strip(),
            jefe_personal_grado=payload.grado or "",
            jefe_personal_nombre=payload.apellidos_nombres,
            jefe_personal_cargo=payload.cargo or "Jefe del GT de Personal",
        )
        db.add(new_dir)
        await db.flush()

        # Dependencia raíz propia del tenant (sin ningún personal ni datos de otras Direcciones)
        dep_code = f"{code_candidate[:22]}-HQ"
        dup_dep = (await db.execute(select(Dependencia).where(Dependencia.codigo == dep_code))).scalar_one_or_none()
        if dup_dep:
            dep_code = f"HQ-{uuid.uuid4().hex[:8].upper()}"

        dep = Dependencia(
            direccion_id=new_dir.id,
            codigo=dep_code,
            nombre=new_dir.nombre[:160],
            siglas=new_dir.siglas[:30],
            nivel=1,
            descripcion=f"Unidad principal de {new_dir.nombre}",
        )
        db.add(dep)
        await db.flush()

        direccion_id = new_dir.id
        assigned_role = "super_admin"
    else:
        if payload.dependencia_id:
            dep = (
                await db.execute(select(Dependencia).where(Dependencia.id == payload.dependencia_id, Dependencia.activa.is_(True)))
            ).scalar_one_or_none()
            if not dep:
                raise bad_request("La dependencia seleccionada no existe o está inactiva")
        else:
            dep = (await db.execute(select(Dependencia).where(Dependencia.activa.is_(True)).order_by(Dependencia.nivel))).scalars().first()
        direccion_id = dep.direccion_id if dep else None

    user = Profile(
        email=email,
        password_hash=hash_password(payload.password),
        cedula=payload.cedula,
        apellidos_nombres=payload.apellidos_nombres,
        grado=payload.grado,
        cargo=payload.cargo,
        telefono=payload.telefono,
        role=assigned_role,
        direccion_id=direccion_id,
        dependencia_id=dep.id if dep else None,
        ultimo_acceso=datetime.now(timezone.utc),
    )
    db.add(user)
    await db.flush()
    db.add(UserPreference(user_id=user.id, widgets_visibles=dict(DEFAULT_WIDGETS_VISIBLES), push_eventos=dict(DEFAULT_PUSH_EVENTOS)))

    await log_activity(
        db,
        modulo="auth",
        accion="register_tenant" if payload.crear_nueva_direccion else "register",
        entidad="profile",
        entidad_id=user.id,
        descripcion=(
            f"Nueva Dirección '{payload.nueva_direccion_nombre}' inicializada por {user.apellidos_nombres}"
            if payload.crear_nueva_direccion
            else f"Nuevo usuario registrado: {user.apellidos_nombres} ({user.email})"
        ),
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(user)

    token, expires_in = create_access_token(user.id, user.email, user.role, user.dependencia_id, user.direccion_id)
    return AuthResponse(access_token=token, expires_in=expires_in, user=await serialize_profile(db, user))


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest):
    settings = get_settings()
    if settings.AUTH_PROVIDER == "supabase" and settings.SUPABASE_URL and settings.SUPABASE_ANON_KEY:
        async with httpx.AsyncClient(timeout=15.0) as client:
            await client.post(
                f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/recover",
                headers={"apikey": settings.SUPABASE_ANON_KEY, "Content-Type": "application/json"},
                json={"email": payload.email.lower().strip()},
            )
    return {"message": "Si el correo existe en el sistema, recibirás instrucciones para restablecer tu contraseña."}


@router.get("/me", response_model=ProfileOut)
async def me(user: Profile = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await serialize_profile(db, user)

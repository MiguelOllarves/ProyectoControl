from __future__ import annotations

import math
import re

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user, require_permission
from app.core.constants import ALL_PERMISSIONS_CATALOG, ROLE_LABELS, ROLE_PERMISSIONS
from app.core.database import get_db
from app.core.exceptions import bad_request, conflict, not_found
from app.models.entities import Cargo, Departamento, Direccion, Personal, Profile
from app.schemas.v1_modules import (
    CargoCreate,
    CargoOut,
    CargoUpdate,
    DepartamentoCreate,
    DepartamentoOut,
    DepartamentoUpdate,
    DireccionOut,
    DireccionUpdate,
)
from app.services.audit_service import log_activity
from app.services.rbac_service import require_user_direccion_id

router = APIRouter(prefix="/organizacion", tags=["Organización Multi-Tenant (Dirección, Departamentos y Cargos)"])


def _serialize_direccion(d: Direccion) -> DireccionOut:
    return DireccionOut(
        id=d.id,
        codigo=d.codigo,
        nombre=d.nombre,
        siglas=d.siglas,
        membrete_linea1=d.membrete_linea1,
        membrete_linea2=d.membrete_linea2,
        membrete_linea3=d.membrete_linea3,
        membrete_linea4=d.membrete_linea4,
        guarnicion=d.guarnicion,
        director_grado=d.director_grado,
        director_nombre=d.director_nombre,
        director_cargo=d.director_cargo,
        subdirector_grado=d.subdirector_grado,
        subdirector_nombre=d.subdirector_nombre,
        subdirector_cargo=d.subdirector_cargo,
        jefe_personal_grado=d.jefe_personal_grado,
        jefe_personal_nombre=d.jefe_personal_nombre,
        jefe_personal_cargo=d.jefe_personal_cargo,
        logo_url=d.logo_url,
        escudo_url=d.escudo_url,
        gemini_configured=bool(d.gemini_api_key),
        activa=d.activa,
    )


@router.get("/permisos-catalogo")
async def get_permissions_catalog(_: Profile = Depends(get_current_user)):
    return {
        "permissions": ALL_PERMISSIONS_CATALOG,
        "roles": [
            {"role": r, "label": ROLE_LABELS[r], "permissions": sorted(perms)}
            for r, perms in ROLE_PERMISSIONS.items()
        ],
    }


# ---------------------------------------------------------------------------
# NIVEL 1: DIRECCIÓN ACTUAL DEL TENANT
# ---------------------------------------------------------------------------
@router.get("/direccion", response_model=DireccionOut)
async def get_my_direccion(
    user: Profile = Depends(require_permission("organizacion:view")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    d = (await db.execute(select(Direccion).where(Direccion.id == dir_id))).scalar_one_or_none()
    if not d:
        raise not_found("Dirección no encontrada")
    return _serialize_direccion(d)


@router.put("/direccion", response_model=DireccionOut)
async def update_my_direccion(
    payload: DireccionUpdate,
    request: Request,
    user: Profile = Depends(require_permission("organizacion:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    d = (await db.execute(select(Direccion).where(Direccion.id == dir_id))).scalar_one_or_none()
    if not d:
        raise not_found("Dirección no encontrada")

    updates = payload.model_dump(exclude_unset=True)
    # Si gemini_api_key viene vacío explícito, no borrar salvo que envíe espacio o nueva llave
    if "gemini_api_key" in updates and updates["gemini_api_key"] == "":
        updates.pop("gemini_api_key")

    for k, v in updates.items():
        setattr(d, k, v)

    await log_activity(
        db,
        modulo="organizacion",
        accion="update_direccion",
        entidad="direccion",
        entidad_id=d.id,
        descripcion=f"Configuración institucional actualizada para {d.siglas}",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(d)
    return _serialize_direccion(d)


# ---------------------------------------------------------------------------
# NIVEL 2: DEPARTAMENTOS / GRUPOS DE TRABAJO (CRUD + PAGINACIÓN + FILTROS)
# ---------------------------------------------------------------------------
@router.get("/departamentos")
async def list_departamentos(
    search: str | None = Query(default=None, max_length=100),
    solo_activos: bool = Query(default=True),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    user: Profile = Depends(require_permission("organizacion:view")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    stmt = select(Departamento).where(Departamento.direccion_id == dir_id)
    if solo_activos:
        stmt = stmt.where(Departamento.activo.is_(True))
    rows = list((await db.execute(stmt.order_by(Departamento.nombre))).scalars().all())

    if search:
        q = search.strip().lower()
        rows = [r for r in rows if q in r.nombre.lower() or q in r.codigo.lower() or q in r.siglas.lower()]

    total = len(rows)
    start = (page - 1) * page_size
    sliced = rows[start : start + page_size]

    cargos_counts = dict(
        (
            await db.execute(
                select(Cargo.departamento_id, func.count(Cargo.id))
                .where(Cargo.direccion_id == dir_id, Cargo.activo.is_(True))
                .group_by(Cargo.departamento_id)
            )
        ).all()
    )
    pers_counts = dict(
        (
            await db.execute(
                select(Personal.departamento_id, func.count(Personal.id))
                .where(Personal.direccion_id == dir_id, Personal.activo.is_(True), Personal.departamento_id.is_not(None))
                .group_by(Personal.departamento_id)
            )
        ).all()
    )

    items = [
        DepartamentoOut(
            id=d.id,
            direccion_id=d.direccion_id,
            codigo=d.codigo,
            nombre=d.nombre,
            siglas=d.siglas,
            descripcion=d.descripcion,
            jefe_grado=d.jefe_grado,
            jefe_nombre=d.jefe_nombre,
            activo=d.activo,
            cargos_count=int(cargos_counts.get(d.id, 0)),
            personal_count=int(pers_counts.get(d.id, 0)),
        )
        for d in sliced
    ]
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.post("/departamentos", response_model=DepartamentoOut, status_code=status.HTTP_201_CREATED)
async def create_departamento(
    payload: DepartamentoCreate,
    request: Request,
    user: Profile = Depends(require_permission("organizacion:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    code = re.sub(r"\s+", "-", payload.codigo.strip().upper())
    dup = (
        await db.execute(select(Departamento).where(Departamento.direccion_id == dir_id, Departamento.codigo == code))
    ).scalar_one_or_none()
    if dup:
        raise conflict(f"Ya existe un departamento con código '{code}' en tu Dirección")

    depto = Departamento(
        direccion_id=dir_id,
        codigo=code,
        nombre=payload.nombre.strip(),
        siglas=payload.siglas.strip().upper(),
        descripcion=payload.descripcion,
        jefe_grado=payload.jefe_grado.strip().upper() if payload.jefe_grado else None,
        jefe_nombre=payload.jefe_nombre.strip().upper() if payload.jefe_nombre else None,
    )
    db.add(depto)
    await db.flush()

    await log_activity(
        db,
        modulo="organizacion",
        accion="create_departamento",
        entidad="departamento",
        entidad_id=depto.id,
        descripcion=f"Departamento creado: {depto.nombre} ({depto.siglas})",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(depto)
    return DepartamentoOut(
        id=depto.id,
        direccion_id=depto.direccion_id,
        codigo=depto.codigo,
        nombre=depto.nombre,
        siglas=depto.siglas,
        descripcion=depto.descripcion,
        jefe_grado=depto.jefe_grado,
        jefe_nombre=depto.jefe_nombre,
        activo=depto.activo,
    )


@router.put("/departamentos/{depto_id}", response_model=DepartamentoOut)
async def update_departamento(
    depto_id: str,
    payload: DepartamentoUpdate,
    request: Request,
    user: Profile = Depends(require_permission("organizacion:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    depto = (
        await db.execute(select(Departamento).where(Departamento.id == depto_id, Departamento.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not depto:
        raise not_found("Departamento no encontrado en tu Dirección")

    for k, v in payload.model_dump(exclude_unset=True).items():
        if k in ("siglas", "jefe_grado", "jefe_nombre") and isinstance(v, str):
            v = v.strip().upper()
        setattr(depto, k, v)

    await log_activity(
        db,
        modulo="organizacion",
        accion="update_departamento",
        entidad="departamento",
        entidad_id=depto.id,
        descripcion=f"Departamento actualizado: {depto.nombre}",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(depto)
    return DepartamentoOut.model_validate(depto)


@router.delete("/departamentos/{depto_id}")
async def delete_departamento(
    depto_id: str,
    request: Request,
    user: Profile = Depends(require_permission("organizacion:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    depto = (
        await db.execute(select(Departamento).where(Departamento.id == depto_id, Departamento.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not depto:
        raise not_found("Departamento no encontrado")
    name = depto.nombre
    await db.delete(depto)
    await log_activity(
        db,
        modulo="organizacion",
        accion="delete_departamento",
        entidad="departamento",
        entidad_id=depto_id,
        descripcion=f"Departamento eliminado: {name}",
        actor=user,
        severidad="warning",
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": f"Departamento '{name}' eliminado"}


# ---------------------------------------------------------------------------
# NIVEL 3: CARGOS DINÁMICOS POR DEPARTAMENTO (CRUD + PAGINACIÓN + FILTROS)
# ---------------------------------------------------------------------------
@router.get("/cargos")
async def list_cargos(
    departamento_id: str | None = Query(default=None),
    aplica_a: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    user: Profile = Depends(require_permission("organizacion:view")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    stmt = select(Cargo).where(Cargo.direccion_id == dir_id, Cargo.activo.is_(True))
    if departamento_id:
        stmt = stmt.where(Cargo.departamento_id == departamento_id)
    if aplica_a:
        stmt = stmt.where((Cargo.aplica_a == aplica_a) | (Cargo.aplica_a == "ambos"))

    rows = list((await db.execute(stmt.order_by(Cargo.nivel_mando, Cargo.nombre))).scalars().all())
    if search:
        q = search.strip().lower()
        rows = [r for r in rows if q in r.nombre.lower() or (r.codigo and q in r.codigo.lower())]

    total = len(rows)
    start = (page - 1) * page_size
    sliced = rows[start : start + page_size]

    items = [
        CargoOut(
            id=c.id,
            direccion_id=c.direccion_id,
            departamento_id=c.departamento_id,
            departamento_nombre=c.departamento.nombre if c.departamento else "",
            nombre=c.nombre,
            codigo=c.codigo,
            es_jefatura=c.es_jefatura,
            nivel_mando=c.nivel_mando,
            aplica_a=c.aplica_a,
            descripcion=c.descripcion,
            activo=c.activo,
        )
        for c in sliced
    ]
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.post("/cargos", response_model=CargoOut, status_code=status.HTTP_201_CREATED)
async def create_cargo(
    payload: CargoCreate,
    request: Request,
    user: Profile = Depends(require_permission("organizacion:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    depto = (
        await db.execute(select(Departamento).where(Departamento.id == payload.departamento_id, Departamento.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not depto:
        raise bad_request("El departamento seleccionado no pertenece a tu Dirección")

    dup = (
        await db.execute(
            select(Cargo).where(Cargo.departamento_id == depto.id, func.lower(Cargo.nombre) == payload.nombre.strip().lower())
        )
    ).scalar_one_or_none()
    if dup:
        raise conflict("Ya existe un cargo con ese nombre en ese departamento")

    cargo = Cargo(
        direccion_id=dir_id,
        departamento_id=depto.id,
        nombre=payload.nombre.strip(),
        codigo=payload.codigo.strip().upper() if payload.codigo else None,
        es_jefatura=payload.es_jefatura,
        nivel_mando=payload.nivel_mando,
        aplica_a=payload.aplica_a,
        descripcion=payload.descripcion,
    )
    db.add(cargo)
    await db.flush()

    await log_activity(
        db,
        modulo="organizacion",
        accion="create_cargo",
        entidad="cargo",
        entidad_id=cargo.id,
        descripcion=f"Cargo creado: {cargo.nombre} en {depto.nombre}",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(cargo)
    return CargoOut(
        id=cargo.id,
        direccion_id=cargo.direccion_id,
        departamento_id=cargo.departamento_id,
        departamento_nombre=depto.nombre,
        nombre=cargo.nombre,
        codigo=cargo.codigo,
        es_jefatura=cargo.es_jefatura,
        nivel_mando=cargo.nivel_mando,
        aplica_a=cargo.aplica_a,
        descripcion=cargo.descripcion,
        activo=cargo.activo,
    )


@router.put("/cargos/{cargo_id}", response_model=CargoOut)
async def update_cargo(
    cargo_id: str,
    payload: CargoUpdate,
    request: Request,
    user: Profile = Depends(require_permission("organizacion:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    cargo = (await db.execute(select(Cargo).where(Cargo.id == cargo_id, Cargo.direccion_id == dir_id))).scalar_one_or_none()
    if not cargo:
        raise not_found("Cargo no encontrado")

    updates = payload.model_dump(exclude_unset=True)
    if "departamento_id" in updates and updates["departamento_id"]:
        depto = (
            await db.execute(select(Departamento).where(Departamento.id == updates["departamento_id"], Departamento.direccion_id == dir_id))
        ).scalar_one_or_none()
        if not depto:
            raise bad_request("Departamento inválido")

    for k, v in updates.items():
        setattr(cargo, k, v)

    await log_activity(
        db,
        modulo="organizacion",
        accion="update_cargo",
        entidad="cargo",
        entidad_id=cargo.id,
        descripcion=f"Cargo actualizado: {cargo.nombre}",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(cargo)
    return CargoOut(
        id=cargo.id,
        direccion_id=cargo.direccion_id,
        departamento_id=cargo.departamento_id,
        departamento_nombre=cargo.departamento.nombre if cargo.departamento else "",
        nombre=cargo.nombre,
        codigo=cargo.codigo,
        es_jefatura=cargo.es_jefatura,
        nivel_mando=cargo.nivel_mando,
        aplica_a=cargo.aplica_a,
        descripcion=cargo.descripcion,
        activo=cargo.activo,
    )


@router.delete("/cargos/{cargo_id}")
async def delete_cargo(
    cargo_id: str,
    request: Request,
    user: Profile = Depends(require_permission("organizacion:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    cargo = (await db.execute(select(Cargo).where(Cargo.id == cargo_id, Cargo.direccion_id == dir_id))).scalar_one_or_none()
    if not cargo:
        raise not_found("Cargo no encontrado")
    name = cargo.nombre
    await db.delete(cargo)
    await log_activity(
        db,
        modulo="organizacion",
        accion="delete_cargo",
        entidad="cargo",
        entidad_id=cargo_id,
        descripcion=f"Cargo eliminado: {name}",
        actor=user,
        severidad="warning",
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": f"Cargo '{name}' eliminado"}

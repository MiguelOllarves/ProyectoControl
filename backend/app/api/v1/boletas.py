from __future__ import annotations

import math
from datetime import date

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, require_permission
from app.core.database import get_db
from app.core.exceptions import bad_request, not_found
from app.models.entities import Direccion, EstatusCatalogo, PermisoBoleta, Personal, Profile
from app.schemas.v1_modules import BoletaCreate, BoletaOut, BoletaUpdate
from app.services.audit_service import log_activity
from app.services.rbac_service import require_user_direccion_id

router = APIRouter(prefix="/boletas", tags=["Boletas de Permiso"])


def _serialize_boleta(b: PermisoBoleta) -> BoletaOut:
    p = b.personal
    return BoletaOut(
        id=b.id,
        direccion_id=b.direccion_id,
        personal_id=b.personal_id,
        personal_grado=p.grado if p else "",
        personal_nombre=p.apellidos_nombres if p else "",
        personal_cedula=p.cedula if p else "",
        personal_departamento=p.departamento.nombre if (p and p.departamento) else (p.dependencia.nombre if p and p.dependencia else ""),
        correlativo=b.correlativo,
        tipo_permiso=b.tipo_permiso,
        fecha_inicio=b.fecha_inicio,
        fecha_fin=b.fecha_fin,
        dias_solicitados=b.dias_solicitados,
        total_dias_otorgados=b.total_dias_otorgados,
        direccion_permiso=b.direccion_permiso,
        telefono_contacto=b.telefono_contacto,
        motivo=b.motivo,
        soporte_url=b.soporte_url,
        cadena_mando=list(b.cadena_mando or []),
        decision_grado_nombre=b.decision_grado_nombre,
        decision_cargo=b.decision_cargo,
        estado=b.estado,
        created_at=b.created_at,
    )


@router.get("")
async def list_boletas(
    search: str | None = Query(default=None, max_length=100),
    tipo_permiso: str | None = Query(default=None),
    estado: str | None = Query(default=None),
    personal_id: str | None = Query(default=None),
    desde: date | None = Query(default=None),
    hasta: date | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
    user: Profile = Depends(require_permission("boletas:view")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    stmt = select(PermisoBoleta).where(PermisoBoleta.direccion_id == dir_id).order_by(desc(PermisoBoleta.created_at))
    if tipo_permiso:
        stmt = stmt.where(PermisoBoleta.tipo_permiso == tipo_permiso)
    if estado:
        stmt = stmt.where(PermisoBoleta.estado == estado)
    if personal_id:
        stmt = stmt.where(PermisoBoleta.personal_id == personal_id)

    rows = list((await db.execute(stmt)).scalars().all())
    if desde:
        rows = [r for r in rows if r.fecha_fin.date() >= desde]
    if hasta:
        rows = [r for r in rows if r.fecha_inicio.date() <= hasta]
    if search:
        q = search.strip().lower()
        rows = [
            r
            for r in rows
            if (r.personal and (q in r.personal.apellidos_nombres.lower() or q in r.personal.cedula.lower()))
            or q in r.tipo_permiso.lower()
            or q in str(r.correlativo)
        ]

    total = len(rows)
    start = (page - 1) * page_size
    return {
        "items": [_serialize_boleta(r) for r in rows[start : start + page_size]],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.post("", response_model=BoletaOut, status_code=status.HTTP_201_CREATED)
async def create_boleta(
    payload: BoletaCreate,
    request: Request,
    user: Profile = Depends(require_permission("boletas:create")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    person = (
        await db.execute(select(Personal).where(Personal.id == payload.personal_id, Personal.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not person:
        raise bad_request("El miembro del personal no pertenece a tu Dirección")

    direccion = (await db.execute(select(Direccion).where(Direccion.id == dir_id))).scalar_one_or_none()
    max_corr = int(
        (
            await db.execute(
                select(func.coalesce(func.max(PermisoBoleta.correlativo), 0)).where(PermisoBoleta.direccion_id == dir_id)
            )
        ).scalar_one()
    )

    cadena = [c.model_dump() for c in payload.cadena_mando]
    if not cadena and direccion:
        if person.departamento and person.departamento.jefe_nombre:
            cadena.append(
                {
                    "grado": person.departamento.jefe_grado or "",
                    "nombres_apellidos": person.departamento.jefe_nombre,
                    "cargo": f"Jefe de {person.departamento.nombre}",
                    "opinion": "",
                }
            )
        elif direccion.jefe_personal_nombre:
            cadena.append(
                {
                    "grado": direccion.jefe_personal_grado or "",
                    "nombres_apellidos": direccion.jefe_personal_nombre,
                    "cargo": direccion.jefe_personal_cargo or "Jefe del GT de Personal",
                    "opinion": "",
                }
            )
        if direccion.subdirector_nombre:
            cadena.append(
                {
                    "grado": direccion.subdirector_grado or "",
                    "nombres_apellidos": direccion.subdirector_nombre,
                    "cargo": direccion.subdirector_cargo or f"Sub-director de la {direccion.siglas}",
                    "opinion": "",
                }
            )

    decision_nom = payload.decision_grado_nombre
    decision_cargo = payload.decision_cargo
    if not decision_nom and direccion:
        decision_nom = f"{direccion.director_grado or ''} {direccion.director_nombre or ''}".strip()
    if not decision_cargo and direccion:
        decision_cargo = direccion.director_cargo or f"Director de la {direccion.nombre}"

    boleta = PermisoBoleta(
        direccion_id=dir_id,
        personal_id=person.id,
        correlativo=max_corr + 1,
        tipo_permiso=payload.tipo_permiso.strip().upper(),
        fecha_inicio=payload.fecha_inicio,
        fecha_fin=payload.fecha_fin,
        dias_solicitados=payload.dias_solicitados,
        total_dias_otorgados=payload.total_dias_otorgados or payload.dias_solicitados,
        direccion_permiso=payload.direccion_permiso.strip(),
        telefono_contacto=payload.telefono_contacto.strip(),
        motivo=payload.motivo,
        soporte_url=payload.soporte_url,
        cadena_mando=cadena,
        decision_grado_nombre=decision_nom,
        decision_cargo=decision_cargo,
        estado=payload.estado,
        sincronizar_estatus=payload.sincronizar_estatus,
        created_by=user.id,
    )
    db.add(boleta)

    # Sincronización automática con la ficha de personal si se aprueba
    if payload.sincronizar_estatus and payload.estado == "aprobado":
        est_map = {
            "ORDINARIO": "Permiso Ordinario",
            "EXTRAORDINARIO": "Permiso Extraordinario",
            "OPERACIONAL": "Permiso Operacional",
            "REPOSO": "Reposo",
        }
        target_name = est_map.get(boleta.tipo_permiso, "Permiso")
        est = (
            await db.execute(select(EstatusCatalogo).where(func.lower(EstatusCatalogo.nombre) == target_name.lower()))
        ).scalar_one_or_none()
        if not est:
            est = (await db.execute(select(EstatusCatalogo).where(func.lower(EstatusCatalogo.nombre) == "permiso"))).scalar_one_or_none()
        if est:
            person.estatus_id = est.id
            person.estatus_actual = est.nombre
            person.fecha_salida = payload.fecha_inicio.date()
            person.fecha_llegada = payload.fecha_fin.date()

    await db.flush()
    await log_activity(
        db,
        modulo="boletas",
        accion="create",
        entidad="permiso_boleta",
        entidad_id=boleta.id,
        descripcion=f"Boleta #{boleta.correlativo} ({boleta.tipo_permiso}) emitida para {person.grado} {person.apellidos_nombres} ({boleta.dias_solicitados} días)",
        actor=user,
        dependencia_id=person.dependencia_id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(boleta)
    return _serialize_boleta(boleta)


@router.put("/{boleta_id}", response_model=BoletaOut)
async def update_boleta(
    boleta_id: str,
    payload: BoletaUpdate,
    request: Request,
    user: Profile = Depends(require_permission("boletas:approve")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    boleta = (
        await db.execute(select(PermisoBoleta).where(PermisoBoleta.id == boleta_id, PermisoBoleta.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not boleta:
        raise not_found("Boleta no encontrada")

    updates = payload.model_dump(exclude_unset=True)
    if "cadena_mando" in updates and updates["cadena_mando"] is not None:
        updates["cadena_mando"] = [c.model_dump() if hasattr(c, "model_dump") else c for c in updates["cadena_mando"]]
    for k, v in updates.items():
        setattr(boleta, k, v)

    await log_activity(
        db,
        modulo="boletas",
        accion="update",
        entidad="permiso_boleta",
        entidad_id=boleta.id,
        descripcion=f"Boleta #{boleta.correlativo} actualizada (estado={boleta.estado})",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(boleta)
    return _serialize_boleta(boleta)


@router.delete("/{boleta_id}")
async def delete_boleta(
    boleta_id: str,
    request: Request,
    user: Profile = Depends(require_permission("boletas:delete")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    boleta = (
        await db.execute(select(PermisoBoleta).where(PermisoBoleta.id == boleta_id, PermisoBoleta.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not boleta:
        raise not_found("Boleta no encontrada")
    corr = boleta.correlativo
    await db.delete(boleta)
    await log_activity(
        db,
        modulo="boletas",
        accion="delete",
        entidad="permiso_boleta",
        entidad_id=boleta_id,
        descripcion=f"Boleta #{corr} eliminada",
        actor=user,
        severidad="warning",
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": f"Boleta #{corr} eliminada"}

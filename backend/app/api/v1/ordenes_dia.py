from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, require_permission
from app.core.database import get_db
from app.core.exceptions import not_found
from app.models.entities import (
    Direccion,
    OrdenDia,
    Profile,
    PuestoServicio,
    RolGuardia,
    RolGuardiaAsignacion,
    TranscripcionOrden,
)
from app.schemas.v1_modules import (
    OrdenDiaGenerateRequest,
    OrdenDiaUpdate,
    TranscripcionCreate,
    TranscripcionOut,
    TranscripcionUpdate,
)
from app.services.audit_service import log_activity
from app.services.rbac_service import require_user_direccion_id

router = APIRouter(prefix="/ordenes-dia", tags=["Orden del Día y Transcripciones"])


# ---------------------------------------------------------------------------
# BANCO DE TRANSCRIPCIONES (PENSAMIENTO DEL LIBERTADOR + MARCO LEGAL FANB)
# ---------------------------------------------------------------------------
@router.get("/transcripciones")
async def list_transcripciones(
    tipo: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    user: Profile = Depends(require_permission("orden_dia:view")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    stmt = select(TranscripcionOrden).where(
        TranscripcionOrden.direccion_id == dir_id,
        TranscripcionOrden.activa.is_(True),
    )
    if tipo:
        stmt = stmt.where(TranscripcionOrden.tipo == tipo)
    rows = list((await db.execute(stmt.order_by(TranscripcionOrden.tipo, TranscripcionOrden.titulo))).scalars().all())
    if search:
        q = search.strip().lower()
        rows = [r for r in rows if q in r.titulo.lower() or q in r.contenido.lower() or (r.referencia and q in r.referencia.lower())]

    total = len(rows)
    start = (page - 1) * page_size
    return {
        "items": [TranscripcionOut.model_validate(r) for r in rows[start : start + page_size]],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.post("/transcripciones", response_model=TranscripcionOut, status_code=status.HTTP_201_CREATED)
async def create_transcripcion(
    payload: TranscripcionCreate,
    user: Profile = Depends(require_permission("orden_dia:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    item = TranscripcionOrden(
        direccion_id=dir_id,
        tipo=payload.tipo,
        titulo=payload.titulo.strip(),
        referencia=payload.referencia,
        contenido=payload.contenido.strip(),
        autor=payload.autor,
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return TranscripcionOut.model_validate(item)


@router.put("/transcripciones/{trans_id}", response_model=TranscripcionOut)
async def update_transcripcion(
    trans_id: str,
    payload: TranscripcionUpdate,
    user: Profile = Depends(require_permission("orden_dia:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    item = (
        await db.execute(
            select(TranscripcionOrden).where(TranscripcionOrden.id == trans_id, TranscripcionOrden.direccion_id == dir_id)
        )
    ).scalar_one_or_none()
    if not item:
        raise not_found("Transcripción no encontrada")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(item, k, v)
    await db.commit()
    await db.refresh(item)
    return TranscripcionOut.model_validate(item)


@router.delete("/transcripciones/{trans_id}")
async def delete_transcripcion(
    trans_id: str,
    user: Profile = Depends(require_permission("orden_dia:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    item = (
        await db.execute(
            select(TranscripcionOrden).where(TranscripcionOrden.id == trans_id, TranscripcionOrden.direccion_id == dir_id)
        )
    ).scalar_one_or_none()
    if not item:
        raise not_found("Transcripción no encontrada")
    await db.delete(item)
    await db.commit()
    return {"message": "Transcripción eliminada"}


# ---------------------------------------------------------------------------
# ÓRDENES DEL DÍA (GENERACIÓN AUTOMÁTICA DESDE ROLES DE SERVICIO)
# ---------------------------------------------------------------------------
def _serialize_orden(o: OrdenDia) -> dict:
    return {
        "id": o.id,
        "direccion_id": o.direccion_id,
        "correlativo": o.correlativo,
        "fecha": o.fecha.isoformat(),
        "fecha_diurno": (o.fecha + timedelta(days=1)).isoformat(),
        "guarnicion": o.guarnicion,
        "pensamiento_id": o.pensamiento_id,
        "marco_legal_id": o.marco_legal_id,
        "pensamiento_texto": o.pensamiento_texto,
        "pensamiento_autor": o.pensamiento_autor,
        "marco_legal_titulo": o.marco_legal_titulo,
        "marco_legal_referencia": o.marco_legal_referencia,
        "marco_legal_texto": o.marco_legal_texto,
        "servicio_diurno": o.servicio_diurno or [],
        "servicio_nocturno": o.servicio_nocturno or [],
        "observaciones": o.observaciones,
        "estado": o.estado,
        "created_at": o.created_at.isoformat(),
    }


@router.get("")
async def list_ordenes_dia(
    search: str | None = Query(default=None, max_length=100),
    estado: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
    user: Profile = Depends(require_permission("orden_dia:view")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    stmt = select(OrdenDia).where(OrdenDia.direccion_id == dir_id).order_by(desc(OrdenDia.fecha))
    if estado:
        stmt = stmt.where(OrdenDia.estado == estado)
    rows = list((await db.execute(stmt)).scalars().all())
    if search:
        q = search.strip().lower()
        rows = [r for r in rows if q in str(r.correlativo) or q in r.fecha.isoformat() or q in r.guarnicion.lower()]

    total = len(rows)
    start = (page - 1) * page_size
    return {
        "items": [_serialize_orden(r) for r in rows[start : start + page_size]],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.post("/generar", status_code=status.HTTP_201_CREATED)
async def generar_orden_dia(
    payload: OrdenDiaGenerateRequest,
    request: Request,
    user: Profile = Depends(require_permission("orden_dia:manage")),
    db: AsyncSession = Depends(get_db),
):
    """Extrae Servicio Diurno (mañana) y Servicio Nocturno (hoy) desde Roles de Guardia activos."""
    dir_id = require_user_direccion_id(user)
    direccion = (await db.execute(select(Direccion).where(Direccion.id == dir_id))).scalar_one_or_none()
    hoy = payload.fecha
    manana = hoy + timedelta(days=1)

    # 1. Servicio Diurno -> Roles de puestos tipo 'diurno' para MAÑANA
    diurno_roles = list(
        (
            await db.execute(
                select(RolGuardia)
                .join(PuestoServicio, RolGuardia.puesto_id == PuestoServicio.id)
                .where(
                    RolGuardia.direccion_id == dir_id,
                    RolGuardia.mes == manana.month,
                    RolGuardia.anio == manana.year,
                    PuestoServicio.tipo_turno == "diurno",
                )
                .order_by(PuestoServicio.orden, PuestoServicio.nombre)
            )
        )
        .scalars()
        .all()
    )

    servicio_diurno: list[dict] = []
    for rol in diurno_roles:
        asigs = (
            await db.execute(
                select(RolGuardiaAsignacion).where(
                    RolGuardiaAsignacion.rol_id == rol.id,
                    RolGuardiaAsignacion.dia == manana.day,
                )
            )
        ).scalars().all()
        for a in asigs:
            if a.personal:
                servicio_diurno.append(
                    {
                        "servicio": a.turno_label or rol.puesto.nombre,
                        "grado": a.personal.grado,
                        "nombre_apellidos": a.personal.apellidos_nombres,
                        "personal_id": a.personal.id,
                    }
                )

    # 2. Servicio Nocturno -> Roles de puestos tipo 'nocturno' para HOY agrupados por área
    nocturno_roles = list(
        (
            await db.execute(
                select(RolGuardia)
                .join(PuestoServicio, RolGuardia.puesto_id == PuestoServicio.id)
                .where(
                    RolGuardia.direccion_id == dir_id,
                    RolGuardia.mes == hoy.month,
                    RolGuardia.anio == hoy.year,
                    PuestoServicio.tipo_turno == "nocturno",
                )
                .order_by(PuestoServicio.area_agrupacion, PuestoServicio.orden)
            )
        )
        .scalars()
        .all()
    )

    nocturno_grouped: dict[str, list[dict]] = defaultdict(list)
    for rol in nocturno_roles:
        asigs = (
            await db.execute(
                select(RolGuardiaAsignacion).where(
                    RolGuardiaAsignacion.rol_id == rol.id,
                    RolGuardiaAsignacion.dia == hoy.day,
                )
            )
        ).scalars().all()
        for a in asigs:
            if a.personal:
                nocturno_grouped[rol.puesto.area_agrupacion].append(
                    {
                        "servicio": a.turno_label or rol.puesto.sub_turno or rol.puesto.nombre,
                        "grado": a.personal.grado,
                        "nombre_apellidos": a.personal.apellidos_nombres,
                        "personal_id": a.personal.id,
                    }
                )

    servicio_nocturno = [{"area": area, "items": items} for area, items in nocturno_grouped.items()]

    # 3. Transcripciones (seleccionadas o rotativas por día del año)
    pensamiento: TranscripcionOrden | None = None
    if payload.pensamiento_id:
        pensamiento = (
            await db.execute(
                select(TranscripcionOrden).where(
                    TranscripcionOrden.id == payload.pensamiento_id, TranscripcionOrden.direccion_id == dir_id
                )
            )
        ).scalar_one_or_none()
    if not pensamiento:
        all_p = list(
            (
                await db.execute(
                    select(TranscripcionOrden).where(
                        TranscripcionOrden.direccion_id == dir_id,
                        TranscripcionOrden.tipo == "pensamiento_libertador",
                        TranscripcionOrden.activa.is_(True),
                    )
                )
            )
            .scalars()
            .all()
        )
        if all_p:
            pensamiento = all_p[hoy.timetuple().tm_yday % len(all_p)]

    marco: TranscripcionOrden | None = None
    if payload.marco_legal_id:
        marco = (
            await db.execute(
                select(TranscripcionOrden).where(
                    TranscripcionOrden.id == payload.marco_legal_id, TranscripcionOrden.direccion_id == dir_id
                )
            )
        ).scalar_one_or_none()
    if not marco:
        all_m = list(
            (
                await db.execute(
                    select(TranscripcionOrden).where(
                        TranscripcionOrden.direccion_id == dir_id,
                        TranscripcionOrden.tipo == "marco_legal",
                        TranscripcionOrden.activa.is_(True),
                    )
                )
            )
            .scalars()
            .all()
        )
        if all_m:
            marco = all_m[hoy.timetuple().tm_yday % len(all_m)]

    existing = (
        await db.execute(select(OrdenDia).where(OrdenDia.direccion_id == dir_id, OrdenDia.fecha == hoy))
    ).scalar_one_or_none()

    guarnicion = payload.guarnicion or (direccion.guarnicion if direccion else "Fuerte Tiuna")

    if existing:
        existing.guarnicion = guarnicion
        existing.pensamiento_id = pensamiento.id if pensamiento else None
        existing.pensamiento_texto = pensamiento.contenido if pensamiento else existing.pensamiento_texto
        existing.pensamiento_autor = pensamiento.autor if pensamiento else "Simón Bolívar"
        existing.marco_legal_id = marco.id if marco else None
        existing.marco_legal_titulo = marco.titulo if marco else existing.marco_legal_titulo
        existing.marco_legal_referencia = marco.referencia if marco else existing.marco_legal_referencia
        existing.marco_legal_texto = marco.contenido if marco else existing.marco_legal_texto
        existing.servicio_diurno = servicio_diurno
        existing.servicio_nocturno = servicio_nocturno
        if payload.observaciones is not None:
            existing.observaciones = payload.observaciones
        orden = existing
    else:
        max_corr = int(
            (
                await db.execute(
                    select(func.coalesce(func.max(OrdenDia.correlativo), 0)).where(OrdenDia.direccion_id == dir_id)
                )
            ).scalar_one()
        )
        orden = OrdenDia(
            direccion_id=dir_id,
            correlativo=max_corr + 1,
            fecha=hoy,
            guarnicion=guarnicion,
            pensamiento_id=pensamiento.id if pensamiento else None,
            pensamiento_texto=pensamiento.contenido if pensamiento else None,
            pensamiento_autor=pensamiento.autor if pensamiento else "Simón Bolívar",
            marco_legal_id=marco.id if marco else None,
            marco_legal_titulo=marco.titulo if marco else None,
            marco_legal_referencia=marco.referencia if marco else None,
            marco_legal_texto=marco.contenido if marco else None,
            servicio_diurno=servicio_diurno,
            servicio_nocturno=servicio_nocturno,
            observaciones=payload.observaciones,
            created_by=user.id,
        )
        db.add(orden)
        await db.flush()

    await log_activity(
        db,
        modulo="orden_dia",
        accion="generate",
        entidad="orden_dia",
        entidad_id=orden.id,
        descripcion=f"Orden del Día N° {orden.correlativo} generada para {hoy.strftime('%d/%m/%Y')} ({len(servicio_diurno)} diurnos, {len(servicio_nocturno)} áreas nocturnas)",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(orden)
    return _serialize_orden(orden)


@router.put("/{orden_id}")
async def update_orden_dia(
    orden_id: str,
    payload: OrdenDiaUpdate,
    user: Profile = Depends(require_permission("orden_dia:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    orden = (await db.execute(select(OrdenDia).where(OrdenDia.id == orden_id, OrdenDia.direccion_id == dir_id))).scalar_one_or_none()
    if not orden:
        raise not_found("Orden del Día no encontrada")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(orden, k, v)
    await db.commit()
    await db.refresh(orden)
    return _serialize_orden(orden)


@router.delete("/{orden_id}")
async def delete_orden_dia(
    orden_id: str,
    user: Profile = Depends(require_permission("orden_dia:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    orden = (await db.execute(select(OrdenDia).where(OrdenDia.id == orden_id, OrdenDia.direccion_id == dir_id))).scalar_one_or_none()
    if not orden:
        raise not_found("Orden del Día no encontrada")
    await db.delete(orden)
    await db.commit()
    return {"message": "Orden del Día eliminada"}

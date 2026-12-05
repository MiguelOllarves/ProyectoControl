from __future__ import annotations

import calendar
import math
from datetime import date

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, require_permission
from app.core.constants import RANK_WEIGHT
from app.core.database import get_db
from app.core.exceptions import bad_request, conflict, not_found
from app.models.entities import (
    Direccion,
    PermisoBoleta,
    Personal,
    Profile,
    PuestoServicio,
    RolGuardia,
    RolGuardiaAsignacion,
)
from app.schemas.v1_modules import (
    GuardiaAutoRotateRequest,
    GuardiaToggleRequest,
    PuestoServicioCreate,
    PuestoServicioOut,
    PuestoServicioUpdate,
    RolGuardiaUpsert,
)
from app.services.audit_service import log_activity
from app.services.rbac_service import require_user_direccion_id

router = APIRouter(prefix="/guardias", tags=["Roles de Servicio Mensual (Guardias)"])

NON_AVAILABLE_KEYWORDS = ("permiso", "reposo", "comisión", "comision", "curso", "f.t.c", "p.d.s.c")


async def _find_availability_conflict(
    db: AsyncSession,
    person: Personal,
    target_date: date,
) -> str | None:
    """Impide asignar guardia a personal de permiso, reposo, curso o comisión en esa fecha."""
    # 1. Revisar boletas de permiso activas (aprobadas o pendientes)
    boletas = (
        await db.execute(
            select(PermisoBoleta).where(
                PermisoBoleta.personal_id == person.id,
                PermisoBoleta.estado.in_(("aprobado", "pendiente")),
            )
        )
    ).scalars().all()
    for b in boletas:
        if b.fecha_inicio.date() <= target_date <= b.fecha_fin.date():
            return f"{person.grado} {person.apellidos_nombres} tiene Boleta de Permiso ({b.tipo_permiso}) del {b.fecha_inicio.strftime('%d/%m/%Y')} al {b.fecha_fin.strftime('%d/%m/%Y')}"

    # 2. Revisar estatus actual en ficha de personal con fechas
    st_low = (person.estatus_actual or "").lower()
    if any(k in st_low for k in NON_AVAILABLE_KEYWORDS):
        if person.fecha_salida and person.fecha_llegada:
            if person.fecha_salida <= target_date <= person.fecha_llegada:
                return f"{person.grado} {person.apellidos_nombres} figura en {person.estatus_actual} del {person.fecha_salida.strftime('%d/%m/%Y')} al {person.fecha_llegada.strftime('%d/%m/%Y')}"
        elif person.fecha_salida is None and person.fecha_llegada is None and target_date == date.today():
            return f"{person.grado} {person.apellidos_nombres} figura actualmente en {person.estatus_actual}"

    return None


async def _compute_blocked_days_for_month(
    db: AsyncSession,
    direccion_id: str,
    people: list[Personal],
    mes: int,
    anio: int,
) -> dict[str, dict[int, str]]:
    days_in_month = calendar.monthrange(anio, mes)[1]
    first_day = date(anio, mes, 1)
    last_day = date(anio, mes, days_in_month)

    boletas = (
        await db.execute(
            select(PermisoBoleta).where(
                PermisoBoleta.direccion_id == direccion_id,
                PermisoBoleta.estado.in_(("aprobado", "pendiente")),
            )
        )
    ).scalars().all()

    blocked: dict[str, dict[int, str]] = {}
    for b in boletas:
        b_start = max(first_day, b.fecha_inicio.date())
        b_end = min(last_day, b.fecha_fin.date())
        if b_start <= b_end:
            for d in range(b_start.day, b_end.day + 1):
                blocked.setdefault(b.personal_id, {})[d] = f"Permiso {b.tipo_permiso}"

    for p in people:
        st_low = (p.estatus_actual or "").lower()
        if any(k in st_low for k in NON_AVAILABLE_KEYWORDS) and p.fecha_salida and p.fecha_llegada:
            p_start = max(first_day, p.fecha_salida)
            p_end = min(last_day, p.fecha_llegada)
            if p_start <= p_end:
                for d in range(p_start.day, p_end.day + 1):
                    blocked.setdefault(p.id, {})[d] = p.estatus_actual

    return blocked


# ---------------------------------------------------------------------------
# CRUD DE PUESTOS DE SERVICIO
# ---------------------------------------------------------------------------
@router.get("/puestos")
async def list_puestos(
    tipo_turno: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    user: Profile = Depends(require_permission("guardias:view")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    stmt = select(PuestoServicio).where(PuestoServicio.direccion_id == dir_id, PuestoServicio.activo.is_(True))
    if tipo_turno:
        stmt = stmt.where(PuestoServicio.tipo_turno == tipo_turno)
    rows = list((await db.execute(stmt.order_by(PuestoServicio.orden, PuestoServicio.nombre))).scalars().all())
    if search:
        q = search.strip().lower()
        rows = [r for r in rows if q in r.nombre.lower() or q in r.area_agrupacion.lower()]

    total = len(rows)
    start = (page - 1) * page_size
    return {
        "items": [PuestoServicioOut.model_validate(r) for r in rows[start : start + page_size]],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.post("/puestos", response_model=PuestoServicioOut, status_code=status.HTTP_201_CREATED)
async def create_puesto(
    payload: PuestoServicioCreate,
    request: Request,
    user: Profile = Depends(require_permission("guardias:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    dup = (
        await db.execute(
            select(PuestoServicio).where(
                PuestoServicio.direccion_id == dir_id,
                PuestoServicio.nombre == payload.nombre.strip(),
                PuestoServicio.area_agrupacion == payload.area_agrupacion.strip(),
            )
        )
    ).scalar_one_or_none()
    if dup:
        raise conflict("Ya existe un puesto de servicio con ese nombre en esa área")

    puesto = PuestoServicio(
        direccion_id=dir_id,
        nombre=payload.nombre.strip(),
        tipo_turno=payload.tipo_turno,
        area_agrupacion=payload.area_agrupacion.strip(),
        sub_turno=payload.sub_turno,
        consignas=payload.consignas,
        orden=payload.orden,
    )
    db.add(puesto)
    await db.flush()
    await log_activity(
        db,
        modulo="guardias",
        accion="create_puesto",
        entidad="puesto_servicio",
        entidad_id=puesto.id,
        descripcion=f"Puesto de servicio creado: {puesto.nombre} ({puesto.tipo_turno})",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(puesto)
    return PuestoServicioOut.model_validate(puesto)


@router.put("/puestos/{puesto_id}", response_model=PuestoServicioOut)
async def update_puesto(
    puesto_id: str,
    payload: PuestoServicioUpdate,
    user: Profile = Depends(require_permission("guardias:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    puesto = (
        await db.execute(select(PuestoServicio).where(PuestoServicio.id == puesto_id, PuestoServicio.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not puesto:
        raise not_found("Puesto de servicio no encontrado")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(puesto, k, v)
    await db.commit()
    await db.refresh(puesto)
    return PuestoServicioOut.model_validate(puesto)


@router.delete("/puestos/{puesto_id}")
async def delete_puesto(
    puesto_id: str,
    user: Profile = Depends(require_permission("guardias:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    puesto = (
        await db.execute(select(PuestoServicio).where(PuestoServicio.id == puesto_id, PuestoServicio.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not puesto:
        raise not_found("Puesto de servicio no encontrado")
    await db.delete(puesto)
    await db.commit()
    return {"message": "Puesto de servicio eliminado"}


# ---------------------------------------------------------------------------
# ROLES DE GUARDIA MENSUALES (MATRIZ INTERACTIVA + DS/FS + BLOQUEOS)
# ---------------------------------------------------------------------------
@router.get("/roles")
async def get_rol_guardia(
    puesto_id: str = Query(...),
    mes: int = Query(..., ge=1, le=12),
    anio: int = Query(..., ge=2020, le=2100),
    user: Profile = Depends(require_permission("guardias:view")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    puesto = (
        await db.execute(select(PuestoServicio).where(PuestoServicio.id == puesto_id, PuestoServicio.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not puesto:
        raise not_found("Puesto de servicio no encontrado")

    direccion = (await db.execute(select(Direccion).where(Direccion.id == dir_id))).scalar_one_or_none()
    rol = (
        await db.execute(
            select(RolGuardia).where(
                RolGuardia.direccion_id == dir_id,
                RolGuardia.puesto_id == puesto_id,
                RolGuardia.mes == mes,
                RolGuardia.anio == anio,
            )
        )
    ).scalar_one_or_none()

    people = list(
        (await db.execute(select(Personal).where(Personal.direccion_id == dir_id, Personal.activo.is_(True)))).scalars().all()
    )
    people.sort(key=lambda r: (0 if r.tipo_personal == "militar" else 1, RANK_WEIGHT.get(r.grado, 99), r.antiguedad or 9999, r.apellidos_nombres))

    days_in_month = calendar.monthrange(anio, mes)[1]
    day_letters = ["L", "M", "M", "J", "V", "S", "D"]
    dias_meta = []
    for d in range(1, days_in_month + 1):
        wd = date(anio, mes, d).weekday()
        dias_meta.append({"dia": d, "letra": day_letters[wd], "es_fin_semana": wd >= 5})

    asignaciones: list[RolGuardiaAsignacion] = []
    if rol:
        asignaciones = list(
            (await db.execute(select(RolGuardiaAsignacion).where(RolGuardiaAsignacion.rol_id == rol.id))).scalars().all()
        )

    asig_map: dict[str, set[int]] = {}
    for a in asignaciones:
        asig_map.setdefault(a.personal_id, set()).add(a.dia)

    blocked = await _compute_blocked_days_for_month(db, dir_id, people, mes, anio)

    # Construir filas con conteo automático DS (L-V) y FS (S-D)
    filas = []
    for p in people:
        dias_p = sorted(asig_map.get(p.id, set()))
        ds = sum(1 for d in dias_p if date(anio, mes, d).weekday() < 5)
        fs = sum(1 for d in dias_p if date(anio, mes, d).weekday() >= 5)
        filas.append(
            {
                "personal_id": p.id,
                "grado": p.grado,
                "apellidos_nombres": p.apellidos_nombres,
                "cedula": p.cedula,
                "tipo_personal": p.tipo_personal,
                "departamento": p.departamento.nombre if p.departamento else "",
                "dias": dias_p,
                "ds": ds,
                "fs": fs,
                "total": ds + fs,
                "bloqueos": blocked.get(p.id, {}),
            }
        )

    return {
        "rol": {
            "id": rol.id if rol else None,
            "puesto_id": puesto.id,
            "puesto_nombre": puesto.nombre,
            "tipo_turno": puesto.tipo_turno,
            "area_agrupacion": puesto.area_agrupacion,
            "mes": mes,
            "anio": anio,
            "titulo_personalizado": rol.titulo_personalizado if rol else None,
            "consignas": (rol.consignas if rol and rol.consignas is not None else puesto.consignas) or "",
            "elaborado_por": (rol.elaborado_por if rol else None)
            or (f"{direccion.jefe_personal_grado or ''} {direccion.jefe_personal_nombre or ''}".strip() if direccion else ""),
            "elaborado_cargo": (rol.elaborado_cargo if rol else None)
            or (direccion.jefe_personal_cargo if direccion else "Jefe del GT de Personal"),
            "revisado_por": (rol.revisado_por if rol else None)
            or (f"{direccion.subdirector_grado or ''} {direccion.subdirector_nombre or ''}".strip() if direccion else ""),
            "revisado_cargo": (rol.revisado_cargo if rol else None)
            or (direccion.subdirector_cargo if direccion else "Sub-director"),
            "vobo_por": (rol.vobo_por if rol else None)
            or (f"{direccion.director_grado or ''} {direccion.director_nombre or ''}".strip() if direccion else ""),
            "vobo_cargo": (rol.vobo_cargo if rol else None)
            or (direccion.director_cargo if direccion else "Director"),
            "estado": rol.estado if rol else "borrador",
        },
        "dias_meta": dias_meta,
        "filas": filas,
    }


@router.post("/roles", status_code=status.HTTP_201_CREATED)
async def upsert_rol_guardia(
    payload: RolGuardiaUpsert,
    request: Request,
    user: Profile = Depends(require_permission("guardias:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    puesto = (
        await db.execute(select(PuestoServicio).where(PuestoServicio.id == payload.puesto_id, PuestoServicio.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not puesto:
        raise bad_request("Puesto de servicio inválido")

    rol = (
        await db.execute(
            select(RolGuardia).where(
                RolGuardia.direccion_id == dir_id,
                RolGuardia.puesto_id == payload.puesto_id,
                RolGuardia.mes == payload.mes,
                RolGuardia.anio == payload.anio,
            )
        )
    ).scalar_one_or_none()

    if rol:
        for k, v in payload.model_dump(exclude={"puesto_id", "mes", "anio"}).items():
            if v is not None:
                setattr(rol, k, v)
    else:
        rol = RolGuardia(
            direccion_id=dir_id,
            puesto_id=payload.puesto_id,
            mes=payload.mes,
            anio=payload.anio,
            titulo_personalizado=payload.titulo_personalizado,
            consignas=payload.consignas if payload.consignas is not None else puesto.consignas,
            elaborado_por=payload.elaborado_por,
            elaborado_cargo=payload.elaborado_cargo,
            revisado_por=payload.revisado_por,
            revisado_cargo=payload.revisado_cargo,
            vobo_por=payload.vobo_por,
            vobo_cargo=payload.vobo_cargo,
            estado=payload.estado,
            created_by=user.id,
        )
        db.add(rol)
        await db.flush()

    await log_activity(
        db,
        modulo="guardias",
        accion="save_rol",
        entidad="rol_guardia",
        entidad_id=rol.id,
        descripcion=f"Rol de servicio '{puesto.nombre}' ({payload.mes:02d}/{payload.anio}) guardado",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(rol)
    return {"id": rol.id, "message": "Rol de servicio guardado"}


@router.post("/roles/{rol_id}/toggle")
async def toggle_guardia_day(
    rol_id: str,
    payload: GuardiaToggleRequest,
    user: Profile = Depends(require_permission("guardias:manage")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    rol = (await db.execute(select(RolGuardia).where(RolGuardia.id == rol_id, RolGuardia.direccion_id == dir_id))).scalar_one_or_none()
    if not rol:
        raise not_found("Rol de guardia no encontrado")

    days_in_month = calendar.monthrange(rol.anio, rol.mes)[1]
    if payload.dia > days_in_month:
        raise bad_request(f"El mes {rol.mes:02d}/{rol.anio} solo tiene {days_in_month} días")

    person = (
        await db.execute(select(Personal).where(Personal.id == payload.personal_id, Personal.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not person:
        raise bad_request("Efectivo no encontrado en tu Dirección")

    existing = (
        await db.execute(
            select(RolGuardiaAsignacion).where(
                RolGuardiaAsignacion.rol_id == rol.id,
                RolGuardiaAsignacion.personal_id == person.id,
                RolGuardiaAsignacion.dia == payload.dia,
            )
        )
    ).scalar_one_or_none()

    if existing:
        await db.delete(existing)
        await db.commit()
        return {"assigned": False, "dia": payload.dia, "personal_id": person.id}

    # VALIDACIÓN DE CRUCE (Permisos, Reposos, Comisiones, Cursos)
    target_date = date(rol.anio, rol.mes, payload.dia)
    conflict_msg = await _find_availability_conflict(db, person, target_date)
    if conflict_msg:
        raise conflict(f"No se puede asignar guardia el {target_date.strftime('%d/%m/%Y')}: {conflict_msg}")

    db.add(
        RolGuardiaAsignacion(
            rol_id=rol.id,
            personal_id=person.id,
            dia=payload.dia,
            turno_label=payload.turno_label,
            observacion=payload.observacion,
        )
    )
    await db.commit()
    return {"assigned": True, "dia": payload.dia, "personal_id": person.id}


@router.post("/roles/{rol_id}/auto-rotar")
async def auto_rotate_guardia(
    rol_id: str,
    payload: GuardiaAutoRotateRequest,
    user: Profile = Depends(require_permission("guardias:manage")),
    db: AsyncSession = Depends(get_db),
):
    """Distribuye equitativamente DS (semana) y FS (fin de semana) evitando días bloqueados por permisos/reposos."""
    dir_id = require_user_direccion_id(user)
    rol = (await db.execute(select(RolGuardia).where(RolGuardia.id == rol_id, RolGuardia.direccion_id == dir_id))).scalar_one_or_none()
    if not rol:
        raise not_found("Rol de guardia no encontrado")

    people = list(
        (
            await db.execute(
                select(Personal).where(
                    Personal.direccion_id == dir_id,
                    Personal.id.in_(payload.personal_ids),
                    Personal.activo.is_(True),
                )
            )
        )
        .scalars()
        .all()
    )
    if not people:
        raise bad_request("Selecciona al menos un efectivo válido")

    if payload.limpiar_existentes:
        await db.execute(delete(RolGuardiaAsignacion).where(RolGuardiaAsignacion.rol_id == rol.id))
        await db.flush()

    existing_rows = (await db.execute(select(RolGuardiaAsignacion).where(RolGuardiaAsignacion.rol_id == rol.id))).scalars().all()
    occupied_days = {r.dia for r in existing_rows}
    ds_count = {p.id: 0 for p in people}
    fs_count = {p.id: 0 for p in people}
    last_day_assigned: dict[str, int] = {}

    for r in existing_rows:
        if r.personal_id in ds_count:
            if date(rol.anio, rol.mes, r.dia).weekday() < 5:
                ds_count[r.personal_id] += 1
            else:
                fs_count[r.personal_id] += 1
            last_day_assigned[r.personal_id] = max(last_day_assigned.get(r.personal_id, -99), r.dia)

    blocked = await _compute_blocked_days_for_month(db, dir_id, people, rol.mes, rol.anio)
    days_in_month = calendar.monthrange(rol.anio, rol.mes)[1]
    assigned_count = 0

    for d in range(1, days_in_month + 1):
        if d in occupied_days:
            continue
        is_weekend = date(rol.anio, rol.mes, d).weekday() >= 5
        candidates = [p for p in people if d not in blocked.get(p.id, {})]
        if not candidates:
            continue
        # Evita días consecutivos cuando hay más de 1 candidato
        non_consecutive = [p for p in candidates if last_day_assigned.get(p.id, -99) < d - 1]
        pool = non_consecutive or candidates
        pool.sort(
            key=lambda p: (
                fs_count[p.id] if is_weekend else ds_count[p.id],
                ds_count[p.id] + fs_count[p.id],
                last_day_assigned.get(p.id, -99),
            )
        )
        chosen = pool[0]
        db.add(RolGuardiaAsignacion(rol_id=rol.id, personal_id=chosen.id, dia=d))
        if is_weekend:
            fs_count[chosen.id] += 1
        else:
            ds_count[chosen.id] += 1
        last_day_assigned[chosen.id] = d
        assigned_count += 1

    await db.commit()
    return {"message": f"Rotación equitativa completada: {assigned_count} guardia(s) asignada(s)", "assigned": assigned_count}

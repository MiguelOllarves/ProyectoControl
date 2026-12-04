from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, require_any_permission, require_permission
from app.core.constants import GRADOS_POR_CATEGORIA, RANK_WEIGHT
from app.core.database import get_db
from app.core.exceptions import bad_request, conflict, not_found
from app.core.security import has_permission, normalize_person_name
from app.models.entities import Dependencia, EstatusCatalogo, Personal, Profile
from app.schemas.domain import (
    PersonalBulkImportRequest,
    PersonalCreate,
    PersonalOut,
    PersonalReorderRequest,
    PersonalUpdate,
)
from app.services.audit_service import log_activity
from app.services.push_service import dispatch_notification
from app.services.rbac_service import ensure_dependencia_access, get_accessible_dependencia_ids

router = APIRouter(prefix="/personal", tags=["Personal y Pase de Lista"])


def _serialize_personal(p: Personal) -> PersonalOut:
    today = date.today()
    vencido = False
    dias_restantes = None
    if p.estatus_actual != "Disponible" and p.fecha_llegada:
        dias_restantes = (p.fecha_llegada - today).days
        vencido = dias_restantes < 0
    return PersonalOut(
        id=p.id,
        cedula=p.cedula,
        apellidos_nombres=p.apellidos_nombres,
        grado=p.grado,
        categoria=p.categoria,
        antiguedad=p.antiguedad,
        dependencia_id=p.dependencia_id,
        dependencia_nombre=p.dependencia.nombre if p.dependencia else "",
        dependencia_siglas=p.dependencia.siglas if p.dependencia else "",
        estatus_id=p.estatus_id,
        estatus_actual=p.estatus_actual,
        fecha_salida=p.fecha_salida,
        fecha_llegada=p.fecha_llegada,
        observaciones=p.observaciones,
        orden=p.orden,
        activo=p.activo,
        vencido=vencido,
        dias_restantes=dias_restantes,
        updated_at=p.updated_at,
    )


async def _resolve_estatus(db: AsyncSession, nombre: str) -> EstatusCatalogo:
    row = (
        await db.execute(select(EstatusCatalogo).where(func.lower(EstatusCatalogo.nombre) == nombre.strip().lower()))
    ).scalar_one_or_none()
    if not row:
        raise bad_request(f"El estatus '{nombre}' no existe en el catálogo configurado")
    return row


@router.get("", response_model=list[PersonalOut])
async def list_personal(
    search: str | None = Query(default=None, max_length=100),
    dependencia_id: str | None = Query(default=None),
    categoria: str | None = Query(default=None),
    grado: str | None = Query(default=None),
    estatus: str | None = Query(default=None),
    solo_vencidos: bool = Query(default=False),
    user: Profile = Depends(require_permission("personal:view")),
    db: AsyncSession = Depends(get_db),
):
    accessible = await get_accessible_dependencia_ids(db, user)
    if not accessible:
        return []

    target_deps = accessible
    if dependencia_id:
        await ensure_dependencia_access(db, user, dependencia_id)
        target_deps = [dependencia_id]

    stmt = select(Personal).where(Personal.activo.is_(True), Personal.dependencia_id.in_(target_deps))
    if categoria:
        stmt = stmt.where(Personal.categoria == categoria)
    if grado:
        stmt = stmt.where(Personal.grado == grado.upper())
    if estatus:
        stmt = stmt.where(Personal.estatus_actual == estatus)

    rows = list((await db.execute(stmt)).scalars().all())

    if search:
        q = search.strip().lower()
        rows = [r for r in rows if q in r.cedula.lower() or q in r.apellidos_nombres.lower() or q in r.grado.lower()]

    rows.sort(key=lambda r: (RANK_WEIGHT.get(r.grado, 99), r.antiguedad or 9999, r.orden, r.apellidos_nombres))
    serialized = [_serialize_personal(r) for r in rows]
    if solo_vencidos:
        serialized = [s for s in serialized if s.vencido]
    return serialized


@router.post("", response_model=PersonalOut, status_code=status.HTTP_201_CREATED)
async def create_personal(
    payload: PersonalCreate,
    request: Request,
    user: Profile = Depends(require_permission("personal:create")),
    db: AsyncSession = Depends(get_db),
):
    dep_id = payload.dependencia_id or user.dependencia_id
    if not dep_id:
        raise bad_request("Debes seleccionar una dependencia válida")
    await ensure_dependencia_access(db, user, dep_id)

    dep = (await db.execute(select(Dependencia).where(Dependencia.id == dep_id, Dependencia.activa.is_(True)))).scalar_one_or_none()
    if not dep:
        raise bad_request("Dependencia no encontrada o inactiva")

    dup_ced = (await db.execute(select(Personal).where(Personal.cedula == payload.cedula))).scalar_one_or_none()
    if dup_ced:
        raise conflict("La cédula ya se encuentra registrada en el sistema")

    norm_name = normalize_person_name(payload.apellidos_nombres)
    dup_name = (await db.execute(select(Personal).where(Personal.nombre_normalizado == norm_name))).scalar_one_or_none()
    if dup_name:
        raise conflict("Ya existe una persona registrada con esos mismos nombres (posible duplicado o nombre invertido)")

    est = await _resolve_estatus(db, payload.estatus_actual)
    max_ord = (await db.execute(select(func.coalesce(func.max(Personal.orden), 0)))).scalar_one()

    person = Personal(
        cedula=payload.cedula,
        apellidos_nombres=payload.apellidos_nombres,
        nombre_normalizado=norm_name,
        grado=payload.grado,
        categoria=payload.categoria,
        antiguedad=payload.antiguedad,
        dependencia_id=dep.id,
        estatus_id=est.id,
        estatus_actual=est.nombre,
        fecha_salida=None if est.es_disponible else payload.fecha_salida,
        fecha_llegada=None if est.es_disponible else payload.fecha_llegada,
        observaciones=payload.observaciones,
        orden=int(max_ord) + 1,
        created_by=user.id,
        updated_by=user.id,
    )
    db.add(person)
    await db.flush()

    await log_activity(
        db,
        modulo="personal_crud",
        accion="create",
        entidad="personal",
        entidad_id=person.id,
        descripcion=f"Registrado {person.grado} {person.apellidos_nombres} (C.I. {person.cedula}) en {dep.siglas}",
        actor=user,
        dependencia_id=dep.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(person)
    return _serialize_personal(person)


@router.post("/bulk", status_code=status.HTTP_201_CREATED)
async def bulk_import_personal(
    payload: PersonalBulkImportRequest,
    request: Request,
    user: Profile = Depends(require_permission("personal:bulk_import")),
    db: AsyncSession = Depends(get_db),
):
    default_dep_id = payload.dependencia_id or user.dependencia_id
    if not default_dep_id:
        raise bad_request("Se requiere dependencia_id para la importación masiva")
    await ensure_dependencia_access(db, user, default_dep_id)

    existing_cedulas = set((await db.execute(select(Personal.cedula))).scalars().all())
    existing_names = set((await db.execute(select(Personal.nombre_normalizado))).scalars().all())
    estatus_rows = (await db.execute(select(EstatusCatalogo))).scalars().all()
    estatus_map = {e.nombre.lower(): e for e in estatus_rows}
    disp = next(e for e in estatus_rows if e.es_disponible)

    current_orden = int((await db.execute(select(func.coalesce(func.max(Personal.orden), 0)))).scalar_one())
    imported = 0
    skipped = 0
    errors: list[dict] = []

    for idx, rec in enumerate(payload.registros, start=1):
        dep_id = rec.dependencia_id or default_dep_id
        try:
            await ensure_dependencia_access(db, user, dep_id)
        except Exception:
            skipped += 1
            errors.append({"fila": idx, "cedula": rec.cedula, "motivo": "Sin permiso sobre la dependencia destino"})
            continue

        norm = normalize_person_name(rec.apellidos_nombres)
        if rec.cedula in existing_cedulas:
            skipped += 1
            errors.append({"fila": idx, "cedula": rec.cedula, "motivo": "Cédula duplicada"})
            continue
        if norm in existing_names:
            skipped += 1
            errors.append({"fila": idx, "cedula": rec.cedula, "motivo": "Nombre duplicado (normalizado)"})
            continue

        est = estatus_map.get(rec.estatus_actual.lower(), disp)
        current_orden += 1
        db.add(
            Personal(
                cedula=rec.cedula,
                apellidos_nombres=rec.apellidos_nombres,
                nombre_normalizado=norm,
                grado=rec.grado,
                categoria=rec.categoria,
                antiguedad=rec.antiguedad,
                dependencia_id=dep_id,
                estatus_id=est.id,
                estatus_actual=est.nombre,
                fecha_salida=None if est.es_disponible else rec.fecha_salida,
                fecha_llegada=None if est.es_disponible else rec.fecha_llegada,
                observaciones=rec.observaciones,
                orden=current_orden,
                created_by=user.id,
                updated_by=user.id,
            )
        )
        existing_cedulas.add(rec.cedula)
        existing_names.add(norm)
        imported += 1

    await log_activity(
        db,
        modulo="bulk_import",
        accion="import",
        entidad="personal",
        descripcion=f"Importación masiva: {imported} importado(s), {skipped} omitido(s).",
        actor=user,
        dependencia_id=default_dep_id,
        metadata={"imported": imported, "skipped": skipped},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {
        "message": f"{imported} registro(s) importado(s). {skipped} omitido(s).",
        "imported": imported,
        "skipped": skipped,
        "errors": errors[:50],
    }


@router.put("/{personal_id}", response_model=PersonalOut)
async def update_personal(
    personal_id: str,
    payload: PersonalUpdate,
    request: Request,
    user: Profile = Depends(require_any_permission("personal:update", "pase_lista:update")),
    db: AsyncSession = Depends(get_db),
):
    person = (await db.execute(select(Personal).where(Personal.id == personal_id, Personal.activo.is_(True)))).scalar_one_or_none()
    if not person:
        raise not_found("Registro de personal no encontrado")

    await ensure_dependencia_access(db, user, person.dependencia_id)

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise bad_request("No se enviaron campos para actualizar")

    # Operador solo puede cambiar estatus, fechas, observaciones y orden (no datos filiatorios)
    if not has_permission(user.role, "personal:update"):
        allowed_operator_fields = {"estatus_actual", "fecha_salida", "fecha_llegada", "observaciones", "orden"}
        disallowed = set(updates.keys()) - allowed_operator_fields
        if disallowed:
            raise bad_request(f"Tu rol '{user.role}' solo puede actualizar estatus/fechas en Pase de Lista (campos denegados: {', '.join(disallowed)})")

    if "dependencia_id" in updates and updates["dependencia_id"]:
        await ensure_dependencia_access(db, user, updates["dependencia_id"])
        person.dependencia_id = updates["dependencia_id"]

    if "cedula" in updates and updates["cedula"] and updates["cedula"] != person.cedula:
        dup = (await db.execute(select(Personal).where(Personal.cedula == updates["cedula"], Personal.id != personal_id))).scalar_one_or_none()
        if dup:
            raise conflict("Esa cédula ya pertenece a otro efectivo")
        person.cedula = updates["cedula"]

    if "apellidos_nombres" in updates and updates["apellidos_nombres"]:
        norm = normalize_person_name(updates["apellidos_nombres"])
        dup_n = (
            await db.execute(select(Personal).where(Personal.nombre_normalizado == norm, Personal.id != personal_id))
        ).scalar_one_or_none()
        if dup_n:
            raise conflict("Ese nombre ya está registrado en otra persona (posible duplicado)")
        person.apellidos_nombres = updates["apellidos_nombres"]
        person.nombre_normalizado = norm

    new_cat = updates.get("categoria", person.categoria)
    new_grado = updates.get("grado", person.grado)
    if new_grado not in GRADOS_POR_CATEGORIA.get(new_cat, []):
        raise bad_request(f"El grado '{new_grado}' no corresponde a la categoría '{new_cat}'")
    person.categoria = new_cat
    person.grado = new_grado

    if "antiguedad" in updates:
        person.antiguedad = updates["antiguedad"]
    if "observaciones" in updates:
        person.observaciones = updates["observaciones"]
    if "orden" in updates and updates["orden"] is not None:
        person.orden = updates["orden"]

    old_estatus = person.estatus_actual
    if "estatus_actual" in updates and updates["estatus_actual"]:
        est = await _resolve_estatus(db, updates["estatus_actual"])
        person.estatus_id = est.id
        person.estatus_actual = est.nombre
        if est.es_disponible:
            person.fecha_salida = None
            person.fecha_llegada = None

    if person.estatus_actual != "Disponible":
        if "fecha_salida" in updates:
            person.fecha_salida = updates["fecha_salida"]
        if "fecha_llegada" in updates:
            person.fecha_llegada = updates["fecha_llegada"]
        if person.fecha_salida and person.fecha_llegada and person.fecha_llegada < person.fecha_salida:
            raise bad_request("La fecha de llegada no puede ser anterior a la fecha de salida")

    person.updated_by = user.id

    modulo = "pase_lista" if set(updates.keys()).issubset({"estatus_actual", "fecha_salida", "fecha_llegada", "observaciones"}) else "personal_crud"
    await log_activity(
        db,
        modulo=modulo,
        accion="update",
        entidad="personal",
        entidad_id=person.id,
        descripcion=(
            f"Pase de lista: {person.grado} {person.apellidos_nombres} ({old_estatus} → {person.estatus_actual})"
            if old_estatus != person.estatus_actual
            else f"Actualizado {person.grado} {person.apellidos_nombres}"
        ),
        actor=user,
        dependencia_id=person.dependencia_id,
        metadata={"campos": list(updates.keys())},
        ip_address=get_client_ip(request),
    )

    if old_estatus != person.estatus_actual:
        await dispatch_notification(
            db,
            titulo="Cambio de Situación de Personal",
            mensaje=f"{person.grado} {person.apellidos_nombres} pasó de {old_estatus} a {person.estatus_actual}.",
            tipo="info",
            categoria="cambios_estatus",
            url_accion="/pase-lista",
            dependencia_id=person.dependencia_id,
        )

    await db.commit()
    await db.refresh(person)
    return _serialize_personal(person)


@router.delete("/{personal_id}")
async def delete_personal(
    personal_id: str,
    request: Request,
    user: Profile = Depends(require_permission("personal:delete")),
    db: AsyncSession = Depends(get_db),
):
    person = (await db.execute(select(Personal).where(Personal.id == personal_id))).scalar_one_or_none()
    if not person:
        raise not_found("Registro no encontrado")
    await ensure_dependencia_access(db, user, person.dependencia_id)

    label = f"{person.grado} {person.apellidos_nombres} (C.I. {person.cedula})"
    dep_id = person.dependencia_id
    await db.delete(person)

    await log_activity(
        db,
        modulo="personal_crud",
        accion="delete",
        entidad="personal",
        entidad_id=personal_id,
        descripcion=f"Personal eliminado: {label}",
        actor=user,
        dependencia_id=dep_id,
        severidad="warning",
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "Personal eliminado satisfactoriamente"}


@router.post("/reorder")
async def reorder_personal(
    payload: PersonalReorderRequest,
    user: Profile = Depends(require_permission("pase_lista:update")),
    db: AsyncSession = Depends(get_db),
):
    if payload.id1 == payload.id2:
        raise bad_request("Los identificadores deben ser distintos")
    p1 = (await db.execute(select(Personal).where(Personal.id == payload.id1))).scalar_one_or_none()
    p2 = (await db.execute(select(Personal).where(Personal.id == payload.id2))).scalar_one_or_none()
    if not p1 or not p2:
        raise not_found("Uno o ambos registros no existen")
    await ensure_dependencia_access(db, user, p1.dependencia_id)
    await ensure_dependencia_access(db, user, p2.dependencia_id)

    if p1.grado != p2.grado or p1.antiguedad != p2.antiguedad:
        raise bad_request("El reordenamiento manual solo aplica entre efectivos del mismo grado y año de antigüedad")

    if p1.orden == p2.orden:
        p2.orden = p1.orden + 1
    else:
        p1.orden, p2.orden = p2.orden, p1.orden
    await db.commit()
    return {"message": "Orden de antigüedad actualizado"}

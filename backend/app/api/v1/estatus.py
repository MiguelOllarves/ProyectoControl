from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user, require_permission
from app.core.database import get_db
from app.core.exceptions import bad_request, conflict, not_found
from app.models.entities import EstatusCatalogo, Personal, Profile
from app.schemas.domain import EstatusCreate, EstatusOut
from app.services.audit_service import log_activity

router = APIRouter(prefix="/estatus", tags=["Catálogo de Estatus"])


@router.get("", response_model=list[EstatusOut])
async def list_estatus(
    _: Profile = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.execute(select(EstatusCatalogo).where(EstatusCatalogo.activo.is_(True)).order_by(EstatusCatalogo.orden, EstatusCatalogo.id))
    ).scalars().all()
    return [EstatusOut.model_validate(r) for r in rows]


@router.post("", response_model=EstatusOut, status_code=status.HTTP_201_CREATED)
async def create_estatus(
    payload: EstatusCreate,
    request: Request,
    user: Profile = Depends(require_permission("estatus:manage")),
    db: AsyncSession = Depends(get_db),
):
    existing = (
        await db.execute(select(EstatusCatalogo).where(func.lower(EstatusCatalogo.nombre) == payload.nombre.lower()))
    ).scalar_one_or_none()
    if existing:
        raise conflict(f"Ya existe un estatus con el nombre '{existing.nombre}'")

    max_order = (await db.execute(select(func.coalesce(func.max(EstatusCatalogo.orden), 0)))).scalar_one()
    estatus = EstatusCatalogo(
        nombre=payload.nombre,
        codigo_corto=(payload.codigo_corto or payload.nombre[:10]).upper(),
        color_bg=payload.color_bg,
        color_border=payload.color_border,
        color_text=payload.color_text,
        color_dot=payload.color_dot,
        es_disponible=False,
        requiere_fechas=payload.requiere_fechas,
        es_sistema=False,
        orden=int(max_order) + 1,
    )
    db.add(estatus)
    await db.flush()

    await log_activity(
        db,
        modulo="estatus_crud",
        accion="create",
        entidad="estatus_catalogo",
        entidad_id=str(estatus.id),
        descripcion=f"Nuevo estatus creado: {estatus.nombre}",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(estatus)
    return EstatusOut.model_validate(estatus)


@router.delete("/{estatus_id}")
async def delete_estatus(
    estatus_id: int,
    request: Request,
    user: Profile = Depends(require_permission("estatus:manage")),
    db: AsyncSession = Depends(get_db),
):
    estatus = (await db.execute(select(EstatusCatalogo).where(EstatusCatalogo.id == estatus_id))).scalar_one_or_none()
    if not estatus:
        raise not_found("Estatus no encontrado")
    if estatus.es_disponible or estatus.es_sistema:
        raise bad_request("No se puede eliminar el estatus principal del sistema ('Disponible')")

    disp = (await db.execute(select(EstatusCatalogo).where(EstatusCatalogo.es_disponible.is_(True)))).scalar_one()
    res = await db.execute(
        update(Personal)
        .where(Personal.estatus_id == estatus.id)
        .values(estatus_id=disp.id, estatus_actual=disp.nombre, fecha_salida=None, fecha_llegada=None)
    )
    reassigned = res.rowcount or 0
    await db.delete(estatus)

    await log_activity(
        db,
        modulo="estatus_crud",
        accion="delete",
        entidad="estatus_catalogo",
        entidad_id=str(estatus_id),
        descripcion=f"Estatus '{estatus.nombre}' eliminado. {reassigned} efectivo(s) reasignado(s) a Disponible.",
        actor=user,
        severidad="warning" if reassigned > 0 else "info",
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": f"Estatus eliminado. {reassigned} efectivo(s) reasignado(s) a Disponible.", "reassigned": reassigned}

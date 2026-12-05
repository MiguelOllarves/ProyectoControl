from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, get_current_user, require_permission
from app.core.database import get_db
from app.core.exceptions import bad_request, conflict, not_found
from app.models.entities import Dependencia, Personal, Profile
from app.schemas.domain import DependenciaCreate, DependenciaOut, DependenciaUpdate
from app.services.audit_service import log_activity
from app.services.rbac_service import get_accessible_dependencia_ids

router = APIRouter(prefix="/dependencias", tags=["Dependencias"])


@router.get("", response_model=list[DependenciaOut])
async def list_dependencias(
    user: Profile = Depends(require_permission("dependencias:view")),
    db: AsyncSession = Depends(get_db),
):
    accessible = await get_accessible_dependencia_ids(db, user)
    if not accessible:
        return []
    deps = list(
        (await db.execute(select(Dependencia).where(Dependencia.id.in_(accessible)).order_by(Dependencia.nivel, Dependencia.nombre)))
        .scalars()
        .all()
    )
    pers_counts = dict(
        (
            await db.execute(
                select(Personal.dependencia_id, func.count(Personal.id))
                .where(Personal.activo.is_(True), Personal.dependencia_id.in_(accessible))
                .group_by(Personal.dependencia_id)
            )
        ).all()
    )
    user_counts = dict(
        (
            await db.execute(
                select(Profile.dependencia_id, func.count(Profile.id))
                .where(Profile.dependencia_id.in_(accessible))
                .group_by(Profile.dependencia_id)
            )
        ).all()
    )
    return [
        DependenciaOut(
            id=d.id,
            codigo=d.codigo,
            nombre=d.nombre,
            siglas=d.siglas,
            parent_id=d.parent_id,
            nivel=d.nivel,
            descripcion=d.descripcion,
            activa=d.activa,
            personal_count=int(pers_counts.get(d.id, 0)),
            usuarios_count=int(user_counts.get(d.id, 0)),
            created_at=d.created_at,
        )
        for d in deps
    ]


@router.post("", response_model=DependenciaOut, status_code=status.HTTP_201_CREATED)
async def create_dependencia(
    payload: DependenciaCreate,
    request: Request,
    user: Profile = Depends(require_permission("dependencias:manage")),
    db: AsyncSession = Depends(get_db),
):
    dup = (await db.execute(select(Dependencia).where(Dependencia.codigo == payload.codigo))).scalar_one_or_none()
    if dup:
        raise conflict(f"Ya existe una dependencia con código '{payload.codigo}'")

    if payload.parent_id:
        parent = (await db.execute(select(Dependencia).where(Dependencia.id == payload.parent_id))).scalar_one_or_none()
        if not parent:
            raise bad_request("La dependencia padre especificada no existe")

    dep = Dependencia(
        direccion_id=user.direccion_id,
        codigo=payload.codigo,
        nombre=payload.nombre,
        siglas=payload.siglas,
        parent_id=payload.parent_id,
        nivel=payload.nivel,
        descripcion=payload.descripcion,
    )
    db.add(dep)
    await db.flush()

    await log_activity(
        db,
        modulo="dependencia_crud",
        accion="create",
        entidad="dependencia",
        entidad_id=dep.id,
        descripcion=f"Dependencia creada: {dep.nombre} ({dep.codigo})",
        actor=user,
        dependencia_id=dep.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(dep)
    return DependenciaOut(
        id=dep.id,
        codigo=dep.codigo,
        nombre=dep.nombre,
        siglas=dep.siglas,
        parent_id=dep.parent_id,
        nivel=dep.nivel,
        descripcion=dep.descripcion,
        activa=dep.activa,
        created_at=dep.created_at,
    )


@router.put("/{dep_id}", response_model=DependenciaOut)
async def update_dependencia(
    dep_id: str,
    payload: DependenciaUpdate,
    request: Request,
    user: Profile = Depends(require_permission("dependencias:manage")),
    db: AsyncSession = Depends(get_db),
):
    dep = (await db.execute(select(Dependencia).where(Dependencia.id == dep_id))).scalar_one_or_none()
    if not dep:
        raise not_found("Dependencia no encontrada")
    if payload.parent_id == dep_id:
        raise bad_request("Una dependencia no puede ser padre de sí misma")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(dep, k, v)

    await log_activity(
        db,
        modulo="dependencia_crud",
        accion="update",
        entidad="dependencia",
        entidad_id=dep.id,
        descripcion=f"Dependencia actualizada: {dep.nombre}",
        actor=user,
        dependencia_id=dep.id,
        metadata={"campos": list(updates.keys())},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(dep)
    return DependenciaOut(
        id=dep.id,
        codigo=dep.codigo,
        nombre=dep.nombre,
        siglas=dep.siglas,
        parent_id=dep.parent_id,
        nivel=dep.nivel,
        descripcion=dep.descripcion,
        activa=dep.activa,
        created_at=dep.created_at,
    )

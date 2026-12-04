from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import forbidden
from app.models.entities import Dependencia, Profile


async def get_accessible_dependencia_ids(db: AsyncSession, user: Profile) -> list[str]:
    """Devuelve la lista de IDs de dependencias visibles para el usuario según su rol."""
    all_deps = (await db.execute(select(Dependencia).where(Dependencia.activa.is_(True)))).scalars().all()
    if user.role == "super_admin":
        return [d.id for d in all_deps]

    if not user.dependencia_id:
        return []

    if user.role == "comandante":
        # Dependencia propia + todas sus sub-dependencias recursivamente
        children_map: dict[str | None, list[str]] = {}
        for dep in all_deps:
            children_map.setdefault(dep.parent_id, []).append(dep.id)

        result: list[str] = []
        queue = [user.dependencia_id]
        visited: set[str] = set()
        while queue:
            current = queue.pop(0)
            if current in visited:
                continue
            visited.add(current)
            result.append(current)
            queue.extend(children_map.get(current, []))
        return result

    # jefe_dependencia, operador y consulta ven únicamente su propia dependencia
    return [user.dependencia_id]


async def ensure_dependencia_access(db: AsyncSession, user: Profile, dependencia_id: str) -> None:
    allowed = await get_accessible_dependencia_ids(db, user)
    if dependencia_id not in allowed:
        raise forbidden("No tienes permisos sobre esta dependencia")

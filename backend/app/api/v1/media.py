from __future__ import annotations

import logging
import math
from datetime import date

import httpx
from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, require_permission
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import not_found
from app.models.entities import Direccion, Personal, PlantillaMedia, Profile
from app.schemas.v1_modules import MediaGenerateAIRequest, PlantillaMediaCreate
from app.services.audit_service import log_activity
from app.services.rbac_service import require_user_direccion_id

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/media", tags=["Afiches de Cumpleaños, Esquelas y Gemini IA"])


def _days_until_birthday(dob: date, today: date) -> int:
    try:
        next_bday = dob.replace(year=today.year)
    except ValueError:
        next_bday = date(today.year, 2, 28)
    if next_bday < today:
        try:
            next_bday = dob.replace(year=today.year + 1)
        except ValueError:
            next_bday = date(today.year + 1, 2, 28)
    return (next_bday - today).days


@router.get("/cumpleanos")
async def list_cumpleanos(
    rango: str = Query(default="mes", pattern="^(hoy|semana|mes|todos)$"),
    user: Profile = Depends(require_permission("media:view")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    rows = list(
        (
            await db.execute(
                select(Personal).where(
                    Personal.direccion_id == dir_id,
                    Personal.activo.is_(True),
                    Personal.fecha_nacimiento.is_not(None),
                )
            )
        )
        .scalars()
        .all()
    )
    today = date.today()
    items = []
    for p in rows:
        assert p.fecha_nacimiento is not None
        days_left = _days_until_birthday(p.fecha_nacimiento, today)
        if rango == "hoy" and days_left != 0:
            continue
        if rango == "semana" and days_left > 7:
            continue
        if rango == "mes" and p.fecha_nacimiento.month != today.month:
            continue
        edad_cumple = today.year - p.fecha_nacimiento.year + (1 if days_left > 0 and p.fecha_nacimiento.month < today.month else 0)
        items.append(
            {
                "id": p.id,
                "cedula": p.cedula,
                "grado": p.grado,
                "apellidos_nombres": p.apellidos_nombres,
                "tipo_personal": p.tipo_personal,
                "categoria": p.categoria,
                "departamento": p.departamento.nombre if p.departamento else "",
                "cargo": p.cargo_rel.nombre if p.cargo_rel else "",
                "fecha_nacimiento": p.fecha_nacimiento.isoformat(),
                "foto_url": p.foto_url,
                "dias_restantes": days_left,
                "es_hoy": days_left == 0,
                "edad_cumple": edad_cumple,
            }
        )

    items.sort(key=lambda x: (x["dias_restantes"], x["apellidos_nombres"]))
    return {"items": items, "total": len(items)}


@router.post("/generar-texto-ia")
async def generar_texto_ia(
    payload: MediaGenerateAIRequest,
    user: Profile = Depends(require_permission("media:create")),
    db: AsyncSession = Depends(get_db),
):
    """Genera dedicatorias de cumpleaños o acuerdos de duelo con Gemini API (o plantilla oficial como fallback)."""
    dir_id = require_user_direccion_id(user)
    direccion = (await db.execute(select(Direccion).where(Direccion.id == dir_id))).scalar_one_or_none()
    person = None
    if payload.personal_id:
        person = (
            await db.execute(select(Personal).where(Personal.id == payload.personal_id, Personal.direccion_id == dir_id))
        ).scalar_one_or_none()

    dir_nombre = direccion.nombre if direccion else "nuestra Dirección"
    persona_label = f"{person.grado} {person.apellidos_nombres}" if person else "nuestro apreciado profesional"

    # Plantilla institucional determinística de respaldo
    if payload.tipo == "cumpleanos":
        fallback = (
            "En este día tan especial, agradecemos el talento, compromiso y valioso aporte que entrega diariamente "
            f"a nuestra {dir_nombre}. Que este nuevo año de vida le traiga salud, éxitos y bendiciones junto a sus seres queridos. ¡Feliz cumpleaños!"
        )
        prompt = (
            f"Redacta una dedicatoria formal de cumpleaños (máximo 45 palabras, español de Venezuela, tono {payload.tono}) "
            f"de parte de la {dir_nombre} del Ejército Bolivariano para {persona_label}. "
            "Devuelve únicamente el párrafo final sin comillas ni encabezados."
        )
    else:
        if payload.es_familiar:
            fallecido = payload.nombre_fallecido or "su apreciado familiar"
            parentesco = payload.parentesco or "familiar"
            fallback = (
                f"El Director y todo el personal militar y no militar que integra la {dir_nombre} del Ejército Bolivariano "
                f"se unen al duelo que embarga a {persona_label}, por el sensible fallecimiento de su {parentesco}, "
                f"{fallecido} (Q.E.P.D.). Elevamos nuestras oraciones por el eterno descanso de su alma y deseamos fortaleza y resignación a sus familiares y amigos."
            )
            prompt = (
                f"Redacta un acuerdo de duelo formal militar (máximo 65 palabras, español de Venezuela, tono sobrio y respetuoso) "
                f"emitido por la {dir_nombre} del Ejército Bolivariano expresando condolencias a {persona_label} "
                f"por el fallecimiento de su {parentesco}, {fallecido}. Devuelve solo el texto del acuerdo."
            )
        else:
            fallback = (
                f"El Director y todo el personal militar y no militar de la {dir_nombre} del Ejército Bolivariano "
                f"cumplen con el penoso deber de participar el sensible fallecimiento de {persona_label} (Q.E.P.D.), "
                "quien en vida demostró honor, lealtad y dedicación al servicio de la Patria. Paz a su alma."
            )
            prompt = (
                f"Redacta un acuerdo de duelo formal militar (máximo 65 palabras, español de Venezuela, tono solemne) "
                f"emitido por la {dir_nombre} del Ejército Bolivariano por el fallecimiento de {persona_label}. "
                "Devuelve solo el texto del acuerdo."
            )

    settings = get_settings()
    api_key = (direccion.gemini_api_key if direccion and direccion.gemini_api_key else None) or settings.GEMINI_API_KEY
    if not api_key:
        return {"texto": fallback, "generado_con_ia": False, "fuente": "plantilla_institucional"}

    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                url,
                params={"key": api_key},
                json={"contents": [{"parts": [{"text": prompt}]}]},
            )
            if resp.status_code == 200:
                data = resp.json()
                text = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text", "")
                    .strip()
                )
                if text:
                    return {"texto": text, "generado_con_ia": True, "fuente": settings.GEMINI_MODEL}
            logger.warning("Gemini API respondió %s: %s", resp.status_code, resp.text[:200])
    except Exception as exc:
        logger.warning("Fallo consultando Gemini API, usando plantilla oficial: %s", exc)

    return {"texto": fallback, "generado_con_ia": False, "fuente": "plantilla_institucional"}


@router.get("/plantillas")
async def list_plantillas(
    tipo: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
    user: Profile = Depends(require_permission("media:view")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    stmt = select(PlantillaMedia).where(PlantillaMedia.direccion_id == dir_id).order_by(desc(PlantillaMedia.created_at))
    if tipo:
        stmt = stmt.where(PlantillaMedia.tipo == tipo)
    rows = list((await db.execute(stmt)).scalars().all())
    if search:
        q = search.strip().lower()
        rows = [r for r in rows if q in r.titulo.lower() or q in r.dedicatoria.lower()]

    total = len(rows)
    start = (page - 1) * page_size
    return {
        "items": [
            {
                "id": r.id,
                "tipo": r.tipo,
                "personal_id": r.personal_id,
                "personal_nombre": f"{r.personal.grado} {r.personal.apellidos_nombres}" if r.personal else "",
                "titulo": r.titulo,
                "dedicatoria": r.dedicatoria,
                "datos_json": r.datos_json,
                "imagen_url": r.imagen_url,
                "generado_con_ia": r.generado_con_ia,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows[start : start + page_size]
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)),
    }


@router.post("/plantillas", status_code=status.HTTP_201_CREATED)
async def save_plantilla(
    payload: PlantillaMediaCreate,
    request: Request,
    user: Profile = Depends(require_permission("media:create")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    item = PlantillaMedia(
        direccion_id=dir_id,
        tipo=payload.tipo,
        personal_id=payload.personal_id,
        titulo=payload.titulo.strip(),
        dedicatoria=payload.dedicatoria.strip(),
        datos_json=payload.datos_json,
        imagen_url=payload.imagen_url,
        generado_con_ia=payload.generado_con_ia,
        created_by=user.id,
    )
    db.add(item)
    await db.flush()
    await log_activity(
        db,
        modulo="media",
        accion=f"create_{payload.tipo}",
        entidad="plantilla_media",
        entidad_id=item.id,
        descripcion=f"Generado arte de {payload.tipo}: {item.titulo}",
        actor=user,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(item)
    return {"id": item.id, "message": "Arte guardado en el historial"}


@router.delete("/plantillas/{item_id}")
async def delete_plantilla(
    item_id: str,
    user: Profile = Depends(require_permission("media:create")),
    db: AsyncSession = Depends(get_db),
):
    dir_id = require_user_direccion_id(user)
    item = (
        await db.execute(select(PlantillaMedia).where(PlantillaMedia.id == item_id, PlantillaMedia.direccion_id == dir_id))
    ).scalar_one_or_none()
    if not item:
        raise not_found("Registro no encontrado")
    await db.delete(item)
    await db.commit()
    return {"message": "Registro eliminado"}

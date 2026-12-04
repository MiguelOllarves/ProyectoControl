from __future__ import annotations

import hmac

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_client_ip, require_permission
from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import not_found, unauthorized
from app.models.entities import AutomationRule, AutomationRun, Profile
from app.schemas.domain import AutomationRuleOut, AutomationRuleUpdate, AutomationRunOut
from app.services.audit_service import log_activity
from app.services.automation_service import execute_automation_rule, run_scheduled_check_all

router = APIRouter(prefix="/automations", tags=["Automatizaciones"])


@router.get("/cron")
async def vercel_cron_trigger(authorization: str | None = Header(default=None)):
    """Endpoint ejecutado por Vercel Cron Jobs para correr las automatizaciones activas."""
    settings = get_settings()
    if settings.CRON_SECRET:
        expected = f"Bearer {settings.CRON_SECRET}"
        if not authorization or not hmac.compare_digest(authorization, expected):
            raise unauthorized("CRON_SECRET inválido")
    await run_scheduled_check_all()
    return {"status": "ok", "message": "Automatizaciones programadas ejecutadas correctamente"}


@router.get("/rules", response_model=list[AutomationRuleOut])
async def list_rules(
    _: Profile = Depends(require_permission("automations:view")),
    db: AsyncSession = Depends(get_db),
):
    rules = (await db.execute(select(AutomationRule).order_by(AutomationRule.codigo))).scalars().all()
    return [AutomationRuleOut.model_validate(r) for r in rules]


@router.put("/rules/{rule_id}", response_model=AutomationRuleOut)
async def update_rule(
    rule_id: str,
    payload: AutomationRuleUpdate,
    request: Request,
    user: Profile = Depends(require_permission("automations:manage")),
    db: AsyncSession = Depends(get_db),
):
    rule = (await db.execute(select(AutomationRule).where(AutomationRule.id == rule_id))).scalar_one_or_none()
    if not rule:
        raise not_found("Regla de automatización no encontrada")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(rule, k, v)

    await log_activity(
        db,
        modulo="settings_update",
        accion="update",
        entidad="automation_rule",
        entidad_id=rule.id,
        descripcion=f"Regla de automatización actualizada: {rule.nombre} (activa={rule.activa})",
        actor=user,
        metadata={"campos": list(updates.keys())},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    await db.refresh(rule)
    return AutomationRuleOut.model_validate(rule)


@router.post("/rules/{rule_id}/run", response_model=AutomationRunOut)
async def trigger_rule(
    rule_id: str,
    user: Profile = Depends(require_permission("automations:run")),
    db: AsyncSession = Depends(get_db),
):
    rule = (await db.execute(select(AutomationRule).where(AutomationRule.id == rule_id))).scalar_one_or_none()
    if not rule:
        raise not_found("Regla de automatización no encontrada")

    run = await execute_automation_rule(db, rule, actor=user)
    await db.commit()
    await db.refresh(run)
    return AutomationRunOut(
        id=run.id,
        rule_id=run.rule_id,
        rule_nombre=rule.nombre,
        estado=run.estado,
        resumen=run.resumen,
        registros_afectados=run.registros_afectados,
        detalle=run.detalle,
        iniciado_en=run.iniciado_en,
        finalizado_en=run.finalizado_en,
    )


@router.get("/runs", response_model=list[AutomationRunOut])
async def list_runs(
    limit: int = Query(default=30, ge=1, le=100),
    _: Profile = Depends(require_permission("automations:view")),
    db: AsyncSession = Depends(get_db),
):
    runs = (await db.execute(select(AutomationRun).order_by(desc(AutomationRun.iniciado_en)).limit(limit))).scalars().all()
    rules_map = {r.id: r.nombre for r in (await db.execute(select(AutomationRule))).scalars().all()}
    return [
        AutomationRunOut(
            id=run.id,
            rule_id=run.rule_id,
            rule_nombre=rules_map.get(run.rule_id, "Regla"),
            estado=run.estado,
            resumen=run.resumen,
            registros_afectados=run.registros_afectados,
            detalle=run.detalle,
            iniciado_en=run.iniciado_en,
            finalizado_en=run.finalizado_en,
        )
        for run in runs
    ]

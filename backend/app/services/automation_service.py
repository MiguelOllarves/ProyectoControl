from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session_factory
from app.models.entities import (
    AuditLog,
    AutomationRule,
    AutomationRun,
    Dependencia,
    EstatusCatalogo,
    ParteDiario,
    ParteDiarioDetalle,
    Personal,
    Profile,
    SystemSetting,
)
from app.services.audit_service import log_activity
from app.services.push_service import dispatch_notification

logger = logging.getLogger(__name__)


async def execute_automation_rule(
    db: AsyncSession,
    rule: AutomationRule,
    *,
    actor: Profile | None = None,
) -> AutomationRun:
    started = datetime.now(timezone.utc)
    estado = "success"
    resumen = ""
    afectados = 0
    detalle: dict[str, Any] = {}

    try:
        if rule.tipo == "daily_snapshot":
            afectados, detalle = await _run_daily_snapshot(db, rule, actor)
            resumen = f"Snapshots diarios generados/actualizados para {afectados} dependencia(s)."
        elif rule.tipo == "overdue_alerts":
            afectados, detalle = await _run_overdue_alerts(db, rule)
            resumen = (
                f"Se detectaron {afectados} permiso(s)/reposo(s) vencido(s) y se emitieron alertas."
                if afectados
                else "Sin permisos vencidos pendientes."
            )
            if afectados > 0:
                estado = "warning"
        elif rule.tipo == "upcoming_expiry":
            afectados, detalle = await _run_upcoming_expiry(db, rule)
            resumen = f"{afectados} profesional(es) con reincorporación programada en las próximas horas."
        elif rule.tipo == "low_availability":
            afectados, detalle = await _run_low_availability(db, rule)
            resumen = (
                f"{afectados} dependencia(s) por debajo del umbral de operatividad."
                if afectados
                else "Todas las dependencias cumplen el umbral mínimo de operatividad."
            )
            if afectados > 0:
                estado = "warning"
        elif rule.tipo == "auto_return":
            afectados, detalle = await _run_auto_return(db, rule)
            resumen = f"Auto-reincorporación ejecutada: {afectados} registro(s) reasignado(s) a Disponible."
        elif rule.tipo == "audit_cleanup":
            afectados, detalle = await _run_audit_cleanup(db, rule)
            resumen = f"Depuración completada: {afectados} evento(s) antiguos eliminados."
        else:
            estado = "error"
            resumen = f"Tipo de automatización no soportado: {rule.tipo}"
    except Exception as exc:
        logger.exception("Error ejecutando regla %s", rule.codigo)
        estado = "error"
        resumen = f"Error durante la ejecución: {exc}"
        detalle = {"error": str(exc)}

    finished = datetime.now(timezone.utc)
    rule.ultima_ejecucion = finished
    rule.ultimo_estado = estado

    run = AutomationRun(
        rule_id=rule.id,
        estado=estado,
        resumen=resumen,
        registros_afectados=afectados,
        detalle=detalle,
        iniciado_en=started,
        finalizado_en=finished,
    )
    db.add(run)

    await log_activity(
        db,
        modulo="automation_run",
        accion="execute",
        entidad="automation_rule",
        entidad_id=rule.id,
        descripcion=f"Automatización '{rule.nombre}': {resumen}",
        actor=actor,
        dependencia_id=rule.dependencia_id,
        metadata={"codigo": rule.codigo, "estado": estado, "afectados": afectados},
        severidad="warning" if estado != "success" else "info",
    )
    return run


async def _run_daily_snapshot(db: AsyncSession, rule: AutomationRule, actor: Profile | None) -> tuple[int, dict]:
    today = date.today()
    dep_stmt = select(Dependencia).where(Dependencia.activa.is_(True))
    if rule.dependencia_id:
        dep_stmt = dep_stmt.where(Dependencia.id == rule.dependencia_id)
    deps = list((await db.execute(dep_stmt)).scalars().all())

    processed = 0
    summary_deps: list[dict[str, Any]] = []
    for dep in deps:
        people = list(
            (await db.execute(select(Personal).where(Personal.activo.is_(True), Personal.dependencia_id == dep.id)))
            .scalars()
            .all()
        )
        total = len(people)
        disp = sum(1 for p in people if p.estatus_actual == "Disponible")
        faltas = total - disp
        pct = round((disp / total) * 100, 2) if total else 0.0

        existing = (
            await db.execute(
                select(ParteDiario).where(ParteDiario.fecha == today, ParteDiario.dependencia_id == dep.id)
            )
        ).scalar_one_or_none()

        if existing:
            existing.total_efectivos = total
            existing.disponibles = disp
            existing.faltas = faltas
            existing.porcentaje_disponibilidad = pct
            existing.generado_por = actor.apellidos_nombres if actor else "Automatización"
            existing.automatizado = actor is None
            await db.execute(delete(ParteDiarioDetalle).where(ParteDiarioDetalle.parte_id == existing.id))
            parte = existing
        else:
            parte = ParteDiario(
                fecha=today,
                dependencia_id=dep.id,
                total_efectivos=total,
                disponibles=disp,
                faltas=faltas,
                porcentaje_disponibilidad=pct,
                resumen_json={"dependencia": dep.siglas},
                generado_por=actor.apellidos_nombres if actor else "Automatización",
                automatizado=actor is None,
            )
            db.add(parte)
            await db.flush()

        for p in people:
            db.add(
                ParteDiarioDetalle(
                    parte_id=parte.id,
                    personal_id=p.id,
                    cedula=p.cedula,
                    apellidos_nombres=p.apellidos_nombres,
                    grado=p.grado,
                    categoria=p.categoria,
                    estatus_actual=p.estatus_actual,
                    fecha_salida=p.fecha_salida,
                    fecha_llegada=p.fecha_llegada,
                )
            )
        processed += 1
        summary_deps.append({"dependencia": dep.siglas, "total": total, "disponibles": disp, "pct": pct})

    if rule.config.get("notificar_comandantes", True):
        await dispatch_notification(
            db,
            titulo="Parte Numérico Diario Consolidado",
            mensaje=f"Se consolidó el cierre diario de {processed} dependencia(s) para el {today.strftime('%d/%m/%Y')}.",
            tipo="success",
            categoria="parte_diario",
            url_accion="/dashboard",
            dependencia_id=rule.dependencia_id,
        )
    return processed, {"fecha": today.isoformat(), "dependencias": summary_deps}


async def _run_overdue_alerts(db: AsyncSession, rule: AutomationRule) -> tuple[int, dict]:
    today = date.today()
    stmt = select(Personal).where(
        Personal.activo.is_(True),
        Personal.estatus_actual != "Disponible",
        Personal.fecha_llegada.is_not(None),
        Personal.fecha_llegada < today,
    )
    if rule.dependencia_id:
        stmt = stmt.where(Personal.dependencia_id == rule.dependencia_id)
    overdue = list((await db.execute(stmt)).scalars().all())

    if overdue:
        by_dep: dict[str, list[Personal]] = {}
        for p in overdue:
            by_dep.setdefault(p.dependencia_id, []).append(p)
        for dep_id, items in by_dep.items():
            names = ", ".join(f"{x.grado} {x.apellidos_nombres}" for x in items[:3])
            extra = f" y {len(items) - 3} más" if len(items) > 3 else ""
            await dispatch_notification(
                db,
                titulo=f"Alerta: {len(items)} permiso(s) vencido(s)",
                mensaje=f"Debían reincorporarse: {names}{extra}.",
                tipo="danger",
                categoria="permisos_vencidos",
                url_accion="/pase-lista",
                dependencia_id=dep_id,
                send_web_push=bool(rule.config.get("enviar_push", True)),
            )

    return len(overdue), {"vencidos": [p.cedula for p in overdue]}


async def _run_upcoming_expiry(db: AsyncSession, rule: AutomationRule) -> tuple[int, dict]:
    today = date.today()
    hours = int(rule.config.get("horas_anticipacion", 24))
    target_date = today + timedelta(days=max(1, hours // 24))
    stmt = select(Personal).where(
        Personal.activo.is_(True),
        Personal.estatus_actual != "Disponible",
        Personal.fecha_llegada >= today,
        Personal.fecha_llegada <= target_date,
    )
    if rule.dependencia_id:
        stmt = stmt.where(Personal.dependencia_id == rule.dependencia_id)
    upcoming = list((await db.execute(stmt)).scalars().all())

    if upcoming:
        await dispatch_notification(
            db,
            titulo=f"Reincorporaciones próximas ({len(upcoming)})",
            mensaje=f"Hay {len(upcoming)} profesional(es) con retorno previsto entre hoy y el {target_date.strftime('%d/%m/%Y')}.",
            tipo="info",
            categoria="proximos_vencer",
            url_accion="/pase-lista",
            dependencia_id=rule.dependencia_id,
            send_web_push=bool(rule.config.get("enviar_push", True)),
        )
    return len(upcoming), {"proximos": [p.cedula for p in upcoming]}


async def _run_low_availability(db: AsyncSession, rule: AutomationRule) -> tuple[int, dict]:
    umbral = float(rule.config.get("umbral_porcentaje", 70))
    setting = (await db.execute(select(SystemSetting).where(SystemSetting.clave == "umbrales_operatividad"))).scalar_one_or_none()
    if setting and isinstance(setting.valor, dict) and "critico" in setting.valor:
        umbral = float(rule.config.get("umbral_porcentaje", setting.valor["critico"]))

    deps = list((await db.execute(select(Dependencia).where(Dependencia.activa.is_(True)))).scalars().all())
    flagged: list[dict[str, Any]] = []
    for dep in deps:
        if rule.dependencia_id and dep.id != rule.dependencia_id:
            continue
        people = list(
            (await db.execute(select(Personal).where(Personal.activo.is_(True), Personal.dependencia_id == dep.id)))
            .scalars()
            .all()
        )
        if not people:
            continue
        disp = sum(1 for p in people if p.estatus_actual == "Disponible")
        pct = round((disp / len(people)) * 100, 2)
        if pct < umbral:
            flagged.append({"dependencia": dep.siglas, "disponibilidad_pct": pct, "umbral": umbral})
            await dispatch_notification(
                db,
                titulo=f"Operatividad baja en {dep.siglas} ({pct}%)",
                mensaje=f"La disponibilidad cayó por debajo del umbral configurado ({umbral}%): {disp}/{len(people)} disponibles.",
                tipo="warning",
                categoria="baja_disponibilidad",
                url_accion="/dashboard",
                dependencia_id=dep.id,
                send_web_push=bool(rule.config.get("enviar_push", True)),
            )
    return len(flagged), {"dependencias_en_alerta": flagged, "umbral": umbral}


async def _run_auto_return(db: AsyncSession, rule: AutomationRule) -> tuple[int, dict]:
    grace_days = int(rule.config.get("dias_gracia", 1))
    cutoff = date.today() - timedelta(days=grace_days)
    disp_status = (
        await db.execute(select(EstatusCatalogo).where(EstatusCatalogo.es_disponible.is_(True)))
    ).scalar_one_or_none()
    if not disp_status:
        return 0, {"error": "No existe estatus Disponible"}

    stmt = select(Personal).where(
        Personal.activo.is_(True),
        Personal.estatus_actual != disp_status.nombre,
        Personal.fecha_llegada.is_not(None),
        Personal.fecha_llegada <= cutoff,
    )
    if rule.dependencia_id:
        stmt = stmt.where(Personal.dependencia_id == rule.dependencia_id)
    expired = list((await db.execute(stmt)).scalars().all())

    for p in expired:
        p.estatus_id = disp_status.id
        p.estatus_actual = disp_status.nombre
        p.fecha_salida = None
        p.fecha_llegada = None

    return len(expired), {"reincorporados": [p.cedula for p in expired]}


async def _run_audit_cleanup(db: AsyncSession, rule: AutomationRule) -> tuple[int, dict]:
    days = int(rule.config.get("dias_retencion", 180))
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    result = await db.execute(delete(AuditLog).where(AuditLog.created_at < cutoff))
    deleted = result.rowcount or 0
    return deleted, {"cutoff": cutoff.isoformat(), "dias_retencion": days}


async def run_scheduled_check_all() -> None:
    """Ejecución periódica desde APScheduler para reglas activas."""
    session_factory = get_session_factory()
    async with session_factory() as db:
        rules = list((await db.execute(select(AutomationRule).where(AutomationRule.activa.is_(True)))).scalars().all())
        for rule in rules:
            await execute_automation_rule(db, rule, actor=None)
        await db.commit()

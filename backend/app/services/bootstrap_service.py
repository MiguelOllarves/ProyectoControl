from __future__ import annotations

import logging
import random
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import BACKEND_ROOT, get_settings
from app.core.constants import DEFAULT_PUSH_EVENTOS, DEFAULT_WIDGETS_VISIBLES
from app.core.security import hash_password, normalize_person_name
from app.models.entities import (
    AuditLog,
    AutomationRule,
    Dependencia,
    EstatusCatalogo,
    Notification,
    ParteDiario,
    Personal,
    Profile,
    SystemSetting,
    UserPreference,
)

logger = logging.getLogger(__name__)

ESTATUS_ALIAS = {
    "DISPONIBLE": "Disponible",
    "P.D.S.C.": "P.D.S.C.",
    "F.T.C.": "F.T.C.",
    "REPOSO": "Reposo",
    "PERMISO": "Permiso",
    "PERMISO EXTRAORDINARIO": "Permiso Extraordinario",
    "PERMISO OPERACIONAL": "Permiso Operacional",
    "COMISION": "Comisión",
    "COMISIÓN": "Comisión",
    "A/O": "A/O",
    "SERVICIO": "Servicio",
    "AYUDANTIA": "Ayudantía",
    "AYUDANTÍA": "Ayudantía",
}


async def bootstrap_initial_data(db: AsyncSession) -> None:
    settings = get_settings()
    if not settings.AUTO_SEED_DEMO_DATA:
        return

    # 1. Dependencias jerárquicas iniciales
    dep_count = (await db.execute(select(func.count(Dependencia.id)))).scalar_one()
    if dep_count == 0:
        cmd = Dependencia(
            codigo="CMD-GRAL",
            nombre="Comando General",
            siglas="CMD-GRAL",
            nivel=1,
            descripcion="Dependencia superior con visibilidad global de unidades subordinadas",
        )
        db.add(cmd)
        await db.flush()

        sub_deps = [
            Dependencia(codigo="AYUD-GRAL", nombre="Ayudantía General y Personal", siglas="AYUD", parent_id=cmd.id, nivel=2, descripcion="Control administrativo del parte numérico"),
            Dependencia(codigo="DIR-OPS", nombre="Dirección de Operaciones", siglas="OPS", parent_id=cmd.id, nivel=2, descripcion="Operaciones y servicios diarios"),
            Dependencia(codigo="DIR-LOG", nombre="Dirección de Logística", siglas="LOG", parent_id=cmd.id, nivel=2, descripcion="Soporte logístico y abastecimiento"),
            Dependencia(codigo="DIR-INT", nombre="Dirección de Inteligencia", siglas="INT", parent_id=cmd.id, nivel=2, descripcion="Análisis e inteligencia estratégica"),
        ]
        db.add_all(sub_deps)
        await db.flush()

    deps = list((await db.execute(select(Dependencia).order_by(Dependencia.nivel, Dependencia.codigo))).scalars().all())
    dep_by_code = {d.codigo: d for d in deps}

    # 2. Catálogo de estatus
    est_count = (await db.execute(select(func.count(EstatusCatalogo.id)))).scalar_one()
    if est_count == 0:
        defaults = [
            ("Disponible", "DISP", "#ecfdf5", "#059669", "#065f46", "#10b981", True, False, True, 1),
            ("P.D.S.C.", "PDSC", "#fffbeb", "#d97706", "#92400e", "#f59e0b", False, True, False, 2),
            ("F.T.C.", "FTC", "#eff6ff", "#2563eb", "#1e40af", "#3b82f6", False, True, False, 3),
            ("Reposo", "REP", "#fef2f2", "#dc2626", "#991b1b", "#ef4444", False, True, False, 4),
            ("Permiso", "PERM", "#fdf4ff", "#c026d3", "#86198f", "#d946ef", False, True, False, 5),
            ("Permiso Extraordinario", "PE", "#fae8ff", "#a21caf", "#701a75", "#d946ef", False, True, False, 6),
            ("Permiso Operacional", "PO", "#f5f3ff", "#7c3aed", "#5b21b6", "#8b5cf6", False, True, False, 7),
            ("Comisión", "COM", "#faf5ff", "#9333ea", "#6b21a8", "#a855f7", False, True, False, 8),
            ("A/O", "A/O", "#f0fdfa", "#0d9488", "#115e59", "#14b8a6", False, False, False, 9),
            ("Servicio", "SERV", "#f8fafc", "#475569", "#334155", "#64748b", False, False, False, 10),
            ("Ayudantía", "AYUD", "#ecfeff", "#0891b2", "#155e75", "#06b6d4", False, False, False, 11),
        ]
        for nom, cod, bg, brd, txt, dot, es_disp, req_f, es_sis, ord_i in defaults:
            db.add(
                EstatusCatalogo(
                    nombre=nom,
                    codigo_corto=cod,
                    color_bg=bg,
                    color_border=brd,
                    color_text=txt,
                    color_dot=dot,
                    es_disponible=es_disp,
                    requiere_fechas=req_f,
                    es_sistema=es_sis,
                    orden=ord_i,
                )
            )
        await db.flush()

    estatus_list = list((await db.execute(select(EstatusCatalogo))).scalars().all())
    estatus_by_upper = {e.nombre.upper(): e for e in estatus_list}

    # 3. Reglas de automatización iniciales
    auto_count = (await db.execute(select(func.count(AutomationRule.id)))).scalar_one()
    if auto_count == 0:
        db.add_all(
            [
                AutomationRule(
                    codigo="DAILY_SNAPSHOT_AM",
                    nombre="Cierre Automático Parte Numérico (Matutino)",
                    descripcion="Congela el snapshot estadístico diario del parte numérico por dependencia.",
                    tipo="daily_snapshot",
                    cron_expression="0 7 * * *",
                    activa=True,
                    config={"notificar_comandantes": True},
                ),
                AutomationRule(
                    codigo="OVERDUE_PERMITS_CHECK",
                    nombre="Detección de Permisos y Reposos Vencidos",
                    descripcion="Identifica personal cuya fecha de llegada venció y envía alerta Push e in-app.",
                    tipo="overdue_alerts",
                    cron_expression="0 8,14 * * *",
                    activa=True,
                    config={"severidad": "critical", "enviar_push": True},
                ),
                AutomationRule(
                    codigo="UPCOMING_EXPIRY_24H",
                    nombre="Recordatorio Preventivo de Reincorporación (24h)",
                    descripcion="Notifica con 24 horas de anticipación el retorno previsto del personal de falta.",
                    tipo="upcoming_expiry",
                    cron_expression="0 18 * * *",
                    activa=True,
                    config={"horas_anticipacion": 24, "enviar_push": True},
                ),
                AutomationRule(
                    codigo="LOW_AVAILABILITY_WATCH",
                    nombre="Vigilancia de Operatividad Mínima",
                    descripcion="Dispara alerta si la disponibilidad cae por debajo del umbral configurado.",
                    tipo="low_availability",
                    cron_expression="30 7,13,19 * * *",
                    activa=True,
                    config={"umbral_porcentaje": 70, "enviar_push": True},
                ),
                AutomationRule(
                    codigo="AUTO_RETURN_EXPIRED",
                    nombre="Auto-reincorporación de Permisos Cumplidos",
                    descripcion="Reasigna automáticamente a Disponible tras superar días de gracia.",
                    tipo="auto_return",
                    cron_expression="0 6 * * *",
                    activa=False,
                    config={"dias_gracia": 1},
                ),
                AutomationRule(
                    codigo="AUDIT_LOG_RETENTION",
                    nombre="Depuración Programada de Bitácora",
                    descripcion="Elimina registros antiguos según política de retención.",
                    tipo="audit_cleanup",
                    cron_expression="0 3 * * 0",
                    activa=True,
                    config={"dias_retencion": 180},
                ),
            ]
        )

    # 4. Configuraciones del sistema
    set_count = (await db.execute(select(func.count(SystemSetting.clave)))).scalar_one()
    if set_count == 0:
        db.add_all(
            [
                SystemSetting(
                    clave="institucion",
                    valor={"nombre": "Sistema de Parte Numérico", "unidad": "Comando General", "zona_horaria": "America/Caracas"},
                    descripcion="Datos institucionales para reportes y encabezados",
                    categoria="general",
                ),
                SystemSetting(
                    clave="umbrales_operatividad",
                    valor={"critico": 65, "advertencia": 80, "optimo": 90},
                    descripcion="Umbrales porcentuales de disponibilidad operativa",
                    categoria="estadisticas",
                ),
                SystemSetting(
                    clave="auditoria_config",
                    valor={
                        "habilitada": True,
                        "dias_retencion": 180,
                        "eventos_activos": [
                            "auth",
                            "personal_crud",
                            "pase_lista",
                            "bulk_import",
                            "estatus_crud",
                            "dependencia_crud",
                            "automation_run",
                            "settings_update",
                            "profile_update",
                        ],
                    },
                    descripcion="Configuración de actividades recientes y auditoría",
                    categoria="auditoria",
                ),
                SystemSetting(
                    clave="push_config",
                    valor={"habilitado_global": True, "reintentos": 2},
                    descripcion="Parámetros globales de notificaciones Web Push",
                    categoria="notificaciones",
                ),
            ]
        )

    # 5. Usuarios de demostración para probar los 5 roles por dependencia (en modo desarrollo)
    user_count = (await db.execute(select(func.count(Profile.id)))).scalar_one()
    if user_count == 0 and settings.APP_ENV != "production":
        demo_users = [
            ("admin@partenumerico.mil.ve", "Admin1234!", "10000001", "COMANDO ADMINISTRADOR GENERAL", "CNEL", "Administrador del Sistema", "super_admin", "CMD-GRAL"),
            ("comandante@partenumerico.mil.ve", "Comandante123!", "10000002", "COMANDANTE DE UNIDAD", "TCNEL", "Comandante", "comandante", "CMD-GRAL"),
            ("ayudantia@partenumerico.mil.ve", "Jefe1234!", "10000003", "JEFE DE AYUDANTIA", "MY", "Jefe de Personal", "jefe_dependencia", "AYUD-GRAL"),
            ("operador@partenumerico.mil.ve", "Operador123!", "10000004", "OPERADOR OPERACIONES", "CAP", "Oficial de Día", "operador", "DIR-OPS"),
            ("consulta@partenumerico.mil.ve", "Consulta123!", "10000005", "AUDITOR LOGISTICA", "PTTE", "Analista de Fuerza", "consulta", "DIR-LOG"),
        ]
        for email, pwd, ced, nom, grd, cargo, role, dep_code in demo_users:
            dep = dep_by_code.get(dep_code) or deps[0]
            profile = Profile(
                email=email,
                password_hash=hash_password(pwd),
                cedula=ced,
                apellidos_nombres=nom,
                grado=grd,
                cargo=cargo,
                role=role,
                dependencia_id=dep.id,
                activo=True,
            )
            db.add(profile)
            await db.flush()
            db.add(
                UserPreference(
                    user_id=profile.id,
                    tema="dark",
                    widgets_visibles=dict(DEFAULT_WIDGETS_VISIBLES),
                    push_eventos=dict(DEFAULT_PUSH_EVENTOS),
                )
            )
            db.add(
                Notification(
                    user_id=profile.id,
                    dependencia_id=dep.id,
                    titulo="Bienvenido al Sistema Parte Numérico v2.0",
                    mensaje=f"Sesión configurada con rol {role} en {dep.nombre}. Activa notificaciones Push en Preferencias.",
                    tipo="info",
                    categoria="general",
                    url_accion="/settings",
                )
            )

    # 6. Auto-migración inicial en entorno local desde legacy/parte_numerico/datos.db si personal está vacío
    pers_count = (await db.execute(select(func.count(Personal.id)))).scalar_one()
    if pers_count == 0 and not settings.is_postgres:
        legacy_db = BACKEND_ROOT.parent / "legacy" / "parte_numerico" / "datos.db"
        if legacy_db.exists():
            await _import_legacy_sqlite(db, legacy_db, deps, estatus_by_upper)

    # 7. Sembrar 7 días de histórico inicial si aún no hay snapshots (para que los gráficos de tendencia y estadísticas avanzadas luzcan reales)
    hist_count = (await db.execute(select(func.count(ParteDiario.id)))).scalar_one()
    if hist_count == 0:
        await _seed_initial_history(db, deps)

    await db.commit()


async def _import_legacy_sqlite(
    db: AsyncSession,
    legacy_path: Path,
    deps: list[Dependencia],
    estatus_by_upper: dict[str, EstatusCatalogo],
) -> None:
    conn = sqlite3.connect(f"file:{legacy_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows = [dict(r) for r in conn.execute("SELECT * FROM personal ORDER BY id").fetchall()]
    finally:
        conn.close()

    sub_deps = [d for d in deps if d.nivel == 2] or deps
    disp_est = estatus_by_upper["DISPONIBLE"]

    for idx, row in enumerate(rows):
        cedula = re.sub(r"[^0-9]", "", str(row.get("cedula") or "").strip())
        nombre = re.sub(r"\s+", " ", str(row.get("apellidos_nombres") or "").strip()).upper()
        if len(cedula) < 5 or len(nombre) < 3:
            continue
        raw_est = str(row.get("estatus_actual") or "Disponible").strip()
        est_name = ESTATUS_ALIAS.get(raw_est.upper(), raw_est)
        est_obj = estatus_by_upper.get(est_name.upper(), disp_est)

        dep = sub_deps[idx % len(sub_deps)]
        f_sal = date.fromisoformat(row["fecha_salida"]) if row.get("fecha_salida") else None
        f_lle = date.fromisoformat(row["fecha_llegada"]) if row.get("fecha_llegada") else None
        if est_obj.es_disponible:
            f_sal = None
            f_lle = None

        db.add(
            Personal(
                cedula=cedula,
                apellidos_nombres=nombre,
                nombre_normalizado=normalize_person_name(nombre),
                grado=str(row["grado"]).strip().upper(),
                categoria=str(row["categoria"]).strip(),
                antiguedad=int(row["antiguedad"]) if row.get("antiguedad") else None,
                dependencia_id=dep.id,
                estatus_id=est_obj.id,
                estatus_actual=est_obj.nombre,
                fecha_salida=f_sal,
                fecha_llegada=f_lle,
                orden=int(row.get("orden") or (idx + 1)),
            )
        )

    db.add(
        AuditLog(
            actor_nombre="Migración ETL",
            actor_role="sistema",
            modulo="bulk_import",
            accion="etl_seed",
            entidad="personal",
            descripcion=f"Se migraron automáticamente {len(rows)} registros saneados desde legacy/parte_numerico/datos.db.",
            severidad="info",
        )
    )
    await db.flush()
    logger.info("Migrados %d registros desde legacy datos.db", len(rows))


async def _seed_initial_history(db: AsyncSession, deps: list[Dependencia]) -> None:
    rng = random.Random(42)
    today = date.today()
    for dep in deps:
        people = list(
            (await db.execute(select(Personal).where(Personal.activo.is_(True), Personal.dependencia_id == dep.id)))
            .scalars()
            .all()
        )
        total = len(people)
        if total == 0:
            continue
        base_disp = sum(1 for p in people if p.estatus_actual == "Disponible")
        for offset in range(7, 0, -1):
            snap_date = today - timedelta(days=offset)
            delta = rng.randint(-2, 2)
            disp = max(0, min(total, base_disp + delta))
            faltas = total - disp
            pct = round((disp / total) * 100, 2)
            db.add(
                ParteDiario(
                    fecha=snap_date,
                    dependencia_id=dep.id,
                    total_efectivos=total,
                    disponibles=disp,
                    faltas=faltas,
                    porcentaje_disponibilidad=pct,
                    resumen_json={"dependencia": dep.siglas, "seed": True},
                    generado_por="Automatización",
                    automatizado=True,
                )
            )

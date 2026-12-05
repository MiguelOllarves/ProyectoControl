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
    Cargo,
    Departamento,
    Dependencia,
    Direccion,
    EstatusCatalogo,
    Notification,
    ParteDiario,
    Personal,
    Profile,
    PuestoServicio,
    SystemSetting,
    TranscripcionOrden,
    UserPreference,
)

logger = logging.getLogger(__name__)

ESTATUS_ALIAS = {
    "DISPONIBLE": "Disponible",
    "P.D.S.C.": "P.D.S.C.",
    "F.T.C.": "F.T.C.",
    "REPOSO": "Reposo",
    "PERMISO": "Permiso",
    "PERMISO ORDINARIO": "Permiso Ordinario",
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

    # 0. Dirección raíz modelo (DTIC-EB) para entorno local / pruebas
    dir_row = (await db.execute(select(Direccion).where(Direccion.codigo == "DTIC-EB"))).scalar_one_or_none()
    if not dir_row:
        dir_row = Direccion(
            codigo="DTIC-EB",
            nombre="Dirección de Tecnología de la Información y las Comunicaciones",
            siglas="DTIC",
            guarnicion="Fuerte Tiuna, Caracas",
            director_grado="GB",
            director_nombre="DIRECTOR DE LA DTIC",
            director_cargo="Director de la Dirección de Tecnología de la Información y las Comunicaciones",
            subdirector_grado="CNEL",
            subdirector_nombre="SUBDIRECTOR DE LA DTIC",
            subdirector_cargo="Sub-director de la DTIC",
            jefe_personal_grado="TCNEL",
            jefe_personal_nombre="JEFE DEL GT DE PERSONAL",
            jefe_personal_cargo="Jefe del GT de Personal",
        )
        db.add(dir_row)
        await db.flush()

    # 0.1 Departamentos, Cargos, Puestos de servicio y Transcripciones iniciales para DTIC-EB
    depto_count = (await db.execute(select(func.count(Departamento.id)).where(Departamento.direccion_id == dir_row.id))).scalar_one()
    if depto_count == 0:
        deptos = [
            Departamento(direccion_id=dir_row.id, codigo="GT-PERS", nombre="Grupo de Trabajo de Personal", siglas="GT-PERS", descripcion="Control integral de personal, boletas y guardias"),
            Departamento(direccion_id=dir_row.id, codigo="AYUD", nombre="Ayudantía", siglas="AYUD", descripcion="Coordinación administrativa de Dirección"),
            Departamento(direccion_id=dir_row.id, codigo="ADMIN", nombre="Administración y Logística", siglas="ADMIN", descripcion="Gestión administrativa y logística"),
            Departamento(direccion_id=dir_row.id, codigo="INFRA", nombre="Infraestructura y Servidores", siglas="INFRA", descripcion="Centro de datos, redes y servidores"),
            Departamento(direccion_id=dir_row.id, codigo="ING-DES", nombre="Ingeniería y Desarrollo", siglas="ING-DES", descripcion="Desarrollo de sistemas y software"),
            Departamento(direccion_id=dir_row.id, codigo="CGC-TIC", nombre="Cuartel General / Comunicaciones", siglas="CGC-TIC", descripcion="Operaciones, seguridad y central telefónica"),
        ]
        db.add_all(deptos)
        await db.flush()
        dep_map = {d.codigo: d for d in deptos}
        db.add_all(
            [
                Cargo(direccion_id=dir_row.id, departamento_id=dep_map["AYUD"].id, nombre="Director", codigo="DIR", es_jefatura=True, nivel_mando=1, aplica_a="militar"),
                Cargo(direccion_id=dir_row.id, departamento_id=dep_map["AYUD"].id, nombre="Subdirector", codigo="SUBDIR", es_jefatura=True, nivel_mando=2, aplica_a="militar"),
                Cargo(direccion_id=dir_row.id, departamento_id=dep_map["GT-PERS"].id, nombre="Jefe del GT de Personal", codigo="J-PERS", es_jefatura=True, nivel_mando=3, aplica_a="militar"),
                Cargo(direccion_id=dir_row.id, departamento_id=dep_map["GT-PERS"].id, nombre="Jefe de Lista", codigo="J-LISTA", es_jefatura=False, nivel_mando=4, aplica_a="ambos"),
                Cargo(direccion_id=dir_row.id, departamento_id=dep_map["INFRA"].id, nombre="Jefe de Servidores", codigo="J-SERV", es_jefatura=True, nivel_mando=3, aplica_a="ambos"),
                Cargo(direccion_id=dir_row.id, departamento_id=dep_map["ING-DES"].id, nombre="Webmaster", codigo="WEB", es_jefatura=False, nivel_mando=5, aplica_a="ambos"),
            ]
        )

    puesto_count = (await db.execute(select(func.count(PuestoServicio.id)).where(PuestoServicio.direccion_id == dir_row.id))).scalar_one()
    if puesto_count == 0:
        db.add_all(
            [
                PuestoServicio(direccion_id=dir_row.id, nombre="Oficial de Día", tipo_turno="diurno", area_agrupacion="Servicio Diurno General", consignas="1.- Relevo a las 09:00 Hrs.\n2.- Revistas cada 2 horas y control de armamento.", orden=1),
                PuestoServicio(direccion_id=dir_row.id, nombre="Operador de Guardia", tipo_turno="diurno", area_agrupacion="Servicio Diurno General", consignas="1.- Monitoreo de sistemas y enlaces.", orden=2),
                PuestoServicio(direccion_id=dir_row.id, nombre="Supervisor Área de Servidores", tipo_turno="diurno", area_agrupacion="Servicio Diurno General", consignas="1.- Supervisión de temperatura y respaldo eléctrico UPS.", orden=3),
                PuestoServicio(direccion_id=dir_row.id, nombre="1er. Turno ronda", tipo_turno="nocturno", area_agrupacion="Servicio nocturno del CGC TIC", sub_turno="1er. Turno ronda", consignas="1.- Rondas perimetrales cada 45 min.", orden=10),
                PuestoServicio(direccion_id=dir_row.id, nombre="Jefe de Puerta Principal", tipo_turno="nocturno", area_agrupacion="Puerta Principal", sub_turno="Aux. 1er. Turno ronda", consignas="1.- Control de acceso nocturno.", orden=11),
            ]
        )

    trans_count = (await db.execute(select(func.count(TranscripcionOrden.id)).where(TranscripcionOrden.direccion_id == dir_row.id))).scalar_one()
    if trans_count == 0:
        db.add_all(
            [
                TranscripcionOrden(
                    direccion_id=dir_row.id,
                    tipo="pensamiento_libertador",
                    titulo="Moral y Luces",
                    referencia="Discurso de Angostura, 15 de febrero de 1819",
                    contenido="Moral y luces son los polos de una República; moral y luces son nuestras primeras necesidades.",
                    autor="Simón Bolívar",
                ),
                TranscripcionOrden(
                    direccion_id=dir_row.id,
                    tipo="marco_legal",
                    titulo="Ley Constitucional de la Fuerza Armada Nacional Bolivariana",
                    referencia="Título I — Disposiciones Fundamentales, Capítulo I, Artículo 4",
                    contenido="Son funciones de la Fuerza Armada Nacional Bolivariana asegurar la soberanía plena y defensa integral de la Nación.",
                    autor="LCFANB",
                ),
            ]
        )

    # 1. Dependencias jerárquicas iniciales vinculadas a DTIC-EB
    dep_count = (await db.execute(select(func.count(Dependencia.id)))).scalar_one()
    if dep_count == 0:
        cmd = Dependencia(
            direccion_id=dir_row.id,
            codigo="CMD-GRAL",
            nombre="Comando General",
            siglas="CMD-GRAL",
            nivel=1,
            descripcion="Dependencia superior con visibilidad global de unidades subordinadas",
        )
        db.add(cmd)
        await db.flush()

        sub_deps = [
            Dependencia(direccion_id=dir_row.id, codigo="AYUD-GRAL", nombre="Ayudantía General y Personal", siglas="AYUD", parent_id=cmd.id, nivel=2, descripcion="Control administrativo del parte numérico"),
            Dependencia(direccion_id=dir_row.id, codigo="DIR-OPS", nombre="Dirección de Operaciones", siglas="OPS", parent_id=cmd.id, nivel=2, descripcion="Operaciones y servicios diarios"),
            Dependencia(direccion_id=dir_row.id, codigo="DIR-LOG", nombre="Dirección de Logística", siglas="LOG", parent_id=cmd.id, nivel=2, descripcion="Soporte logístico y abastecimiento"),
            Dependencia(direccion_id=dir_row.id, codigo="DIR-INT", nombre="Dirección de Inteligencia", siglas="INT", parent_id=cmd.id, nivel=2, descripcion="Análisis e inteligencia estratégica"),
        ]
        db.add_all(sub_deps)
        await db.flush()

    deps = list((await db.execute(select(Dependencia).where(Dependencia.direccion_id == dir_row.id).order_by(Dependencia.nivel, Dependencia.codigo))).scalars().all())
    dep_by_code = {d.codigo: d for d in deps}

    # 2. Catálogo de estatus ampliado
    est_count = (await db.execute(select(func.count(EstatusCatalogo.id)))).scalar_one()
    if est_count == 0:
        defaults = [
            ("Disponible", "DISP", "#ecfdf5", "#059669", "#065f46", "#10b981", True, False, True, 1),
            ("P.D.S.C.", "PDSC", "#fffbeb", "#d97706", "#92400e", "#f59e0b", False, True, False, 2),
            ("F.T.C.", "FTC", "#eff6ff", "#2563eb", "#1e40af", "#3b82f6", False, True, False, 3),
            ("Reposo", "REP", "#fef2f2", "#dc2626", "#991b1b", "#ef4444", False, True, False, 4),
            ("Permiso", "PERM", "#fdf4ff", "#c026d3", "#86198f", "#d946ef", False, True, False, 5),
            ("Permiso Ordinario", "P-ORD", "#fdf4ff", "#a855f7", "#6b21a8", "#a855f7", False, True, False, 6),
            ("Permiso Extraordinario", "PE", "#fae8ff", "#a21caf", "#701a75", "#d946ef", False, True, False, 7),
            ("Permiso Operacional", "PO", "#f5f3ff", "#7c3aed", "#5b21b6", "#8b5cf6", False, True, False, 8),
            ("Comisión", "COM", "#faf5ff", "#9333ea", "#6b21a8", "#a855f7", False, True, False, 9),
            ("Comisión de Estudio", "C-EST", "#eff6ff", "#0284c7", "#075985", "#0ea5e9", False, True, False, 10),
            ("Comisión Operacional", "C-OPS", "#fef3c7", "#d97706", "#92400e", "#f59e0b", False, True, False, 11),
            ("Curso de Perfeccionamiento", "C-PER", "#f0f9ff", "#0369a1", "#0c4a6e", "#0284c7", False, True, False, 12),
            ("Curso de Especialización", "C-ESP", "#eef2ff", "#4f46e5", "#3730a3", "#6366f1", False, True, False, 13),
            ("A/O", "A/O", "#f0fdfa", "#0d9488", "#115e59", "#14b8a6", False, False, False, 14),
            ("Servicio", "SERV", "#f8fafc", "#475569", "#334155", "#64748b", False, False, False, 15),
            ("Ayudantía", "AYUD", "#ecfeff", "#0891b2", "#155e75", "#06b6d4", False, False, False, 16),
            ("Presente / Activo", "PRES", "#ecfdf5", "#10b981", "#065f46", "#10b981", True, False, False, 17),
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
                AutomationRule(direccion_id=dir_row.id, codigo="DAILY_SNAPSHOT_AM", nombre="Cierre Automático Parte Numérico (Matutino)", descripcion="Congela el snapshot estadístico diario.", tipo="daily_snapshot", cron_expression="0 7 * * *", activa=True, config={"notificar_comandantes": True}),
                AutomationRule(direccion_id=dir_row.id, codigo="OVERDUE_PERMITS_CHECK", nombre="Detección de Permisos y Reposos Vencidos", descripcion="Identifica personal vencido y emite alerta Push.", tipo="overdue_alerts", cron_expression="0 8,14 * * *", activa=True, config={"severidad": "critical", "enviar_push": True}),
                AutomationRule(direccion_id=dir_row.id, codigo="UPCOMING_EXPIRY_24H", nombre="Recordatorio Preventivo de Reincorporación (24h)", descripcion="Notifica retornos próximos.", tipo="upcoming_expiry", cron_expression="0 18 * * *", activa=True, config={"horas_anticipacion": 24, "enviar_push": True}),
                AutomationRule(direccion_id=dir_row.id, codigo="LOW_AVAILABILITY_WATCH", nombre="Vigilancia de Operatividad Mínima", descripcion="Alerta si baja del umbral configurado.", tipo="low_availability", cron_expression="30 7,13,19 * * *", activa=True, config={"umbral_porcentaje": 70, "enviar_push": True}),
                AutomationRule(direccion_id=dir_row.id, codigo="AUTO_RETURN_EXPIRED", nombre="Auto-reincorporación de Permisos Cumplidos", descripcion="Reasigna a Disponible tras días de gracia.", tipo="auto_return", cron_expression="0 6 * * *", activa=False, config={"dias_gracia": 1}),
                AutomationRule(direccion_id=dir_row.id, codigo="AUDIT_LOG_RETENTION", nombre="Depuración Programada de Bitácora", descripcion="Mantiene la retención de bitácora.", tipo="audit_cleanup", cron_expression="0 3 * * 0", activa=True, config={"dias_retencion": 180}),
            ]
        )

    # 4. Configuraciones del sistema
    set_count = (await db.execute(select(func.count(SystemSetting.clave)))).scalar_one()
    if set_count == 0:
        db.add_all(
            [
                SystemSetting(clave="institucion", valor={"nombre": "ProyectoControl — Ejército Bolivariano", "unidad": dir_row.nombre, "zona_horaria": "America/Caracas"}, descripcion="Datos institucionales", categoria="general"),
                SystemSetting(clave="umbrales_operatividad", valor={"critico": 65, "advertencia": 80, "optimo": 90}, descripcion="Umbrales de disponibilidad", categoria="estadisticas"),
                SystemSetting(clave="auditoria_config", valor={"habilitada": True, "dias_retencion": 180, "eventos_activos": ["auth", "personal_crud", "pase_lista", "bulk_import", "estatus_crud", "dependencia_crud", "organizacion", "boletas", "guardias", "orden_dia", "media", "automation_run", "settings_update", "profile_update"]}, descripcion="Configuración de auditoría", categoria="auditoria"),
                SystemSetting(clave="push_config", valor={"habilitado_global": True, "reintentos": 2}, descripcion="Parámetros Web Push", categoria="notificaciones"),
            ]
        )

    # 5. Usuarios de demostración
    user_count = (await db.execute(select(func.count(Profile.id)))).scalar_one()
    if user_count == 0 and settings.APP_ENV != "production":
        demo_users = [
            ("admin@partenumerico.mil.ve", "Admin1234!", "10000001", "COMANDO ADMINISTRADOR GENERAL", "CNEL", "Administrador de Dirección", "super_admin", "CMD-GRAL"),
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
                direccion_id=dir_row.id,
                dependencia_id=dep.id,
                activo=True,
            )
            db.add(profile)
            await db.flush()
            db.add(UserPreference(user_id=profile.id, tema="dark", widgets_visibles=dict(DEFAULT_WIDGETS_VISIBLES), push_eventos=dict(DEFAULT_PUSH_EVENTOS)))
            db.add(Notification(direccion_id=dir_row.id, user_id=profile.id, dependencia_id=dep.id, titulo="Bienvenido a ProyectoControl v1.0", mensaje=f"Sesión activa en {dir_row.siglas} ({dep.nombre}).", tipo="info", categoria="general", url_accion="/dashboard"))

    # 6. Auto-migración en local SQLite desde legacy datos.db
    pers_count = (await db.execute(select(func.count(Personal.id)))).scalar_one()
    if pers_count == 0 and not settings.is_postgres:
        legacy_db = BACKEND_ROOT.parent / "legacy" / "parte_numerico" / "datos.db"
        if legacy_db.exists():
            await _import_legacy_sqlite(db, legacy_db, dir_row.id, deps, estatus_by_upper)

    hist_count = (await db.execute(select(func.count(ParteDiario.id)))).scalar_one()
    if hist_count == 0:
        await _seed_initial_history(db, dir_row.id, deps)

    await db.commit()


async def _import_legacy_sqlite(
    db: AsyncSession,
    legacy_path: Path,
    direccion_id: str,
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
                direccion_id=direccion_id,
                cedula=cedula,
                apellidos_nombres=nombre,
                nombre_normalizado=normalize_person_name(nombre),
                tipo_personal="militar",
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
    db.add(AuditLog(direccion_id=direccion_id, actor_nombre="Migración ETL", actor_role="sistema", modulo="bulk_import", accion="etl_seed", entidad="personal", descripcion=f"Migrados {len(rows)} registros iniciales.", severidad="info"))
    await db.flush()


async def _seed_initial_history(db: AsyncSession, direccion_id: str, deps: list[Dependencia]) -> None:
    rng = random.Random(42)
    today = date.today()
    for dep in deps:
        people = list((await db.execute(select(Personal).where(Personal.activo.is_(True), Personal.dependencia_id == dep.id))).scalars().all())
        total = len(people)
        if total == 0:
            continue
        base_disp = sum(1 for p in people if p.estatus_actual == "Disponible")
        for offset in range(7, 0, -1):
            snap_date = today - timedelta(days=offset)
            disp = max(0, min(total, base_disp + rng.randint(-2, 2)))
            faltas = total - disp
            db.add(
                ParteDiario(
                    direccion_id=direccion_id,
                    fecha=snap_date,
                    dependencia_id=dep.id,
                    total_efectivos=total,
                    disponibles=disp,
                    faltas=faltas,
                    porcentaje_disponibilidad=round((disp / total) * 100, 2),
                    resumen_json={"dependencia": dep.siglas, "seed": True},
                    generado_por="Automatización",
                    automatizado=True,
                )
            )

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.constants import DEFAULT_PUSH_EVENTOS, DEFAULT_WIDGETS_VISIBLES
from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Dependencia(Base):
    __tablename__ = "dependencias"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    codigo: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    nombre: Mapped[str] = mapped_column(String(160), nullable=False)
    siglas: Mapped[str] = mapped_column(String(30), nullable=False)
    parent_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("dependencias.id", ondelete="SET NULL"), nullable=True)
    nivel: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    activa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class EstatusCatalogo(Base):
    __tablename__ = "estatus_catalogo"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    codigo_corto: Mapped[str] = mapped_column(String(30), nullable=False)
    color_bg: Mapped[str] = mapped_column(String(30), default="#f1f5f9", nullable=False)
    color_border: Mapped[str] = mapped_column(String(30), default="#475569", nullable=False)
    color_text: Mapped[str] = mapped_column(String(30), default="#334155", nullable=False)
    color_dot: Mapped[str] = mapped_column(String(30), default="#64748b", nullable=False)
    es_disponible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    requiere_fechas: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    es_sistema: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    orden: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str | None] = mapped_column(Text, nullable=True)  # Usado en AUTH_PROVIDER=local
    cedula: Mapped[str | None] = mapped_column(String(15), unique=True, nullable=True)
    apellidos_nombres: Mapped[str] = mapped_column(String(180), nullable=False)
    grado: Mapped[str | None] = mapped_column(String(15), nullable=True)
    cargo: Mapped[str | None] = mapped_column(String(120), nullable=True)
    telefono: Mapped[str | None] = mapped_column(String(30), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    role: Mapped[str] = mapped_column(String(30), default="consulta", nullable=False, index=True)
    dependencia_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("dependencias.id", ondelete="RESTRICT"), nullable=True, index=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    ultimo_acceso: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    dependencia: Mapped[Dependencia | None] = relationship("Dependencia", lazy="joined")


class Personal(Base):
    __tablename__ = "personal"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    cedula: Mapped[str] = mapped_column(String(15), unique=True, nullable=False, index=True)
    apellidos_nombres: Mapped[str] = mapped_column(String(180), nullable=False)
    nombre_normalizado: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    grado: Mapped[str] = mapped_column(String(15), nullable=False)
    categoria: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    antiguedad: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dependencia_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("dependencias.id", ondelete="RESTRICT"), nullable=False, index=True)
    estatus_id: Mapped[int] = mapped_column(Integer, ForeignKey("estatus_catalogo.id", ondelete="RESTRICT"), nullable=False, index=True)
    estatus_actual: Mapped[str] = mapped_column(String(80), default="Disponible", nullable=False)
    fecha_salida: Mapped[date | None] = mapped_column(Date, nullable=True)
    fecha_llegada: Mapped[date | None] = mapped_column(Date, nullable=True)
    observaciones: Mapped[str | None] = mapped_column(Text, nullable=True)
    orden: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True)
    updated_by: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    dependencia: Mapped[Dependencia] = relationship("Dependencia", lazy="joined")
    estatus: Mapped[EstatusCatalogo] = relationship("EstatusCatalogo", lazy="joined")


class ParteDiario(Base):
    __tablename__ = "partes_diarios"
    __table_args__ = (UniqueConstraint("fecha", "dependencia_id", name="uq_parte_fecha_dependencia"),)

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    fecha: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    dependencia_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("dependencias.id", ondelete="CASCADE"), nullable=True)
    total_efectivos: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    disponibles: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    faltas: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    porcentaje_disponibilidad: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    resumen_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    generado_por: Mapped[str] = mapped_column(String(120), default="sistema", nullable=False)
    automatizado: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ParteDiarioDetalle(Base):
    __tablename__ = "partes_diarios_detalle"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    parte_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("partes_diarios.id", ondelete="CASCADE"), nullable=False, index=True)
    personal_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("personal.id", ondelete="SET NULL"), nullable=True)
    cedula: Mapped[str] = mapped_column(String(15), nullable=False)
    apellidos_nombres: Mapped[str] = mapped_column(String(180), nullable=False)
    grado: Mapped[str] = mapped_column(String(15), nullable=False)
    categoria: Mapped[str] = mapped_column(String(40), nullable=False)
    estatus_actual: Mapped[str] = mapped_column(String(80), nullable=False)
    fecha_salida: Mapped[date | None] = mapped_column(Date, nullable=True)
    fecha_llegada: Mapped[date | None] = mapped_column(Date, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    actor_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True)
    actor_nombre: Mapped[str] = mapped_column(String(180), default="Sistema", nullable=False)
    actor_role: Mapped[str] = mapped_column(String(30), default="sistema", nullable=False)
    dependencia_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("dependencias.id", ondelete="SET NULL"), nullable=True, index=True)
    modulo: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    accion: Mapped[str] = mapped_column(String(50), nullable=False)
    entidad: Mapped[str] = mapped_column(String(60), nullable=False)
    entidad_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    severidad: Mapped[str] = mapped_column(String(16), default="info", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=True, index=True)
    dependencia_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("dependencias.id", ondelete="CASCADE"), nullable=True, index=True)
    titulo: Mapped[str] = mapped_column(String(160), nullable=False)
    mensaje: Mapped[str] = mapped_column(Text, nullable=False)
    tipo: Mapped[str] = mapped_column(String(20), default="info", nullable=False)
    categoria: Mapped[str] = mapped_column(String(40), default="general", nullable=False)
    leida: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    url_accion: Mapped[str | None] = mapped_column(String(255), nullable=True)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class PushSubscription(Base):
    __tablename__ = "push_subscriptions"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    endpoint: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    p256dh: Mapped[str] = mapped_column(Text, nullable=False)
    auth: Mapped[str] = mapped_column(Text, nullable=False)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    device_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    activa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AutomationRule(Base):
    __tablename__ = "automation_rules"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    codigo: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(140), nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    tipo: Mapped[str] = mapped_column(String(40), nullable=False)
    cron_expression: Mapped[str] = mapped_column(String(60), default="0 7 * * *", nullable=False)
    activa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    dependencia_id: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("dependencias.id", ondelete="CASCADE"), nullable=True)
    config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    ultima_ejecucion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ultimo_estado: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class AutomationRun(Base):
    __tablename__ = "automation_runs"

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=new_uuid)
    rule_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("automation_rules.id", ondelete="CASCADE"), nullable=False, index=True)
    estado: Mapped[str] = mapped_column(String(20), nullable=False)
    resumen: Mapped[str] = mapped_column(Text, nullable=False)
    registros_afectados: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    detalle: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    iniciado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    finalizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class UserPreference(Base):
    __tablename__ = "user_preferences"

    user_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True)
    tema: Mapped[str] = mapped_column(String(16), default="system", nullable=False)
    idioma: Mapped[str] = mapped_column(String(10), default="es-VE", nullable=False)
    formato_fecha: Mapped[str] = mapped_column(String(20), default="DD/MM/YYYY", nullable=False)
    densidad_tabla: Mapped[str] = mapped_column(String(16), default="comfortable", nullable=False)
    dashboard_3d_activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    widgets_visibles: Mapped[dict] = mapped_column(JSON, default=lambda: dict(DEFAULT_WIDGETS_VISIBLES), nullable=False)
    push_habilitado: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    push_eventos: Mapped[dict] = mapped_column(JSON, default=lambda: dict(DEFAULT_PUSH_EVENTOS), nullable=False)
    sonido_alertas: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    actividades_por_pagina: Mapped[int] = mapped_column(Integer, default=25, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    clave: Mapped[str] = mapped_column(String(80), primary_key=True)
    valor: Mapped[dict] = mapped_column(JSON, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text, nullable=True)
    categoria: Mapped[str] = mapped_column(String(40), default="general", nullable=False)
    updated_by: Mapped[str | None] = mapped_column(Uuid(as_uuid=False), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

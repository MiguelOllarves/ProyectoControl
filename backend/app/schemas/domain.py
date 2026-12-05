from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.core.constants import ALL_GRADOS, CATEGORIAS_NO_MILITAR, GRADOS_POR_CATEGORIA

CEDULA_REGEX = re.compile(r"^[0-9]{5,12}$")
COLOR_REGEX = re.compile(r"^(#[0-9a-fA-F]{3,8}|hsl\([0-9.,%\s]+\))$")
CRON_REGEX = re.compile(r"^[\d*/,-]+\s+[\d*/,-]+\s+[\d*/,-]+\s+[\d*/,-]+\s+[\d*/,-]+$")
PASSWORD_UPPER = re.compile(r"[A-Z]")
PASSWORD_LOWER = re.compile(r"[a-z]")
PASSWORD_DIGIT = re.compile(r"[0-9]")


def validate_strong_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres")
    if not PASSWORD_UPPER.search(password):
        raise ValueError("La contraseña debe incluir al menos una letra mayúscula")
    if not PASSWORD_LOWER.search(password):
        raise ValueError("La contraseña debe incluir al menos una letra minúscula")
    if not PASSWORD_DIGIT.search(password):
        raise ValueError("La contraseña debe incluir al menos un número")
    return password


# ---------------------------------------------------------------------------
# AUTH & MULTI-TENANT REGISTRATION SCHEMAS
# ---------------------------------------------------------------------------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    apellidos_nombres: str = Field(min_length=3, max_length=180)
    cedula: str = Field(min_length=5, max_length=15)
    grado: str | None = Field(default=None, max_length=15)
    cargo: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    dependencia_id: str | None = None
    # Modo Multi-Tenant: crear una nueva Dirección / Unidad totalmente aislada y vacía
    crear_nueva_direccion: bool = False
    nueva_direccion_nombre: str | None = Field(default=None, max_length=220)
    nueva_direccion_siglas: str | None = Field(default=None, max_length=40)
    nueva_direccion_codigo: str | None = Field(default=None, max_length=40)
    nueva_direccion_guarnicion: str | None = Field(default=None, max_length=120)

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        return validate_strong_password(v)

    @field_validator("cedula")
    @classmethod
    def check_cedula(cls, v: str) -> str:
        clean = re.sub(r"[^0-9]", "", v.strip())
        if not CEDULA_REGEX.match(clean):
            raise ValueError("La cédula debe contener únicamente entre 5 y 12 dígitos")
        return clean

    @field_validator("apellidos_nombres")
    @classmethod
    def check_name(cls, v: str) -> str:
        clean = re.sub(r"\s+", " ", v.strip()).upper()
        if len(clean) < 3:
            raise ValueError("Ingresa apellidos y nombres válidos")
        return clean

    @field_validator("grado")
    @classmethod
    def check_grado(cls, v: str | None) -> str | None:
        if not v:
            return None
        clean = v.strip().upper()
        if clean not in ALL_GRADOS and clean != "CIVIL":
            raise ValueError(f"Grado inválido. Permitidos: {', '.join(ALL_GRADOS)}")
        return clean

    @model_validator(mode="after")
    def validate_new_direction(self) -> "RegisterRequest":
        if self.crear_nueva_direccion:
            if not self.nueva_direccion_nombre or len(self.nueva_direccion_nombre.strip()) < 3:
                raise ValueError("Debes indicar el nombre de la nueva Dirección / Unidad")
            if not self.nueva_direccion_siglas or len(self.nueva_direccion_siglas.strip()) < 2:
                raise ValueError("Debes indicar las siglas de la nueva Dirección / Unidad")
        return self


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=6, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_new_password(cls, v: str) -> str:
        return validate_strong_password(v)


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    cedula: str | None = None
    apellidos_nombres: str
    grado: str | None = None
    cargo: str | None = None
    telefono: str | None = None
    avatar_url: str | None = None
    role: str
    role_label: str = ""
    direccion_id: str | None = None
    direccion_nombre: str | None = None
    direccion_siglas: str | None = None
    dependencia_id: str | None = None
    dependencia_nombre: str | None = None
    dependencia_siglas: str | None = None
    departamento_id: str | None = None
    departamento_nombre: str | None = None
    custom_permissions: list[str] = Field(default_factory=list)
    activo: bool = True
    ultimo_acceso: datetime | None = None
    created_at: datetime | None = None
    permissions: list[str] = Field(default_factory=list)
    accessible_dependencias: list[str] = Field(default_factory=list)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: ProfileOut


class ProfileUpdateRequest(BaseModel):
    apellidos_nombres: str | None = Field(default=None, min_length=3, max_length=180)
    cedula: str | None = Field(default=None, min_length=5, max_length=15)
    grado: str | None = Field(default=None, max_length=15)
    cargo: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    avatar_url: str | None = Field(default=None, max_length=500000)

    @field_validator("cedula")
    @classmethod
    def check_cedula(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        clean = re.sub(r"[^0-9]", "", v.strip())
        if not CEDULA_REGEX.match(clean):
            raise ValueError("La cédula debe tener entre 5 y 12 dígitos")
        return clean

    @field_validator("apellidos_nombres")
    @classmethod
    def check_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return re.sub(r"\s+", " ", v.strip()).upper()

    @field_validator("grado")
    @classmethod
    def check_grado(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        clean = v.strip().upper()
        if clean not in ALL_GRADOS and clean != "CIVIL":
            raise ValueError("Grado militar inválido")
        return clean


class AdminUserCreateRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    apellidos_nombres: str = Field(min_length=3, max_length=180)
    cedula: str | None = Field(default=None, max_length=15)
    grado: str | None = Field(default=None, max_length=15)
    cargo: str | None = Field(default=None, max_length=120)
    role: Literal["super_admin", "comandante", "jefe_dependencia", "operador", "consulta"] = "operador"
    dependencia_id: str | None = None
    departamento_id: str | None = None
    custom_permissions: list[str] = Field(default_factory=list)

    @field_validator("password")
    @classmethod
    def check_pwd(cls, v: str) -> str:
        return validate_strong_password(v)

    @field_validator("apellidos_nombres")
    @classmethod
    def clean_nom(cls, v: str) -> str:
        return re.sub(r"\s+", " ", v.strip()).upper()


class AdminUserUpdateRequest(BaseModel):
    role: Literal["super_admin", "comandante", "jefe_dependencia", "operador", "consulta"] | None = None
    dependencia_id: str | None = None
    departamento_id: str | None = None
    custom_permissions: list[str] | None = None
    activo: bool | None = None
    cargo: str | None = Field(default=None, max_length=120)


# ---------------------------------------------------------------------------
# DEPENDENCIAS & ESTATUS SCHEMAS
# ---------------------------------------------------------------------------
class DependenciaCreate(BaseModel):
    codigo: str = Field(min_length=2, max_length=30)
    nombre: str = Field(min_length=3, max_length=160)
    siglas: str = Field(min_length=2, max_length=30)
    parent_id: str | None = None
    nivel: int = Field(default=2, ge=1, le=6)
    descripcion: str | None = Field(default=None, max_length=500)

    @field_validator("codigo", "siglas")
    @classmethod
    def upper_clean(cls, v: str) -> str:
        return re.sub(r"\s+", "-", v.strip().upper())

    @field_validator("nombre")
    @classmethod
    def clean_nombre(cls, v: str) -> str:
        return re.sub(r"\s+", " ", v.strip())


class DependenciaUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=3, max_length=160)
    siglas: str | None = Field(default=None, min_length=2, max_length=30)
    parent_id: str | None = None
    nivel: int | None = Field(default=None, ge=1, le=6)
    descripcion: str | None = Field(default=None, max_length=500)
    activa: bool | None = None


class DependenciaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    codigo: str
    nombre: str
    siglas: str
    parent_id: str | None
    nivel: int
    descripcion: str | None
    activa: bool
    personal_count: int = 0
    usuarios_count: int = 0
    created_at: datetime


class EstatusCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    codigo_corto: str | None = Field(default=None, min_length=1, max_length=30)
    color_bg: str = Field(default="#f1f5f9")
    color_border: str = Field(default="#475569")
    color_text: str = Field(default="#334155")
    color_dot: str = Field(default="#64748b")
    requiere_fechas: bool = True

    @field_validator("nombre")
    @classmethod
    def clean_nombre(cls, v: str) -> str:
        clean = re.sub(r"\s+", " ", v.strip())
        if len(clean) < 2:
            raise ValueError("El nombre del estatus debe tener al menos 2 caracteres")
        return clean

    @field_validator("color_bg", "color_border", "color_text", "color_dot")
    @classmethod
    def validate_color(cls, v: str) -> str:
        if not COLOR_REGEX.match(v.strip()):
            raise ValueError("Color inválido (usa formato HEX #rrggbb o hsl(...))")
        return v.strip()


class EstatusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    codigo_corto: str
    color_bg: str
    color_border: str
    color_text: str
    color_dot: str
    es_disponible: bool
    requiere_fechas: bool
    es_sistema: bool
    activo: bool
    orden: int


# ---------------------------------------------------------------------------
# PERSONAL SCHEMAS (Militar y No Militar + Ficha Completa)
# ---------------------------------------------------------------------------
class PersonalBaseValidation(BaseModel):
    cedula: str = Field(min_length=5, max_length=15)
    apellidos_nombres: str = Field(min_length=3, max_length=180)
    tipo_personal: Literal["militar", "no_militar"] = "militar"
    categoria: str
    grado: str = "CIVIL"
    arma_servicio: str | None = Field(default=None, max_length=80)
    clasificacion_civil: str | None = Field(default=None, max_length=80)
    antiguedad: int | None = Field(default=None, ge=1950, le=2100)
    fecha_nacimiento: date | None = None
    foto_url: str | None = Field(default=None, max_length=1500000)
    direccion_habitacion: str | None = Field(default=None, max_length=500)
    telefono: str | None = Field(default=None, max_length=40)
    dependencia_id: str | None = None
    departamento_id: str | None = None
    cargo_id: str | None = None
    estatus_actual: str = Field(default="Disponible", min_length=2, max_length=80)
    fecha_salida: date | None = None
    fecha_llegada: date | None = None
    observaciones: str | None = Field(default=None, max_length=500)
    soporte_documental: str | None = Field(default=None, max_length=500)

    @field_validator("cedula")
    @classmethod
    def validate_cedula(cls, v: str) -> str:
        clean = re.sub(r"[^0-9]", "", str(v).strip())
        if not CEDULA_REGEX.match(clean):
            raise ValueError("La cédula debe tener entre 5 y 12 dígitos numéricos")
        return clean

    @field_validator("apellidos_nombres")
    @classmethod
    def validate_name(cls, v: str) -> str:
        clean = re.sub(r"\s+", " ", v.strip()).upper()
        if len(clean) < 3:
            raise ValueError("Apellidos y nombres debe tener al menos 3 caracteres")
        return clean

    @field_validator("grado")
    @classmethod
    def validate_grado(cls, v: str) -> str:
        return v.strip().upper() or "CIVIL"

    @model_validator(mode="after")
    def validate_cross_fields(self) -> "PersonalBaseValidation":
        if self.tipo_personal == "militar":
            if self.categoria not in GRADOS_POR_CATEGORIA:
                raise ValueError(f"Categoría militar inválida. Opciones: {', '.join(GRADOS_POR_CATEGORIA.keys())}")
            allowed = GRADOS_POR_CATEGORIA.get(self.categoria, [])
            if self.grado not in allowed:
                raise ValueError(f"El grado '{self.grado}' no pertenece a '{self.categoria}'. Permitidos: {', '.join(allowed)}")
        else:
            if not self.categoria or self.categoria not in CATEGORIAS_NO_MILITAR:
                self.categoria = self.clasificacion_civil or "Personal Civil"
            if not self.grado:
                self.grado = "CIVIL"

        if self.fecha_salida and self.fecha_llegada and self.fecha_llegada < self.fecha_salida:
            raise ValueError("La fecha de llegada no puede ser anterior a la fecha de salida")
        if self.estatus_actual.strip().lower() in ("disponible", "presente / activo"):
            self.fecha_salida = None
            self.fecha_llegada = None
        return self


class PersonalCreate(PersonalBaseValidation):
    pass


class PersonalUpdate(BaseModel):
    cedula: str | None = Field(default=None, min_length=5, max_length=15)
    apellidos_nombres: str | None = Field(default=None, min_length=3, max_length=180)
    tipo_personal: Literal["militar", "no_militar"] | None = None
    categoria: str | None = None
    grado: str | None = None
    arma_servicio: str | None = Field(default=None, max_length=80)
    clasificacion_civil: str | None = Field(default=None, max_length=80)
    antiguedad: int | None = Field(default=None, ge=1950, le=2100)
    fecha_nacimiento: date | None = None
    foto_url: str | None = Field(default=None, max_length=1500000)
    direccion_habitacion: str | None = Field(default=None, max_length=500)
    telefono: str | None = Field(default=None, max_length=40)
    dependencia_id: str | None = None
    departamento_id: str | None = None
    cargo_id: str | None = None
    estatus_actual: str | None = Field(default=None, min_length=2, max_length=80)
    fecha_salida: date | None = None
    fecha_llegada: date | None = None
    observaciones: str | None = Field(default=None, max_length=500)
    soporte_documental: str | None = Field(default=None, max_length=500)
    orden: int | None = Field(default=None, ge=0)

    @field_validator("cedula")
    @classmethod
    def validate_cedula(cls, v: str | None) -> str | None:
        if v is None:
            return None
        clean = re.sub(r"[^0-9]", "", v.strip())
        if not CEDULA_REGEX.match(clean):
            raise ValueError("La cédula debe tener entre 5 y 12 dígitos")
        return clean

    @field_validator("apellidos_nombres")
    @classmethod
    def validate_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return re.sub(r"\s+", " ", v.strip()).upper()

    @field_validator("grado")
    @classmethod
    def validate_grado(cls, v: str | None) -> str | None:
        return v.strip().upper() if v is not None else None

    @model_validator(mode="after")
    def validate_dates(self) -> "PersonalUpdate":
        if self.fecha_salida and self.fecha_llegada and self.fecha_llegada < self.fecha_salida:
            raise ValueError("La fecha de llegada no puede ser anterior a la fecha de salida")
        return self


class PersonalBulkImportRequest(BaseModel):
    dependencia_id: str | None = None
    departamento_id: str | None = None
    registros: list[PersonalCreate] = Field(min_length=1, max_length=2000)


class PersonalReorderRequest(BaseModel):
    id1: str
    id2: str


class PersonalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    direccion_id: str | None = None
    cedula: str
    apellidos_nombres: str
    tipo_personal: str = "militar"
    grado: str
    categoria: str
    arma_servicio: str | None = None
    clasificacion_civil: str | None = None
    antiguedad: int | None
    fecha_nacimiento: date | None = None
    foto_url: str | None = None
    direccion_habitacion: str | None = None
    telefono: str | None = None
    dependencia_id: str
    dependencia_nombre: str = ""
    dependencia_siglas: str = ""
    departamento_id: str | None = None
    departamento_nombre: str = ""
    cargo_id: str | None = None
    cargo_nombre: str = ""
    estatus_id: int
    estatus_actual: str
    fecha_salida: date | None
    fecha_llegada: date | None
    observaciones: str | None
    soporte_documental: str | None = None
    orden: int
    activo: bool
    vencido: bool = False
    dias_restantes: int | None = None
    updated_at: datetime


# ---------------------------------------------------------------------------
# NOTIFICATIONS, AUTOMATIONS, AUDIT, PREFERENCES SCHEMAS
# ---------------------------------------------------------------------------
class PushKeys(BaseModel):
    p256dh: str = Field(min_length=10)
    auth: str = Field(min_length=6)


class PushSubscriptionCreate(BaseModel):
    endpoint: str = Field(min_length=10, max_length=2048)
    keys: PushKeys
    device_label: str | None = Field(default=None, max_length=120)

    @field_validator("endpoint")
    @classmethod
    def validate_https(cls, v: str) -> str:
        if not (v.startswith("https://") or v.startswith("http://localhost")):
            raise ValueError("El endpoint de Web Push debe usar HTTPS")
        return v


class PushBroadcastRequest(BaseModel):
    titulo: str = Field(min_length=3, max_length=160)
    mensaje: str = Field(min_length=3, max_length=500)
    tipo: Literal["info", "success", "warning", "danger"] = "info"
    dependencia_id: str | None = None
    url_accion: str | None = Field(default="/dashboard", max_length=255)


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    titulo: str
    mensaje: str
    tipo: str
    categoria: str
    leida: bool
    url_accion: str | None
    created_at: datetime


class AutomationRuleUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=3, max_length=140)
    descripcion: str | None = Field(default=None, max_length=500)
    cron_expression: str | None = None
    activa: bool | None = None
    config: dict[str, Any] | None = None

    @field_validator("cron_expression")
    @classmethod
    def validate_cron(cls, v: str | None) -> str | None:
        if v is None:
            return None
        clean = v.strip()
        if not CRON_REGEX.match(clean):
            raise ValueError("Expresión cron inválida (esperado formato de 5 campos)")
        return clean


class AutomationRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    codigo: str
    nombre: str
    descripcion: str | None
    tipo: str
    cron_expression: str
    activa: bool
    dependencia_id: str | None
    config: dict[str, Any]
    ultima_ejecucion: datetime | None
    ultimo_estado: str | None


class AutomationRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    rule_id: str
    rule_nombre: str = ""
    estado: str
    resumen: str
    registros_afectados: int
    detalle: dict[str, Any]
    iniciado_en: datetime
    finalizado_en: datetime


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor_id: str | None
    actor_nombre: str
    actor_role: str
    dependencia_id: str | None
    modulo: str
    accion: str
    entidad: str
    entidad_id: str | None
    descripcion: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    severidad: str
    created_at: datetime


class AuditConfigUpdate(BaseModel):
    habilitada: bool = True
    dias_retencion: int = Field(default=180, ge=7, le=3650)
    eventos_activos: list[str] = Field(min_length=1)


class UserPreferencesUpdate(BaseModel):
    tema: Literal["light", "dark", "system"] | None = None
    idioma: Literal["es-VE", "es-ES", "en-US"] | None = None
    formato_fecha: Literal["DD/MM/YYYY", "YYYY-MM-DD", "MM/DD/YYYY"] | None = None
    densidad_tabla: Literal["compact", "comfortable", "spacious"] | None = None
    dashboard_3d_activo: bool | None = None
    widgets_visibles: dict[str, bool] | None = None
    push_habilitado: bool | None = None
    push_eventos: dict[str, bool] | None = None
    sonido_alertas: bool | None = None
    actividades_por_pagina: int | None = Field(default=None, ge=10, le=100)


class UserPreferencesOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    tema: str
    idioma: str
    formato_fecha: str
    densidad_tabla: str
    dashboard_3d_activo: bool
    widgets_visibles: dict[str, bool]
    push_habilitado: bool
    push_eventos: dict[str, bool]
    sonido_alertas: bool
    actividades_por_pagina: int
    updated_at: datetime | None = None


class SystemSettingUpdate(BaseModel):
    valor: dict[str, Any]
    descripcion: str | None = Field(default=None, max_length=300)

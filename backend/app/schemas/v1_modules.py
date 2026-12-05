from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


# ---------------------------------------------------------------------------
# ORGANIZACIÓN: DIRECCIÓN (NIVEL 1), DEPARTAMENTOS (NIVEL 2), CARGOS (NIVEL 3)
# ---------------------------------------------------------------------------
class DireccionUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=3, max_length=220)
    siglas: str | None = Field(default=None, min_length=2, max_length=40)
    membrete_linea1: str | None = Field(default=None, max_length=180)
    membrete_linea2: str | None = Field(default=None, max_length=180)
    membrete_linea3: str | None = Field(default=None, max_length=180)
    membrete_linea4: str | None = Field(default=None, max_length=180)
    guarnicion: str | None = Field(default=None, max_length=120)
    director_grado: str | None = Field(default=None, max_length=30)
    director_nombre: str | None = Field(default=None, max_length=180)
    director_cargo: str | None = Field(default=None, max_length=180)
    subdirector_grado: str | None = Field(default=None, max_length=30)
    subdirector_nombre: str | None = Field(default=None, max_length=180)
    subdirector_cargo: str | None = Field(default=None, max_length=180)
    jefe_personal_grado: str | None = Field(default=None, max_length=30)
    jefe_personal_nombre: str | None = Field(default=None, max_length=180)
    jefe_personal_cargo: str | None = Field(default=None, max_length=180)
    logo_url: str | None = Field(default=None, max_length=1500000)
    escudo_url: str | None = Field(default=None, max_length=1500000)
    gemini_api_key: str | None = Field(default=None, max_length=300)


class DireccionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    codigo: str
    nombre: str
    siglas: str
    membrete_linea1: str
    membrete_linea2: str
    membrete_linea3: str
    membrete_linea4: str
    guarnicion: str
    director_grado: str | None
    director_nombre: str | None
    director_cargo: str | None
    subdirector_grado: str | None
    subdirector_nombre: str | None
    subdirector_cargo: str | None
    jefe_personal_grado: str | None
    jefe_personal_nombre: str | None
    jefe_personal_cargo: str | None
    logo_url: str | None
    escudo_url: str | None
    gemini_configured: bool = False
    activa: bool


class DepartamentoCreate(BaseModel):
    codigo: str = Field(min_length=2, max_length=40)
    nombre: str = Field(min_length=3, max_length=180)
    siglas: str = Field(min_length=2, max_length=40)
    descripcion: str | None = Field(default=None, max_length=500)
    jefe_grado: str | None = Field(default=None, max_length=30)
    jefe_nombre: str | None = Field(default=None, max_length=180)


class DepartamentoUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=3, max_length=180)
    siglas: str | None = Field(default=None, min_length=2, max_length=40)
    descripcion: str | None = Field(default=None, max_length=500)
    jefe_grado: str | None = Field(default=None, max_length=30)
    jefe_nombre: str | None = Field(default=None, max_length=180)
    activo: bool | None = None


class DepartamentoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    direccion_id: str
    codigo: str
    nombre: str
    siglas: str
    descripcion: str | None
    jefe_grado: str | None
    jefe_nombre: str | None
    activo: bool
    cargos_count: int = 0
    personal_count: int = 0


class CargoCreate(BaseModel):
    departamento_id: str
    nombre: str = Field(min_length=2, max_length=160)
    codigo: str | None = Field(default=None, max_length=40)
    es_jefatura: bool = False
    nivel_mando: int = Field(default=3, ge=1, le=10)
    aplica_a: Literal["militar", "no_militar", "ambos"] = "ambos"
    descripcion: str | None = Field(default=None, max_length=400)


class CargoUpdate(BaseModel):
    departamento_id: str | None = None
    nombre: str | None = Field(default=None, min_length=2, max_length=160)
    codigo: str | None = Field(default=None, max_length=40)
    es_jefatura: bool | None = None
    nivel_mando: int | None = Field(default=None, ge=1, le=10)
    aplica_a: Literal["militar", "no_militar", "ambos"] | None = None
    descripcion: str | None = Field(default=None, max_length=400)
    activo: bool | None = None


class CargoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    direccion_id: str
    departamento_id: str
    departamento_nombre: str = ""
    nombre: str
    codigo: str | None
    es_jefatura: bool
    nivel_mando: int
    aplica_a: str
    descripcion: str | None
    activo: bool


# ---------------------------------------------------------------------------
# MÓDULO B: BOLETAS DE PERMISO
# ---------------------------------------------------------------------------
class CadenaMandoItem(BaseModel):
    grado: str = ""
    nombres_apellidos: str = ""
    cargo: str = ""
    opinion: Literal["F", "D", ""] = ""


class BoletaCreate(BaseModel):
    personal_id: str
    tipo_permiso: str = Field(min_length=2, max_length=80)
    fecha_inicio: datetime
    fecha_fin: datetime
    dias_solicitados: int = Field(ge=1, le=365)
    total_dias_otorgados: int | None = Field(default=None, ge=1, le=365)
    direccion_permiso: str = Field(min_length=3, max_length=500)
    telefono_contacto: str = Field(min_length=5, max_length=40)
    motivo: str | None = Field(default=None, max_length=500)
    soporte_url: str | None = Field(default=None, max_length=1500000)
    cadena_mando: list[CadenaMandoItem] = Field(default_factory=list)
    decision_grado_nombre: str | None = Field(default=None, max_length=180)
    decision_cargo: str | None = Field(default=None, max_length=180)
    estado: Literal["pendiente", "aprobado", "rechazado", "anulado"] = "aprobado"
    sincronizar_estatus: bool = True

    @model_validator(mode="after")
    def check_dates(self) -> "BoletaCreate":
        if self.fecha_fin < self.fecha_inicio:
            raise ValueError("La fecha/hora de finalización no puede ser anterior al inicio del permiso")
        if self.total_dias_otorgados is None:
            self.total_dias_otorgados = self.dias_solicitados
        return self


class BoletaUpdate(BaseModel):
    tipo_permiso: str | None = Field(default=None, min_length=2, max_length=80)
    fecha_inicio: datetime | None = None
    fecha_fin: datetime | None = None
    dias_solicitados: int | None = Field(default=None, ge=1, le=365)
    total_dias_otorgados: int | None = Field(default=None, ge=1, le=365)
    direccion_permiso: str | None = Field(default=None, max_length=500)
    telefono_contacto: str | None = Field(default=None, max_length=40)
    motivo: str | None = Field(default=None, max_length=500)
    cadena_mando: list[CadenaMandoItem] | None = None
    decision_grado_nombre: str | None = Field(default=None, max_length=180)
    decision_cargo: str | None = Field(default=None, max_length=180)
    estado: Literal["pendiente", "aprobado", "rechazado", "anulado"] | None = None


class BoletaOut(BaseModel):
    id: str
    direccion_id: str
    personal_id: str
    personal_grado: str
    personal_nombre: str
    personal_cedula: str
    personal_departamento: str = ""
    correlativo: int
    tipo_permiso: str
    fecha_inicio: datetime
    fecha_fin: datetime
    dias_solicitados: int
    total_dias_otorgados: int
    direccion_permiso: str
    telefono_contacto: str
    motivo: str | None
    soporte_url: str | None
    cadena_mando: list[dict[str, Any]]
    decision_grado_nombre: str | None
    decision_cargo: str | None
    estado: str
    created_at: datetime


# ---------------------------------------------------------------------------
# MÓDULO C: PUESTOS DE SERVICIO Y ROLES DE GUARDIA MENSUAL
# ---------------------------------------------------------------------------
class PuestoServicioCreate(BaseModel):
    nombre: str = Field(min_length=2, max_length=160)
    tipo_turno: Literal["diurno", "nocturno"] = "diurno"
    area_agrupacion: str = Field(default="Servicio General", min_length=2, max_length=160)
    sub_turno: str | None = Field(default=None, max_length=100)
    consignas: str | None = None
    orden: int = Field(default=10, ge=0, le=999)


class PuestoServicioUpdate(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=160)
    tipo_turno: Literal["diurno", "nocturno"] | None = None
    area_agrupacion: str | None = Field(default=None, max_length=160)
    sub_turno: str | None = Field(default=None, max_length=100)
    consignas: str | None = None
    orden: int | None = Field(default=None, ge=0, le=999)
    activo: bool | None = None


class PuestoServicioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    direccion_id: str
    nombre: str
    tipo_turno: str
    area_agrupacion: str
    sub_turno: str | None
    consignas: str | None
    orden: int
    activo: bool


class RolGuardiaUpsert(BaseModel):
    puesto_id: str
    mes: int = Field(ge=1, le=12)
    anio: int = Field(ge=2020, le=2100)
    titulo_personalizado: str | None = Field(default=None, max_length=240)
    consignas: str | None = None
    elaborado_por: str | None = Field(default=None, max_length=180)
    elaborado_cargo: str | None = Field(default=None, max_length=160)
    revisado_por: str | None = Field(default=None, max_length=180)
    revisado_cargo: str | None = Field(default=None, max_length=160)
    vobo_por: str | None = Field(default=None, max_length=180)
    vobo_cargo: str | None = Field(default=None, max_length=160)
    estado: Literal["borrador", "activo", "cerrado"] = "activo"


class GuardiaToggleRequest(BaseModel):
    personal_id: str
    dia: int = Field(ge=1, le=31)
    turno_label: str | None = Field(default=None, max_length=80)
    observacion: str | None = Field(default=None, max_length=300)


class GuardiaAutoRotateRequest(BaseModel):
    personal_ids: list[str] = Field(min_length=1)
    limpiar_existentes: bool = False


# ---------------------------------------------------------------------------
# MÓDULO D: TRANSCRIPCIONES Y ORDEN DEL DÍA
# ---------------------------------------------------------------------------
class TranscripcionCreate(BaseModel):
    tipo: Literal["pensamiento_libertador", "marco_legal"]
    titulo: str = Field(min_length=2, max_length=200)
    referencia: str | None = Field(default=None, max_length=200)
    contenido: str = Field(min_length=5)
    autor: str | None = Field(default="Simón Bolívar", max_length=120)


class TranscripcionUpdate(BaseModel):
    titulo: str | None = Field(default=None, min_length=2, max_length=200)
    referencia: str | None = Field(default=None, max_length=200)
    contenido: str | None = Field(default=None, min_length=5)
    autor: str | None = Field(default=None, max_length=120)
    activa: bool | None = None


class TranscripcionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    direccion_id: str
    tipo: str
    titulo: str
    referencia: str | None
    contenido: str
    autor: str | None
    activa: bool


class OrdenDiaGenerateRequest(BaseModel):
    fecha: date
    guarnicion: str | None = Field(default=None, max_length=120)
    pensamiento_id: str | None = None
    marco_legal_id: str | None = None
    observaciones: str | None = None
    sobrescribir: bool = True


class OrdenDiaUpdate(BaseModel):
    guarnicion: str | None = Field(default=None, max_length=120)
    pensamiento_texto: str | None = None
    pensamiento_autor: str | None = None
    marco_legal_titulo: str | None = None
    marco_legal_referencia: str | None = None
    marco_legal_texto: str | None = None
    servicio_diurno: list[dict[str, Any]] | None = None
    servicio_nocturno: list[dict[str, Any]] | None = None
    observaciones: str | None = None
    estado: Literal["borrador", "emitida", "archivada"] | None = None


# ---------------------------------------------------------------------------
# MÓDULO E: MEDIA (CUMPLEAÑOS Y ESQUELAS) + GEMINI IA
# ---------------------------------------------------------------------------
class MediaGenerateAIRequest(BaseModel):
    tipo: Literal["cumpleanos", "esquela"]
    personal_id: str | None = None
    es_familiar: bool = False
    parentesco: str | None = Field(default=None, max_length=80)
    nombre_fallecido: str | None = Field(default=None, max_length=180)
    lugar_velorio: str | None = Field(default=None, max_length=240)
    fecha_sepelio: str | None = Field(default=None, max_length=120)
    tono: str | None = Field(default="institucional solemne", max_length=80)


class PlantillaMediaCreate(BaseModel):
    tipo: Literal["cumpleanos", "esquela"]
    personal_id: str | None = None
    titulo: str = Field(min_length=2, max_length=200)
    dedicatoria: str = Field(min_length=5)
    datos_json: dict[str, Any] = Field(default_factory=dict)
    imagen_url: str | None = Field(default=None, max_length=3000000)
    generado_con_ia: bool = False

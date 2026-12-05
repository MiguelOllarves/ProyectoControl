export type UserRole = 'super_admin' | 'comandante' | 'jefe_dependencia' | 'operador' | 'consulta'

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface UserProfile {
  id: string
  email: string
  cedula: string | null
  apellidos_nombres: string
  grado: string | null
  cargo: string | null
  telefono: string | null
  avatar_url: string | null
  role: UserRole
  role_label: string
  direccion_id: string | null
  direccion_nombre: string | null
  direccion_siglas: string | null
  dependencia_id: string | null
  dependencia_nombre: string | null
  dependencia_siglas: string | null
  departamento_id: string | null
  departamento_nombre: string | null
  custom_permissions: string[]
  activo: boolean
  ultimo_acceso: string | null
  created_at: string | null
  permissions: string[]
  accessible_dependencias: string[]
}

export interface AuthResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: UserProfile
}

export interface Direccion {
  id: string
  codigo: string
  nombre: string
  siglas: string
  membrete_linea1: string
  membrete_linea2: string
  membrete_linea3: string
  membrete_linea4: string
  guarnicion: string
  director_grado: string | null
  director_nombre: string | null
  director_cargo: string | null
  subdirector_grado: string | null
  subdirector_nombre: string | null
  subdirector_cargo: string | null
  jefe_personal_grado: string | null
  jefe_personal_nombre: string | null
  jefe_personal_cargo: string | null
  logo_url: string | null
  escudo_url: string | null
  gemini_configured: boolean
  activa: boolean
}

export interface Departamento {
  id: string
  direccion_id: string
  codigo: string
  nombre: string
  siglas: string
  descripcion: string | null
  jefe_grado: string | null
  jefe_nombre: string | null
  activo: boolean
  cargos_count: number
  personal_count: number
}

export interface Cargo {
  id: string
  direccion_id: string
  departamento_id: string
  departamento_nombre: string
  nombre: string
  codigo: string | null
  es_jefatura: boolean
  nivel_mando: number
  aplica_a: 'militar' | 'no_militar' | 'ambos'
  descripcion: string | null
  activo: boolean
}

export interface PermissionCatalogItem {
  key: string
  modulo: string
  label: string
}

export interface Dependencia {
  id: string
  codigo: string
  nombre: string
  siglas: string
  parent_id: string | null
  nivel: number
  descripcion: string | null
  activa: boolean
  personal_count?: number
  usuarios_count?: number
  created_at?: string
}

export interface EstatusItem {
  id: number
  nombre: string
  codigo_corto: string
  color_bg: string
  color_border: string
  color_text: string
  color_dot: string
  es_disponible: boolean
  requiere_fechas: boolean
  es_sistema: boolean
  activo: boolean
  orden: number
}

export interface PersonalRecord {
  id: string
  direccion_id: string | null
  cedula: string
  apellidos_nombres: string
  tipo_personal: 'militar' | 'no_militar'
  grado: string
  categoria: string
  arma_servicio: string | null
  clasificacion_civil: string | null
  antiguedad: number | null
  fecha_nacimiento: string | null
  foto_url: string | null
  direccion_habitacion: string | null
  telefono: string | null
  dependencia_id: string
  dependencia_nombre: string
  dependencia_siglas: string
  departamento_id: string | null
  departamento_nombre: string
  cargo_id: string | null
  cargo_nombre: string
  estatus_id: number
  estatus_actual: string
  fecha_salida: string | null
  fecha_llegada: string | null
  observaciones: string | null
  soporte_documental: string | null
  orden: number
  activo: boolean
  vencido: boolean
  dias_restantes: number | null
  updated_at: string
}

export interface CadenaMandoItem {
  grado: string
  nombres_apellidos: string
  cargo: string
  opinion: 'F' | 'D' | ''
}

export interface BoletaPermiso {
  id: string
  direccion_id: string
  personal_id: string
  personal_grado: string
  personal_nombre: string
  personal_cedula: string
  personal_departamento: string
  correlativo: number
  tipo_permiso: string
  fecha_inicio: string
  fecha_fin: string
  dias_solicitados: number
  total_dias_otorgados: number
  direccion_permiso: string
  telefono_contacto: string
  motivo: string | null
  soporte_url: string | null
  cadena_mando: CadenaMandoItem[]
  decision_grado_nombre: string | null
  decision_cargo: string | null
  estado: 'pendiente' | 'aprobado' | 'rechazado' | 'anulado'
  created_at: string
}

export interface PuestoServicio {
  id: string
  direccion_id: string
  nombre: string
  tipo_turno: 'diurno' | 'nocturno'
  area_agrupacion: string
  sub_turno: string | null
  consignas: string | null
  orden: number
  activo: boolean
}

export interface RolGuardiaDiaMeta {
  dia: number
  letra: string
  es_fin_semana: boolean
}

export interface RolGuardiaFila {
  personal_id: string
  grado: string
  apellidos_nombres: string
  cedula: string
  tipo_personal: string
  departamento: string
  dias: number[]
  ds: number
  fs: number
  total: number
  bloqueos: Record<number, string>
}

export interface RolGuardiaData {
  id: string | null
  puesto_id: string
  puesto_nombre: string
  tipo_turno: 'diurno' | 'nocturno'
  area_agrupacion: string
  mes: number
  anio: number
  titulo_personalizado: string | null
  consignas: string
  elaborado_por: string
  elaborado_cargo: string
  revisado_por: string
  revisado_cargo: string
  vobo_por: string
  vobo_cargo: string
  estado: 'borrador' | 'activo' | 'cerrado'
}

export interface RolGuardiaResponse {
  rol: RolGuardiaData
  dias_meta: RolGuardiaDiaMeta[]
  filas: RolGuardiaFila[]
}

export interface TranscripcionOrden {
  id: string
  direccion_id: string
  tipo: 'pensamiento_libertador' | 'marco_legal'
  titulo: string
  referencia: string | null
  contenido: string
  autor: string | null
  activa: boolean
}

export interface OrdenDiaServicioItem {
  servicio: string
  grado: string
  nombre_apellidos: string
  personal_id?: string
}

export interface OrdenDiaNocturnoArea {
  area: string
  items: OrdenDiaServicioItem[]
}

export interface OrdenDia {
  id: string
  direccion_id: string
  correlativo: number
  fecha: string
  fecha_diurno: string
  guarnicion: string
  pensamiento_id: string | null
  marco_legal_id: string | null
  pensamiento_texto: string | null
  pensamiento_autor: string | null
  marco_legal_titulo: string | null
  marco_legal_referencia: string | null
  marco_legal_texto: string | null
  servicio_diurno: OrdenDiaServicioItem[]
  servicio_nocturno: OrdenDiaNocturnoArea[]
  observaciones: string | null
  estado: 'borrador' | 'emitida' | 'archivada'
  created_at: string
}

export interface CumpleaneroItem {
  id: string
  cedula: string
  grado: string
  apellidos_nombres: string
  tipo_personal: string
  categoria: string
  departamento: string
  cargo: string
  fecha_nacimiento: string
  foto_url: string | null
  dias_restantes: number
  es_hoy: boolean
  edad_cumple: number
}

export interface PlantillaMedia {
  id: string
  tipo: 'cumpleanos' | 'esquela'
  personal_id: string | null
  personal_nombre: string
  titulo: string
  dedicatoria: string
  datos_json: Record<string, any>
  imagen_url: string | null
  generado_con_ia: boolean
  created_at: string
}

export interface DashboardAnalytics {
  generated_at: string
  kpis: {
    total_efectivos: number
    disponibles: number
    faltas: number
    tasa_disponibilidad: number
    tasa_ausentismo: number
    permisos_vencidos: number
    proximos_vencer_48h: number
    dependencias_activas: number
  }
  resumen_categorias: Record<
    string,
    {
      Personal: number
      Disponible: number
      Falta: number
      DetalleFaltas: Record<string, number>
    }
  >
  distribucion_grados: Array<{ grado: string; total: number; disponibles: number; faltas: number }>
  distribucion_estatus: Array<{ estatus: string; cantidad: number; porcentaje: number }>
  estadisticas_avanzadas: {
    antiguedad: {
      count: number
      min: number | null
      max: number | null
      rango: number | null
      media: number | null
      mediana: number | null
      moda: number | null
      desviacion_std: number
      varianza: number
      percentiles: Record<string, number | null>
    }
    duracion_permisos_dias: {
      muestras: number
      promedio: number
      mediana: number
      min: number
      max: number
    }
    indice_concentracion_faltas_hhi: number
    entropia_shannon_estatus: number
    tendencia_pendiente_diaria: number
    disponibilidad_std_historica: number
    pronostico_disponibilidad_siguiente: number
    anomalias_dependencias: Array<{
      id: string
      siglas: string
      nombre: string
      disponibilidad_pct: number
      z_score: number
    }>
  }
  dependencias_resumen: Array<{
    id: string
    codigo: string
    nombre: string
    siglas: string
    total: number
    disponibles: number
    faltas: number
    disponibilidad_pct: number
    z_score: number
    anomalia: boolean
  }>
  charts_3d: {
    matrix_categoria_estatus: {
      categorias: string[]
      estatus: string[]
      data: [number, number, number][]
      max_value: number
    }
    seniority_grado_cohorte: {
      grados: string[]
      cohortes: string[]
      data: [number, number, number, number][]
      max_value: number
    }
    dependencia_categoria: {
      dependencias: string[]
      categorias: string[]
      data: [number, number, number, number][]
      max_value: number
    }
  }
  historico: Array<{
    fecha: string
    total: number
    disponibles: number
    faltas: number
    disponibilidad_pct: number
  }>
  alertas: {
    vencidos: Array<Record<string, any>>
    proximos_vencer: Array<Record<string, any>>
  }
  personal_por_estatus: Record<string, Array<Record<string, any>>>
}

export interface NotificationItem {
  id: string
  titulo: string
  mensaje: string
  tipo: 'info' | 'success' | 'warning' | 'danger'
  categoria: string
  leida: boolean
  url_accion: string | null
  created_at: string
}

export interface AutomationRule {
  id: string
  codigo: string
  nombre: string
  descripcion: string | null
  tipo: string
  cron_expression: string
  activa: boolean
  dependencia_id: string | null
  config: Record<string, any>
  ultima_ejecucion: string | null
  ultimo_estado: string | null
}

export interface AutomationRun {
  id: string
  rule_id: string
  rule_nombre: string
  estado: 'success' | 'warning' | 'error'
  resumen: string
  registros_afectados: number
  detalle: Record<string, any>
  iniciado_en: string
  finalizado_en: string
}

export interface AuditActivity {
  id: string
  actor_id: string | null
  actor_nombre: string
  actor_role: string
  dependencia_id: string | null
  modulo: string
  accion: string
  entidad: string
  entidad_id: string | null
  descripcion: string
  metadata: Record<string, any>
  severidad: 'info' | 'warning' | 'critical'
  created_at: string
}

export interface UserPreferences {
  user_id?: string
  tema: 'light' | 'dark' | 'system'
  idioma: 'es-VE' | 'es-ES' | 'en-US'
  formato_fecha: 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY'
  densidad_tabla: 'compact' | 'comfortable' | 'spacious'
  dashboard_3d_activo: boolean
  widgets_visibles: Record<string, boolean>
  push_habilitado: boolean
  push_eventos: Record<string, boolean>
  sonido_alertas: boolean
  actividades_por_pagina: number
}

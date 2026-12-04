export type UserRole = 'super_admin' | 'comandante' | 'jefe_dependencia' | 'operador' | 'consulta'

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
  dependencia_id: string | null
  dependencia_nombre: string | null
  dependencia_siglas: string | null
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
  cedula: string
  apellidos_nombres: string
  grado: string
  categoria: string
  antiguedad: number | null
  dependencia_id: string
  dependencia_nombre: string
  dependencia_siglas: string
  estatus_id: number
  estatus_actual: string
  fecha_salida: string | null
  fecha_llegada: string | null
  observaciones: string | null
  orden: number
  activo: boolean
  vencido: boolean
  dias_restantes: number | null
  updated_at: string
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

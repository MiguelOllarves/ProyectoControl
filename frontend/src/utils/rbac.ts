import type { UserRole } from '@/types'

export const ROLE_META: Record<
  UserRole,
  { label: string; badgeClass: string; scopeDescription: string }
> = {
  super_admin: {
    label: 'Administrador General',
    badgeClass: 'bg-purple-500/15 text-purple-600 dark:text-purple-300 border-purple-500/30',
    scopeDescription: 'Acceso total a todas las dependencias, roles, automatizaciones y ajustes.',
  },
  comandante: {
    label: 'Comandante de Unidad',
    badgeClass: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30',
    scopeDescription: 'Ve y gestiona su dependencia y todas las sub-dependencias subordinadas.',
  },
  jefe_dependencia: {
    label: 'Jefe de Dependencia',
    badgeClass: 'bg-blue-500/15 text-blue-700 dark:text-blue-300 border-blue-500/30',
    scopeDescription: 'Gestiona personal, pase de lista, estatus y reportes de su dependencia.',
  },
  operador: {
    label: 'Operador de Pase de Lista',
    badgeClass: 'bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30',
    scopeDescription: 'Actualiza estatus y fechas en el pase de lista de su dependencia.',
  },
  consulta: {
    label: 'Consulta / Auditoría',
    badgeClass: 'bg-slate-500/15 text-slate-700 dark:text-slate-300 border-slate-500/30',
    scopeDescription: 'Solo lectura de indicadores y nómina de su dependencia asignada.',
  },
}

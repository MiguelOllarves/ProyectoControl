<script setup lang="ts">
import { AlertOctagon, BarChart3, CheckCircle2, Gauge, Sigma, Users } from 'lucide-vue-next'
import type { DashboardAnalytics } from '@/types'

defineProps<{
  analytics: DashboardAnalytics
  showAdvanced?: boolean
}>()
</script>

<template>
  <div class="space-y-4">
    <!-- KPIs Primarios (Nivel Mínimo / Operativo) -->
    <div class="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <span class="text-xs font-semibold uppercase tracking-wide text-slate-500">Fuerza Total</span>
          <div class="p-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
            <Users class="w-4 h-4" />
          </div>
        </div>
        <p class="text-2xl sm:text-3xl font-extrabold mt-2">{{ analytics.kpis.total_efectivos }}</p>
        <p class="text-[11px] text-slate-500 mt-1">{{ analytics.kpis.dependencias_activas }} dependencia(s) en alcance</p>
      </div>

      <div class="rounded-2xl border border-emerald-500/25 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <span class="text-xs font-semibold uppercase tracking-wide text-emerald-600 dark:text-emerald-400">Disponibles</span>
          <div class="p-2 rounded-xl bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
            <CheckCircle2 class="w-4 h-4" />
          </div>
        </div>
        <p class="text-2xl sm:text-3xl font-extrabold text-emerald-600 dark:text-emerald-400 mt-2">
          {{ analytics.kpis.disponibles }}
        </p>
        <p class="text-[11px] text-slate-500 mt-1">Operatividad: <strong>{{ analytics.kpis.tasa_disponibilidad }}%</strong></p>
      </div>

      <div class="rounded-2xl border border-rose-500/25 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <span class="text-xs font-semibold uppercase tracking-wide text-rose-600 dark:text-rose-400">Faltas / Ausencias</span>
          <div class="p-2 rounded-xl bg-rose-500/15 text-rose-600 dark:text-rose-400">
            <AlertOctagon class="w-4 h-4" />
          </div>
        </div>
        <p class="text-2xl sm:text-3xl font-extrabold text-rose-600 dark:text-rose-400 mt-2">{{ analytics.kpis.faltas }}</p>
        <p class="text-[11px] text-slate-500 mt-1">
          Ausentismo: <strong>{{ analytics.kpis.tasa_ausentismo }}%</strong> · {{ analytics.kpis.permisos_vencidos }} vencido(s)
        </p>
      </div>

      <div class="rounded-2xl border border-sky-500/25 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-sm">
        <div class="flex items-center justify-between">
          <span class="text-xs font-semibold uppercase tracking-wide text-sky-600 dark:text-sky-400">Pronóstico +24h</span>
          <div class="p-2 rounded-xl bg-sky-500/15 text-sky-600 dark:text-sky-400">
            <Gauge class="w-4 h-4" />
          </div>
        </div>
        <p class="text-2xl sm:text-3xl font-extrabold text-sky-600 dark:text-sky-400 mt-2">
          {{ analytics.estadisticas_avanzadas.pronostico_disponibilidad_siguiente }}%
        </p>
        <p class="text-[11px] text-slate-500 mt-1">
          {{ analytics.kpis.proximos_vencer_48h }} retorno(s) próximos (48h)
        </p>
      </div>
    </div>

    <!-- Parámetros Estadísticos Intermedios y Avanzados -->
    <div
      v-if="showAdvanced"
      class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm space-y-4"
    >
      <div class="flex items-center justify-between flex-wrap gap-2">
        <div class="flex items-center gap-2">
          <Sigma class="w-4 h-4 text-purple-500" />
          <h3 class="font-bold text-sm sm:text-base">Parámetros Estadísticos Avanzados</h3>
        </div>
        <span class="text-[11px] font-medium text-slate-500">
          Tendencia central · Dispersión · Percentiles · Concentración · Entropía · Anomalías Z-Score
        </span>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
        <!-- Antigüedad -->
        <div class="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-4 space-y-2 text-xs">
          <p class="font-bold text-slate-700 dark:text-slate-200 flex items-center gap-1.5">
            <BarChart3 class="w-3.5 h-3.5 text-emerald-500" />
            Antigüedad (Año Graduación)
          </p>
          <div class="grid grid-cols-2 gap-y-1.5">
            <span class="text-slate-500">Mín / Máx (Rango):</span>
            <span class="font-semibold text-right">
              {{ analytics.estadisticas_avanzadas.antiguedad.min ?? '—' }} – {{ analytics.estadisticas_avanzadas.antiguedad.max ?? '—' }}
              ({{ analytics.estadisticas_avanzadas.antiguedad.rango ?? 0 }}a)
            </span>
            <span class="text-slate-500">Media / Mediana / Moda:</span>
            <span class="font-semibold text-right">
              {{ analytics.estadisticas_avanzadas.antiguedad.media ?? '—' }} /
              {{ analytics.estadisticas_avanzadas.antiguedad.mediana ?? '—' }} /
              {{ analytics.estadisticas_avanzadas.antiguedad.moda ?? '—' }}
            </span>
            <span class="text-slate-500">Desv. Estándar (σ):</span>
            <span class="font-semibold text-right">{{ analytics.estadisticas_avanzadas.antiguedad.desviacion_std }} años</span>
            <span class="text-slate-500">Varianza (σ²):</span>
            <span class="font-semibold text-right">{{ analytics.estadisticas_avanzadas.antiguedad.varianza }}</span>
          </div>
          <div class="pt-2 border-t border-slate-200 dark:border-slate-700 flex flex-wrap gap-1.5">
            <span
              v-for="(val, key) in analytics.estadisticas_avanzadas.antiguedad.percentiles"
              :key="key"
              class="px-2 py-0.5 rounded-md bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-[10px] font-mono"
            >
              {{ String(key).toUpperCase() }}: {{ val ?? '—' }}
            </span>
          </div>
        </div>

        <!-- Índices de Dispersión y Ausentismo -->
        <div class="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-4 space-y-2 text-xs">
          <p class="font-bold text-slate-700 dark:text-slate-200">Índices Analíticos y Permisos</p>
          <div class="grid grid-cols-2 gap-y-1.5">
            <span class="text-slate-500">Concentración Faltas (HHI):</span>
            <span class="font-semibold text-right">{{ analytics.estadisticas_avanzadas.indice_concentracion_faltas_hhi }}</span>
            <span class="text-slate-500">Entropía Shannon (bits):</span>
            <span class="font-semibold text-right">{{ analytics.estadisticas_avanzadas.entropia_shannon_estatus }}</span>
            <span class="text-slate-500">σ Histórica Operatividad:</span>
            <span class="font-semibold text-right">{{ analytics.estadisticas_avanzadas.disponibilidad_std_historica }}%</span>
            <span class="text-slate-500">Duración Media Permiso:</span>
            <span class="font-semibold text-right">
              {{ analytics.estadisticas_avanzadas.duracion_permisos_dias.promedio }} días
              (n={{ analytics.estadisticas_avanzadas.duracion_permisos_dias.muestras }})
            </span>
            <span class="text-slate-500">Min / Mediana / Máx Días:</span>
            <span class="font-semibold text-right">
              {{ analytics.estadisticas_avanzadas.duracion_permisos_dias.min }} /
              {{ analytics.estadisticas_avanzadas.duracion_permisos_dias.mediana }} /
              {{ analytics.estadisticas_avanzadas.duracion_permisos_dias.max }}
            </span>
          </div>
        </div>

        <!-- Z-Score por Dependencia -->
        <div class="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-4 space-y-2 text-xs">
          <p class="font-bold text-slate-700 dark:text-slate-200">Desempeño y Z-Score por Dependencia</p>
          <div class="space-y-1.5 max-h-36 overflow-y-auto pr-1">
            <div
              v-for="dep in analytics.dependencias_resumen"
              :key="dep.id"
              class="flex items-center justify-between gap-2 py-1 border-b border-slate-200/70 dark:border-slate-700/60 last:border-0"
            >
              <span class="font-semibold truncate">{{ dep.siglas }}</span>
              <div class="flex items-center gap-2 shrink-0">
                <span class="font-mono">{{ dep.disponibilidad_pct }}%</span>
                <span
                  class="px-1.5 py-0.5 rounded text-[10px] font-mono font-bold"
                  :class="
                    dep.anomalia
                      ? 'bg-rose-500/20 text-rose-500'
                      : dep.z_score >= 0.5
                        ? 'bg-emerald-500/20 text-emerald-500'
                        : 'bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300'
                  "
                >
                  z={{ dep.z_score }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

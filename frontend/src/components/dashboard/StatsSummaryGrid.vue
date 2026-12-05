<script setup lang="ts">
import { AlertOctagon, CheckCircle2, Gauge, Users } from 'lucide-vue-next'
import type { DashboardAnalytics } from '@/types'

defineProps<{
  analytics: DashboardAnalytics
}>()
</script>

<template>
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
</template>

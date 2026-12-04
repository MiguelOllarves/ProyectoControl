<script setup lang="ts">
import { AlertTriangle, Clock } from 'lucide-vue-next'
import type { DashboardAnalytics } from '@/types'
import { formatDate } from '@/utils/formatters'
import { usePreferencesStore } from '@/stores/preferences'

defineProps<{
  analytics: DashboardAnalytics
}>()

const prefs = usePreferencesStore()
</script>

<template>
  <div v-if="analytics.alertas.vencidos.length || analytics.alertas.proximos_vencer.length" class="grid grid-cols-1 lg:grid-cols-2 gap-4">
    <div
      v-if="analytics.alertas.vencidos.length"
      class="rounded-2xl border border-rose-500/40 bg-rose-500/10 p-4 space-y-2"
    >
      <div class="flex items-center gap-2 text-rose-600 dark:text-rose-400 font-bold text-sm">
        <AlertTriangle class="w-4 h-4" />
        Permisos / Reposos Vencidos ({{ analytics.alertas.vencidos.length }})
      </div>
      <div class="space-y-1.5 max-h-40 overflow-y-auto text-xs">
        <div v-for="p in analytics.alertas.vencidos" :key="p.id" class="flex justify-between gap-2 text-rose-700 dark:text-rose-200">
          <span class="truncate"><strong>{{ p.grado }} {{ p.apellidos_nombres }}</strong> · {{ p.estatus_actual }}</span>
          <span class="shrink-0 font-semibold">Venció {{ formatDate(p.fecha_llegada, prefs.prefs.formato_fecha) }} ({{ p.dias_vencido }}d)</span>
        </div>
      </div>
    </div>

    <div
      v-if="analytics.alertas.proximos_vencer.length"
      class="rounded-2xl border border-amber-500/40 bg-amber-500/10 p-4 space-y-2"
    >
      <div class="flex items-center gap-2 text-amber-700 dark:text-amber-300 font-bold text-sm">
        <Clock class="w-4 h-4" />
        Próximos a Reincorporarse en 48h ({{ analytics.alertas.proximos_vencer.length }})
      </div>
      <div class="space-y-1.5 max-h-40 overflow-y-auto text-xs">
        <div v-for="p in analytics.alertas.proximos_vencer" :key="p.id" class="flex justify-between gap-2 text-amber-800 dark:text-amber-200">
          <span class="truncate"><strong>{{ p.grado }} {{ p.apellidos_nombres }}</strong> · {{ p.estatus_actual }}</span>
          <span class="shrink-0 font-semibold">Retorna {{ formatDate(p.fecha_llegada, prefs.prefs.formato_fecha) }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

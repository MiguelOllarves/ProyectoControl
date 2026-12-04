<script setup lang="ts">
import { Activity, AlertTriangle, Info, ShieldAlert } from 'lucide-vue-next'
import type { AuditActivity } from '@/types'
import { formatDateTime, formatRelativeTime } from '@/utils/formatters'

withDefaults(
  defineProps<{
    items: AuditActivity[]
    compact?: boolean
  }>(),
  { compact: false },
)
</script>

<template>
  <div class="space-y-2.5">
    <div v-if="items.length === 0" class="py-8 text-center text-xs text-slate-500">
      No hay actividades registradas con los filtros seleccionados.
    </div>

    <div
      v-for="item in items"
      :key="item.id"
      class="flex items-start gap-3 rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40 p-3 transition hover:border-emerald-500/30"
    >
      <div
        class="h-8 w-8 rounded-xl shrink-0 flex items-center justify-center"
        :class="{
          'bg-rose-500/15 text-rose-500': item.severidad === 'critical',
          'bg-amber-500/15 text-amber-500': item.severidad === 'warning',
          'bg-emerald-500/15 text-emerald-500': item.severidad === 'info',
        }"
      >
        <ShieldAlert v-if="item.severidad === 'critical'" class="w-4 h-4" />
        <AlertTriangle v-else-if="item.severidad === 'warning'" class="w-4 h-4" />
        <Activity v-else-if="item.modulo === 'automation_run'" class="w-4 h-4" />
        <Info v-else class="w-4 h-4" />
      </div>

      <div class="min-w-0 flex-1">
        <p class="text-xs font-semibold text-slate-800 dark:text-slate-100 leading-snug">
          {{ item.descripcion }}
        </p>
        <div class="flex flex-wrap items-center gap-x-2 gap-y-0.5 mt-1 text-[11px] text-slate-500">
          <span class="font-medium text-slate-600 dark:text-slate-300">{{ item.actor_nombre }}</span>
          <span>·</span>
          <span class="px-1.5 py-0.2 rounded bg-slate-200/70 dark:bg-slate-700/70 text-[10px] font-mono">{{ item.modulo }}</span>
          <span>·</span>
          <span :title="formatDateTime(item.created_at)">{{ compact ? formatRelativeTime(item.created_at) : formatDateTime(item.created_at) }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

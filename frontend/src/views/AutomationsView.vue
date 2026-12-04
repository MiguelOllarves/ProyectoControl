<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Bot, Clock, Play, Power } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useNotificationsStore } from '@/stores/notifications'
import { usePermissions } from '@/composables/usePermissions'
import { formatDateTime } from '@/utils/formatters'
import type { AutomationRule, AutomationRun } from '@/types'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'

const notif = useNotificationsStore()
const { can } = usePermissions()

const rules = ref<AutomationRule[]>([])
const runs = ref<AutomationRun[]>([])
const loading = ref(true)
const runningId = ref<string | null>(null)

async function loadAll() {
  loading.value = true
  try {
    const [r1, r2] = await Promise.all([
      api.get<AutomationRule[]>('/automations/rules'),
      api.get<AutomationRun[]>('/automations/runs'),
    ])
    rules.value = r1.data
    runs.value = r2.data
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    loading.value = false
  }
}

async function toggleRule(rule: AutomationRule) {
  try {
    const { data } = await api.put<AutomationRule>(`/automations/rules/${rule.id}`, { activa: !rule.activa })
    const idx = rules.value.findIndex((r) => r.id === rule.id)
    if (idx !== -1) rules.value[idx] = data
    notif.pushToast(`Regla "${rule.nombre}" ${data.activa ? 'activada' : 'pausada'}`, 'info')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  }
}

async function runNow(rule: AutomationRule) {
  runningId.value = rule.id
  try {
    const { data } = await api.post<AutomationRun>(`/automations/rules/${rule.id}/run`)
    notif.pushToast(data.resumen, data.estado === 'error' ? 'error' : 'success')
    await loadAll()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    runningId.value = null
  }
}

onMounted(loadAll)
</script>

<template>
  <div class="space-y-6">
    <div>
      <h2 class="text-lg font-bold">Motor de Automatizaciones Operativas</h2>
      <p class="text-xs text-slate-500">
        Cierres diarios de Parte Numérico, vigilancia de vencimientos, alertas de operatividad mínima y depuración automática.
      </p>
    </div>

    <SkeletonLoader v-if="loading" variant="cards" :rows="6" />

    <template v-else>
      <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        <div
          v-for="rule in rules"
          :key="rule.id"
          class="rounded-2xl border bg-white dark:bg-slate-900 p-5 shadow-sm flex flex-col justify-between gap-4"
          :class="rule.activa ? 'border-emerald-500/30' : 'border-slate-200 dark:border-slate-800 opacity-80'"
        >
          <div class="space-y-2">
            <div class="flex items-start justify-between gap-2">
              <div class="flex items-center gap-2">
                <div class="p-2 rounded-xl bg-emerald-500/15 text-emerald-500">
                  <Bot class="w-4 h-4" />
                </div>
                <div>
                  <h3 class="font-bold text-sm leading-tight">{{ rule.nombre }}</h3>
                  <span class="text-[10px] font-mono text-slate-500">{{ rule.codigo }}</span>
                </div>
              </div>
              <button
                v-if="can('automations:manage')"
                type="button"
                :title="rule.activa ? 'Pausar automatización' : 'Activar automatización'"
                class="p-1.5 rounded-xl border text-xs font-bold transition"
                :class="rule.activa ? 'bg-emerald-500/15 text-emerald-500 border-emerald-500/30' : 'bg-slate-100 dark:bg-slate-800 text-slate-400 border-slate-700'"
                @click="toggleRule(rule)"
              >
                <Power class="w-4 h-4" />
              </button>
            </div>
            <p class="text-xs text-slate-600 dark:text-slate-400">{{ rule.descripcion }}</p>
          </div>

          <div class="space-y-3 pt-2 border-t border-slate-100 dark:border-slate-800">
            <div class="flex items-center justify-between text-[11px] text-slate-500">
              <span class="inline-flex items-center gap-1 font-mono"><Clock class="w-3.5 h-3.5" /> {{ rule.cron_expression }}</span>
              <span>{{ rule.ultima_ejecucion ? formatDateTime(rule.ultima_ejecucion) : 'Sin ejecutar' }}</span>
            </div>
            <button
              v-if="can('automations:run')"
              type="button"
              :disabled="runningId === rule.id"
              class="w-full py-2 rounded-xl bg-slate-900 dark:bg-emerald-600 hover:bg-slate-800 dark:hover:bg-emerald-500 text-white text-xs font-bold flex items-center justify-center gap-1.5 disabled:opacity-50"
              @click="runNow(rule)"
            >
              <Play class="w-3.5 h-3.5" />
              {{ runningId === rule.id ? 'Ejecutando...' : 'Ejecutar Ahora' }}
            </button>
          </div>
        </div>
      </div>

      <!-- Historial de Ejecuciones -->
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
        <div class="px-5 py-3.5 border-b border-slate-200 dark:border-slate-800">
          <h3 class="font-bold text-sm">Historial de Ejecuciones Automáticas</h3>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 uppercase">
              <tr>
                <th class="px-4 py-2.5">Regla</th>
                <th class="px-4 py-2.5">Estado</th>
                <th class="px-4 py-2.5">Resumen</th>
                <th class="px-4 py-2.5 text-center">Afectados</th>
                <th class="px-4 py-2.5">Fecha</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
              <tr v-if="!runs.length">
                <td colspan="5" class="px-4 py-6 text-center text-slate-500">Aún no se han ejecutado reglas. Pulsa "Ejecutar Ahora" en cualquiera.</td>
              </tr>
              <tr v-for="run in runs" :key="run.id">
                <td class="px-4 py-2.5 font-semibold">{{ run.rule_nombre }}</td>
                <td class="px-4 py-2.5">
                  <span
                    class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase"
                    :class="{
                      'bg-emerald-500/15 text-emerald-500': run.estado === 'success',
                      'bg-amber-500/15 text-amber-500': run.estado === 'warning',
                      'bg-rose-500/15 text-rose-500': run.estado === 'error',
                    }"
                  >
                    {{ run.estado }}
                  </span>
                </td>
                <td class="px-4 py-2.5">{{ run.resumen }}</td>
                <td class="px-4 py-2.5 text-center font-mono font-bold">{{ run.registros_afectados }}</td>
                <td class="px-4 py-2.5 text-slate-500 whitespace-nowrap">{{ formatDateTime(run.iniciado_en) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Download, Filter, Printer, RefreshCw, RotateCcw } from 'lucide-vue-next'
import { useDashboardStore } from '@/stores/dashboard'
import { usePersonalStore } from '@/stores/personal'
import { usePreferencesStore } from '@/stores/preferences'
import { useNotificationsStore } from '@/stores/notifications'
import { api, extractApiError } from '@/services/api'
import type { AuditActivity } from '@/types'
import { CATEGORIAS } from '@/utils/validators'
import { exportPersonalToExcel } from '@/utils/exportExcel'
import { printDashboardPDF } from '@/utils/exportPdf'
import { formatDate } from '@/utils/formatters'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'
import StatsSummaryGrid from '@/components/dashboard/StatsSummaryGrid.vue'
import Chart3DBarMatrix from '@/components/dashboard/Chart3DBarMatrix.vue'
import Chart3DSeniority from '@/components/dashboard/Chart3DSeniority.vue'
import ChartTrendAnalytics from '@/components/dashboard/ChartTrendAnalytics.vue'
import AlertsPanel from '@/components/dashboard/AlertsPanel.vue'
import ActivityFeed from '@/components/activities/ActivityFeed.vue'

const dashStore = useDashboardStore()
const personalStore = usePersonalStore()
const prefsStore = usePreferencesStore()
const notif = useNotificationsStore()

const recentActivities = ref<AuditActivity[]>([])
const loadingActivities = ref(false)
const exporting = ref(false)

const widgets = computed(() => prefsStore.prefs.widgets_visibles || {})

async function refreshAll() {
  try {
    await Promise.all([dashStore.fetchAnalytics(), loadRecent()])
  } catch (err) {
    notif.pushToast(extractApiError(err, 'Error cargando analítica del dashboard'), 'error')
  }
}

async function loadRecent() {
  loadingActivities.value = true
  try {
    const { data } = await api.get<AuditActivity[]>('/activities', { params: { limit: 6 } })
    recentActivities.value = data
  } catch {
    recentActivities.value = []
  } finally {
    loadingActivities.value = false
  }
}

async function handleExportExcel() {
  exporting.value = true
  try {
    const rows = await personalStore.loadPersonal({
      dependencia_id: dashStore.filters.dependencia_id || undefined,
      categoria: dashStore.filters.categoria || undefined,
      estatus: dashStore.filters.estatus || undefined,
    })
    exportPersonalToExcel(rows, `Parte_Numerico_${new Date().toISOString().slice(0, 10)}.xlsx`)
    notif.pushToast(`Excel generado con ${rows.length} registro(s)`, 'success')
  } catch (err) {
    notif.pushToast(extractApiError(err, 'Error exportando Excel'), 'error')
  } finally {
    exporting.value = false
  }
}

function handleExportPDF() {
  if (!dashStore.analytics) return
  printDashboardPDF(dashStore.analytics)
}

async function handleResetFilters() {
  dashStore.resetFilters()
  await dashStore.fetchAnalytics()
}

onMounted(async () => {
  await Promise.all([personalStore.loadCatalogs(), refreshAll()])
})
</script>

<template>
  <div class="space-y-6">
    <!-- Barra superior de filtros dinámicos y acciones -->
    <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-wrap items-center gap-2 flex-1">
        <div class="inline-flex items-center gap-1.5 text-xs font-bold text-slate-500 mr-1">
          <Filter class="w-4 h-4 text-emerald-500" />
          Filtros:
        </div>

        <select
          v-model="dashStore.filters.dependencia_id"
          class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs font-medium"
          @change="dashStore.fetchAnalytics()"
        >
          <option value="">Todas las dependencias accesibles</option>
          <option v-for="dep in personalStore.dependencias" :key="dep.id" :value="dep.id">
            {{ dep.siglas }} — {{ dep.nombre }}
          </option>
        </select>

        <select
          v-model="dashStore.filters.categoria"
          class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs font-medium"
          @change="dashStore.fetchAnalytics()"
        >
          <option value="">Todas las categorías</option>
          <option v-for="cat in CATEGORIAS" :key="cat" :value="cat">{{ cat }}</option>
        </select>

        <select
          v-model="dashStore.filters.estatus"
          class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs font-medium"
          @change="dashStore.fetchAnalytics()"
        >
          <option value="">Todos los estatus</option>
          <option v-for="e in personalStore.estatusList" :key="e.id" :value="e.nombre">{{ e.nombre }}</option>
        </select>

        <select
          v-model.number="dashStore.filters.days"
          class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs font-medium"
          @change="dashStore.fetchAnalytics()"
        >
          <option :value="7">Últimos 7 días</option>
          <option :value="14">Últimos 14 días</option>
          <option :value="30">Últimos 30 días</option>
        </select>

        <button
          type="button"
          class="p-2 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
          title="Limpiar filtros"
          @click="handleResetFilters"
        >
          <RotateCcw class="w-4 h-4" />
        </button>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          :disabled="exporting"
          class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-sm disabled:opacity-50"
          @click="handleExportExcel"
        >
          <Download class="w-4 h-4" />
          Excel
        </button>
        <button
          type="button"
          :disabled="!dashStore.analytics"
          class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 dark:bg-slate-700 dark:hover:bg-slate-600 text-white text-xs font-semibold shadow-sm"
          @click="handleExportPDF"
        >
          <Printer class="w-4 h-4" />
          PDF
        </button>
        <button
          type="button"
          :disabled="dashStore.loading"
          class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-sm"
          @click="refreshAll"
        >
          <RefreshCw class="w-4 h-4" :class="dashStore.loading ? 'animate-spin' : ''" />
          Actualizar
        </button>
      </div>
    </div>

    <!-- Esqueletos de Carga -->
    <template v-if="dashStore.loading && !dashStore.analytics">
      <SkeletonLoader variant="kpis" />
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <SkeletonLoader variant="chart" />
        <SkeletonLoader variant="chart" />
      </div>
      <SkeletonLoader variant="table" :rows="5" />
    </template>

    <!-- Contenido Dinámico -->
    <template v-else-if="dashStore.analytics">
      <StatsSummaryGrid
        v-if="widgets.kpis !== false"
        :analytics="dashStore.analytics"
        :show-advanced="widgets.advanced_stats !== false"
      />

      <AlertsPanel v-if="widgets.alerts !== false" :analytics="dashStore.analytics" />

      <!-- Gráficos 3D Interactivos -->
      <div class="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <Chart3DBarMatrix v-if="widgets.chart3d_matrix !== false" :analytics="dashStore.analytics" />
        <Chart3DSeniority v-if="widgets.chart3d_seniority !== false" :analytics="dashStore.analytics" />
      </div>

      <!-- Tendencia + Actividades Recientes -->
      <div class="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div class="xl:col-span-2">
          <ChartTrendAnalytics v-if="widgets.chart_trends !== false" :analytics="dashStore.analytics" />
        </div>
        <div v-if="widgets.recent_activity !== false" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm flex flex-col">
          <div class="flex items-center justify-between mb-3">
            <h3 class="font-bold text-sm sm:text-base">Actividades Recientes</h3>
            <RouterLink to="/actividades" class="text-xs font-semibold text-emerald-600 dark:text-emerald-400 hover:underline">
              Ver todo
            </RouterLink>
          </div>
          <SkeletonLoader v-if="loadingActivities" variant="feed" :rows="4" />
          <ActivityFeed v-else :items="recentActivities" compact />
        </div>
      </div>

      <!-- Tabla Clásica del Parte Numérico -->
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
        <div class="px-5 py-3.5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <h3 class="font-bold text-sm sm:text-base">Resumen Numérico por Categoría</h3>
          <span class="text-xs text-slate-500">Corte: {{ formatDate(dashStore.analytics.generated_at, prefsStore.prefs.formato_fecha) }}</span>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm text-center">
            <thead class="bg-slate-900 text-white text-xs uppercase">
              <tr>
                <th class="px-4 py-3 text-left">Situación</th>
                <th class="px-4 py-3">Ofic/Gral</th>
                <th class="px-4 py-3">Ofic/Sup</th>
                <th class="px-4 py-3">Ofic/Sub</th>
                <th class="px-4 py-3">TT/PP</th>
                <th class="px-4 py-3 text-emerald-400">Total</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-200 dark:divide-slate-800">
              <tr class="font-bold">
                <td class="px-4 py-2.5 text-left uppercase">Personal</td>
                <td v-for="cat in CATEGORIAS" :key="`p-${cat}`" class="px-4 py-2.5">
                  {{ dashStore.analytics.resumen_categorias[cat]?.Personal || 0 }}
                </td>
                <td class="px-4 py-2.5 text-emerald-600 dark:text-emerald-400">{{ dashStore.analytics.kpis.total_efectivos }}</td>
              </tr>
              <tr class="font-bold">
                <td class="px-4 py-2.5 text-left uppercase text-emerald-600 dark:text-emerald-400">Disponible</td>
                <td v-for="cat in CATEGORIAS" :key="`d-${cat}`" class="px-4 py-2.5 text-emerald-600 dark:text-emerald-400">
                  {{ dashStore.analytics.resumen_categorias[cat]?.Disponible || 0 }}
                </td>
                <td class="px-4 py-2.5 text-emerald-600 dark:text-emerald-400">{{ dashStore.analytics.kpis.disponibles }}</td>
              </tr>
              <tr class="font-bold border-b-2 border-slate-300 dark:border-slate-700">
                <td class="px-4 py-2.5 text-left uppercase text-rose-600 dark:text-rose-400">Falta</td>
                <td v-for="cat in CATEGORIAS" :key="`f-${cat}`" class="px-4 py-2.5 text-rose-600 dark:text-rose-400">
                  {{ dashStore.analytics.resumen_categorias[cat]?.Falta || 0 }}
                </td>
                <td class="px-4 py-2.5 text-rose-600 dark:text-rose-400">{{ dashStore.analytics.kpis.faltas }}</td>
              </tr>
              <tr
                v-for="st in dashStore.analytics.distribucion_estatus.filter((e) => e.estatus !== 'Disponible')"
                :key="st.estatus"
                class="hover:bg-slate-50 dark:hover:bg-slate-800/50 text-xs"
              >
                <td class="px-4 py-2 text-left font-semibold">{{ st.estatus }}</td>
                <td v-for="cat in CATEGORIAS" :key="`${st.estatus}-${cat}`" class="px-4 py-2">
                  {{ dashStore.analytics.resumen_categorias[cat]?.DetalleFaltas?.[st.estatus] || 0 }}
                </td>
                <td class="px-4 py-2 font-bold">{{ st.cantidad }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Tarjetas de Detalle por Estatus -->
      <div v-if="widgets.status_cards !== false" class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        <div
          v-for="st in dashStore.analytics.distribucion_estatus"
          :key="`card-${st.estatus}`"
          class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm"
        >
          <div
            class="px-4 py-2.5 flex items-center justify-between text-white text-xs font-bold uppercase"
            :style="{ backgroundColor: personalStore.getEstatusStyle(st.estatus).border }"
          >
            <span>{{ st.estatus }}</span>
            <span class="px-2 py-0.5 rounded-full bg-white/20">{{ st.cantidad }} ({{ st.porcentaje }}%)</span>
          </div>
          <div class="p-3.5 max-h-44 overflow-y-auto space-y-1 text-xs">
            <p v-if="!(dashStore.analytics.personal_por_estatus[st.estatus]?.length)" class="italic text-slate-400">
              Sin efectivos en este estatus
            </p>
            <div
              v-for="p in dashStore.analytics.personal_por_estatus[st.estatus] || []"
              :key="p.id"
              class="flex items-center justify-between gap-2 py-0.5 border-b border-slate-100 dark:border-slate-800/60 last:border-0"
            >
              <span class="truncate"><strong>{{ p.grado }}</strong> {{ p.apellidos_nombres }}</span>
              <span class="text-[10px] text-slate-400 shrink-0">{{ p.dependencia_siglas }}</span>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

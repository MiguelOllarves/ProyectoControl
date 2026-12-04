<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { BellRing, LayoutGrid, Palette, Save, ServerCog } from 'lucide-vue-next'
import { usePreferencesStore } from '@/stores/preferences'
import { useNotificationsStore } from '@/stores/notifications'
import { usePermissions } from '@/composables/usePermissions'
import { api, extractApiError } from '@/services/api'
import { isPushSupported, showLocalBrowserNotification, subscribeToWebPush, unsubscribeFromWebPush } from '@/services/push'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'

const prefsStore = usePreferencesStore()
const notif = useNotificationsStore()
const { can } = usePermissions()

const loading = ref(true)
const saving = ref(false)
const pushBusy = ref(false)
const pushSupported = isPushSupported()

const instSettings = reactive({
  nombre: 'Sistema de Parte Numérico',
  unidad: 'Comando General',
  zona_horaria: 'America/Caracas',
})

const thresholds = reactive({
  critico: 65,
  advertencia: 80,
  optimo: 90,
})

const widgetLabels: Record<string, string> = {
  kpis: 'Tarjetas KPI principales',
  chart3d_matrix: 'Gráfico 3D: Matriz Categoría × Estatus',
  chart3d_seniority: 'Gráfico 3D: Grado × Antigüedad',
  chart_trends: 'Evolución histórica y pronóstico',
  advanced_stats: 'Parámetros estadísticos avanzados (σ, percentiles, HHI, Z-Score)',
  alerts: 'Alertas de vencimientos y retornos',
  recent_activity: 'Resumen de actividades recientes',
  status_cards: 'Tarjetas detalladas por estatus',
}

const pushEventLabels: Record<string, string> = {
  permisos_vencidos: 'Permisos y reposos vencidos',
  proximos_vencer: 'Reincorporaciones próximas (24-48h)',
  baja_disponibilidad: 'Alertas de operatividad crítica',
  cambios_estatus: 'Cambios en el pase de lista',
  parte_diario: 'Cierre diario automatizado',
  seguridad: 'Eventos de seguridad y accesos',
}

async function loadAll() {
  loading.value = true
  try {
    await prefsStore.loadPreferences()
    const { data } = await api.get<{ settings: Array<{ clave: string; valor: Record<string, any> }> }>('/settings/system')
    for (const s of data.settings) {
      if (s.clave === 'institucion') Object.assign(instSettings, s.valor)
      if (s.clave === 'umbrales_operatividad') Object.assign(thresholds, s.valor)
    }
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    loading.value = false
  }
}

async function savePreferences() {
  saving.value = true
  try {
    await prefsStore.savePreferences({ ...prefsStore.prefs })
    notif.pushToast('Preferencias guardadas correctamente', 'success')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

async function toggleWebPush() {
  pushBusy.value = true
  try {
    if (!prefsStore.prefs.push_habilitado) {
      const res = await subscribeToWebPush()
      await prefsStore.savePreferences({ push_habilitado: true })
      showLocalBrowserNotification('Notificaciones Push Activas', 'Recibirás alertas del Sistema Parte Numérico en este dispositivo.')
      notif.pushToast(
        res.mode === 'vapid' ? 'Web Push VAPID activado en este dispositivo' : 'Notificaciones locales y centro in-app activados',
        'success',
      )
    } else {
      await unsubscribeFromWebPush()
      await prefsStore.savePreferences({ push_habilitado: false })
      notif.pushToast('Notificaciones Push desactivadas en este dispositivo', 'info')
    }
  } catch (err) {
    notif.pushToast(extractApiError(err, 'No se pudo configurar Push'), 'error')
  } finally {
    pushBusy.value = false
  }
}

async function saveSystemSettings() {
  saving.value = true
  try {
    await Promise.all([
      api.put('/settings/system/institucion', { valor: { ...instSettings } }),
      api.put('/settings/system/umbrales_operatividad', { valor: { ...thresholds } }),
    ])
    notif.pushToast('Configuración global del sistema actualizada', 'success')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

onMounted(loadAll)
</script>

<template>
  <SkeletonLoader v-if="loading" variant="cards" :rows="4" />

  <div v-else class="space-y-6">
    <!-- Preferencias Visuales y Regionales -->
    <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm space-y-5">
      <div class="flex items-center gap-2 font-bold text-base">
        <Palette class="w-5 h-5 text-emerald-500" />
        Preferencias de Interfaz y Visualización
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div>
          <label class="block text-xs font-semibold mb-1.5">Tema visual</label>
          <select v-model="prefsStore.prefs.tema" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
            <option value="dark">Oscuro (Comando)</option>
            <option value="light">Claro</option>
            <option value="system">Automático del Sistema</option>
          </select>
        </div>
        <div>
          <label class="block text-xs font-semibold mb-1.5">Densidad de tablas</label>
          <select v-model="prefsStore.prefs.densidad_tabla" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
            <option value="compact">Compacta</option>
            <option value="comfortable">Equilibrada</option>
            <option value="spacious">Amplia</option>
          </select>
        </div>
        <div>
          <label class="block text-xs font-semibold mb-1.5">Formato de fecha</label>
          <select v-model="prefsStore.prefs.formato_fecha" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
            <option value="DD/MM/YYYY">DD/MM/YYYY</option>
            <option value="YYYY-MM-DD">YYYY-MM-DD</option>
            <option value="MM/DD/YYYY">MM/DD/YYYY</option>
          </select>
        </div>
        <div>
          <label class="block text-xs font-semibold mb-1.5">Actividades por página</label>
          <input v-model.number="prefsStore.prefs.actividades_por_pagina" type="number" min="10" max="100" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
        </div>
      </div>

      <div class="flex flex-wrap gap-4 pt-2 border-t border-slate-100 dark:border-slate-800 text-sm">
        <label class="inline-flex items-center gap-2 cursor-pointer font-medium">
          <input v-model="prefsStore.prefs.dashboard_3d_activo" type="checkbox" class="rounded" />
          Habilitar motor de gráficos 3D WebGL (ECharts-GL)
        </label>
        <label class="inline-flex items-center gap-2 cursor-pointer font-medium">
          <input v-model="prefsStore.prefs.sonido_alertas" type="checkbox" class="rounded" />
          Sonido en alertas críticas
        </label>
      </div>
    </div>

    <!-- Widgets visibles del Panel de Control -->
    <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm space-y-4">
      <div class="flex items-center gap-2 font-bold text-base">
        <LayoutGrid class="w-5 h-5 text-sky-500" />
        Widgets Visibles del Panel de Control
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <label
          v-for="(label, key) in widgetLabels"
          :key="key"
          class="flex items-center gap-2.5 p-3 rounded-xl border border-slate-200 dark:border-slate-800 text-xs font-medium cursor-pointer"
        >
          <input v-model="prefsStore.prefs.widgets_visibles[key]" type="checkbox" class="rounded" />
          <span>{{ label }}</span>
        </label>
      </div>
    </div>

    <!-- Notificaciones Push -->
    <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex items-center gap-2 font-bold text-base">
          <BellRing class="w-5 h-5 text-amber-500" />
          Notificaciones Push (PWA)
        </div>
        <button
          type="button"
          :disabled="!pushSupported || pushBusy"
          class="px-4 py-2 rounded-xl text-xs font-bold transition disabled:opacity-50"
          :class="prefsStore.prefs.push_habilitado ? 'bg-rose-600 hover:bg-rose-700 text-white' : 'bg-emerald-600 hover:bg-emerald-700 text-white'"
          @click="toggleWebPush"
        >
          {{ pushBusy ? 'Configurando...' : prefsStore.prefs.push_habilitado ? 'Desactivar Push' : 'Activar Push en este dispositivo' }}
        </button>
      </div>
      <p v-if="!pushSupported" class="text-xs text-amber-500">
        Tu navegador actual no soporta Service Worker Push API.
      </p>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        <label
          v-for="(label, key) in pushEventLabels"
          :key="key"
          class="flex items-center gap-2.5 p-3 rounded-xl border border-slate-200 dark:border-slate-800 text-xs font-medium cursor-pointer"
        >
          <input v-model="prefsStore.prefs.push_eventos[key]" type="checkbox" class="rounded" />
          <span>{{ label }}</span>
        </label>
      </div>

      <div class="flex justify-end pt-2">
        <button
          type="button"
          :disabled="saving"
          class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-bold disabled:opacity-50"
          @click="savePreferences"
        >
          <Save class="w-4 h-4" />
          {{ saving ? 'Guardando...' : 'Guardar Preferencias Personales' }}
        </button>
      </div>
    </div>

    <!-- Configuraciones Globales del Sistema (solo super_admin) -->
    <div v-if="can('settings:system_manage')" class="rounded-2xl border border-purple-500/30 bg-white dark:bg-slate-900 p-6 shadow-sm space-y-4">
      <div class="flex items-center gap-2 font-bold text-base">
        <ServerCog class="w-5 h-5 text-purple-500" />
        Configuración Institucional del Sistema (Administrador General)
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div>
          <label class="block text-xs font-semibold mb-1">Nombre del Sistema</label>
          <input v-model="instSettings.nombre" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
        </div>
        <div>
          <label class="block text-xs font-semibold mb-1">Unidad Principal</label>
          <input v-model="instSettings.unidad" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
        </div>
        <div>
          <label class="block text-xs font-semibold mb-1">Zona Horaria</label>
          <input v-model="instSettings.zona_horaria" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
        </div>
        <div>
          <label class="block text-xs font-semibold mb-1">Umbral Crítico Operatividad (%)</label>
          <input v-model.number="thresholds.critico" type="number" min="10" max="95" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
        </div>
        <div>
          <label class="block text-xs font-semibold mb-1">Umbral Advertencia (%)</label>
          <input v-model.number="thresholds.advertencia" type="number" min="10" max="98" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
        </div>
        <div>
          <label class="block text-xs font-semibold mb-1">Umbral Óptimo (%)</label>
          <input v-model.number="thresholds.optimo" type="number" min="10" max="100" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
        </div>
      </div>
      <div class="flex justify-end">
        <button
          type="button"
          :disabled="saving"
          class="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-purple-600 hover:bg-purple-700 text-white text-sm font-bold disabled:opacity-50"
          @click="saveSystemSettings"
        >
          <Save class="w-4 h-4" />
          Guardar Configuración del Sistema
        </button>
      </div>
    </div>
  </div>
</template>

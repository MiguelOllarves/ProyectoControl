<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { RefreshCw, Search, Sliders } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useNotificationsStore } from '@/stores/notifications'
import { usePreferencesStore } from '@/stores/preferences'
import { usePermissions } from '@/composables/usePermissions'
import type { AuditActivity } from '@/types'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'
import ActivityFeed from '@/components/activities/ActivityFeed.vue'

const notif = useNotificationsStore()
const prefs = usePreferencesStore()
const { can } = usePermissions()

const items = ref<AuditActivity[]>([])
const loading = ref(true)
const savingConfig = ref(false)
const showConfig = ref(false)

const filters = reactive({
  search: '',
  modulo: '',
  severidad: '',
  solo_mias: false,
})

const auditConfig = reactive({
  habilitada: true,
  dias_retencion: 180,
  eventos_activos: [] as string[],
})

const allModules = [
  { key: 'auth', label: 'Autenticación y Sesiones' },
  { key: 'personal_crud', label: 'CRUD de Personal' },
  { key: 'pase_lista', label: 'Pase de Lista' },
  { key: 'bulk_import', label: 'Importación Masiva' },
  { key: 'estatus_crud', label: 'Gestión de Estatus' },
  { key: 'dependencia_crud', label: 'Gestión de Dependencias' },
  { key: 'automation_run', label: 'Ejecución Automatizaciones' },
  { key: 'profile_update', label: 'Cambios de Perfil' },
  { key: 'settings_update', label: 'Ajustes del Sistema' },
]

async function fetchActivities() {
  loading.value = true
  try {
    const params: Record<string, unknown> = {
      limit: prefs.prefs.actividades_por_pagina || 25,
      solo_mias: filters.solo_mias,
    }
    if (filters.search) params.search = filters.search
    if (filters.modulo) params.modulo = filters.modulo
    if (filters.severidad) params.severidad = filters.severidad

    const { data } = await api.get<AuditActivity[]>('/activities', { params })
    items.value = data
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    loading.value = false
  }
}

async function fetchAuditConfig() {
  try {
    const { data } = await api.get('/activities/config')
    auditConfig.habilitada = Boolean(data.habilitada)
    auditConfig.dias_retencion = Number(data.dias_retencion || 180)
    auditConfig.eventos_activos = Array.isArray(data.eventos_activos) ? data.eventos_activos : []
  } catch {
    // defaults
  }
}

function toggleModuleEvent(key: string) {
  if (auditConfig.eventos_activos.includes(key)) {
    auditConfig.eventos_activos = auditConfig.eventos_activos.filter((e) => e !== key)
  } else {
    auditConfig.eventos_activos = [...auditConfig.eventos_activos, key]
  }
}

async function saveAuditConfig() {
  if (auditConfig.eventos_activos.length === 0) {
    notif.pushToast('Selecciona al menos un módulo para auditar', 'error')
    return
  }
  savingConfig.value = true
  try {
    await api.put('/activities/config', auditConfig)
    notif.pushToast('Configuración de actividades guardada', 'success')
    showConfig.value = false
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    savingConfig.value = false
  }
}

onMounted(async () => {
  await Promise.all([fetchActivities(), fetchAuditConfig()])
})
</script>

<template>
  <div class="space-y-5">
    <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-wrap items-center gap-2 flex-1">
        <div class="relative flex-1 min-w-[200px] max-w-xs">
          <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            v-model="filters.search"
            type="text"
            placeholder="Filtrar actividades..."
            class="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs"
            @keyup.enter="fetchActivities"
          />
        </div>
        <select v-model="filters.modulo" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" @change="fetchActivities">
          <option value="">Todos los módulos</option>
          <option v-for="m in allModules" :key="m.key" :value="m.key">{{ m.label }}</option>
        </select>
        <select v-model="filters.severidad" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" @change="fetchActivities">
          <option value="">Todas las severidades</option>
          <option value="info">Info</option>
          <option value="warning">Advertencia</option>
          <option value="critical">Crítica</option>
        </select>
        <label class="inline-flex items-center gap-1.5 text-xs font-medium cursor-pointer px-2">
          <input v-model="filters.solo_mias" type="checkbox" class="rounded" @change="fetchActivities" />
          Solo mis actividades
        </label>
      </div>

      <div class="flex items-center gap-2">
        <button
          v-if="can('activities:configure')"
          type="button"
          class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800"
          @click="showConfig = !showConfig"
        >
          <Sliders class="w-4 h-4" /> Configurar Auditoría
        </button>
        <button
          type="button"
          class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold"
          @click="fetchActivities"
        >
          <RefreshCw class="w-4 h-4" :class="loading ? 'animate-spin' : ''" /> Actualizar
        </button>
      </div>
    </div>

    <!-- Panel configurable de actividades -->
    <div v-if="showConfig && can('activities:configure')" class="rounded-2xl border border-emerald-500/30 bg-white dark:bg-slate-900 p-5 shadow-sm space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 class="font-bold text-sm">Configuración del Registro de Actividades</h3>
          <p class="text-xs text-slate-500">Elige qué módulos auditar y cuántos días conservar el historial.</p>
        </div>
        <label class="inline-flex items-center gap-2 text-xs font-semibold">
          <input v-model="auditConfig.habilitada" type="checkbox" class="rounded" />
          Auditoría global habilitada
        </label>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
        <label
          v-for="m in allModules"
          :key="m.key"
          class="flex items-center gap-2 p-2.5 rounded-xl border border-slate-200 dark:border-slate-800 text-xs cursor-pointer"
        >
          <input
            type="checkbox"
            :checked="auditConfig.eventos_activos.includes(m.key)"
            class="rounded"
            @change="toggleModuleEvent(m.key)"
          />
          <span>{{ m.label }}</span>
        </label>
      </div>

      <div class="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100 dark:border-slate-800">
        <label class="flex items-center gap-2 text-xs font-semibold">
          Retención (días):
          <input v-model.number="auditConfig.dias_retencion" type="number" min="7" max="3650" class="w-24 px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800" />
        </label>
        <button
          type="button"
          :disabled="savingConfig"
          class="px-4 py-2 rounded-xl bg-emerald-600 text-white text-xs font-bold"
          @click="saveAuditConfig"
        >
          {{ savingConfig ? 'Guardando...' : 'Guardar Configuración' }}
        </button>
      </div>
    </div>

    <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
      <SkeletonLoader v-if="loading" variant="feed" :rows="6" />
      <ActivityFeed v-else :items="items" />
    </div>
  </div>
</template>

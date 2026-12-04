import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
import { api } from '@/services/api'
import type { UserPreferences } from '@/types'

const DEFAULT_PREFS: UserPreferences = {
  tema: 'dark',
  idioma: 'es-VE',
  formato_fecha: 'DD/MM/YYYY',
  densidad_tabla: 'comfortable',
  dashboard_3d_activo: true,
  widgets_visibles: {
    kpis: true,
    chart3d_matrix: true,
    chart3d_seniority: true,
    chart_trends: true,
    advanced_stats: true,
    alerts: true,
    recent_activity: true,
    status_cards: true,
  },
  push_habilitado: false,
  push_eventos: {
    permisos_vencidos: true,
    proximos_vencer: true,
    baja_disponibilidad: true,
    cambios_estatus: false,
    parte_diario: true,
    seguridad: true,
  },
  sonido_alertas: true,
  actividades_por_pagina: 25,
}

export const usePreferencesStore = defineStore('preferences', () => {
  const savedRaw = localStorage.getItem('pn_user_prefs')
  const prefs = ref<UserPreferences>(savedRaw ? { ...DEFAULT_PREFS, ...JSON.parse(savedRaw) } : { ...DEFAULT_PREFS })
  const loading = ref(false)
  const isDark = ref(true)

  function applyTheme(theme: UserPreferences['tema']) {
    const prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches
    const shouldDark = theme === 'dark' || (theme === 'system' && prefersDark)
    isDark.value = shouldDark
    document.documentElement.classList.toggle('dark', shouldDark)
    const metaTheme = document.querySelector('meta[name="theme-color"]')
    if (metaTheme) metaTheme.setAttribute('content', shouldDark ? '#0f172a' : '#f8fafc')
  }

  watch(
    () => prefs.value.tema,
    (t) => applyTheme(t),
    { immediate: true },
  )

  async function loadPreferences() {
    loading.value = true
    try {
      const { data } = await api.get<UserPreferences>('/settings/preferences')
      prefs.value = { ...DEFAULT_PREFS, ...data }
      localStorage.setItem('pn_user_prefs', JSON.stringify(prefs.value))
      applyTheme(prefs.value.tema)
    } finally {
      loading.value = false
    }
  }

  async function savePreferences(partial: Partial<UserPreferences>) {
    loading.value = true
    try {
      const { data } = await api.put<UserPreferences>('/settings/preferences', partial)
      prefs.value = { ...DEFAULT_PREFS, ...data }
      localStorage.setItem('pn_user_prefs', JSON.stringify(prefs.value))
      applyTheme(prefs.value.tema)
      return prefs.value
    } finally {
      loading.value = false
    }
  }

  function toggleTheme() {
    const next = isDark.value ? 'light' : 'dark'
    prefs.value.tema = next
    localStorage.setItem('pn_user_prefs', JSON.stringify(prefs.value))
    applyTheme(next)
    api.put('/settings/preferences', { tema: next }).catch(() => {})
  }

  return {
    prefs,
    loading,
    isDark,
    applyTheme,
    loadPreferences,
    savePreferences,
    toggleTheme,
  }
})

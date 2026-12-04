import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'
import type { DashboardAnalytics } from '@/types'

export const useDashboardStore = defineStore('dashboard', () => {
  const analytics = ref<DashboardAnalytics | null>(null)
  const loading = ref(false)
  const filters = ref<{
    dependencia_id: string
    categoria: string
    estatus: string
    days: number
  }>({
    dependencia_id: '',
    categoria: '',
    estatus: '',
    days: 14,
  })

  async function fetchAnalytics() {
    loading.value = true
    try {
      const params: Record<string, string | number> = { days: filters.value.days }
      if (filters.value.dependencia_id) params.dependencia_id = filters.value.dependencia_id
      if (filters.value.categoria) params.categoria = filters.value.categoria
      if (filters.value.estatus) params.estatus = filters.value.estatus
      const { data } = await api.get<DashboardAnalytics>('/dashboard/analytics', { params })
      analytics.value = data
      return data
    } finally {
      loading.value = false
    }
  }

  function resetFilters() {
    filters.value = { dependencia_id: '', categoria: '', estatus: '', days: 14 }
  }

  return {
    analytics,
    loading,
    filters,
    fetchAnalytics,
    resetFilters,
  }
})

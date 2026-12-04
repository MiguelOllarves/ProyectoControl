import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'
import type { Dependencia, EstatusItem, PersonalRecord } from '@/types'

export const usePersonalStore = defineStore('personal', () => {
  const personal = ref<PersonalRecord[]>([])
  const estatusList = ref<EstatusItem[]>([])
  const dependencias = ref<Dependencia[]>([])
  const loading = ref(false)
  const loadingCatalogs = ref(false)

  async function loadCatalogs() {
    loadingCatalogs.value = true
    try {
      const [estRes, depRes] = await Promise.all([
        api.get<EstatusItem[]>('/estatus'),
        api.get<Dependencia[]>('/dependencias'),
      ])
      estatusList.value = estRes.data
      dependencias.value = depRes.data
    } finally {
      loadingCatalogs.value = false
    }
  }

  async function loadPersonal(params?: {
    search?: string
    dependencia_id?: string
    categoria?: string
    estatus?: string
    solo_vencidos?: boolean
  }) {
    loading.value = true
    try {
      const { data } = await api.get<PersonalRecord[]>('/personal', { params })
      personal.value = data
      return data
    } finally {
      loading.value = false
    }
  }

  async function createPersonal(payload: Record<string, unknown>) {
    const { data } = await api.post<PersonalRecord>('/personal', payload)
    personal.value.push(data)
    return data
  }

  async function updatePersonal(id: string, payload: Record<string, unknown>) {
    const { data } = await api.put<PersonalRecord>(`/personal/${id}`, payload)
    const idx = personal.value.findIndex((p) => p.id === id)
    if (idx !== -1) personal.value[idx] = data
    return data
  }

  async function deletePersonal(id: string) {
    await api.delete(`/personal/${id}`)
    personal.value = personal.value.filter((p) => p.id !== id)
  }

  function getEstatusStyle(nombre: string) {
    const found = estatusList.value.find((e) => e.nombre === nombre)
    if (found) {
      return {
        bg: found.color_bg,
        border: found.color_border,
        text: found.color_text,
        dot: found.color_dot,
      }
    }
    return { bg: '#f1f5f9', border: '#64748b', text: '#334155', dot: '#64748b' }
  }

  return {
    personal,
    estatusList,
    dependencias,
    loading,
    loadingCatalogs,
    loadCatalogs,
    loadPersonal,
    createPersonal,
    updatePersonal,
    deletePersonal,
    getEstatusStyle,
  }
})

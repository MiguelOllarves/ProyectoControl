import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'
import type {
  Cargo,
  Departamento,
  Dependencia,
  Direccion,
  EstatusItem,
  PaginatedResponse,
  PersonalRecord,
} from '@/types'

export const usePersonalStore = defineStore('personal', () => {
  const personal = ref<PersonalRecord[]>([])
  const paginatedMeta = ref({ total: 0, page: 1, page_size: 20, total_pages: 1 })
  const estatusList = ref<EstatusItem[]>([])
  const dependencias = ref<Dependencia[]>([])
  const direccion = ref<Direccion | null>(null)
  const departamentos = ref<Departamento[]>([])
  const cargos = ref<Cargo[]>([])
  const loading = ref(false)
  const loadingCatalogs = ref(false)

  async function loadCatalogs() {
    loadingCatalogs.value = true
    try {
      const [estRes, depRes, dirRes, dptoRes, cargoRes] = await Promise.all([
        api.get<EstatusItem[]>('/estatus'),
        api.get<Dependencia[]>('/dependencias'),
        api.get<Direccion>('/organizacion/direccion').catch(() => ({ data: null })),
        api.get<PaginatedResponse<Departamento>>('/organizacion/departamentos', { params: { page_size: 200 } }).catch(() => ({ data: { items: [] } })),
        api.get<PaginatedResponse<Cargo>>('/organizacion/cargos', { params: { page_size: 200 } }).catch(() => ({ data: { items: [] } })),
      ])
      estatusList.value = estRes.data
      dependencias.value = depRes.data
      if (dirRes.data) direccion.value = dirRes.data
      departamentos.value = dptoRes.data.items || []
      cargos.value = cargoRes.data.items || []
    } finally {
      loadingCatalogs.value = false
    }
  }

  async function loadPersonal(params?: {
    search?: string
    dependencia_id?: string
    departamento_id?: string
    cargo_id?: string
    tipo_personal?: string
    categoria?: string
    grado?: string
    estatus?: string
    solo_vencidos?: boolean
    cumpleanos_mes?: number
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

  async function loadPersonalPaginated(params: {
    search?: string
    dependencia_id?: string
    departamento_id?: string
    cargo_id?: string
    tipo_personal?: string
    categoria?: string
    grado?: string
    estatus?: string
    solo_vencidos?: boolean
    cumpleanos_mes?: number
    page?: number
    page_size?: number
  }) {
    loading.value = true
    try {
      const cleanParams: Record<string, unknown> = {}
      for (const [k, v] of Object.entries(params)) {
        if (v !== '' && v !== undefined && v !== null) cleanParams[k] = v
      }
      const { data } = await api.get<PaginatedResponse<PersonalRecord>>('/personal/paginated', { params: cleanParams })
      personal.value = data.items
      paginatedMeta.value = {
        total: data.total,
        page: data.page,
        page_size: data.page_size,
        total_pages: data.total_pages,
      }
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
    paginatedMeta,
    estatusList,
    dependencias,
    direccion,
    departamentos,
    cargos,
    loading,
    loadingCatalogs,
    loadCatalogs,
    loadPersonal,
    loadPersonalPaginated,
    createPersonal,
    updatePersonal,
    deletePersonal,
    getEstatusStyle,
  }
})

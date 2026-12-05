<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import {
  CalendarDays,
  Lock,
  Pencil,
  Plus,
  Printer,
  Save,
  Search,
  Settings2,
  Shuffle,
  Trash2,
  X,
} from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { usePersonalStore } from '@/stores/personal'
import { useNotificationsStore } from '@/stores/notifications'
import { usePermissions } from '@/composables/usePermissions'
import { MESES_ES } from '@/utils/validators'
import { printRolGuardiaPDF } from '@/utils/officialDocsPdf'
import type { PaginatedResponse, PuestoServicio, RolGuardiaResponse } from '@/types'
import PaginationBar from '@/components/common/PaginationBar.vue'
import ConfirmModal from '@/components/common/ConfirmModal.vue'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'

const store = usePersonalStore()
const notif = useNotificationsStore()
const { can } = usePermissions()

const activeTab = ref<'matriz' | 'puestos'>('matriz')
const loading = ref(false)
const saving = ref(false)

// ---------------- PUESTOS DE SERVICIO ----------------
const allPuestos = ref<PuestoServicio[]>([])
const puestosPage = ref<PuestoServicio[]>([])
const puestoMeta = reactive({ page: 1, page_size: 15, total: 0, total_pages: 1, search: '', tipo_turno: '' })
const puestoModal = ref(false)
const editingPuesto = ref<PuestoServicio | null>(null)
const deletingPuesto = ref<PuestoServicio | null>(null)
const puestoForm = reactive({
  nombre: '',
  tipo_turno: 'diurno' as 'diurno' | 'nocturno',
  area_agrupacion: 'Servicio Diurno',
  sub_turno: '',
  consignas: '1. El relevo del servicio se efectuará a las 09:00 Hrs.\n2. Mantener estricto control de novedades y plan de defensa inmediata.',
  orden: 10,
})

async function loadPuestos() {
  const [allRes, pageRes] = await Promise.all([
    api.get<PaginatedResponse<PuestoServicio>>('/guardias/puestos', { params: { page_size: 200 } }),
    api.get<PaginatedResponse<PuestoServicio>>('/guardias/puestos', {
      params: {
        search: puestoMeta.search || undefined,
        tipo_turno: puestoMeta.tipo_turno || undefined,
        page: puestoMeta.page,
        page_size: puestoMeta.page_size,
      },
    }),
  ])
  allPuestos.value = allRes.data.items
  puestosPage.value = pageRes.data.items
  puestoMeta.total = pageRes.data.total
  puestoMeta.total_pages = pageRes.data.total_pages
  if (!selectedPuestoId.value && allPuestos.value.length) {
    selectedPuestoId.value = allPuestos.value[0].id
  }
}

function openPuestoModal(p?: PuestoServicio) {
  editingPuesto.value = p || null
  puestoForm.nombre = p?.nombre || ''
  puestoForm.tipo_turno = p?.tipo_turno || 'diurno'
  puestoForm.area_agrupacion = p?.area_agrupacion || 'Servicio Diurno'
  puestoForm.sub_turno = p?.sub_turno || ''
  puestoForm.consignas = p?.consignas || ''
  puestoForm.orden = p?.orden ?? 10
  puestoModal.value = true
}

async function savePuesto() {
  saving.value = true
  try {
    const payload = {
      nombre: puestoForm.nombre,
      tipo_turno: puestoForm.tipo_turno,
      area_agrupacion: puestoForm.area_agrupacion,
      sub_turno: puestoForm.sub_turno || null,
      consignas: puestoForm.consignas || null,
      orden: Number(puestoForm.orden),
    }
    if (editingPuesto.value) {
      await api.put(`/guardias/puestos/${editingPuesto.value.id}`, payload)
      notif.pushToast('Puesto de servicio actualizado', 'success')
    } else {
      await api.post('/guardias/puestos', payload)
      notif.pushToast('Puesto de servicio creado', 'success')
    }
    puestoModal.value = false
    await loadPuestos()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

async function confirmDeletePuesto() {
  if (!deletingPuesto.value) return
  saving.value = true
  try {
    await api.delete(`/guardias/puestos/${deletingPuesto.value.id}`)
    notif.pushToast('Puesto eliminado', 'warning')
    deletingPuesto.value = null
    await loadPuestos()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

// ---------------- MATRIZ MENSUAL DE GUARDIA ----------------
const now = new Date()
const selectedPuestoId = ref('')
const selectedMes = ref(now.getMonth() + 1)
const selectedAnio = ref(now.getFullYear())
const rowSearch = ref('')
const soloAsignados = ref(false)
const rolData = ref<RolGuardiaResponse | null>(null)
const togglingKey = ref('')

// Selección para auto-rotación equitativa
const selectedForRotate = ref<string[]>([])
const rotateModalOpen = ref(false)
const rotateClearFirst = ref(false)

const filteredFilas = computed(() => {
  if (!rolData.value) return []
  const q = rowSearch.value.trim().toLowerCase()
  return rolData.value.filas.filter((f) => {
    if (soloAsignados.value && f.total === 0) return false
    if (q && !f.apellidos_nombres.toLowerCase().includes(q) && !f.grado.toLowerCase().includes(q) && !f.cedula.includes(q)) {
      return false
    }
    return true
  })
})

async function loadMatrix() {
  if (!selectedPuestoId.value) {
    rolData.value = null
    return
  }
  loading.value = true
  try {
    const { data } = await api.get<RolGuardiaResponse>('/guardias/roles', {
      params: { puesto_id: selectedPuestoId.value, mes: selectedMes.value, anio: selectedAnio.value },
    })
    rolData.value = data
  } catch (err) {
    notif.pushToast(extractApiError(err, 'Error cargando matriz de guardia'), 'error')
  } finally {
    loading.value = false
  }
}

async function ensureRolExists(): Promise<string | null> {
  if (!rolData.value) return null
  if (rolData.value.rol.id) return rolData.value.rol.id
  const { data } = await api.post<{ id: string }>('/guardias/roles', {
    puesto_id: rolData.value.rol.puesto_id,
    mes: rolData.value.rol.mes,
    anio: rolData.value.rol.anio,
    titulo_personalizado: rolData.value.rol.titulo_personalizado || null,
    consignas: rolData.value.rol.consignas,
    elaborado_por: rolData.value.rol.elaborado_por,
    elaborado_cargo: rolData.value.rol.elaborado_cargo,
    revisado_por: rolData.value.rol.revisado_por,
    revisado_cargo: rolData.value.rol.revisado_cargo,
    vobo_por: rolData.value.rol.vobo_por,
    vobo_cargo: rolData.value.rol.vobo_cargo,
    estado: 'activo',
  })
  rolData.value.rol.id = data.id
  return data.id
}

async function saveRolMetadata() {
  if (!rolData.value) return
  saving.value = true
  try {
    const { data } = await api.post<{ id: string }>('/guardias/roles', {
      puesto_id: rolData.value.rol.puesto_id,
      mes: rolData.value.rol.mes,
      anio: rolData.value.rol.anio,
      titulo_personalizado: rolData.value.rol.titulo_personalizado || null,
      consignas: rolData.value.rol.consignas,
      elaborado_por: rolData.value.rol.elaborado_por,
      elaborado_cargo: rolData.value.rol.elaborado_cargo,
      revisado_por: rolData.value.rol.revisado_por,
      revisado_cargo: rolData.value.rol.revisado_cargo,
      vobo_por: rolData.value.rol.vobo_por,
      vobo_cargo: rolData.value.rol.vobo_cargo,
      estado: 'activo',
    })
    rolData.value.rol.id = data.id
    notif.pushToast('Consignas y firmas del rol guardadas', 'success')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

async function handleToggleCell(personalId: string, dia: number, blockedReason?: string) {
  if (!can('guardias:manage')) return
  if (blockedReason) {
    notif.pushToast(`Día bloqueado: ${blockedReason}`, 'warning')
    return
  }
  const key = `${personalId}:${dia}`
  if (togglingKey.value) return
  togglingKey.value = key
  try {
    const rolId = await ensureRolExists()
    if (!rolId) return
    await api.post(`/guardias/roles/${rolId}/toggle`, { personal_id: personalId, dia })
    await loadMatrix()
  } catch (err) {
    notif.pushToast(extractApiError(err, 'No se pudo asignar el día'), 'error')
  } finally {
    togglingKey.value = ''
  }
}

function openRotateModal() {
  if (!rolData.value) return
  const alreadyAssigned = rolData.value.filas.filter((f) => f.total > 0).map((f) => f.personal_id)
  selectedForRotate.value = alreadyAssigned.length ? alreadyAssigned : rolData.value.filas.slice(0, 8).map((f) => f.personal_id)
  rotateClearFirst.value = false
  rotateModalOpen.value = true
}

function toggleRotateMember(id: string) {
  const idx = selectedForRotate.value.indexOf(id)
  if (idx >= 0) selectedForRotate.value.splice(idx, 1)
  else selectedForRotate.value.push(id)
}

async function runAutoRotate() {
  if (!selectedForRotate.value.length) {
    notif.pushToast('Selecciona al menos un efectivo para rotar', 'warning')
    return
  }
  saving.value = true
  try {
    const rolId = await ensureRolExists()
    if (!rolId) return
    const { data } = await api.post<{ message: string }>(`/guardias/roles/${rolId}/auto-rotar`, {
      personal_ids: selectedForRotate.value,
      limpiar_existentes: rotateClearFirst.value,
    })
    notif.pushToast(data.message, 'success')
    rotateModalOpen.value = false
    await loadMatrix()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

watch(() => [selectedPuestoId.value, selectedMes.value, selectedAnio.value], () => {
  loadMatrix()
})

watch(() => [puestoMeta.search, puestoMeta.tipo_turno, puestoMeta.page_size], () => {
  puestoMeta.page = 1
  loadPuestos()
})

onMounted(async () => {
  await store.loadCatalogs()
  await loadPuestos()
  if (selectedPuestoId.value) await loadMatrix()
})
</script>

<template>
  <div class="space-y-4">
    <!-- Tabs -->
    <div class="flex flex-wrap items-center justify-between gap-2 p-1.5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
      <div class="flex gap-2">
        <button
          type="button"
          class="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition"
          :class="activeTab === 'matriz' ? 'bg-emerald-600 text-white shadow' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'"
          @click="activeTab = 'matriz'"
        >
          <CalendarDays class="w-4 h-4" /> Matriz Mensual de Servicio
        </button>
        <button
          type="button"
          class="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition"
          :class="activeTab === 'puestos' ? 'bg-emerald-600 text-white shadow' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'"
          @click="activeTab = 'puestos'"
        >
          <Settings2 class="w-4 h-4" /> Puestos de Servicio ({{ allPuestos.length }})
        </button>
      </div>
    </div>

    <!-- TAB 1: MATRIZ MENSUAL -->
    <template v-if="activeTab === 'matriz'">
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm space-y-3">
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5 items-end">
          <div class="lg:col-span-2">
            <label class="block text-[11px] font-semibold text-slate-500 mb-1">Puesto de Servicio</label>
            <select v-model="selectedPuestoId" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs font-semibold">
              <option v-if="!allPuestos.length" value="">Crea un puesto de servicio primero...</option>
              <option v-for="p in allPuestos" :key="p.id" :value="p.id">
                [{{ p.tipo_turno.toUpperCase() }}] {{ p.nombre }} — {{ p.area_agrupacion }}
              </option>
            </select>
          </div>
          <div>
            <label class="block text-[11px] font-semibold text-slate-500 mb-1">Mes</label>
            <select v-model.number="selectedMes" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs font-semibold">
              <option v-for="(m, i) in MESES_ES" :key="m" :value="i + 1">{{ m }}</option>
            </select>
          </div>
          <div>
            <label class="block text-[11px] font-semibold text-slate-500 mb-1">Año</label>
            <input v-model.number="selectedAnio" type="number" min="2020" max="2100" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs font-semibold" />
          </div>
          <div class="flex flex-wrap gap-1.5">
            <button
              v-if="can('guardias:manage') && rolData"
              type="button"
              class="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-bold"
              @click="openRotateModal"
            >
              <Shuffle class="w-3.5 h-3.5" /> Auto-Rotar
            </button>
            <button
              v-if="rolData"
              type="button"
              class="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold"
              @click="printRolGuardiaPDF(rolData, store.direccion, soloAsignados)"
            >
              <Printer class="w-3.5 h-3.5" /> PDF Oficial
            </button>
          </div>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-xs">
          <div class="flex items-center gap-3">
            <div class="relative w-56">
              <Search class="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
              <input v-model="rowSearch" type="text" placeholder="Filtrar personal en matriz..." class="w-full pl-8 pr-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
            </div>
            <label class="flex items-center gap-1.5 cursor-pointer font-medium">
              <input v-model="soloAsignados" type="checkbox" class="rounded text-emerald-600" /> Solo con guardias asignadas
            </label>
          </div>
          <div class="flex items-center gap-3 text-[11px] text-slate-500">
            <span class="inline-flex items-center gap-1"><span class="px-1.5 py-0.5 rounded bg-emerald-600 text-white font-bold text-[10px]">X</span> Asignado</span>
            <span class="inline-flex items-center gap-1"><span class="px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-500 font-bold text-[10px]"><Lock class="w-2.5 h-2.5 inline" /></span> Bloqueado (Permiso/Reposo/Curso)</span>
            <span><strong>DS:</strong> Lun–Vie · <strong>FS:</strong> Sáb–Dom</span>
          </div>
        </div>
      </div>

      <SkeletonLoader v-if="loading" variant="table" :rows="8" />

      <div v-else-if="rolData" class="space-y-4">
        <!-- Tabla Matriz Interactiva -->
        <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
          <div class="overflow-x-auto">
            <table class="w-full text-[11px] border-collapse">
              <thead>
                <tr class="bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200">
                  <th rowspan="2" class="border border-slate-200 dark:border-slate-700 px-2 py-1.5 text-center w-8">N°</th>
                  <th rowspan="2" class="border border-slate-200 dark:border-slate-700 px-2 py-1.5 text-center w-14">GRADO</th>
                  <th rowspan="2" class="border border-slate-200 dark:border-slate-700 px-2.5 py-1.5 text-left min-w-[180px] sticky left-0 bg-slate-100 dark:bg-slate-800 z-10">NOMBRES Y APELLIDOS</th>
                  <th
                    v-for="d in rolData.dias_meta"
                    :key="`n-${d.dia}`"
                    class="border border-slate-200 dark:border-slate-700 px-1 py-1 text-center w-7 font-mono"
                    :class="d.es_fin_semana ? 'bg-amber-500/15 text-amber-700 dark:text-amber-300' : ''"
                  >
                    {{ String(d.dia).padStart(2, '0') }}
                  </th>
                  <th rowspan="2" class="border border-slate-200 dark:border-slate-700 px-2 py-1 text-center bg-emerald-500/10">DS</th>
                  <th rowspan="2" class="border border-slate-200 dark:border-slate-700 px-2 py-1 text-center bg-amber-500/15">FS</th>
                </tr>
                <tr class="bg-slate-50 dark:bg-slate-800/70 text-[10px]">
                  <th
                    v-for="d in rolData.dias_meta"
                    :key="`l-${d.dia}`"
                    class="border border-slate-200 dark:border-slate-700 px-1 py-0.5 text-center font-bold"
                    :class="d.es_fin_semana ? 'bg-amber-500/15 text-amber-700 dark:text-amber-300' : 'text-slate-500'"
                  >
                    {{ d.letra }}
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="!filteredFilas.length">
                  <td :colspan="rolData.dias_meta.length + 5" class="py-8 text-center text-slate-400">
                    No hay efectivos para mostrar en la matriz.
                  </td>
                </tr>
                <tr v-for="(f, idx) in filteredFilas" :key="f.personal_id" class="hover:bg-slate-50 dark:hover:bg-slate-800/30">
                  <td class="border border-slate-200 dark:border-slate-800 px-1.5 py-1 text-center font-mono text-slate-400">{{ String(idx + 1).padStart(2, '0') }}</td>
                  <td class="border border-slate-200 dark:border-slate-800 px-1.5 py-1 text-center font-bold">{{ f.grado }}</td>
                  <td class="border border-slate-200 dark:border-slate-800 px-2 py-1 font-medium whitespace-nowrap sticky left-0 bg-white dark:bg-slate-900 z-10">
                    {{ f.apellidos_nombres }}
                  </td>
                  <td
                    v-for="d in rolData.dias_meta"
                    :key="`${f.personal_id}-${d.dia}`"
                    class="border border-slate-200 dark:border-slate-800 p-0 text-center"
                    :class="d.es_fin_semana ? 'bg-amber-500/5' : ''"
                  >
                    <button
                      type="button"
                      :title="f.bloqueos[d.dia] ? `Bloqueado: ${f.bloqueos[d.dia]}` : `Día ${d.dia} (${d.letra})`"
                      class="w-full h-7 flex items-center justify-center font-extrabold transition"
                      :class="
                        f.bloqueos[d.dia]
                          ? 'bg-rose-500/15 text-rose-500 cursor-not-allowed'
                          : f.dias.includes(d.dia)
                            ? 'bg-emerald-600 text-white hover:bg-emerald-700'
                            : 'hover:bg-emerald-500/15 text-transparent hover:text-emerald-600/50'
                      "
                      @click="handleToggleCell(f.personal_id, d.dia, f.bloqueos[d.dia])"
                    >
                      <Lock v-if="f.bloqueos[d.dia]" class="w-3 h-3" />
                      <span v-else-if="f.dias.includes(d.dia)">X</span>
                      <span v-else>·</span>
                    </button>
                  </td>
                  <td class="border border-slate-200 dark:border-slate-800 px-2 py-1 text-center font-mono font-bold bg-emerald-500/5">{{ f.ds }}</td>
                  <td class="border border-slate-200 dark:border-slate-800 px-2 py-1 text-center font-mono font-bold bg-amber-500/10">{{ f.fs }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Bloque de Consignas y Firmas Tripartito -->
        <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm space-y-4">
          <div class="flex items-center justify-between">
            <h3 class="font-bold text-sm">Consignas del Servicio y Bloque de Firmas Tripartito</h3>
            <button
              v-if="can('guardias:manage')"
              type="button"
              :disabled="saving"
              class="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold"
              @click="saveRolMetadata"
            >
              <Save class="w-3.5 h-3.5" /> {{ saving ? 'Guardando...' : 'Guardar Consignas y Firmas' }}
            </button>
          </div>

          <textarea
            v-model="rolData.rol.consignas"
            rows="3"
            placeholder="Consignas / Instrucciones del servicio (horarios de relevo, revistas, armamento, plan de defensa)..."
            class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs"
          />

          <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div class="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 space-y-2">
              <p class="text-[11px] font-bold uppercase text-emerald-600">Elaborado por (Izquierda)</p>
              <input v-model="rolData.rol.elaborado_por" placeholder="Grado y Nombre" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs" />
              <input v-model="rolData.rol.elaborado_cargo" placeholder="Jefe del GT de Personal" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs" />
            </div>
            <div class="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 space-y-2">
              <p class="text-[11px] font-bold uppercase text-sky-600">Revisado por (Centro)</p>
              <input v-model="rolData.rol.revisado_por" placeholder="Grado y Nombre" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs" />
              <input v-model="rolData.rol.revisado_cargo" placeholder="Sub-director" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs" />
            </div>
            <div class="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 space-y-2">
              <p class="text-[11px] font-bold uppercase text-amber-600">Vo.Bo (Derecha)</p>
              <input v-model="rolData.rol.vobo_por" placeholder="Grado y Nombre" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs" />
              <input v-model="rolData.rol.vobo_cargo" placeholder="Director" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs" />
            </div>
          </div>
        </div>
      </div>

      <div v-else class="rounded-2xl border border-dashed border-slate-300 dark:border-slate-700 p-10 text-center space-y-2">
        <p class="text-sm font-semibold text-slate-500">Aún no hay puestos de servicio configurados en esta Dirección.</p>
        <button type="button" class="px-4 py-2 rounded-xl bg-emerald-600 text-white text-xs font-bold" @click="activeTab = 'puestos'; openPuestoModal()">
          Crear Primer Puesto de Servicio
        </button>
      </div>
    </template>

    <!-- TAB 2: PUESTOS DE SERVICIO (CRUD PAGINADO) -->
    <template v-else>
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap gap-2 flex-1">
          <div class="relative min-w-[200px] flex-1 max-w-xs">
            <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input v-model="puestoMeta.search" type="text" placeholder="Buscar puesto o área..." class="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
          </div>
          <select v-model="puestoMeta.tipo_turno" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
            <option value="">Todos los turnos</option>
            <option value="diurno">Diurno (Orden del Día - Secc. B)</option>
            <option value="nocturno">Nocturno (Orden del Día - Secc. C)</option>
          </select>
        </div>
        <button
          v-if="can('guardias:manage')"
          type="button"
          class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold"
          @click="openPuestoModal()"
        >
          <Plus class="w-4 h-4" /> Nuevo Puesto
        </button>
      </div>

      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs sm:text-sm">
            <thead class="bg-slate-100 dark:bg-slate-800/90 text-[11px] uppercase text-slate-600 dark:text-slate-300">
              <tr>
                <th class="px-4 py-3">Puesto de Servicio</th>
                <th class="px-4 py-3">Turno</th>
                <th class="px-4 py-3">Área Agrupación / Sub-Turno</th>
                <th class="px-4 py-3 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 dark:divide-slate-800/70">
              <tr v-for="p in puestosPage" :key="p.id" class="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                <td class="px-4 py-2.5 font-semibold">{{ p.nombre }}</td>
                <td class="px-4 py-2.5">
                  <span class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase" :class="p.tipo_turno === 'diurno' ? 'bg-amber-500/15 text-amber-600' : 'bg-indigo-500/15 text-indigo-500'">
                    {{ p.tipo_turno }}
                  </span>
                </td>
                <td class="px-4 py-2.5 text-xs text-slate-500">{{ p.area_agrupacion }} <span v-if="p.sub_turno">· {{ p.sub_turno }}</span></td>
                <td class="px-4 py-2.5 text-right whitespace-nowrap">
                  <button v-if="can('guardias:manage')" type="button" class="p-1.5 rounded-lg text-sky-500 hover:bg-sky-500/10 mr-1" @click="openPuestoModal(p)"><Pencil class="w-4 h-4" /></button>
                  <button v-if="can('guardias:manage')" type="button" class="p-1.5 rounded-lg text-rose-500 hover:bg-rose-500/10" @click="deletingPuesto = p"><Trash2 class="w-4 h-4" /></button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <PaginationBar
          :page="puestoMeta.page"
          :total-pages="puestoMeta.total_pages"
          :total="puestoMeta.total"
          :page-size="puestoMeta.page_size"
          @update:page="(p) => { puestoMeta.page = p; loadPuestos() }"
          @update:page-size="(s) => { puestoMeta.page_size = s }"
        />
      </div>
    </template>

    <!-- Modal Puesto -->
    <Teleport to="body">
      <div v-if="puestoModal" class="fixed inset-0 z-[105] bg-slate-950/65 backdrop-blur-sm flex items-center justify-center p-4" @click.self="puestoModal = false">
        <div class="w-full max-w-lg rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
          <div class="flex items-center justify-between"><h3 class="font-bold">{{ editingPuesto ? 'Editar Puesto de Servicio' : 'Nuevo Puesto de Servicio' }}</h3><button type="button" @click="puestoModal = false"><X class="w-5 h-5" /></button></div>
          <form class="grid grid-cols-2 gap-3" @submit.prevent="savePuesto">
            <div class="col-span-2"><label class="block text-xs font-semibold mb-1">Nombre del Puesto *</label><input v-model="puestoForm.nombre" required placeholder="Ej. Oficial de Día, Supervisor Área de Servidores" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
            <div>
              <label class="block text-xs font-semibold mb-1">Tipo de Turno *</label>
              <select v-model="puestoForm.tipo_turno" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
                <option value="diurno">Diurno (Orden del Día - Secc. B)</option>
                <option value="nocturno">Nocturno (Orden del Día - Secc. C)</option>
              </select>
            </div>
            <div><label class="block text-xs font-semibold mb-1">Orden</label><input v-model.number="puestoForm.orden" type="number" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
            <div><label class="block text-xs font-semibold mb-1">Área de Agrupación *</label><input v-model="puestoForm.area_agrupacion" required placeholder="Ej. Área de Servidores" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
            <div><label class="block text-xs font-semibold mb-1">Sub-Turno / Ronda</label><input v-model="puestoForm.sub_turno" placeholder="Ej. 1er. Turno ronda" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
            <div class="col-span-2"><label class="block text-xs font-semibold mb-1">Consignas predeterminadas</label><textarea v-model="puestoForm.consignas" rows="3" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" /></div>
            <div class="col-span-2 flex justify-end gap-2">
              <button type="button" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold" @click="puestoModal = false">Cancelar</button>
              <button type="submit" :disabled="saving" class="px-5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-bold">Guardar</button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>

    <!-- Modal Auto-Rotación Equitativa -->
    <Teleport to="body">
      <div v-if="rotateModalOpen && rolData" class="fixed inset-0 z-[105] bg-slate-950/65 backdrop-blur-sm flex items-center justify-center p-4" @click.self="rotateModalOpen = false">
        <div class="w-full max-w-xl max-h-[88vh] overflow-y-auto rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
          <div class="flex items-center justify-between">
            <div>
              <h3 class="font-bold">Rotación Equitativa Automática (DS / FS)</h3>
              <p class="text-xs text-slate-500">Distribuye los días del mes equilibrando semana y fines de semana, saltando permisos/reposos.</p>
            </div>
            <button type="button" @click="rotateModalOpen = false"><X class="w-5 h-5" /></button>
          </div>
          <label class="flex items-center gap-2 text-xs font-semibold">
            <input v-model="rotateClearFirst" type="checkbox" class="rounded text-emerald-600" /> Limpiar asignaciones previas de este mes antes de rotar
          </label>
          <div class="max-h-64 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800 border border-slate-200 dark:border-slate-800 rounded-xl">
            <label v-for="f in rolData.filas" :key="f.personal_id" class="flex items-center justify-between px-3 py-2 text-xs cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-800/50">
              <span class="flex items-center gap-2">
                <input type="checkbox" :checked="selectedForRotate.includes(f.personal_id)" @change="toggleRotateMember(f.personal_id)" />
                <strong>{{ f.grado }}</strong> {{ f.apellidos_nombres }}
              </span>
              <span class="text-[11px] text-slate-500">DS {{ f.ds }} · FS {{ f.fs }}</span>
            </label>
          </div>
          <div class="flex justify-end gap-2">
            <button type="button" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold" @click="rotateModalOpen = false">Cancelar</button>
            <button type="button" :disabled="saving" class="px-5 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-bold" @click="runAutoRotate">
              {{ saving ? 'Calculando...' : `Auto-Rotar (${selectedForRotate.length} efectivos)` }}
            </button>
          </div>
        </div>
      </div>
    </Teleport>

    <ConfirmModal :open="Boolean(deletingPuesto)" title="Eliminar Puesto" :message="`¿Eliminar el puesto ${deletingPuesto?.nombre}?`" danger :loading="saving" @cancel="deletingPuesto = null" @confirm="confirmDeletePuesto" />
  </div>
</template>

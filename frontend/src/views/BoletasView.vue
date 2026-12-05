<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { CheckCircle2, FileText, Plus, Printer, Search, Trash2, X, XCircle } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { usePersonalStore } from '@/stores/personal'
import { useNotificationsStore } from '@/stores/notifications'
import { usePermissions } from '@/composables/usePermissions'
import {
  ALL_GRADOS_WITH_CIVIL,
  boletaSchema,
  extractZodErrors,
  formatCedulaConPuntos,
  formatMilitaryDateTime,
  TIPOS_PERMISO,
} from '@/utils/validators'
import { printBoletaPermisoPDF } from '@/utils/officialDocsPdf'
import type { BoletaPermiso, CadenaMandoItem, PaginatedResponse, PersonalRecord } from '@/types'
import PaginationBar from '@/components/common/PaginationBar.vue'
import ConfirmModal from '@/components/common/ConfirmModal.vue'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'

const store = usePersonalStore()
const notif = useNotificationsStore()
const { can } = usePermissions()

const boletas = ref<BoletaPermiso[]>([])
const allPeople = ref<PersonalRecord[]>([])
const loading = ref(false)
const saving = ref(false)
const modalOpen = ref(false)
const deleting = ref<BoletaPermiso | null>(null)
const errors = ref<Record<string, string>>({})

const filters = reactive({
  search: '',
  tipo_permiso: '',
  estado: '',
  desde: '',
  hasta: '',
  page: 1,
  page_size: 15,
  total: 0,
  total_pages: 1,
})

const form = reactive({
  personal_id: '',
  tipo_permiso: 'EXTRAORDINARIO',
  fecha_inicio: '',
  fecha_fin: '',
  dias_solicitados: 3,
  total_dias_otorgados: 3,
  direccion_permiso: '',
  telefono_contacto: '',
  motivo: '',
  cadena_mando: [] as CadenaMandoItem[],
  decision_grado_nombre: '',
  decision_cargo: '',
  estado: 'aprobado' as 'pendiente' | 'aprobado' | 'rechazado' | 'anulado',
  sincronizar_estatus: true,
})

const previewDesdeMil = computed(() => formatMilitaryDateTime(form.fecha_inicio))
const previewHastaMil = computed(() => formatMilitaryDateTime(form.fecha_fin))

function defaultDateTime(offsetDays = 0, hour = '18:00'): string {
  const dt = new Date()
  dt.setDate(dt.getDate() + offsetDays)
  const y = dt.getFullYear()
  const m = String(dt.getMonth() + 1).padStart(2, '0')
  const d = String(dt.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}T${hour}`
}

async function fetchBoletas() {
  loading.value = true
  try {
    const { data } = await api.get<PaginatedResponse<BoletaPermiso>>('/boletas', {
      params: {
        search: filters.search.trim() || undefined,
        tipo_permiso: filters.tipo_permiso || undefined,
        estado: filters.estado || undefined,
        desde: filters.desde || undefined,
        hasta: filters.hasta || undefined,
        page: filters.page,
        page_size: filters.page_size,
      },
    })
    boletas.value = data.items
    filters.total = data.total
    filters.total_pages = data.total_pages
  } catch (err) {
    notif.pushToast(extractApiError(err, 'Error cargando boletas'), 'error')
  } finally {
    loading.value = false
  }
}

function buildDefaultChain(person?: PersonalRecord) {
  const dir = store.direccion
  const rows: CadenaMandoItem[] = []
  const depto = person?.departamento_id ? store.departamentos.find((d) => d.id === person.departamento_id) : null
  if (depto?.jefe_nombre) {
    rows.push({
      grado: depto.jefe_grado || '',
      nombres_apellidos: depto.jefe_nombre,
      cargo: `Jefe de ${depto.nombre}`,
      opinion: '',
    })
  } else if (dir?.jefe_personal_nombre) {
    rows.push({
      grado: dir.jefe_personal_grado || '',
      nombres_apellidos: dir.jefe_personal_nombre,
      cargo: dir.jefe_personal_cargo || 'Jefe del GT de Personal',
      opinion: '',
    })
  }
  if (dir?.subdirector_nombre) {
    rows.push({
      grado: dir.subdirector_grado || '',
      nombres_apellidos: dir.subdirector_nombre,
      cargo: dir.subdirector_cargo || `Subdirector de la ${dir.siglas}`,
      opinion: '',
    })
  }
  if (!rows.length) {
    rows.push({ grado: '', nombres_apellidos: '', cargo: 'Jefe de Departamento / GT', opinion: '' })
    rows.push({ grado: '', nombres_apellidos: '', cargo: 'Subdirector', opinion: '' })
  }
  return rows
}

function openNewModal() {
  errors.value = {}
  const first = allPeople.value[0]
  form.personal_id = first?.id || ''
  form.tipo_permiso = 'EXTRAORDINARIO'
  form.fecha_inicio = defaultDateTime(0, '18:00')
  form.fecha_fin = defaultDateTime(3, '18:00')
  form.dias_solicitados = 3
  form.total_dias_otorgados = 3
  form.direccion_permiso = first?.direccion_habitacion || ''
  form.telefono_contacto = first?.telefono || ''
  form.motivo = ''
  form.cadena_mando = buildDefaultChain(first)
  form.decision_grado_nombre = [store.direccion?.director_grado, store.direccion?.director_nombre].filter(Boolean).join(' ')
  form.decision_cargo = store.direccion?.director_cargo || `Director de la ${store.direccion?.nombre || 'Dirección'}`
  form.estado = 'aprobado'
  form.sincronizar_estatus = true
  modalOpen.value = true
}

function onPersonChange() {
  const person = allPeople.value.find((p) => p.id === form.personal_id)
  if (!person) return
  if (person.direccion_habitacion) form.direccion_permiso = person.direccion_habitacion
  if (person.telefono) form.telefono_contacto = person.telefono
  form.cadena_mando = buildDefaultChain(person)
}

watch(
  () => [form.fecha_inicio, form.fecha_fin],
  () => {
    if (!form.fecha_inicio || !form.fecha_fin) return
    const ms = new Date(form.fecha_fin).getTime() - new Date(form.fecha_inicio).getTime()
    if (!Number.isNaN(ms) && ms >= 0) {
      const days = Math.max(1, Math.round(ms / (1000 * 60 * 60 * 24)))
      form.dias_solicitados = days
      form.total_dias_otorgados = days
    }
  },
)

function addChainRow() {
  form.cadena_mando.push({ grado: '', nombres_apellidos: '', cargo: '', opinion: '' })
}

function removeChainRow(idx: number) {
  form.cadena_mando.splice(idx, 1)
}

async function submitBoleta() {
  errors.value = {}
  const parsed = boletaSchema.safeParse({
    ...form,
    dias_solicitados: Number(form.dias_solicitados),
    total_dias_otorgados: Number(form.total_dias_otorgados),
  })
  if (!parsed.success) {
    errors.value = extractZodErrors(parsed.error)
    return
  }

  saving.value = true
  try {
    const { data } = await api.post<BoletaPermiso>('/boletas', {
      ...parsed.data,
      cadena_mando: form.cadena_mando.filter((r) => r.nombres_apellidos.trim() || r.cargo.trim()),
    })
    notif.pushToast(`Boleta #${data.correlativo} emitida correctamente`, 'success')
    modalOpen.value = false
    await fetchBoletas()
  } catch (err) {
    notif.pushToast(extractApiError(err, 'No se pudo emitir la boleta'), 'error')
  } finally {
    saving.value = false
  }
}

async function updateEstado(boleta: BoletaPermiso, estado: 'aprobado' | 'anulado') {
  try {
    await api.put(`/boletas/${boleta.id}`, { estado })
    notif.pushToast(`Boleta #${boleta.correlativo} marcada como ${estado}`, 'success')
    await fetchBoletas()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  }
}

async function confirmDelete() {
  if (!deleting.value) return
  saving.value = true
  try {
    await api.delete(`/boletas/${deleting.value.id}`)
    notif.pushToast('Boleta eliminada', 'warning')
    deleting.value = null
    await fetchBoletas()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

watch(() => [filters.tipo_permiso, filters.estado, filters.desde, filters.hasta, filters.page_size], () => {
  filters.page = 1
  fetchBoletas()
})

let timer: ReturnType<typeof setTimeout> | null = null
watch(() => filters.search, () => {
  if (timer) clearTimeout(timer)
  timer = setTimeout(() => { filters.page = 1; fetchBoletas() }, 300)
})

onMounted(async () => {
  await store.loadCatalogs()
  const [peopleRes] = await Promise.all([api.get<PersonalRecord[]>('/personal'), fetchBoletas()])
  allPeople.value = peopleRes.data
})
</script>

<template>
  <div class="space-y-4">
    <!-- Cabecera y Filtros -->
    <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 class="font-bold text-base flex items-center gap-2">
            <FileText class="w-5 h-5 text-emerald-500" /> Boletas de Permiso Oficiales (Media Carta × 2)
          </h2>
          <p class="text-xs text-slate-500">Autocompleta dirección/teléfono de la ficha, usa formato militar DDHHMMMESAA y bloquea guardias en las fechas otorgadas.</p>
        </div>
        <button
          v-if="can('boletas:create')"
          type="button"
          class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow"
          @click="openNewModal"
        >
          <Plus class="w-4 h-4" /> Emitir Boleta de Permiso
        </button>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2">
        <div class="relative">
          <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input v-model="filters.search" type="text" placeholder="Buscar nombre, C.I. o N°..." class="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
        </div>
        <select v-model="filters.tipo_permiso" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Tipo: Todos</option>
          <option v-for="t in TIPOS_PERMISO" :key="t" :value="t">{{ t }}</option>
        </select>
        <select v-model="filters.estado" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Estado: Todos</option>
          <option value="aprobado">Aprobado</option>
          <option value="pendiente">Pendiente</option>
          <option value="anulado">Anulado</option>
        </select>
        <input v-model="filters.desde" type="date" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
        <input v-model="filters.hasta" type="date" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
      </div>
    </div>

    <SkeletonLoader v-if="loading" variant="table" :rows="6" />

    <!-- Tabla Paginada -->
    <div v-else class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs sm:text-sm">
          <thead class="bg-slate-100 dark:bg-slate-800/90 text-[11px] uppercase text-slate-600 dark:text-slate-300">
            <tr>
              <th class="px-3 py-3 text-center">N°</th>
              <th class="px-3 py-3">Personal</th>
              <th class="px-3 py-3">Tipo Permiso</th>
              <th class="px-3 py-3">Desde → Hasta (Militar)</th>
              <th class="px-3 py-3 text-center">Días</th>
              <th class="px-3 py-3 text-center">Estado</th>
              <th class="px-3 py-3 text-right">Acciones</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 dark:divide-slate-800/70">
            <tr v-if="!boletas.length">
              <td colspan="7" class="px-4 py-10 text-center text-slate-400">No hay boletas de permiso emitidas todavía.</td>
            </tr>
            <tr v-for="b in boletas" :key="b.id" class="hover:bg-slate-50 dark:hover:bg-slate-800/40">
              <td class="px-3 py-2.5 text-center font-mono font-bold text-emerald-600">#{{ String(b.correlativo).padStart(4, '0') }}</td>
              <td class="px-3 py-2.5">
                <p class="font-semibold">{{ b.personal_grado }} {{ b.personal_nombre }}</p>
                <p class="text-[11px] text-slate-500">C.I.V.- {{ formatCedulaConPuntos(b.personal_cedula) }} · {{ b.telefono_contacto }}</p>
              </td>
              <td class="px-3 py-2.5"><span class="px-2 py-0.5 rounded-lg bg-slate-100 dark:bg-slate-800 font-bold text-[11px]">{{ b.tipo_permiso }}</span></td>
              <td class="px-3 py-2.5 font-mono text-xs">
                <span class="font-semibold">{{ formatMilitaryDateTime(b.fecha_inicio) }}</span>
                <span class="mx-1 text-slate-400">→</span>
                <span class="font-semibold">{{ formatMilitaryDateTime(b.fecha_fin) }}</span>
              </td>
              <td class="px-3 py-2.5 text-center font-mono font-bold">{{ String(b.total_dias_otorgados).padStart(2, '0') }}</td>
              <td class="px-3 py-2.5 text-center">
                <span
                  class="px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase"
                  :class="
                    b.estado === 'aprobado'
                      ? 'bg-emerald-500/15 text-emerald-600'
                      : b.estado === 'pendiente'
                        ? 'bg-amber-500/15 text-amber-600'
                        : 'bg-rose-500/15 text-rose-500'
                  "
                >
                  {{ b.estado }}
                </span>
              </td>
              <td class="px-3 py-2.5 text-right whitespace-nowrap space-x-1">
                <button
                  type="button"
                  title="Imprimir PDF Media Carta (×2)"
                  class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
                  @click="printBoletaPermisoPDF(b, store.direccion)"
                >
                  <Printer class="w-3.5 h-3.5" /> PDF ×2
                </button>
                <button
                  v-if="can('boletas:approve') && b.estado !== 'aprobado'"
                  type="button"
                  title="Aprobar"
                  class="p-1.5 rounded-lg text-emerald-500 hover:bg-emerald-500/10"
                  @click="updateEstado(b, 'aprobado')"
                >
                  <CheckCircle2 class="w-4 h-4" />
                </button>
                <button
                  v-if="can('boletas:approve') && b.estado === 'aprobado'"
                  type="button"
                  title="Anular"
                  class="p-1.5 rounded-lg text-amber-500 hover:bg-amber-500/10"
                  @click="updateEstado(b, 'anulado')"
                >
                  <XCircle class="w-4 h-4" />
                </button>
                <button
                  v-if="can('boletas:delete')"
                  type="button"
                  title="Eliminar"
                  class="p-1.5 rounded-lg text-rose-500 hover:bg-rose-500/10"
                  @click="deleting = b"
                >
                  <Trash2 class="w-4 h-4" />
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <PaginationBar
        :page="filters.page"
        :total-pages="filters.total_pages"
        :total="filters.total"
        :page-size="filters.page_size"
        @update:page="(p) => { filters.page = p; fetchBoletas() }"
        @update:page-size="(s) => { filters.page_size = s }"
      />
    </div>

    <!-- Modal Emisión de Boleta -->
    <Teleport to="body">
      <div v-if="modalOpen" class="fixed inset-0 z-[105] bg-slate-950/65 backdrop-blur-sm flex items-center justify-center p-4" @click.self="modalOpen = false">
        <div class="w-full max-w-3xl max-h-[92vh] overflow-y-auto rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-2xl p-6 space-y-4">
          <div class="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
            <div>
              <h3 class="font-bold text-lg">Emitir Boleta de Permiso Oficial</h3>
              <p class="text-xs text-slate-500">Se genera en formato institucional Media Carta (original y duplicado) con fechas militares.</p>
            </div>
            <button type="button" @click="modalOpen = false"><X class="w-5 h-5" /></button>
          </div>

          <form class="space-y-4" novalidate @submit.prevent="submitBoleta">
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
              <div class="sm:col-span-2">
                <label class="block text-xs font-semibold mb-1">Personal Solicitante *</label>
                <select v-model="form.personal_id" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" @change="onPersonChange">
                  <option value="">Seleccione un efectivo...</option>
                  <option v-for="p in allPeople" :key="p.id" :value="p.id">
                    {{ p.grado }} {{ p.apellidos_nombres }} — C.I. {{ formatCedulaConPuntos(p.cedula) }}
                  </option>
                </select>
                <p v-if="errors.personal_id" class="text-xs text-rose-500 mt-1">{{ errors.personal_id }}</p>
              </div>

              <div>
                <label class="block text-xs font-semibold mb-1">Tipo de Permiso *</label>
                <select v-model="form.tipo_permiso" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
                  <option v-for="t in TIPOS_PERMISO" :key="t" :value="t">{{ t }}</option>
                </select>
              </div>

              <div>
                <label class="block text-xs font-semibold mb-1">Estado Inicial</label>
                <select v-model="form.estado" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
                  <option value="aprobado">Aprobado (emisión directa)</option>
                  <option value="pendiente">Pendiente de firma</option>
                </select>
              </div>

              <div>
                <label class="block text-xs font-semibold mb-1">Desde (Fecha y Hora) * <span class="font-mono text-emerald-600 ml-1">{{ previewDesdeMil }}</span></label>
                <input v-model="form.fecha_inicio" type="datetime-local" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
              </div>

              <div>
                <label class="block text-xs font-semibold mb-1">Hasta (Fecha y Hora) * <span class="font-mono text-emerald-600 ml-1">{{ previewHastaMil }}</span></label>
                <input v-model="form.fecha_fin" type="datetime-local" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
                <p v-if="errors.fecha_fin" class="text-xs text-rose-500 mt-1">{{ errors.fecha_fin }}</p>
              </div>

              <div>
                <label class="block text-xs font-semibold mb-1">N° días solicitados *</label>
                <input v-model.number="form.dias_solicitados" type="number" min="1" max="365" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
              </div>

              <div>
                <label class="block text-xs font-semibold mb-1">Total días otorgados *</label>
                <input v-model.number="form.total_dias_otorgados" type="number" min="1" max="365" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
              </div>

              <div class="sm:col-span-2">
                <label class="block text-xs font-semibold mb-1">Dirección durante el permiso *</label>
                <input v-model="form.direccion_permiso" type="text" placeholder="Dirección de habitación / destino" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
                <p v-if="errors.direccion_permiso" class="text-xs text-rose-500 mt-1">{{ errors.direccion_permiso }}</p>
              </div>

              <div>
                <label class="block text-xs font-semibold mb-1">Teléfono de contacto *</label>
                <input v-model="form.telefono_contacto" type="text" placeholder="Ej. 0414-0000000" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
                <p v-if="errors.telefono_contacto" class="text-xs text-rose-500 mt-1">{{ errors.telefono_contacto }}</p>
              </div>

              <div>
                <label class="block text-xs font-semibold mb-1">Motivo / Observación (Opcional)</label>
                <input v-model="form.motivo" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
              </div>
            </div>

            <!-- Cadena de Mando Dinámica -->
            <div class="rounded-xl border border-slate-200 dark:border-slate-800 p-3.5 space-y-2.5">
              <div class="flex items-center justify-between">
                <p class="text-xs font-bold uppercase text-emerald-600 dark:text-emerald-400">Cadena de Mando (Opinión y Firma)</p>
                <button type="button" class="text-xs font-semibold text-emerald-600 hover:underline" @click="addChainRow">+ Agregar fila</button>
              </div>
              <div v-for="(row, idx) in form.cadena_mando" :key="idx" class="grid grid-cols-12 gap-2 items-center">
                <select v-model="row.grado" class="col-span-2 px-2 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
                  <option value="">Grado</option>
                  <option v-for="g in ALL_GRADOS_WITH_CIVIL" :key="g" :value="g">{{ g }}</option>
                </select>
                <input v-model="row.nombres_apellidos" placeholder="Nombres y Apellidos" class="col-span-4 px-2 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs uppercase" />
                <input v-model="row.cargo" placeholder="Cargo" class="col-span-4 px-2 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
                <select v-model="row.opinion" class="col-span-1 px-1 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
                  <option value="">—</option>
                  <option value="F">F</option>
                  <option value="D">D</option>
                </select>
                <button type="button" class="col-span-1 p-1 text-rose-500 hover:bg-rose-500/10 rounded-lg justify-self-center" @click="removeChainRow(idx)">
                  <Trash2 class="w-3.5 h-3.5" />
                </button>
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-2 border-t border-slate-200 dark:border-slate-800">
                <div>
                  <label class="block text-[11px] font-semibold mb-1">Decisión — Grado, Nombres y Apellidos (Director)</label>
                  <input v-model="form.decision_grado_nombre" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs uppercase" />
                </div>
                <div>
                  <label class="block text-[11px] font-semibold mb-1">Decisión — Cargo Oficial</label>
                  <input v-model="form.decision_cargo" class="w-full px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
                </div>
              </div>
            </div>

            <label class="flex items-center gap-2 text-xs font-semibold cursor-pointer">
              <input v-model="form.sincronizar_estatus" type="checkbox" class="rounded text-emerald-600" />
              Actualizar automáticamente el estatus y fechas del efectivo en el Parte Numérico
            </label>

            <div class="flex justify-end gap-2 pt-2">
              <button type="button" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold" @click="modalOpen = false">Cancelar</button>
              <button type="submit" :disabled="saving" class="px-5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold">
                {{ saving ? 'Emitiendo...' : 'Emitir Boleta' }}
              </button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>

    <ConfirmModal :open="Boolean(deleting)" title="Eliminar Boleta" :message="`¿Eliminar la Boleta #${deleting?.correlativo}?`" danger :loading="saving" @cancel="deleting = null" @confirm="confirmDelete" />
  </div>
</template>

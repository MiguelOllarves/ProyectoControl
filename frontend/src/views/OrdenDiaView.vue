<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { BookOpen, FileCheck2, Pencil, Plus, Printer, Search, Sparkles, Trash2, X } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { usePersonalStore } from '@/stores/personal'
import { useNotificationsStore } from '@/stores/notifications'
import { usePermissions } from '@/composables/usePermissions'
import { printOrdenDiaPDF } from '@/utils/officialDocsPdf'
import type { OrdenDia, PaginatedResponse, TranscripcionOrden } from '@/types'
import PaginationBar from '@/components/common/PaginationBar.vue'
import ConfirmModal from '@/components/common/ConfirmModal.vue'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'

const store = usePersonalStore()
const notif = useNotificationsStore()
const { can } = usePermissions()

const activeTab = ref<'ordenes' | 'transcripciones'>('ordenes')
const loading = ref(false)
const saving = ref(false)

// ---------------- ÓRDENES DEL DÍA ----------------
const ordenes = ref<OrdenDia[]>([])
const ordenMeta = reactive({ page: 1, page_size: 10, total: 0, total_pages: 1, search: '', estado: '' })
const selectedOrden = ref<OrdenDia | null>(null)
const deletingOrden = ref<OrdenDia | null>(null)
const genModalOpen = ref(false)
const genForm = reactive({
  fecha: new Date().toISOString().slice(0, 10),
  guarnicion: '',
  pensamiento_id: '',
  marco_legal_id: '',
  observaciones: '',
})

// ---------------- TRANSCRIPCIONES ----------------
const allTrans = ref<TranscripcionOrden[]>([])
const transPage = ref<TranscripcionOrden[]>([])
const transMeta = reactive({ page: 1, page_size: 10, total: 0, total_pages: 1, search: '', tipo: '' })
const transModal = ref(false)
const editingTrans = ref<TranscripcionOrden | null>(null)
const deletingTrans = ref<TranscripcionOrden | null>(null)
const transForm = reactive({
  tipo: 'pensamiento_libertador' as 'pensamiento_libertador' | 'marco_legal',
  titulo: '',
  referencia: '',
  contenido: '',
  autor: 'Simón Bolívar',
})

const pensamientos = computed(() => allTrans.value.filter((t) => t.tipo === 'pensamiento_libertador'))
const marcosLegales = computed(() => allTrans.value.filter((t) => t.tipo === 'marco_legal'))

async function loadOrdenes() {
  loading.value = true
  try {
    const { data } = await api.get<PaginatedResponse<OrdenDia>>('/ordenes-dia', {
      params: {
        search: ordenMeta.search || undefined,
        estado: ordenMeta.estado || undefined,
        page: ordenMeta.page,
        page_size: ordenMeta.page_size,
      },
    })
    ordenes.value = data.items
    ordenMeta.total = data.total
    ordenMeta.total_pages = data.total_pages
    if (!selectedOrden.value && data.items.length) selectedOrden.value = data.items[0]
  } catch (err) {
    notif.pushToast(extractApiError(err, 'Error cargando Órdenes del Día'), 'error')
  } finally {
    loading.value = false
  }
}

async function loadTranscripciones() {
  const [allRes, pageRes] = await Promise.all([
    api.get<PaginatedResponse<TranscripcionOrden>>('/ordenes-dia/transcripciones', { params: { page_size: 200 } }),
    api.get<PaginatedResponse<TranscripcionOrden>>('/ordenes-dia/transcripciones', {
      params: {
        search: transMeta.search || undefined,
        tipo: transMeta.tipo || undefined,
        page: transMeta.page,
        page_size: transMeta.page_size,
      },
    }),
  ])
  allTrans.value = allRes.data.items
  transPage.value = pageRes.data.items
  transMeta.total = pageRes.data.total
  transMeta.total_pages = pageRes.data.total_pages
}

function openGenModal() {
  genForm.fecha = new Date().toISOString().slice(0, 10)
  genForm.guarnicion = store.direccion?.guarnicion || 'Fuerte Tiuna'
  genForm.pensamiento_id = pensamientos.value[0]?.id || ''
  genForm.marco_legal_id = marcosLegales.value[0]?.id || ''
  genForm.observaciones = ''
  genModalOpen.value = true
}

async function generateOrden() {
  saving.value = true
  try {
    const { data } = await api.post<OrdenDia>('/ordenes-dia/generar', {
      fecha: genForm.fecha,
      guarnicion: genForm.guarnicion || undefined,
      pensamiento_id: genForm.pensamiento_id || undefined,
      marco_legal_id: genForm.marco_legal_id || undefined,
      observaciones: genForm.observaciones || undefined,
    })
    notif.pushToast(`Orden del Día N° ${data.correlativo} generada desde los Roles de Servicio`, 'success')
    genModalOpen.value = false
    selectedOrden.value = data
    await loadOrdenes()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

async function confirmDeleteOrden() {
  if (!deletingOrden.value) return
  saving.value = true
  try {
    await api.delete(`/ordenes-dia/${deletingOrden.value.id}`)
    notif.pushToast('Orden del Día eliminada', 'warning')
    if (selectedOrden.value?.id === deletingOrden.value.id) selectedOrden.value = null
    deletingOrden.value = null
    await loadOrdenes()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

function openTransModal(t?: TranscripcionOrden) {
  editingTrans.value = t || null
  transForm.tipo = t?.tipo || 'pensamiento_libertador'
  transForm.titulo = t?.titulo || ''
  transForm.referencia = t?.referencia || ''
  transForm.contenido = t?.contenido || ''
  transForm.autor = t?.autor || (t?.tipo === 'marco_legal' ? '' : 'Simón Bolívar')
  transModal.value = true
}

async function saveTrans() {
  saving.value = true
  try {
    const payload = {
      tipo: transForm.tipo,
      titulo: transForm.titulo,
      referencia: transForm.referencia || null,
      contenido: transForm.contenido,
      autor: transForm.autor || null,
    }
    if (editingTrans.value) {
      await api.put(`/ordenes-dia/transcripciones/${editingTrans.value.id}`, payload)
      notif.pushToast('Transcripción actualizada', 'success')
    } else {
      await api.post('/ordenes-dia/transcripciones', payload)
      notif.pushToast('Transcripción agregada al banco', 'success')
    }
    transModal.value = false
    await loadTranscripciones()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

async function confirmDeleteTrans() {
  if (!deletingTrans.value) return
  saving.value = true
  try {
    await api.delete(`/ordenes-dia/transcripciones/${deletingTrans.value.id}`)
    notif.pushToast('Transcripción eliminada', 'warning')
    deletingTrans.value = null
    await loadTranscripciones()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

watch(() => [ordenMeta.search, ordenMeta.estado, ordenMeta.page_size], () => { ordenMeta.page = 1; loadOrdenes() })
watch(() => [transMeta.search, transMeta.tipo, transMeta.page_size], () => { transMeta.page = 1; loadTranscripciones() })

onMounted(async () => {
  await store.loadCatalogs()
  await Promise.all([loadOrdenes(), loadTranscripciones()])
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
          :class="activeTab === 'ordenes' ? 'bg-emerald-600 text-white shadow' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'"
          @click="activeTab = 'ordenes'"
        >
          <FileCheck2 class="w-4 h-4" /> Órdenes del Día ({{ ordenMeta.total }})
        </button>
        <button
          type="button"
          class="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition"
          :class="activeTab === 'transcripciones' ? 'bg-emerald-600 text-white shadow' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'"
          @click="activeTab = 'transcripciones'"
        >
          <BookOpen class="w-4 h-4" /> Banco de Transcripciones ({{ allTrans.length }})
        </button>
      </div>

      <button
        v-if="activeTab === 'ordenes' && can('orden_dia:manage')"
        type="button"
        class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow"
        @click="openGenModal"
      >
        <Sparkles class="w-4 h-4" /> Generar desde Roles de Guardia
      </button>
      <button
        v-if="activeTab === 'transcripciones' && can('orden_dia:manage')"
        type="button"
        class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow"
        @click="openTransModal()"
      >
        <Plus class="w-4 h-4" /> Nueva Transcripción
      </button>
    </div>

    <!-- TAB 1: ÓRDENES DEL DÍA -->
    <template v-if="activeTab === 'ordenes'">
      <div class="grid grid-cols-1 xl:grid-cols-12 gap-4">
        <!-- Listado Izquierdo -->
        <div class="xl:col-span-5 space-y-3">
          <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 flex gap-2">
            <div class="relative flex-1">
              <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input v-model="ordenMeta.search" type="text" placeholder="Buscar N°, fecha o guarnición..." class="w-full pl-9 pr-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
            </div>
          </div>

          <SkeletonLoader v-if="loading" variant="table" :rows="5" />

          <div v-else class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
            <div class="divide-y divide-slate-100 dark:divide-slate-800">
              <div v-if="!ordenes.length" class="p-8 text-center text-xs text-slate-400">
                Aún no se ha generado ninguna Orden del Día. Haz clic en “Generar desde Roles de Guardia”.
              </div>
              <div
                v-for="o in ordenes"
                :key="o.id"
                class="p-3.5 cursor-pointer transition flex items-center justify-between gap-2"
                :class="selectedOrden?.id === o.id ? 'bg-emerald-500/10 border-l-4 border-emerald-500' : 'hover:bg-slate-50 dark:hover:bg-slate-800/40'"
                @click="selectedOrden = o"
              >
                <div class="min-w-0">
                  <p class="font-bold text-sm">Orden del Día N° {{ String(o.correlativo).padStart(3, '0') }}</p>
                  <p class="text-xs text-slate-500">{{ o.guarnicion }} · {{ o.fecha }}</p>
                  <p class="text-[11px] text-emerald-600 dark:text-emerald-400 mt-0.5">
                    Diurno: {{ o.servicio_diurno.length }} · Áreas Nocturnas: {{ o.servicio_nocturno.length }}
                  </p>
                </div>
                <div class="flex items-center gap-1">
                  <button type="button" title="Imprimir PDF" class="p-1.5 rounded-lg bg-emerald-600 text-white hover:bg-emerald-700" @click.stop="printOrdenDiaPDF(o, store.direccion)">
                    <Printer class="w-3.5 h-3.5" />
                  </button>
                  <button v-if="can('orden_dia:manage')" type="button" title="Eliminar" class="p-1.5 rounded-lg text-rose-500 hover:bg-rose-500/10" @click.stop="deletingOrden = o">
                    <Trash2 class="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
            <PaginationBar
              :page="ordenMeta.page"
              :total-pages="ordenMeta.total_pages"
              :total="ordenMeta.total"
              :page-size="ordenMeta.page_size"
              @update:page="(p) => { ordenMeta.page = p; loadOrdenes() }"
              @update:page-size="(s) => { ordenMeta.page_size = s }"
            />
          </div>
        </div>

        <!-- Vista Previa Oficial Derecha -->
        <div class="xl:col-span-7">
          <div v-if="selectedOrden" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-sm space-y-5">
            <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
              <div>
                <h3 class="font-bold text-base">Orden del Día N° {{ String(selectedOrden.correlativo).padStart(3, '0') }}</h3>
                <p class="text-xs text-slate-500">{{ selectedOrden.guarnicion }}, {{ selectedOrden.fecha }}</p>
              </div>
              <button
                type="button"
                class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow"
                @click="printOrdenDiaPDF(selectedOrden, store.direccion)"
              >
                <Printer class="w-4 h-4" /> Imprimir / Exportar PDF Oficial
              </button>
            </div>

            <!-- Sección A -->
            <div class="space-y-3">
              <h4 class="text-xs font-extrabold uppercase tracking-wider text-emerald-600 border-b border-slate-200 dark:border-slate-800 pb-1">A. Transcripciones</h4>
              <div v-if="selectedOrden.pensamiento_texto" class="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs italic space-y-1">
                <p>“{{ selectedOrden.pensamiento_texto }}”</p>
                <p class="text-right font-bold not-italic">— {{ selectedOrden.pensamiento_autor || 'Simón Bolívar' }}</p>
              </div>
              <div v-if="selectedOrden.marco_legal_texto" class="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs space-y-1">
                <p class="font-bold">{{ selectedOrden.marco_legal_titulo }} {{ selectedOrden.marco_legal_referencia ? `(${selectedOrden.marco_legal_referencia})` : '' }}</p>
                <p class="text-slate-600 dark:text-slate-300">{{ selectedOrden.marco_legal_texto }}</p>
              </div>
            </div>

            <!-- Sección B -->
            <div class="space-y-2">
              <h4 class="text-xs font-extrabold uppercase tracking-wider text-amber-600 border-b border-slate-200 dark:border-slate-800 pb-1">
                B. Servicio Diurno (Para el {{ selectedOrden.fecha_diurno }})
              </h4>
              <table class="w-full text-xs border border-slate-200 dark:border-slate-700">
                <thead class="bg-slate-100 dark:bg-slate-800">
                  <tr>
                    <th class="px-3 py-2 text-left">Servicio</th>
                    <th class="px-3 py-2 text-center">Grado</th>
                    <th class="px-3 py-2 text-left">Nombres y Apellidos</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-200 dark:divide-slate-800">
                  <tr v-if="!selectedOrden.servicio_diurno.length"><td colspan="3" class="px-3 py-4 text-center text-slate-400">Sin asignaciones diurnas en roles de guardia para {{ selectedOrden.fecha_diurno }}.</td></tr>
                  <tr v-for="(s, i) in selectedOrden.servicio_diurno" :key="i">
                    <td class="px-3 py-1.5 font-semibold">{{ s.servicio }}</td>
                    <td class="px-3 py-1.5 text-center font-bold">{{ s.grado }}</td>
                    <td class="px-3 py-1.5">{{ s.nombre_apellidos }}</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <!-- Sección C -->
            <div class="space-y-2.5">
              <h4 class="text-xs font-extrabold uppercase tracking-wider text-indigo-500 border-b border-slate-200 dark:border-slate-800 pb-1">
                C. Servicio Nocturno ({{ selectedOrden.fecha }})
              </h4>
              <p v-if="!selectedOrden.servicio_nocturno.length" class="text-xs text-slate-400">Sin asignaciones nocturnas registradas para {{ selectedOrden.fecha }}.</p>
              <div v-for="grp in selectedOrden.servicio_nocturno" :key="grp.area" class="space-y-1">
                <p class="text-xs font-bold uppercase text-slate-700 dark:text-slate-200">{{ grp.area }}</p>
                <table class="w-full text-xs border border-slate-200 dark:border-slate-700">
                  <thead class="bg-slate-100 dark:bg-slate-800">
                    <tr><th class="px-3 py-1.5 text-left">Turno / Ronda</th><th class="px-3 py-1.5 text-center">Grado</th><th class="px-3 py-1.5 text-left">Nombres y Apellidos</th></tr>
                  </thead>
                  <tbody class="divide-y divide-slate-200 dark:divide-slate-800">
                    <tr v-for="(it, idx) in grp.items" :key="idx">
                      <td class="px-3 py-1.5 font-semibold">{{ it.servicio }}</td>
                      <td class="px-3 py-1.5 text-center font-bold">{{ it.grado }}</td>
                      <td class="px-3 py-1.5">{{ it.nombre_apellidos }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          <div v-else class="rounded-2xl border border-dashed border-slate-300 dark:border-slate-700 p-12 text-center text-xs text-slate-400">
            Selecciona una Orden del Día para previsualizarla o genera una nueva automáticamente desde tus Roles de Guardia.
          </div>
        </div>
      </div>
    </template>

    <!-- TAB 2: BANCO DE TRANSCRIPCIONES -->
    <template v-else>
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-wrap gap-2">
        <div class="relative flex-1 min-w-[200px] max-w-xs">
          <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input v-model="transMeta.search" type="text" placeholder="Buscar cita o artículo..." class="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
        </div>
        <select v-model="transMeta.tipo" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Todos los tipos</option>
          <option value="pensamiento_libertador">Pensamiento del Libertador</option>
          <option value="marco_legal">Marco Legal FANB</option>
        </select>
      </div>

      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
        <div class="divide-y divide-slate-100 dark:divide-slate-800">
          <div v-for="t in transPage" :key="t.id" class="p-4 flex items-start justify-between gap-3 hover:bg-slate-50 dark:hover:bg-slate-800/40">
            <div class="space-y-1 min-w-0">
              <div class="flex items-center gap-2">
                <span class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase" :class="t.tipo === 'pensamiento_libertador' ? 'bg-amber-500/15 text-amber-600' : 'bg-sky-500/15 text-sky-600'">
                  {{ t.tipo === 'pensamiento_libertador' ? 'Pensamiento Libertador' : 'Marco Legal FANB' }}
                </span>
                <p class="font-bold text-sm truncate">{{ t.titulo }}</p>
              </div>
              <p v-if="t.referencia" class="text-[11px] text-slate-500">{{ t.referencia }}</p>
              <p class="text-xs text-slate-600 dark:text-slate-300">{{ t.contenido }}</p>
            </div>
            <div class="flex gap-1 shrink-0">
              <button v-if="can('orden_dia:manage')" type="button" class="p-1.5 rounded-lg text-sky-500 hover:bg-sky-500/10" @click="openTransModal(t)"><Pencil class="w-4 h-4" /></button>
              <button v-if="can('orden_dia:manage')" type="button" class="p-1.5 rounded-lg text-rose-500 hover:bg-rose-500/10" @click="deletingTrans = t"><Trash2 class="w-4 h-4" /></button>
            </div>
          </div>
        </div>
        <PaginationBar
          :page="transMeta.page"
          :total-pages="transMeta.total_pages"
          :total="transMeta.total"
          :page-size="transMeta.page_size"
          @update:page="(p) => { transMeta.page = p; loadTranscripciones() }"
          @update:page-size="(s) => { transMeta.page_size = s }"
        />
      </div>
    </template>

    <!-- Modal Generar Orden del Día -->
    <Teleport to="body">
      <div v-if="genModalOpen" class="fixed inset-0 z-[105] bg-slate-950/65 backdrop-blur-sm flex items-center justify-center p-4" @click.self="genModalOpen = false">
        <div class="w-full max-w-lg rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
          <div class="flex items-center justify-between"><h3 class="font-bold">Generar Orden del Día Automática</h3><button type="button" @click="genModalOpen = false"><X class="w-5 h-5" /></button></div>
          <p class="text-xs text-slate-500">El sistema extrae el Servicio Diurno del día siguiente y el Servicio Nocturno de hoy directamente desde tus Roles de Servicio Mensual.</p>
          <form class="space-y-3" @submit.prevent="generateOrden">
            <div class="grid grid-cols-2 gap-3">
              <div><label class="block text-xs font-semibold mb-1">Fecha de Emisión *</label><input v-model="genForm.fecha" type="date" required class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
              <div><label class="block text-xs font-semibold mb-1">Guarnición</label><input v-model="genForm.guarnicion" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
            </div>
            <div>
              <label class="block text-xs font-semibold mb-1">Pensamiento del Libertador</label>
              <select v-model="genForm.pensamiento_id" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
                <option value="">Rotativo automático</option>
                <option v-for="p in pensamientos" :key="p.id" :value="p.id">{{ p.titulo }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold mb-1">Marco Legal FANB</label>
              <select v-model="genForm.marco_legal_id" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
                <option value="">Rotativo automático</option>
                <option v-for="m in marcosLegales" :key="m.id" :value="m.id">{{ m.titulo }} — {{ m.referencia }}</option>
              </select>
            </div>
            <div><label class="block text-xs font-semibold mb-1">Observaciones / Disposiciones</label><textarea v-model="genForm.observaciones" rows="2" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" /></div>
            <div class="flex justify-end gap-2">
              <button type="button" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold" @click="genModalOpen = false">Cancelar</button>
              <button type="submit" :disabled="saving" class="px-5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-bold">{{ saving ? 'Generando...' : 'Generar Orden del Día' }}</button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>

    <!-- Modal Transcripción -->
    <Teleport to="body">
      <div v-if="transModal" class="fixed inset-0 z-[105] bg-slate-950/65 backdrop-blur-sm flex items-center justify-center p-4" @click.self="transModal = false">
        <div class="w-full max-w-lg rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
          <div class="flex items-center justify-between"><h3 class="font-bold">{{ editingTrans ? 'Editar Transcripción' : 'Nueva Transcripción' }}</h3><button type="button" @click="transModal = false"><X class="w-5 h-5" /></button></div>
          <form class="space-y-3" @submit.prevent="saveTrans">
            <div>
              <label class="block text-xs font-semibold mb-1">Tipo *</label>
              <select v-model="transForm.tipo" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
                <option value="pensamiento_libertador">Pensamiento del Libertador</option>
                <option value="marco_legal">Marco Legal / Ley Constitucional FANB</option>
              </select>
            </div>
            <div><label class="block text-xs font-semibold mb-1">Título *</label><input v-model="transForm.titulo" required class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
            <div class="grid grid-cols-2 gap-3">
              <div><label class="block text-xs font-semibold mb-1">Referencia / Artículo</label><input v-model="transForm.referencia" placeholder="Ej. Art. 5 Ley Constitucional FANB" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" /></div>
              <div><label class="block text-xs font-semibold mb-1">Autor</label><input v-model="transForm.autor" placeholder="Simón Bolívar" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" /></div>
            </div>
            <div><label class="block text-xs font-semibold mb-1">Contenido *</label><textarea v-model="transForm.contenido" required rows="4" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" /></div>
            <div class="flex justify-end gap-2">
              <button type="button" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold" @click="transModal = false">Cancelar</button>
              <button type="submit" :disabled="saving" class="px-5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-bold">Guardar</button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>

    <ConfirmModal :open="Boolean(deletingOrden)" title="Eliminar Orden del Día" :message="`¿Eliminar la Orden del Día N° ${deletingOrden?.correlativo}?`" danger :loading="saving" @cancel="deletingOrden = null" @confirm="confirmDeleteOrden" />
    <ConfirmModal :open="Boolean(deletingTrans)" title="Eliminar Transcripción" :message="`¿Eliminar '${deletingTrans?.titulo}'?`" danger :loading="saving" @cancel="deletingTrans = null" @confirm="confirmDeleteTrans" />
  </div>
</template>

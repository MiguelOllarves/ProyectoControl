<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import { Cake, Download, FileSpreadsheet, FilterX, Pencil, Plus, Printer, Search, Settings2, Trash2 } from 'lucide-vue-next'
import { usePersonalStore } from '@/stores/personal'
import { useAuthStore } from '@/stores/auth'
import { useNotificationsStore } from '@/stores/notifications'
import { usePermissions } from '@/composables/usePermissions'
import { extractApiError } from '@/services/api'
import { ALL_GRADOS_WITH_CIVIL, CATEGORIAS, CATEGORIAS_NO_MILITAR, MESES_ES } from '@/utils/validators'
import { exportPersonalToExcel } from '@/utils/exportExcel'
import { printPersonalListPDF } from '@/utils/exportPdf'
import { getInitials } from '@/utils/formatters'
import type { PersonalRecord } from '@/types'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'
import ConfirmModal from '@/components/common/ConfirmModal.vue'
import PaginationBar from '@/components/common/PaginationBar.vue'
import PersonalFormModal from '@/components/personal/PersonalFormModal.vue'
import ExcelImportModal from '@/components/personal/ExcelImportModal.vue'
import EstatusManagerModal from '@/components/personal/EstatusManagerModal.vue'

const store = usePersonalStore()
const auth = useAuthStore()
const notif = useNotificationsStore()
const { can } = usePermissions()

const filters = reactive({
  search: '',
  tipo_personal: '',
  dependencia_id: '',
  departamento_id: '',
  cargo_id: '',
  categoria: '',
  grado: '',
  estatus: '',
  cumpleanos_mes: '' as string | number,
  page: 1,
  page_size: 20,
})

const formModalOpen = ref(false)
const importModalOpen = ref(false)
const estatusModalOpen = ref(false)
const editing = ref<PersonalRecord | null>(null)
const deleting = ref<PersonalRecord | null>(null)
const saving = ref(false)

let searchTimer: ReturnType<typeof setTimeout> | null = null

async function fetchPage() {
  try {
    await store.loadPersonalPaginated({
      search: filters.search.trim() || undefined,
      tipo_personal: filters.tipo_personal || undefined,
      dependencia_id: filters.dependencia_id || undefined,
      departamento_id: filters.departamento_id || undefined,
      cargo_id: filters.cargo_id || undefined,
      categoria: filters.categoria || undefined,
      grado: filters.grado || undefined,
      estatus: filters.estatus || undefined,
      cumpleanos_mes: filters.cumpleanos_mes ? Number(filters.cumpleanos_mes) : undefined,
      page: filters.page,
      page_size: filters.page_size,
    })
  } catch (err) {
    notif.pushToast(extractApiError(err, 'No se pudo cargar la nómina'), 'error')
  }
}

watch(
  () => [
    filters.tipo_personal,
    filters.dependencia_id,
    filters.departamento_id,
    filters.cargo_id,
    filters.categoria,
    filters.grado,
    filters.estatus,
    filters.cumpleanos_mes,
    filters.page_size,
  ],
  () => {
    filters.page = 1
    fetchPage()
  },
)

watch(
  () => filters.search,
  () => {
    if (searchTimer) clearTimeout(searchTimer)
    searchTimer = setTimeout(() => {
      filters.page = 1
      fetchPage()
    }, 300)
  },
)

function clearFilters() {
  filters.search = ''
  filters.tipo_personal = ''
  filters.dependencia_id = ''
  filters.departamento_id = ''
  filters.cargo_id = ''
  filters.categoria = ''
  filters.grado = ''
  filters.estatus = ''
  filters.cumpleanos_mes = ''
  filters.page = 1
  fetchPage()
}

function openNew() {
  editing.value = null
  formModalOpen.value = true
}

function openEdit(record: PersonalRecord) {
  editing.value = record
  formModalOpen.value = true
}

async function handleSave(payload: Record<string, unknown>, id?: string) {
  saving.value = true
  try {
    if (id) {
      await store.updatePersonal(id, payload)
      notif.pushToast('Ficha de personal actualizada', 'success')
    } else {
      await store.createPersonal(payload)
      notif.pushToast('Personal registrado satisfactoriamente', 'success')
    }
    formModalOpen.value = false
    await fetchPage()
  } catch (err) {
    notif.pushToast(extractApiError(err, 'No se pudo guardar'), 'error')
  } finally {
    saving.value = false
  }
}

async function confirmDelete() {
  if (!deleting.value) return
  saving.value = true
  try {
    await store.deletePersonal(deleting.value.id)
    notif.pushToast('Registro eliminado', 'warning')
    deleting.value = null
    await fetchPage()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await store.loadCatalogs()
  await fetchPage()
})
</script>

<template>
  <div class="space-y-4">
    <!-- Barra de Filtros Avanzados y Acciones -->
    <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div class="relative flex-1 min-w-[220px] max-w-sm">
          <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            v-model="filters.search"
            type="text"
            placeholder="Buscar por cédula, apellidos, grado o teléfono..."
            class="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs"
          />
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <button
            v-if="can('estatus:manage')"
            type="button"
            class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-semibold"
            @click="estatusModalOpen = true"
          >
            <Settings2 class="w-4 h-4" /> Estatus
          </button>
          <button
            v-if="can('personal:bulk_import')"
            type="button"
            class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-sky-600/15 text-sky-600 dark:text-sky-400 hover:bg-sky-600/25 text-xs font-semibold"
            @click="importModalOpen = true"
          >
            <FileSpreadsheet class="w-4 h-4" /> Importar Excel
          </button>
          <button
            type="button"
            class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-amber-500/15 text-amber-700 dark:text-amber-300 hover:bg-amber-500/25 text-xs font-semibold"
            @click="exportPersonalToExcel(store.personal)"
          >
            <Download class="w-4 h-4" /> Excel
          </button>
          <button
            type="button"
            class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-rose-500/15 text-rose-600 dark:text-rose-400 hover:bg-rose-500/25 text-xs font-semibold"
            @click="printPersonalListPDF(store.personal)"
          >
            <Printer class="w-4 h-4" /> PDF
          </button>
          <button
            v-if="can('personal:create')"
            type="button"
            class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow-sm"
            @click="openNew"
          >
            <Plus class="w-4 h-4" /> Registrar Personal
          </button>
        </div>
      </div>

      <!-- Fila de filtros avanzados -->
      <div class="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
        <select v-model="filters.tipo_personal" class="px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Tipo: Todos</option>
          <option value="militar">Personal Militar</option>
          <option value="no_militar">Personal No Militar</option>
        </select>

        <select v-model="filters.departamento_id" class="px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Depto: Todos</option>
          <option v-for="dp in store.departamentos" :key="dp.id" :value="dp.id">{{ dp.siglas }} — {{ dp.nombre }}</option>
        </select>

        <select v-model="filters.cargo_id" class="px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Cargo: Todos</option>
          <option v-for="c in store.cargos" :key="c.id" :value="c.id">{{ c.nombre }}</option>
        </select>

        <select v-model="filters.categoria" class="px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Categoría: Todas</option>
          <optgroup label="Militar">
            <option v-for="c in CATEGORIAS" :key="c" :value="c">{{ c }}</option>
          </optgroup>
          <optgroup label="No Militar">
            <option v-for="c in CATEGORIAS_NO_MILITAR" :key="c" :value="c">{{ c }}</option>
          </optgroup>
        </select>

        <select v-model="filters.grado" class="px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Grado: Todos</option>
          <option v-for="g in ALL_GRADOS_WITH_CIVIL" :key="g" :value="g">{{ g }}</option>
        </select>

        <select v-model="filters.estatus" class="px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Estatus: Todos</option>
          <option v-for="e in store.estatusList" :key="e.id" :value="e.nombre">{{ e.nombre }}</option>
        </select>

        <div class="flex gap-1.5">
          <select v-model="filters.cumpleanos_mes" class="flex-1 min-w-0 px-2 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
            <option value="">Cumpleaños</option>
            <option v-for="(m, idx) in MESES_ES" :key="m" :value="idx + 1">{{ m }}</option>
          </select>
          <button
            type="button"
            title="Limpiar filtros"
            class="px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-600 dark:text-slate-300"
            @click="clearFilters"
          >
            <FilterX class="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>

    <SkeletonLoader v-if="store.loading" variant="table" :rows="8" />

    <div v-else class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs sm:text-sm">
          <thead class="bg-slate-100 dark:bg-slate-800/90 text-slate-600 dark:text-slate-300 text-[11px] uppercase">
            <tr>
              <th class="px-3 py-3 text-center w-10">N°</th>
              <th class="px-3 py-3">Efectivo</th>
              <th class="px-3 py-3">Tipo / Grado</th>
              <th class="px-3 py-3">Cédula / Teléfono</th>
              <th class="px-3 py-3">Depto / Cargo</th>
              <th class="px-3 py-3">Estatus</th>
              <th class="px-3 py-3 text-right">Acciones</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 dark:divide-slate-800/70">
            <tr v-if="store.personal.length === 0">
              <td colspan="7" class="px-6 py-10 text-center text-slate-400">
                No se encontraron registros con los filtros aplicados.
              </td>
            </tr>
            <tr v-for="(p, idx) in store.personal" :key="p.id" class="hover:bg-slate-50 dark:hover:bg-slate-800/40">
              <td class="px-3 py-2.5 text-center font-mono text-slate-400">
                {{ (store.paginatedMeta.page - 1) * store.paginatedMeta.page_size + idx + 1 }}
              </td>
              <td class="px-3 py-2.5">
                <div class="flex items-center gap-2.5">
                  <img
                    v-if="p.foto_url"
                    :src="p.foto_url"
                    alt="Foto"
                    class="h-8 w-8 rounded-full object-cover ring-1 ring-amber-500/40 shrink-0"
                  />
                  <div
                    v-else
                    class="h-8 w-8 rounded-full bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-300 text-[10px] font-bold flex items-center justify-center shrink-0"
                  >
                    {{ getInitials(p.apellidos_nombres) }}
                  </div>
                  <div class="min-w-0">
                    <p class="font-semibold text-xs sm:text-sm truncate">{{ p.apellidos_nombres }}</p>
                    <p class="text-[11px] text-slate-500 flex items-center gap-1.5">
                      <span>{{ p.categoria }}</span>
                      <span v-if="p.fecha_nacimiento" class="inline-flex items-center gap-0.5 text-amber-600 dark:text-amber-400">
                        <Cake class="w-3 h-3" /> {{ p.fecha_nacimiento }}
                      </span>
                    </p>
                  </div>
                </div>
              </td>
              <td class="px-3 py-2.5">
                <span
                  class="inline-block px-2 py-0.5 rounded-md text-[10px] font-bold uppercase mr-1"
                  :class="
                    p.tipo_personal === 'no_militar'
                      ? 'bg-sky-500/15 text-sky-600 dark:text-sky-400'
                      : 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300'
                  "
                >
                  {{ p.grado }}
                </span>
                <p class="text-[10px] text-slate-500 mt-0.5">{{ p.tipo_personal === 'no_militar' ? 'No Militar' : p.arma_servicio || 'Militar' }}</p>
              </td>
              <td class="px-3 py-2.5">
                <p class="font-mono text-xs">{{ p.cedula }}</p>
                <p class="text-[11px] text-slate-500">{{ p.telefono || 'Sin teléfono' }}</p>
              </td>
              <td class="px-3 py-2.5">
                <p class="text-xs font-semibold">{{ p.departamento_nombre || p.dependencia_siglas }}</p>
                <p class="text-[11px] text-slate-500">{{ p.cargo_nombre || 'Sin cargo asignado' }}</p>
              </td>
              <td class="px-3 py-2.5">
                <span
                  class="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold border"
                  :style="{
                    backgroundColor: store.getEstatusStyle(p.estatus_actual).bg,
                    borderColor: store.getEstatusStyle(p.estatus_actual).border,
                    color: store.getEstatusStyle(p.estatus_actual).text,
                  }"
                >
                  <span class="h-1.5 w-1.5 rounded-full" :style="{ backgroundColor: store.getEstatusStyle(p.estatus_actual).dot }" />
                  {{ p.estatus_actual }}
                </span>
              </td>
              <td class="px-3 py-2.5 text-right whitespace-nowrap">
                <button
                  v-if="can('personal:update')"
                  type="button"
                  title="Editar"
                  class="p-1.5 rounded-lg text-sky-500 hover:bg-sky-500/10 mr-1"
                  @click="openEdit(p)"
                >
                  <Pencil class="w-4 h-4" />
                </button>
                <button
                  v-if="can('personal:delete')"
                  type="button"
                  title="Eliminar"
                  class="p-1.5 rounded-lg text-rose-500 hover:bg-rose-500/10"
                  @click="deleting = p"
                >
                  <Trash2 class="w-4 h-4" />
                </button>
                <span v-if="!can('personal:update') && !can('personal:delete')" class="text-[11px] text-slate-400">Solo lectura</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <PaginationBar
        :page="store.paginatedMeta.page"
        :total-pages="store.paginatedMeta.total_pages"
        :total="store.paginatedMeta.total"
        :page-size="filters.page_size"
        @update:page="(p) => { filters.page = p; fetchPage() }"
        @update:page-size="(s) => { filters.page_size = s }"
      />
    </div>

    <PersonalFormModal
      :open="formModalOpen"
      :editing="editing"
      :dependencias="store.dependencias"
      :departamentos="store.departamentos"
      :cargos="store.cargos"
      :estatus-list="store.estatusList"
      :default-dependencia-id="auth.user?.dependencia_id || ''"
      :saving="saving"
      @close="formModalOpen = false"
      @save="handleSave"
    />

    <ExcelImportModal
      :open="importModalOpen"
      :dependencias="store.dependencias"
      :default-dependencia-id="auth.user?.dependencia_id || ''"
      @close="importModalOpen = false"
      @imported="fetchPage()"
    />

    <EstatusManagerModal
      :open="estatusModalOpen"
      :estatus-list="store.estatusList"
      @close="estatusModalOpen = false"
      @changed="store.loadCatalogs()"
    />

    <ConfirmModal
      :open="Boolean(deleting)"
      title="Eliminar Efectivo"
      :message="`¿Confirmas eliminar a ${deleting?.grado} ${deleting?.apellidos_nombres} (C.I. ${deleting?.cedula})? Esta acción quedará registrada en la bitácora.`"
      confirm-text="Sí, eliminar"
      danger
      :loading="saving"
      @cancel="deleting = null"
      @confirm="confirmDelete"
    />
  </div>
</template>

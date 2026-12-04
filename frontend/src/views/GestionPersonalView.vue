<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Download, FileSpreadsheet, Pencil, Plus, Printer, Search, Settings2, Trash2 } from 'lucide-vue-next'
import { usePersonalStore } from '@/stores/personal'
import { useAuthStore } from '@/stores/auth'
import { useNotificationsStore } from '@/stores/notifications'
import { usePermissions } from '@/composables/usePermissions'
import { extractApiError } from '@/services/api'
import { CATEGORIAS } from '@/utils/validators'
import { exportPersonalToExcel } from '@/utils/exportExcel'
import { printPersonalListPDF } from '@/utils/exportPdf'
import type { PersonalRecord } from '@/types'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'
import ConfirmModal from '@/components/common/ConfirmModal.vue'
import PersonalFormModal from '@/components/personal/PersonalFormModal.vue'
import ExcelImportModal from '@/components/personal/ExcelImportModal.vue'
import EstatusManagerModal from '@/components/personal/EstatusManagerModal.vue'

const store = usePersonalStore()
const auth = useAuthStore()
const notif = useNotificationsStore()
const { can } = usePermissions()

const search = ref('')
const filterDep = ref('')
const filterCat = ref('')
const formModalOpen = ref(false)
const importModalOpen = ref(false)
const estatusModalOpen = ref(false)
const editing = ref<PersonalRecord | null>(null)
const deleting = ref<PersonalRecord | null>(null)
const saving = ref(false)

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return store.personal.filter((p) => {
    if (q && !p.cedula.includes(q) && !p.apellidos_nombres.toLowerCase().includes(q) && !p.grado.toLowerCase().includes(q)) {
      return false
    }
    if (filterDep.value && p.dependencia_id !== filterDep.value) return false
    if (filterCat.value && p.categoria !== filterCat.value) return false
    return true
  })
})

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
      notif.pushToast('Efectivo actualizado satisfactoriamente', 'success')
    } else {
      await store.createPersonal(payload)
      notif.pushToast('Personal registrado satisfactoriamente', 'success')
    }
    formModalOpen.value = false
    await store.loadPersonal()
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
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  await Promise.all([store.loadCatalogs(), store.loadPersonal()])
})
</script>

<template>
  <div class="space-y-4">
    <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-wrap items-center gap-2 flex-1">
        <div class="relative flex-1 min-w-[200px] max-w-xs">
          <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            v-model="search"
            type="text"
            placeholder="Buscar en nómina..."
            class="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs"
          />
        </div>
        <select v-model="filterDep" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Todas las dependencias</option>
          <option v-for="d in store.dependencias" :key="d.id" :value="d.id">{{ d.siglas }}</option>
        </select>
        <select v-model="filterCat" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Todas las categorías</option>
          <option v-for="c in CATEGORIAS" :key="c" :value="c">{{ c }}</option>
        </select>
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
          @click="exportPersonalToExcel(filtered)"
        >
          <Download class="w-4 h-4" /> Excel
        </button>
        <button
          type="button"
          class="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-rose-500/15 text-rose-600 dark:text-rose-400 hover:bg-rose-500/25 text-xs font-semibold"
          @click="printPersonalListPDF(filtered)"
        >
          <Printer class="w-4 h-4" /> PDF
        </button>
        <button
          v-if="can('personal:create')"
          type="button"
          class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow-sm"
          @click="openNew"
        >
          <Plus class="w-4 h-4" /> Registrar Nuevo
        </button>
      </div>
    </div>

    <SkeletonLoader v-if="store.loading" variant="table" :rows="8" />

    <div v-else class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs sm:text-sm">
          <thead class="bg-slate-100 dark:bg-slate-800/90 text-slate-600 dark:text-slate-300 text-[11px] uppercase">
            <tr>
              <th class="px-3 py-3 text-center w-10">N°</th>
              <th class="px-3 py-3">Grado</th>
              <th class="px-3 py-3">Apellidos y Nombres</th>
              <th class="px-3 py-3">Cédula</th>
              <th class="px-3 py-3">Categoría</th>
              <th class="px-3 py-3">Dependencia</th>
              <th class="px-3 py-3 text-center">Año</th>
              <th class="px-3 py-3 text-right">Acciones</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 dark:divide-slate-800/70">
            <tr v-for="(p, idx) in filtered" :key="p.id" class="hover:bg-slate-50 dark:hover:bg-slate-800/40">
              <td class="px-3 py-2.5 text-center font-mono text-slate-400">{{ idx + 1 }}</td>
              <td class="px-3 py-2.5 font-bold">{{ p.grado }}</td>
              <td class="px-3 py-2.5 font-medium whitespace-nowrap">{{ p.apellidos_nombres }}</td>
              <td class="px-3 py-2.5 font-mono text-slate-500">{{ p.cedula }}</td>
              <td class="px-3 py-2.5 text-xs text-slate-500">{{ p.categoria }}</td>
              <td class="px-3 py-2.5 text-xs font-semibold">{{ p.dependencia_siglas }}</td>
              <td class="px-3 py-2.5 text-center font-mono text-xs">{{ p.antiguedad ?? '—' }}</td>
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
    </div>

    <PersonalFormModal
      :open="formModalOpen"
      :editing="editing"
      :dependencias="store.dependencias"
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
      @imported="store.loadPersonal()"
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

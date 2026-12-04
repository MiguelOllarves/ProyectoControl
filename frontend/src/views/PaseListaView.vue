<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { AlertTriangle, Search } from 'lucide-vue-next'
import { usePersonalStore } from '@/stores/personal'
import { usePreferencesStore } from '@/stores/preferences'
import { useNotificationsStore } from '@/stores/notifications'
import { usePermissions } from '@/composables/usePermissions'
import { extractApiError } from '@/services/api'
import type { PersonalRecord } from '@/types'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'

const store = usePersonalStore()
const prefs = usePreferencesStore()
const notif = useNotificationsStore()
const { can } = usePermissions()

const search = ref('')
const filterDep = ref('')
const filterStatus = ref('')
const onlyOverdue = ref(false)
const savingRow = ref<string | null>(null)

const canEditLista = computed(() => can('pase_lista:update'))

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return store.personal.filter((p) => {
    if (q && !p.cedula.toLowerCase().includes(q) && !p.apellidos_nombres.toLowerCase().includes(q) && !p.grado.toLowerCase().includes(q)) {
      return false
    }
    if (filterDep.value && p.dependencia_id !== filterDep.value) return false
    if (filterStatus.value && p.estatus_actual !== filterStatus.value) return false
    if (onlyOverdue.value && !p.vencido) return false
    return true
  })
})

const rowPadding = computed(() => {
  if (prefs.prefs.densidad_tabla === 'compact') return 'py-1.5'
  if (prefs.prefs.densidad_tabla === 'spacious') return 'py-4'
  return 'py-2.5'
})

async function onChangeEstatus(person: PersonalRecord, nuevoEstatus: string) {
  savingRow.value = person.id
  try {
    await store.updatePersonal(person.id, { estatus_actual: nuevoEstatus })
    notif.pushToast(`${person.grado} ${person.apellidos_nombres} → ${nuevoEstatus}`, 'success')
  } catch (err) {
    notif.pushToast(extractApiError(err, 'No se pudo actualizar el estatus'), 'error')
    await store.loadPersonal()
  } finally {
    savingRow.value = null
  }
}

async function onChangeFecha(person: PersonalRecord, field: 'fecha_salida' | 'fecha_llegada', val: string) {
  const nextSal = field === 'fecha_salida' ? val || null : person.fecha_salida
  const nextLle = field === 'fecha_llegada' ? val || null : person.fecha_llegada
  if (nextSal && nextLle && nextLle < nextSal) {
    notif.pushToast('La fecha de llegada no puede ser anterior a la fecha de salida', 'error')
    return
  }

  savingRow.value = person.id
  try {
    await store.updatePersonal(person.id, { [field]: val || null })
    notif.pushToast('Fecha actualizada correctamente', 'success')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
    await store.loadPersonal()
  } finally {
    savingRow.value = null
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
            placeholder="Buscar cédula, nombre o grado..."
            class="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs"
          />
        </div>

        <select v-model="filterDep" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Todas las dependencias</option>
          <option v-for="d in store.dependencias" :key="d.id" :value="d.id">{{ d.siglas }} — {{ d.nombre }}</option>
        </select>

        <select v-model="filterStatus" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Todos los estatus</option>
          <option v-for="e in store.estatusList" :key="e.id" :value="e.nombre">{{ e.nombre }}</option>
        </select>

        <label class="inline-flex items-center gap-1.5 text-xs font-medium px-2.5 py-2 rounded-xl bg-rose-500/10 text-rose-600 dark:text-rose-400 cursor-pointer">
          <input v-model="onlyOverdue" type="checkbox" class="rounded" />
          Solo vencidos
        </label>
      </div>

      <span class="text-xs font-semibold px-3 py-1.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
        {{ filtered.length }} de {{ store.personal.length }} efectivos
      </span>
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
              <th class="px-3 py-3">Dep.</th>
              <th class="px-3 py-3 w-48">Estatus</th>
              <th class="px-3 py-3 w-36">F. Salida</th>
              <th class="px-3 py-3 w-36">F. Llegada</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 dark:divide-slate-800/70">
            <tr
              v-for="(p, idx) in filtered"
              :key="p.id"
              class="hover:bg-slate-50 dark:hover:bg-slate-800/40 transition"
              :class="p.vencido ? 'bg-rose-500/5' : ''"
            >
              <td class="px-3 text-center text-slate-400 font-mono" :class="rowPadding">{{ idx + 1 }}</td>
              <td class="px-3 font-bold whitespace-nowrap" :class="rowPadding">{{ p.grado }}</td>
              <td class="px-3 whitespace-nowrap" :class="rowPadding">
                <div class="flex items-center gap-2">
                  <span class="font-medium">{{ p.apellidos_nombres }}</span>
                  <span
                    v-if="p.vencido"
                    class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-md bg-rose-500/15 text-rose-500 text-[10px] font-bold"
                  >
                    <AlertTriangle class="w-3 h-3" /> VENCIDO
                  </span>
                </div>
              </td>
              <td class="px-3 font-mono text-slate-500" :class="rowPadding">{{ p.cedula }}</td>
              <td class="px-3 text-xs font-semibold text-slate-500" :class="rowPadding">{{ p.dependencia_siglas }}</td>
              <td class="px-3" :class="rowPadding">
                <select
                  :value="p.estatus_actual"
                  :disabled="!canEditLista || savingRow === p.id"
                  :style="{
                    backgroundColor: store.getEstatusStyle(p.estatus_actual).bg,
                    color: store.getEstatusStyle(p.estatus_actual).text,
                    borderColor: store.getEstatusStyle(p.estatus_actual).border,
                  }"
                  class="w-full px-2.5 py-1.5 rounded-lg border text-xs font-semibold disabled:opacity-70 cursor-pointer"
                  @change="onChangeEstatus(p, ($event.target as HTMLSelectElement).value)"
                >
                  <option v-for="st in store.estatusList" :key="st.id" :value="st.nombre">{{ st.nombre }}</option>
                </select>
              </td>
              <td class="px-3" :class="rowPadding">
                <input
                  type="date"
                  :value="p.fecha_salida || ''"
                  :disabled="!canEditLista || p.estatus_actual === 'Disponible' || savingRow === p.id"
                  class="w-full px-2 py-1 rounded-lg border border-slate-200 dark:border-slate-700 bg-transparent text-xs disabled:opacity-40"
                  @change="onChangeFecha(p, 'fecha_salida', ($event.target as HTMLInputElement).value)"
                />
              </td>
              <td class="px-3" :class="rowPadding">
                <input
                  type="date"
                  :value="p.fecha_llegada || ''"
                  :min="p.fecha_salida || undefined"
                  :disabled="!canEditLista || p.estatus_actual === 'Disponible' || savingRow === p.id"
                  class="w-full px-2 py-1 rounded-lg border text-xs bg-transparent disabled:opacity-40"
                  :class="p.vencido ? 'border-rose-500 text-rose-500 font-bold' : 'border-slate-200 dark:border-slate-700'"
                  @change="onChangeFecha(p, 'fecha_llegada', ($event.target as HTMLInputElement).value)"
                />
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

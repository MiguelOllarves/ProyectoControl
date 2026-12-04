<script setup lang="ts">
import { computed, ref } from 'vue'
import { CheckCircle2, FileSpreadsheet, Upload, X, XCircle } from 'lucide-vue-next'
import type { Dependencia } from '@/types'
import { parseAndValidateExcelFile, type ParsedExcelRow } from '@/utils/exportExcel'
import { api, extractApiError } from '@/services/api'
import { useNotificationsStore } from '@/stores/notifications'

const props = defineProps<{
  open: boolean
  dependencias: Dependencia[]
  defaultDependenciaId: string
}>()

const emit = defineEmits<{
  (e: 'close'): void
  (e: 'imported'): void
}>()

const notif = useNotificationsStore()
const rows = ref<ParsedExcelRow[]>([])
const targetDepId = ref(props.defaultDependenciaId || props.dependencias[0]?.id || '')
const importing = ref(false)
const fileName = ref('')

const validRows = computed(() => rows.value.filter((r) => r.valid))
const invalidRows = computed(() => rows.value.filter((r) => !r.valid))

async function onFileSelected(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  fileName.value = file.name
  try {
    rows.value = await parseAndValidateExcelFile(file)
    if (!targetDepId.value && props.dependencias.length) {
      targetDepId.value = props.defaultDependenciaId || props.dependencias[0].id
    }
  } catch {
    notif.pushToast('No se pudo leer el archivo Excel. Verifica que sea .xlsx o .xls válido.', 'error')
  }
  input.value = ''
}

async function runImport() {
  if (!validRows.value.length) return
  importing.value = true
  try {
    const payload = {
      dependencia_id: targetDepId.value || props.defaultDependenciaId,
      registros: validRows.value.map((r) => ({
        cedula: r.cedula,
        apellidos_nombres: r.apellidos_nombres,
        categoria: r.categoria,
        grado: r.grado,
        antiguedad: r.antiguedad,
        estatus_actual: r.estatus_actual || 'Disponible',
      })),
    }
    const { data } = await api.post('/personal/bulk', payload)
    notif.pushToast(data.message, 'success')
    rows.value = []
    fileName.value = ''
    emit('imported')
    emit('close')
  } catch (err) {
    notif.pushToast(extractApiError(err, 'Error en la importación masiva'), 'error')
  } finally {
    importing.value = false
  }
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      role="dialog"
      aria-modal="true"
      class="fixed inset-0 z-[105] bg-slate-950/65 backdrop-blur-sm flex items-center justify-center p-4"
      @click.self="emit('close')"
    >
      <div class="w-full max-w-3xl max-h-[90vh] flex flex-col rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-2xl overflow-hidden">
        <div class="px-6 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <FileSpreadsheet class="w-5 h-5 text-emerald-500" />
            <h2 class="font-bold text-lg">Importación Masiva Validada (Excel)</h2>
          </div>
          <button type="button" class="text-slate-400 hover:text-slate-200" @click="emit('close')">
            <X class="w-5 h-5" />
          </button>
        </div>

        <div class="p-6 overflow-y-auto space-y-4">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold mb-1">Dependencia destino</label>
              <select v-model="targetDepId" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
                <option v-for="d in dependencias" :key="d.id" :value="d.id">{{ d.siglas }} — {{ d.nombre }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold mb-1">Archivo (.xlsx / .xls)</label>
              <label class="flex items-center justify-center gap-2 px-3 py-2 rounded-xl border border-dashed border-emerald-500/60 bg-emerald-500/5 hover:bg-emerald-500/10 text-xs font-semibold text-emerald-600 dark:text-emerald-400 cursor-pointer">
                <Upload class="w-4 h-4" />
                {{ fileName || 'Seleccionar archivo Excel' }}
                <input type="file" accept=".xlsx,.xls" class="hidden" @change="onFileSelected" />
              </label>
            </div>
          </div>

          <p class="text-[11px] text-slate-500">
            Columnas esperadas: <strong>Cédula</strong>, <strong>Apellidos y Nombres</strong>, <strong>Categoría</strong>, <strong>Grado</strong>, y opcionalmente <strong>Año</strong> y <strong>Situación</strong>.
          </p>

          <div v-if="rows.length" class="space-y-3">
            <div class="flex gap-3 text-xs font-semibold">
              <span class="px-3 py-1 rounded-full bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                Válidos: {{ validRows.length }}
              </span>
              <span class="px-3 py-1 rounded-full bg-rose-500/15 text-rose-600 dark:text-rose-400">
                Con errores: {{ invalidRows.length }}
              </span>
            </div>

            <div class="max-h-64 overflow-y-auto border border-slate-200 dark:border-slate-800 rounded-xl">
              <table class="w-full text-xs">
                <thead class="bg-slate-100 dark:bg-slate-800 sticky top-0">
                  <tr>
                    <th class="px-2 py-2 text-left">Fila</th>
                    <th class="px-2 py-2 text-left">Cédula</th>
                    <th class="px-2 py-2 text-left">Nombre</th>
                    <th class="px-2 py-2 text-left">Grado</th>
                    <th class="px-2 py-2 text-left">Validación</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
                  <tr v-for="r in rows.slice(0, 80)" :key="r.rowNumber">
                    <td class="px-2 py-1.5 font-mono">{{ r.rowNumber }}</td>
                    <td class="px-2 py-1.5 font-mono">{{ r.cedula }}</td>
                    <td class="px-2 py-1.5">{{ r.apellidos_nombres }}</td>
                    <td class="px-2 py-1.5">{{ r.grado }}</td>
                    <td class="px-2 py-1.5">
                      <span v-if="r.valid" class="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400">
                        <CheckCircle2 class="w-3.5 h-3.5" /> OK
                      </span>
                      <span v-else class="inline-flex items-center gap-1 text-rose-500">
                        <XCircle class="w-3.5 h-3.5" /> {{ r.errors.join(' · ') }}
                      </span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="px-6 py-4 border-t border-slate-200 dark:border-slate-800 flex justify-end gap-2">
          <button type="button" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-sm" @click="emit('close')">
            Cancelar
          </button>
          <button
            type="button"
            :disabled="importing || !validRows.length"
            class="px-5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-bold disabled:opacity-50"
            @click="runImport"
          >
            {{ importing ? 'Importando...' : `Importar ${validRows.length} válidos` }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

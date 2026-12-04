<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { X } from 'lucide-vue-next'
import type { Dependencia, EstatusItem, PersonalRecord } from '@/types'
import { CATEGORIAS, extractZodErrors, GRADOS_POR_CATEGORIA, personalSchema } from '@/utils/validators'

const props = defineProps<{
  open: boolean
  editing: PersonalRecord | null
  dependencias: Dependencia[]
  estatusList: EstatusItem[]
  defaultDependenciaId: string
  saving?: boolean
}>()

const emit = defineEmits<{
  (e: 'close'): void
  (e: 'save', payload: Record<string, unknown>, id?: string): void
}>()

const errors = ref<Record<string, string>>({})

const form = reactive({
  cedula: '',
  apellidos_nombres: '',
  categoria: 'Oficiales Subalternos',
  grado: 'CAP',
  antiguedad: '' as string | number,
  dependencia_id: '',
  estatus_actual: 'Disponible',
  fecha_salida: '',
  fecha_llegada: '',
  observaciones: '',
})

const availableGrados = computed(() => GRADOS_POR_CATEGORIA[form.categoria] || [])

watch(
  () => [props.open, props.editing],
  () => {
    errors.value = {}
    if (props.editing) {
      form.cedula = props.editing.cedula
      form.apellidos_nombres = props.editing.apellidos_nombres
      form.categoria = props.editing.categoria
      form.grado = props.editing.grado
      form.antiguedad = props.editing.antiguedad ?? ''
      form.dependencia_id = props.editing.dependencia_id
      form.estatus_actual = props.editing.estatus_actual
      form.fecha_salida = props.editing.fecha_salida || ''
      form.fecha_llegada = props.editing.fecha_llegada || ''
      form.observaciones = props.editing.observaciones || ''
    } else {
      form.cedula = ''
      form.apellidos_nombres = ''
      form.categoria = 'Oficiales Subalternos'
      form.grado = 'CAP'
      form.antiguedad = ''
      form.dependencia_id = props.defaultDependenciaId || props.dependencias[0]?.id || ''
      form.estatus_actual = 'Disponible'
      form.fecha_salida = ''
      form.fecha_llegada = ''
      form.observaciones = ''
    }
  },
  { immediate: true },
)

function onCategoriaChange() {
  if (!availableGrados.value.includes(form.grado)) {
    form.grado = availableGrados.value[0] || ''
  }
}

function submit() {
  errors.value = {}
  const candidate = {
    cedula: form.cedula,
    apellidos_nombres: form.apellidos_nombres.toUpperCase(),
    categoria: form.categoria,
    grado: form.grado,
    antiguedad: form.antiguedad === '' ? null : Number(form.antiguedad),
    dependencia_id: form.dependencia_id,
    estatus_actual: form.estatus_actual,
    fecha_salida: form.estatus_actual === 'Disponible' ? null : form.fecha_salida || null,
    fecha_llegada: form.estatus_actual === 'Disponible' ? null : form.fecha_llegada || null,
    observaciones: form.observaciones || null,
  }

  const parsed = personalSchema.safeParse(candidate)
  if (!parsed.success) {
    errors.value = extractZodErrors(parsed.error)
    return
  }

  emit('save', parsed.data, props.editing?.id)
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
      <div class="w-full max-w-lg max-h-[90vh] overflow-y-auto rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-2xl p-6 space-y-4">
        <div class="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
          <h2 class="font-bold text-lg">{{ editing ? 'Editar Efectivo' : 'Registrar Nuevo Personal' }}</h2>
          <button type="button" class="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200" @click="emit('close')">
            <X class="w-5 h-5" />
          </button>
        </div>

        <form class="grid grid-cols-1 sm:grid-cols-2 gap-3.5" novalidate @submit.prevent="submit">
          <div>
            <label class="block text-xs font-semibold mb-1">Cédula *</label>
            <input
              v-model="form.cedula"
              type="text"
              inputmode="numeric"
              class="w-full px-3 py-2 rounded-xl border bg-slate-50 dark:bg-slate-800 text-sm"
              :class="errors.cedula ? 'border-rose-500' : 'border-slate-300 dark:border-slate-700'"
              @input="form.cedula = form.cedula.replace(/[^0-9]/g, '')"
            />
            <p v-if="errors.cedula" class="text-xs text-rose-500 mt-1">{{ errors.cedula }}</p>
          </div>

          <div>
            <label class="block text-xs font-semibold mb-1">Año Graduación</label>
            <input
              v-model="form.antiguedad"
              type="number"
              min="1950"
              max="2100"
              placeholder="Ej. 2015"
              class="w-full px-3 py-2 rounded-xl border bg-slate-50 dark:bg-slate-800 text-sm"
              :class="errors.antiguedad ? 'border-rose-500' : 'border-slate-300 dark:border-slate-700'"
            />
            <p v-if="errors.antiguedad" class="text-xs text-rose-500 mt-1">{{ errors.antiguedad }}</p>
          </div>

          <div class="sm:col-span-2">
            <label class="block text-xs font-semibold mb-1">Apellidos y Nombres *</label>
            <input
              v-model="form.apellidos_nombres"
              type="text"
              class="w-full px-3 py-2 rounded-xl border bg-slate-50 dark:bg-slate-800 text-sm uppercase"
              :class="errors.apellidos_nombres ? 'border-rose-500' : 'border-slate-300 dark:border-slate-700'"
            />
            <p v-if="errors.apellidos_nombres" class="text-xs text-rose-500 mt-1">{{ errors.apellidos_nombres }}</p>
          </div>

          <div>
            <label class="block text-xs font-semibold mb-1">Categoría *</label>
            <select
              v-model="form.categoria"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
              @change="onCategoriaChange"
            >
              <option v-for="c in CATEGORIAS" :key="c" :value="c">{{ c }}</option>
            </select>
          </div>

          <div>
            <label class="block text-xs font-semibold mb-1">Grado *</label>
            <select
              v-model="form.grado"
              class="w-full px-3 py-2 rounded-xl border bg-slate-50 dark:bg-slate-800 text-sm"
              :class="errors.grado ? 'border-rose-500' : 'border-slate-300 dark:border-slate-700'"
            >
              <option v-for="g in availableGrados" :key="g" :value="g">{{ g }}</option>
            </select>
            <p v-if="errors.grado" class="text-xs text-rose-500 mt-1">{{ errors.grado }}</p>
          </div>

          <div>
            <label class="block text-xs font-semibold mb-1">Dependencia *</label>
            <select
              v-model="form.dependencia_id"
              class="w-full px-3 py-2 rounded-xl border bg-slate-50 dark:bg-slate-800 text-sm"
              :class="errors.dependencia_id ? 'border-rose-500' : 'border-slate-300 dark:border-slate-700'"
            >
              <option v-for="d in dependencias" :key="d.id" :value="d.id">{{ d.siglas }} — {{ d.nombre }}</option>
            </select>
            <p v-if="errors.dependencia_id" class="text-xs text-rose-500 mt-1">{{ errors.dependencia_id }}</p>
          </div>

          <div>
            <label class="block text-xs font-semibold mb-1">Estatus Actual</label>
            <select v-model="form.estatus_actual" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
              <option v-for="e in estatusList" :key="e.id" :value="e.nombre">{{ e.nombre }}</option>
            </select>
          </div>

          <template v-if="form.estatus_actual !== 'Disponible'">
            <div>
              <label class="block text-xs font-semibold mb-1">Fecha Salida</label>
              <input v-model="form.fecha_salida" type="date" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold mb-1">Fecha Llegada</label>
              <input
                v-model="form.fecha_llegada"
                type="date"
                class="w-full px-3 py-2 rounded-xl border bg-slate-50 dark:bg-slate-800 text-sm"
                :class="errors.fecha_llegada ? 'border-rose-500' : 'border-slate-300 dark:border-slate-700'"
              />
              <p v-if="errors.fecha_llegada" class="text-xs text-rose-500 mt-1">{{ errors.fecha_llegada }}</p>
            </div>
          </template>

          <div class="sm:col-span-2">
            <label class="block text-xs font-semibold mb-1">Observaciones</label>
            <textarea v-model="form.observaciones" rows="2" maxlength="500" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
          </div>

          <div class="sm:col-span-2 flex justify-end gap-2 pt-2">
            <button
              type="button"
              class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-sm font-medium"
              @click="emit('close')"
            >
              Cancelar
            </button>
            <button
              type="submit"
              :disabled="saving"
              class="px-5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-bold disabled:opacity-50"
            >
              {{ saving ? 'Guardando...' : 'Guardar' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </Teleport>
</template>

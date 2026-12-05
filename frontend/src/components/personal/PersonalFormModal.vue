<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { Camera, Shield, Trash2, User, X } from 'lucide-vue-next'
import type { Cargo, Departamento, Dependencia, EstatusItem, PersonalRecord } from '@/types'
import {
  CATEGORIAS,
  CATEGORIAS_NO_MILITAR,
  extractZodErrors,
  GRADOS_POR_CATEGORIA,
  personalSchema,
  resizeImageFileToDataUrl,
} from '@/utils/validators'

const props = defineProps<{
  open: boolean
  editing: PersonalRecord | null
  dependencias: Dependencia[]
  departamentos?: Departamento[]
  cargos?: Cargo[]
  estatusList: EstatusItem[]
  defaultDependenciaId: string
  saving?: boolean
}>()

const emit = defineEmits<{
  (e: 'close'): void
  (e: 'save', payload: Record<string, unknown>, id?: string): void
}>()

const errors = ref<Record<string, string>>({})
const photoError = ref('')

const form = reactive({
  tipo_personal: 'militar' as 'militar' | 'no_militar',
  cedula: '',
  apellidos_nombres: '',
  categoria: 'Oficiales Subalternos',
  grado: 'CAP',
  arma_servicio: '',
  clasificacion_civil: '',
  antiguedad: '' as string | number,
  fecha_nacimiento: '',
  foto_url: '',
  direccion_habitacion: '',
  telefono: '',
  dependencia_id: '',
  departamento_id: '',
  cargo_id: '',
  estatus_actual: 'Disponible',
  fecha_salida: '',
  fecha_llegada: '',
  observaciones: '',
  soporte_documental: '',
})

const availableGrados = computed(() =>
  form.tipo_personal === 'militar' ? GRADOS_POR_CATEGORIA[form.categoria] || [] : ['CIVIL'],
)

const filteredCargos = computed(() => {
  const list = props.cargos || []
  return list.filter((c) => {
    if (form.departamento_id && c.departamento_id !== form.departamento_id) return false
    if (c.aplica_a !== 'ambos' && c.aplica_a !== form.tipo_personal) return false
    return true
  })
})

const isAvailableStatus = computed(() => {
  const s = form.estatus_actual.toLowerCase()
  return s === 'disponible' || s === 'presente / activo'
})

watch(
  () => [props.open, props.editing],
  () => {
    errors.value = {}
    photoError.value = ''
    if (props.editing) {
      form.tipo_personal = props.editing.tipo_personal || 'militar'
      form.cedula = props.editing.cedula
      form.apellidos_nombres = props.editing.apellidos_nombres
      form.categoria = props.editing.categoria
      form.grado = props.editing.grado
      form.arma_servicio = props.editing.arma_servicio || ''
      form.clasificacion_civil = props.editing.clasificacion_civil || ''
      form.antiguedad = props.editing.antiguedad ?? ''
      form.fecha_nacimiento = props.editing.fecha_nacimiento || ''
      form.foto_url = props.editing.foto_url || ''
      form.direccion_habitacion = props.editing.direccion_habitacion || ''
      form.telefono = props.editing.telefono || ''
      form.dependencia_id = props.editing.dependencia_id
      form.departamento_id = props.editing.departamento_id || ''
      form.cargo_id = props.editing.cargo_id || ''
      form.estatus_actual = props.editing.estatus_actual
      form.fecha_salida = props.editing.fecha_salida || ''
      form.fecha_llegada = props.editing.fecha_llegada || ''
      form.observaciones = props.editing.observaciones || ''
      form.soporte_documental = props.editing.soporte_documental || ''
    } else {
      form.tipo_personal = 'militar'
      form.cedula = ''
      form.apellidos_nombres = ''
      form.categoria = 'Oficiales Subalternos'
      form.grado = 'CAP'
      form.arma_servicio = ''
      form.clasificacion_civil = ''
      form.antiguedad = ''
      form.fecha_nacimiento = ''
      form.foto_url = ''
      form.direccion_habitacion = ''
      form.telefono = ''
      form.dependencia_id = props.defaultDependenciaId || props.dependencias[0]?.id || ''
      form.departamento_id = ''
      form.cargo_id = ''
      form.estatus_actual = 'Disponible'
      form.fecha_salida = ''
      form.fecha_llegada = ''
      form.observaciones = ''
      form.soporte_documental = ''
    }
  },
  { immediate: true },
)

function switchTipo(tipo: 'militar' | 'no_militar') {
  form.tipo_personal = tipo
  if (tipo === 'militar') {
    if (!CATEGORIAS.includes(form.categoria)) {
      form.categoria = 'Oficiales Subalternos'
    }
    const allowed = GRADOS_POR_CATEGORIA[form.categoria] || ['CAP']
    if (!allowed.includes(form.grado)) form.grado = allowed[0]
  } else {
    if (!CATEGORIAS_NO_MILITAR.includes(form.categoria)) {
      form.categoria = 'Personal Civil'
    }
    form.grado = 'CIVIL'
  }
}

function onCategoriaChange() {
  if (form.tipo_personal === 'militar' && !availableGrados.value.includes(form.grado)) {
    form.grado = availableGrados.value[0] || ''
  }
}

function onDeptoChange() {
  if (form.cargo_id && !filteredCargos.value.some((c) => c.id === form.cargo_id)) {
    form.cargo_id = ''
  }
}

async function onPhotoSelected(event: Event) {
  photoError.value = ''
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  if (!file.type.startsWith('image/')) {
    photoError.value = 'Selecciona un archivo de imagen válido (JPG/PNG)'
    return
  }
  try {
    form.foto_url = await resizeImageFileToDataUrl(file, 520, 0.85)
  } catch {
    photoError.value = 'No se pudo procesar la fotografía'
  }
}

function submit() {
  errors.value = {}
  const candidate = {
    tipo_personal: form.tipo_personal,
    cedula: form.cedula,
    apellidos_nombres: form.apellidos_nombres.toUpperCase(),
    categoria: form.categoria,
    grado: form.tipo_personal === 'militar' ? form.grado : 'CIVIL',
    arma_servicio: form.tipo_personal === 'militar' ? form.arma_servicio || null : null,
    clasificacion_civil: form.tipo_personal === 'no_militar' ? form.clasificacion_civil || form.categoria : null,
    antiguedad: form.antiguedad === '' ? null : Number(form.antiguedad),
    fecha_nacimiento: form.fecha_nacimiento || null,
    foto_url: form.foto_url || null,
    direccion_habitacion: form.direccion_habitacion || null,
    telefono: form.telefono || null,
    dependencia_id: form.dependencia_id,
    departamento_id: form.departamento_id || null,
    cargo_id: form.cargo_id || null,
    estatus_actual: form.estatus_actual,
    fecha_salida: isAvailableStatus.value ? null : form.fecha_salida || null,
    fecha_llegada: isAvailableStatus.value ? null : form.fecha_llegada || null,
    observaciones: form.observaciones || null,
    soporte_documental: form.soporte_documental || null,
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
      <div class="w-full max-w-2xl max-h-[92vh] overflow-y-auto rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-2xl p-6 space-y-4">
        <div class="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
          <div>
            <h2 class="font-bold text-lg">{{ editing ? 'Editar Ficha de Personal' : 'Registrar Nuevo Personal' }}</h2>
            <p class="text-xs text-slate-500">Ficha integral para Parte Numérico, Boletas, Guardias y Cumpleaños</p>
          </div>
          <button type="button" class="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200" @click="emit('close')">
            <X class="w-5 h-5" />
          </button>
        </div>

        <!-- Selector Personal Militar vs No Militar -->
        <div class="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-100 dark:bg-slate-800">
          <button
            type="button"
            class="flex items-center justify-center gap-2 py-2 rounded-lg text-xs font-bold transition"
            :class="
              form.tipo_personal === 'militar'
                ? 'bg-emerald-600 text-white shadow'
                : 'text-slate-600 dark:text-slate-300'
            "
            @click="switchTipo('militar')"
          >
            <Shield class="w-4 h-4" /> Personal Militar
          </button>
          <button
            type="button"
            class="flex items-center justify-center gap-2 py-2 rounded-lg text-xs font-bold transition"
            :class="
              form.tipo_personal === 'no_militar'
                ? 'bg-sky-600 text-white shadow'
                : 'text-slate-600 dark:text-slate-300'
            "
            @click="switchTipo('no_militar')"
          >
            <User class="w-4 h-4" /> Personal No Militar / Civil
          </button>
        </div>

        <form class="grid grid-cols-1 sm:grid-cols-2 gap-3.5" novalidate @submit.prevent="submit">
          <!-- Fotografía Institucional -->
          <div class="sm:col-span-2 flex items-center gap-4 p-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40">
            <div class="h-16 w-16 rounded-full overflow-hidden border-2 border-amber-500/60 bg-slate-200 dark:bg-slate-700 flex items-center justify-center shrink-0">
              <img v-if="form.foto_url" :src="form.foto_url" alt="Foto carnet" class="h-full w-full object-cover" />
              <Camera v-else class="w-6 h-6 text-slate-400" />
            </div>
            <div class="flex-1 min-w-0">
              <p class="text-xs font-bold">Fotografía Retrato / Carnet Institucional</p>
              <p class="text-[11px] text-slate-500 mb-2">Se usa automáticamente en la ficha y en el afiche oficial de cumpleaños.</p>
              <div class="flex flex-wrap items-center gap-2">
                <label class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold cursor-pointer">
                  <Camera class="w-3.5 h-3.5" /> Subir Foto
                  <input type="file" accept="image/*" class="hidden" @change="onPhotoSelected" />
                </label>
                <button
                  v-if="form.foto_url"
                  type="button"
                  class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-rose-500/15 text-rose-600 text-xs font-semibold"
                  @click="form.foto_url = ''"
                >
                  <Trash2 class="w-3.5 h-3.5" /> Quitar
                </button>
              </div>
              <p v-if="photoError" class="text-xs text-rose-500 mt-1">{{ photoError }}</p>
            </div>
          </div>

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
            <label class="block text-xs font-semibold mb-1">Fecha de Nacimiento</label>
            <input
              v-model="form.fecha_nacimiento"
              type="date"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
            />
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

          <!-- Categoría / Grado / Arma o Clasificación Civil -->
          <template v-if="form.tipo_personal === 'militar'">
            <div>
              <label class="block text-xs font-semibold mb-1">Categoría Militar *</label>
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
              <label class="block text-xs font-semibold mb-1">Arma / Servicio</label>
              <input
                v-model="form.arma_servicio"
                type="text"
                placeholder="Ej. Comunicaciones, Ingeniería, Infantería"
                class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
              />
            </div>

            <div>
              <label class="block text-xs font-semibold mb-1">Año Graduación / Antigüedad</label>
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
          </template>

          <template v-else>
            <div>
              <label class="block text-xs font-semibold mb-1">Clasificación Civil *</label>
              <select
                v-model="form.categoria"
                class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
              >
                <option v-for="c in CATEGORIAS_NO_MILITAR" :key="c" :value="c">{{ c }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold mb-1">Especialidad / Profesión</label>
              <input
                v-model="form.clasificacion_civil"
                type="text"
                placeholder="Ej. Ing. en Sistemas, Lic. Administración"
                class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
              />
            </div>
          </template>

          <!-- Contacto y Dirección (para Boletas de Permiso) -->
          <div>
            <label class="block text-xs font-semibold mb-1">Teléfono de Contacto</label>
            <input
              v-model="form.telefono"
              type="text"
              placeholder="Ej. 0414-0000000"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
            />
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

          <!-- Estructura Dinámica: Departamento y Cargo -->
          <div>
            <label class="block text-xs font-semibold mb-1">Departamento / Grupo de Trabajo</label>
            <select
              v-model="form.departamento_id"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
              @change="onDeptoChange"
            >
              <option value="">Sin asignar</option>
              <option v-for="dp in departamentos || []" :key="dp.id" :value="dp.id">{{ dp.siglas }} — {{ dp.nombre }}</option>
            </select>
          </div>

          <div>
            <label class="block text-xs font-semibold mb-1">Cargo Específico</label>
            <select
              v-model="form.cargo_id"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
            >
              <option value="">Sin asignar</option>
              <option v-for="cg in filteredCargos" :key="cg.id" :value="cg.id">{{ cg.nombre }}</option>
            </select>
          </div>

          <div class="sm:col-span-2">
            <label class="block text-xs font-semibold mb-1">Dirección de Habitación Completa</label>
            <input
              v-model="form.direccion_habitacion"
              type="text"
              placeholder="Urbanización / Sector / Calle / Edificio / Municipio / Estado"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
            />
          </div>

          <!-- Estatus / Situación y Soporte Documental -->
          <div>
            <label class="block text-xs font-semibold mb-1">Estatus / Situación Actual</label>
            <select v-model="form.estatus_actual" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
              <option v-for="e in estatusList" :key="e.id" :value="e.nombre">{{ e.nombre }}</option>
            </select>
          </div>

          <div>
            <label class="block text-xs font-semibold mb-1">Soporte Documental (Oficio / Reposo)</label>
            <input
              v-model="form.soporte_documental"
              type="text"
              placeholder="Ej. Oficio N° 0142 / Reposo IVSS"
              class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
            />
          </div>

          <template v-if="!isAvailableStatus">
            <div>
              <label class="block text-xs font-semibold mb-1">Fecha Inicio / Salida</label>
              <input v-model="form.fecha_salida" type="date" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold mb-1">Fecha Fin / Llegada</label>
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
              {{ saving ? 'Guardando...' : 'Guardar Ficha' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </Teleport>
</template>

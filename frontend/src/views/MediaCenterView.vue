<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import {
  Cake,
  Camera,
  Download,
  History,
  Printer,
  Ribbon,
  Save,
  Search,
  Sparkles,
  Trash2,
} from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { usePersonalStore } from '@/stores/personal'
import { useNotificationsStore } from '@/stores/notifications'
import { usePermissions } from '@/composables/usePermissions'
import { MESES_ES, resizeImageFileToDataUrl } from '@/utils/validators'
import { renderBirthdayPosterCanvas, renderObituaryCanvas } from '@/utils/canvasMediaRenderer'
import { printEsquelaPDF } from '@/utils/officialDocsPdf'
import type { CumpleaneroItem, PaginatedResponse, PersonalRecord, PlantillaMedia } from '@/types'
import PaginationBar from '@/components/common/PaginationBar.vue'

const store = usePersonalStore()
const notif = useNotificationsStore()
const { can } = usePermissions()

const activeTab = ref<'cumpleanos' | 'esquelas' | 'historial'>('cumpleanos')
const allPeople = ref<PersonalRecord[]>([])
const generatingIA = ref(false)
const saving = ref(false)

// ---------------- TAB 1: CUMPLEAÑOS ----------------
const bdayRange = ref<'hoy' | 'semana' | 'mes' | 'todos'>('mes')
const cumpleaneros = ref<CumpleaneroItem[]>([])
const bdayCanvas = ref<HTMLCanvasElement | null>(null)
const bdayForm = reactive({
  personal_id: '',
  grado: 'CAP',
  apellidos_nombres: 'NOMBRE DEL PROFESIONAL',
  tipo_personal: 'militar',
  foto_url: '',
  fecha_label: '',
  intro_text: '',
  mensaje:
    'En este día tan especial, agradecemos el talento, compromiso y valioso aporte que entrega diariamente a nuestra Dirección. Que este nuevo año de vida le traiga salud, éxitos y bendiciones junto a sus seres queridos. ¡Feliz cumpleaños!',
  generado_con_ia: false,
})

async function loadCumpleanos() {
  try {
    const { data } = await api.get<{ items: CumpleaneroItem[] }>('/media/cumpleanos', { params: { rango: bdayRange.value } })
    cumpleaneros.value = data.items
  } catch (err) {
    notif.pushToast(extractApiError(err, 'Error cargando cumpleaños'), 'error')
  }
}

function selectPersonForBday(p: {
  id: string
  grado: string
  apellidos_nombres: string
  tipo_personal?: string
  foto_url?: string | null
  fecha_nacimiento?: string | null
}) {
  bdayForm.personal_id = p.id
  bdayForm.grado = p.grado
  bdayForm.apellidos_nombres = p.apellidos_nombres
  bdayForm.tipo_personal = p.tipo_personal || 'militar'
  bdayForm.foto_url = p.foto_url || ''
  if (p.fecha_nacimiento) {
    const parts = p.fecha_nacimiento.split('-').map(Number)
    if (parts.length === 3) {
      bdayForm.fecha_label = `${String(parts[2]).padStart(2, '0')} de ${MESES_ES[(parts[1] || 1) - 1]}`
    }
  } else {
    bdayForm.fecha_label = ''
  }
  bdayForm.intro_text = `La ${store.direccion?.nombre || 'Dirección'} se complace en felicitar en el día de su cumpleaños a:`
  redrawBday()
}

function onBdayPersonDropdown() {
  const found = allPeople.value.find((p) => p.id === bdayForm.personal_id)
  if (found) selectPersonForBday(found)
}

async function onCustomBdayPhoto(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  try {
    bdayForm.foto_url = await resizeImageFileToDataUrl(file, 640, 0.9)
    redrawBday()
  } catch {
    notif.pushToast('No se pudo cargar la foto', 'error')
  }
}

async function redrawBday() {
  await nextTick()
  if (!bdayCanvas.value) return
  await renderBirthdayPosterCanvas(
    bdayCanvas.value,
    {
      grado: bdayForm.grado,
      apellidos_nombres: bdayForm.apellidos_nombres,
      tipo_personal: bdayForm.tipo_personal,
      foto_url: bdayForm.foto_url || null,
      intro_text: bdayForm.intro_text || undefined,
      mensaje: bdayForm.mensaje,
      fecha_label: bdayForm.fecha_label || undefined,
    },
    store.direccion,
  )
}

async function generateBdayAI() {
  generatingIA.value = true
  try {
    const { data } = await api.post<{ texto: string; generado_con_ia: boolean; fuente: string }>('/media/generar-texto-ia', {
      tipo: 'cumpleanos',
      personal_id: bdayForm.personal_id || null,
      tono: 'institucional cálido y motivador',
    })
    bdayForm.mensaje = data.texto
    bdayForm.generado_con_ia = data.generado_con_ia
    notif.pushToast(data.generado_con_ia ? `Dedicatoria generada con ${data.fuente}` : 'Dedicatoria institucional generada', 'success')
    redrawBday()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    generatingIA.value = false
  }
}

function downloadCanvasPng(canvasEl: HTMLCanvasElement | null, filename: string) {
  if (!canvasEl) return
  const link = document.createElement('a')
  link.download = filename
  link.href = canvasEl.toDataURL('image/png', 1.0)
  link.click()
}

async function saveBdayToHistory() {
  saving.value = true
  try {
    await api.post('/media/plantillas', {
      tipo: 'cumpleanos',
      personal_id: bdayForm.personal_id || null,
      titulo: `Cumpleaños: ${bdayForm.grado} ${bdayForm.apellidos_nombres}`,
      dedicatoria: bdayForm.mensaje,
      datos_json: {
        grado: bdayForm.grado,
        apellidos_nombres: bdayForm.apellidos_nombres,
        fecha_label: bdayForm.fecha_label,
      },
      imagen_url: bdayCanvas.value ? bdayCanvas.value.toDataURL('image/jpeg', 0.72) : null,
      generado_con_ia: bdayForm.generado_con_ia,
    })
    notif.pushToast('Afiche guardado en el historial', 'success')
    await loadHistorial()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

// ---------------- TAB 2: ESQUELAS DE FALLECIMIENTO ----------------
const obitCanvas = ref<HTMLCanvasElement | null>(null)
const obitForm = reactive({
  personal_id: '',
  es_familiar: true,
  parentesco: 'Madre',
  nombre_fallecido: '',
  titulo: 'ACUERDO DE DUELO',
  lugar_velorio: '',
  fecha_sepelio: '',
  dedicatoria:
    'El Director y todo el personal militar y no militar que integra nuestra Dirección se unen al profundo duelo que embarga a la familia, elevando oraciones por el eterno descanso de su alma.',
  generado_con_ia: false,
})

const selectedObitPerson = computed(() => allPeople.value.find((p) => p.id === obitForm.personal_id) || null)

const computedObitDisplayName = computed(() => {
  if (obitForm.es_familiar) {
    return obitForm.nombre_fallecido.trim() || 'NOMBRE DEL FAMILIAR FALLECIDO'
  }
  if (selectedObitPerson.value) {
    return `${selectedObitPerson.value.grado} ${selectedObitPerson.value.apellidos_nombres}`
  }
  return obitForm.nombre_fallecido.trim() || 'NOMBRE DEL PROFESIONAL'
})

const computedObitSubtitle = computed(() => {
  if (obitForm.es_familiar && selectedObitPerson.value) {
    return `Quien en vida fuera ${obitForm.parentesco || 'familiar'} de ${selectedObitPerson.value.grado} ${selectedObitPerson.value.apellidos_nombres}`
  }
  return 'Sensible fallecimiento de nuestro apreciado compañero de armas'
})

async function redrawObit() {
  await nextTick()
  if (!obitCanvas.value) return
  const today = new Date()
  const fechaStr = `${store.direccion?.guarnicion || 'Fuerte Tiuna'}, ${today.getDate()} de ${MESES_ES[today.getMonth()]} de ${today.getFullYear()}`
  await renderObituaryCanvas(
    obitCanvas.value,
    {
      titulo: obitForm.titulo,
      nombre_fallecido: computedObitDisplayName.value,
      subtitulo: computedObitSubtitle.value,
      dedicatoria: obitForm.dedicatoria,
      lugar_velorio: obitForm.lugar_velorio || undefined,
      fecha_sepelio: obitForm.fecha_sepelio || undefined,
      guarnicion_fecha: fechaStr,
    },
    store.direccion,
  )
}

async function generateObitAI() {
  generatingIA.value = true
  try {
    const { data } = await api.post<{ texto: string; generado_con_ia: boolean; fuente: string }>('/media/generar-texto-ia', {
      tipo: 'esquela',
      personal_id: obitForm.personal_id || null,
      es_familiar: obitForm.es_familiar,
      parentesco: obitForm.parentesco || null,
      nombre_fallecido: obitForm.nombre_fallecido || null,
      lugar_velorio: obitForm.lugar_velorio || null,
      fecha_sepelio: obitForm.fecha_sepelio || null,
    })
    obitForm.dedicatoria = data.texto
    obitForm.generado_con_ia = data.generado_con_ia
    notif.pushToast(data.generado_con_ia ? `Acuerdo redactado con ${data.fuente}` : 'Acuerdo de duelo generado', 'success')
    redrawObit()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    generatingIA.value = false
  }
}

function handlePrintEsquela() {
  printEsquelaPDF(
    {
      titulo: obitForm.titulo,
      nombreFallecido: computedObitDisplayName.value,
      subtitulo: computedObitSubtitle.value,
      dedicatoria: obitForm.dedicatoria,
      lugarVelorio: obitForm.lugar_velorio || undefined,
      fechaSepelio: obitForm.fecha_sepelio || undefined,
    },
    store.direccion,
  )
}

async function saveObitToHistory() {
  saving.value = true
  try {
    await api.post('/media/plantillas', {
      tipo: 'esquela',
      personal_id: obitForm.personal_id || null,
      titulo: `Esquela: ${computedObitDisplayName.value}`,
      dedicatoria: obitForm.dedicatoria,
      datos_json: {
        es_familiar: obitForm.es_familiar,
        parentesco: obitForm.parentesco,
        nombre_fallecido: computedObitDisplayName.value,
        lugar_velorio: obitForm.lugar_velorio,
        fecha_sepelio: obitForm.fecha_sepelio,
      },
      imagen_url: obitCanvas.value ? obitCanvas.value.toDataURL('image/jpeg', 0.72) : null,
      generado_con_ia: obitForm.generado_con_ia,
    })
    notif.pushToast('Esquela guardada en el historial', 'success')
    await loadHistorial()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

// ---------------- TAB 3: HISTORIAL ----------------
const historial = ref<PlantillaMedia[]>([])
const histMeta = reactive({ page: 1, page_size: 12, total: 0, total_pages: 1, search: '', tipo: '' })

async function loadHistorial() {
  const { data } = await api.get<PaginatedResponse<PlantillaMedia>>('/media/plantillas', {
    params: {
      search: histMeta.search || undefined,
      tipo: histMeta.tipo || undefined,
      page: histMeta.page,
      page_size: histMeta.page_size,
    },
  })
  historial.value = data.items
  histMeta.total = data.total
  histMeta.total_pages = data.total_pages
}

async function deleteHistItem(id: string) {
  try {
    await api.delete(`/media/plantillas/${id}`)
    notif.pushToast('Arte eliminado del historial', 'warning')
    await loadHistorial()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  }
}

watch(bdayRange, loadCumpleanos)
watch(() => [bdayForm.grado, bdayForm.apellidos_nombres, bdayForm.intro_text, bdayForm.mensaje, bdayForm.fecha_label, activeTab.value], () => {
  if (activeTab.value === 'cumpleanos') redrawBday()
})
watch(() => [obitForm.personal_id, obitForm.es_familiar, obitForm.parentesco, obitForm.nombre_fallecido, obitForm.titulo, obitForm.lugar_velorio, obitForm.fecha_sepelio, obitForm.dedicatoria, activeTab.value], () => {
  if (activeTab.value === 'esquelas') redrawObit()
})
watch(() => [histMeta.search, histMeta.tipo, histMeta.page_size], () => {
  histMeta.page = 1
  loadHistorial()
})

onMounted(async () => {
  await store.loadCatalogs()
  const [peopleRes] = await Promise.all([api.get<PersonalRecord[]>('/personal'), loadCumpleanos(), loadHistorial()])
  allPeople.value = peopleRes.data
  if (cumpleaneros.value.length) {
    selectPersonForBday(cumpleaneros.value[0])
  } else if (allPeople.value.length) {
    selectPersonForBday(allPeople.value[0])
  } else {
    redrawBday()
  }
  if (allPeople.value.length) obitForm.personal_id = allPeople.value[0].id
})
</script>

<template>
  <div class="space-y-4">
    <!-- Tabs -->
    <div class="flex flex-wrap gap-2 p-1.5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
      <button
        type="button"
        class="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition"
        :class="activeTab === 'cumpleanos' ? 'bg-emerald-600 text-white shadow' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'"
        @click="activeTab = 'cumpleanos'"
      >
        <Cake class="w-4 h-4" /> Afiches de Cumpleaños (HD)
      </button>
      <button
        type="button"
        class="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition"
        :class="activeTab === 'esquelas' ? 'bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 shadow' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'"
        @click="activeTab = 'esquelas'"
      >
        <Ribbon class="w-4 h-4" /> Esquelas de Fallecimiento
      </button>
      <button
        type="button"
        class="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition"
        :class="activeTab === 'historial' ? 'bg-emerald-600 text-white shadow' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'"
        @click="activeTab = 'historial'"
      >
        <History class="w-4 h-4" /> Historial ({{ histMeta.total }})
      </button>
    </div>

    <!-- TAB 1: CUMPLEAÑOS -->
    <div v-if="activeTab === 'cumpleanos'" class="grid grid-cols-1 xl:grid-cols-12 gap-5">
      <div class="xl:col-span-6 space-y-4">
        <!-- Próximos Cumpleañeros -->
        <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm space-y-3">
          <div class="flex items-center justify-between gap-2">
            <h3 class="font-bold text-sm flex items-center gap-1.5"><Cake class="w-4 h-4 text-amber-500" /> Cumpleañeros de la Dirección</h3>
            <select v-model="bdayRange" class="px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
              <option value="hoy">Hoy</option>
              <option value="semana">Próximos 7 días</option>
              <option value="mes">Este mes</option>
              <option value="todos">Todos con fecha</option>
            </select>
          </div>
          <div v-if="!cumpleaneros.length" class="text-xs text-slate-400 py-2">
            No hay cumpleañeros en este rango. Puedes elegir cualquier miembro de la nómina abajo.
          </div>
          <div v-else class="flex flex-wrap gap-2 max-h-36 overflow-y-auto">
            <button
              v-for="c in cumpleaneros"
              :key="c.id"
              type="button"
              class="px-3 py-1.5 rounded-xl border text-left text-xs transition"
              :class="
                bdayForm.personal_id === c.id
                  ? 'bg-emerald-600 text-white border-emerald-600'
                  : 'border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800'
              "
              @click="selectPersonForBday(c)"
            >
              <p class="font-bold">{{ c.grado }} {{ c.apellidos_nombres }}</p>
              <p class="text-[10px] opacity-80">{{ c.es_hoy ? '🎉 ¡HOY!' : `En ${c.dias_restantes} días` }} · {{ c.fecha_nacimiento }}</p>
            </button>
          </div>
        </div>

        <!-- Editor del Afiche -->
        <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm space-y-3.5">
          <h3 class="font-bold text-sm">Personalizar Afiche de Cumpleaños (1080 × 1350 PNG)</h3>

          <div>
            <label class="block text-xs font-semibold mb-1">Seleccionar Personal</label>
            <select v-model="bdayForm.personal_id" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" @change="onBdayPersonDropdown">
              <option value="">Personalizado...</option>
              <option v-for="p in allPeople" :key="p.id" :value="p.id">{{ p.grado }} {{ p.apellidos_nombres }}</option>
            </select>
          </div>

          <div class="grid grid-cols-3 gap-2.5">
            <div>
              <label class="block text-xs font-semibold mb-1">Grado (Insignia)</label>
              <input v-model="bdayForm.grado" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs uppercase font-bold" />
            </div>
            <div class="col-span-2">
              <label class="block text-xs font-semibold mb-1">Nombre en Cinta Dorada</label>
              <input v-model="bdayForm.apellidos_nombres" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs uppercase" />
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-3">
            <label class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-xs font-semibold cursor-pointer">
              <Camera class="w-3.5 h-3.5" /> Cambiar Fotografía
              <input type="file" accept="image/*" class="hidden" @change="onCustomBdayPhoto" />
            </label>
            <input v-model="bdayForm.fecha_label" placeholder="Ej. 15 de Diciembre (opcional)" class="flex-1 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
          </div>

          <div>
            <div class="flex items-center justify-between mb-1">
              <label class="text-xs font-semibold">Dedicatoria / Mensaje Central</label>
              <button
                v-if="can('media:create')"
                type="button"
                :disabled="generatingIA"
                class="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-500/15 text-amber-600 dark:text-amber-300 hover:bg-amber-500/25 text-[11px] font-bold"
                @click="generateBdayAI"
              >
                <Sparkles class="w-3.5 h-3.5" /> {{ generatingIA ? 'Redactando...' : 'Redactar con Gemini IA' }}
              </button>
            </div>
            <textarea v-model="bdayForm.mensaje" rows="4" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
          </div>

          <div class="flex flex-wrap gap-2 pt-2">
            <button
              type="button"
              class="flex-1 inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow"
              @click="downloadCanvasPng(bdayCanvas, `cumpleanos_${bdayForm.apellidos_nombres.replace(/\s+/g, '_')}.png`)"
            >
              <Download class="w-4 h-4" /> Descargar PNG HD (WhatsApp)
            </button>
            <button
              v-if="can('media:create')"
              type="button"
              :disabled="saving"
              class="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-bold"
              @click="saveBdayToHistory"
            >
              <Save class="w-4 h-4" /> Guardar
            </button>
          </div>
        </div>
      </div>

      <!-- Preview Canvas HD -->
      <div class="xl:col-span-6 flex flex-col items-center justify-start">
        <div class="w-full max-w-[460px] rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-950 p-3 shadow-2xl">
          <canvas ref="bdayCanvas" class="w-full h-auto rounded-xl block" />
        </div>
        <p class="text-[11px] text-slate-500 mt-2">Resolución nativa exportada: 1080 × 1350 px (formato vertical HD para WhatsApp).</p>
      </div>
    </div>

    <!-- TAB 2: ESQUELAS DE FALLECIMIENTO -->
    <div v-if="activeTab === 'esquelas'" class="grid grid-cols-1 xl:grid-cols-12 gap-5">
      <div class="xl:col-span-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm space-y-4">
        <div>
          <h3 class="font-bold text-base">Generador de Esquelas y Acuerdos de Duelo</h3>
          <p class="text-xs text-slate-500">Para fallecimiento de un miembro de la Dirección o de un familiar directo.</p>
        </div>

        <div class="grid grid-cols-2 gap-2 p-1 rounded-xl bg-slate-100 dark:bg-slate-800">
          <button
            type="button"
            class="py-2 rounded-lg text-xs font-bold transition"
            :class="obitForm.es_familiar ? 'bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-900' : 'text-slate-600 dark:text-slate-300'"
            @click="obitForm.es_familiar = true"
          >
            Familiar Directo
          </button>
          <button
            type="button"
            class="py-2 rounded-lg text-xs font-bold transition"
            :class="!obitForm.es_familiar ? 'bg-slate-900 text-white dark:bg-slate-100 dark:text-slate-900' : 'text-slate-600 dark:text-slate-300'"
            @click="obitForm.es_familiar = false"
          >
            Miembro de la Unidad
          </button>
        </div>

        <div class="space-y-3">
          <div>
            <label class="block text-xs font-semibold mb-1">{{ obitForm.es_familiar ? 'Personal de la Dirección (Deudo)' : 'Personal Fallecido' }}</label>
            <select v-model="obitForm.personal_id" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
              <option value="">Seleccione...</option>
              <option v-for="p in allPeople" :key="p.id" :value="p.id">{{ p.grado }} {{ p.apellidos_nombres }}</option>
            </select>
          </div>

          <div v-if="obitForm.es_familiar" class="grid grid-cols-3 gap-2.5">
            <div>
              <label class="block text-xs font-semibold mb-1">Parentesco</label>
              <input v-model="obitForm.parentesco" placeholder="Madre, Padre..." class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
            </div>
            <div class="col-span-2">
              <label class="block text-xs font-semibold mb-1">Nombre Completo del Fallecido</label>
              <input v-model="obitForm.nombre_fallecido" placeholder="Nombres y Apellidos" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs uppercase" />
            </div>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <div>
              <label class="block text-xs font-semibold mb-1">Lugar de Velatorio (Opcional)</label>
              <input v-model="obitForm.lugar_velorio" placeholder="Ej. Funeraria Vallés, Capilla II" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
            </div>
            <div>
              <label class="block text-xs font-semibold mb-1">Fecha / Hora Sepelio (Opcional)</label>
              <input v-model="obitForm.fecha_sepelio" placeholder="Ej. Mañana 14:00 Hrs, Cementerio del Este" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
            </div>
          </div>

          <div>
            <div class="flex items-center justify-between mb-1">
              <label class="text-xs font-semibold">Texto del Acuerdo de Duelo</label>
              <button
                v-if="can('media:create')"
                type="button"
                :disabled="generatingIA"
                class="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-amber-500/15 text-amber-600 dark:text-amber-300 text-[11px] font-bold"
                @click="generateObitAI"
              >
                <Sparkles class="w-3.5 h-3.5" /> {{ generatingIA ? 'Redactando...' : 'Redactar con Gemini IA' }}
              </button>
            </div>
            <textarea v-model="obitForm.dedicatoria" rows="5" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
          </div>

          <div class="flex flex-wrap gap-2 pt-2">
            <button
              type="button"
              class="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 text-xs font-bold shadow"
              @click="downloadCanvasPng(obitCanvas, `esquela_${computedObitDisplayName.replace(/\s+/g, '_')}.png`)"
            >
              <Download class="w-4 h-4" /> Descargar PNG
            </button>
            <button
              type="button"
              class="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow"
              @click="handlePrintEsquela"
            >
              <Printer class="w-4 h-4" /> Imprimir PDF
            </button>
            <button
              v-if="can('media:create')"
              type="button"
              :disabled="saving"
              class="inline-flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-bold"
              @click="saveObitToHistory"
            >
              <Save class="w-4 h-4" /> Guardar
            </button>
          </div>
        </div>
      </div>

      <div class="xl:col-span-6 flex flex-col items-center justify-start">
        <div class="w-full max-w-[460px] rounded-2xl border border-slate-800 bg-black p-3 shadow-2xl">
          <canvas ref="obitCanvas" class="w-full h-auto rounded-xl block" />
        </div>
      </div>
    </div>

    <!-- TAB 3: HISTORIAL PAGINADO -->
    <div v-if="activeTab === 'historial'" class="space-y-4">
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-wrap gap-2">
        <div class="relative flex-1 min-w-[200px] max-w-xs">
          <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input v-model="histMeta.search" type="text" placeholder="Buscar arte guardado..." class="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
        </div>
        <select v-model="histMeta.tipo" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
          <option value="">Todos los tipos</option>
          <option value="cumpleanos">Cumpleaños</option>
          <option value="esquela">Esquelas</option>
        </select>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        <div v-if="!historial.length" class="col-span-full rounded-2xl border border-dashed border-slate-300 dark:border-slate-700 p-10 text-center text-xs text-slate-400">
          No hay artes guardados en el historial todavía.
        </div>
        <div v-for="item in historial" :key="item.id" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm flex flex-col">
          <img v-if="item.imagen_url" :src="item.imagen_url" :alt="item.titulo" class="w-full aspect-[4/5] object-cover bg-slate-950" />
          <div class="p-3 space-y-1.5 flex-1 flex flex-col justify-between">
            <div>
              <span class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase" :class="item.tipo === 'cumpleanos' ? 'bg-emerald-500/15 text-emerald-600' : 'bg-slate-500/20 text-slate-400'">
                {{ item.tipo }}
              </span>
              <p class="font-bold text-xs mt-1 line-clamp-1">{{ item.titulo }}</p>
              <p class="text-[11px] text-slate-500 line-clamp-2 mt-0.5">{{ item.dedicatoria }}</p>
            </div>
            <div class="flex items-center justify-between pt-2 border-t border-slate-100 dark:border-slate-800">
              <a v-if="item.imagen_url" :href="item.imagen_url" :download="`${item.tipo}_${item.id.slice(0, 6)}.jpg`" class="text-xs font-bold text-emerald-600 hover:underline flex items-center gap-1">
                <Download class="w-3.5 h-3.5" /> Descargar
              </a>
              <button v-if="can('media:create')" type="button" class="p-1 text-rose-500 hover:bg-rose-500/10 rounded-lg" @click="deleteHistItem(item.id)">
                <Trash2 class="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      </div>

      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
        <PaginationBar
          :page="histMeta.page"
          :total-pages="histMeta.total_pages"
          :total="histMeta.total"
          :page-size="histMeta.page_size"
          @update:page="(p) => { histMeta.page = p; loadHistorial() }"
          @update:page-size="(s) => { histMeta.page_size = s }"
        />
      </div>
    </div>
  </div>
</template>

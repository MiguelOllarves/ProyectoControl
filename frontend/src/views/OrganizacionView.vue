<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import {
  Briefcase,
  Building2,
  Camera,
  Check,
  KeyRound,
  Layers,
  Pencil,
  Plus,
  Save,
  Search,
  ShieldCheck,
  Trash2,
  UserPlus,
  Users,
  X,
} from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { usePersonalStore } from '@/stores/personal'
import { useNotificationsStore } from '@/stores/notifications'
import { usePermissions } from '@/composables/usePermissions'
import { ALL_GRADOS_WITH_CIVIL, resizeImageFileToDataUrl } from '@/utils/validators'
import { ROLE_META } from '@/utils/rbac'
import type { Cargo, Departamento, Direccion, PaginatedResponse, PermissionCatalogItem, UserProfile, UserRole } from '@/types'
import PaginationBar from '@/components/common/PaginationBar.vue'
import ConfirmModal from '@/components/common/ConfirmModal.vue'

const store = usePersonalStore()
const notif = useNotificationsStore()
const { can } = usePermissions()

const activeTab = ref<'direccion' | 'departamentos' | 'cargos' | 'usuarios'>('direccion')
const saving = ref(false)

// ---------------- TAB 1: DIRECCIÓN ----------------
const dirForm = reactive({
  nombre: '',
  siglas: '',
  membrete_linea1: 'REPÚBLICA BOLIVARIANA DE VENEZUELA',
  membrete_linea2: 'MINISTERIO DEL PODER POPULAR PARA LA DEFENSA',
  membrete_linea3: 'EJÉRCITO BOLIVARIANO',
  membrete_linea4: '',
  guarnicion: 'Fuerte Tiuna',
  director_grado: '',
  director_nombre: '',
  director_cargo: '',
  subdirector_grado: '',
  subdirector_nombre: '',
  subdirector_cargo: '',
  jefe_personal_grado: '',
  jefe_personal_nombre: '',
  jefe_personal_cargo: '',
  logo_url: '',
  escudo_url: '',
  gemini_api_key: '',
})
const geminiConfigured = ref(false)

async function loadDireccion() {
  try {
    const { data } = await api.get<Direccion>('/organizacion/direccion')
    store.direccion = data
    dirForm.nombre = data.nombre
    dirForm.siglas = data.siglas
    dirForm.membrete_linea1 = data.membrete_linea1
    dirForm.membrete_linea2 = data.membrete_linea2
    dirForm.membrete_linea3 = data.membrete_linea3
    dirForm.membrete_linea4 = data.membrete_linea4
    dirForm.guarnicion = data.guarnicion
    dirForm.director_grado = data.director_grado || ''
    dirForm.director_nombre = data.director_nombre || ''
    dirForm.director_cargo = data.director_cargo || ''
    dirForm.subdirector_grado = data.subdirector_grado || ''
    dirForm.subdirector_nombre = data.subdirector_nombre || ''
    dirForm.subdirector_cargo = data.subdirector_cargo || ''
    dirForm.jefe_personal_grado = data.jefe_personal_grado || ''
    dirForm.jefe_personal_nombre = data.jefe_personal_nombre || ''
    dirForm.jefe_personal_cargo = data.jefe_personal_cargo || ''
    dirForm.logo_url = data.logo_url || ''
    dirForm.escudo_url = data.escudo_url || ''
    dirForm.gemini_api_key = ''
    geminiConfigured.value = data.gemini_configured
  } catch (err) {
    notif.pushToast(extractApiError(err, 'No se pudo cargar la Dirección'), 'error')
  }
}

async function onUploadBrand(event: Event, field: 'logo_url' | 'escudo_url') {
  const file = (event.target as HTMLInputElement).files?.[0]
  if (!file) return
  try {
    dirForm[field] = await resizeImageFileToDataUrl(file, 480, 0.9)
  } catch {
    notif.pushToast('No se pudo leer la imagen', 'error')
  }
}

async function saveDireccion() {
  saving.value = true
  try {
    const payload: Record<string, unknown> = { ...dirForm }
    if (!dirForm.gemini_api_key.trim()) delete payload.gemini_api_key
    const { data } = await api.put<Direccion>('/organizacion/direccion', payload)
    store.direccion = data
    geminiConfigured.value = data.gemini_configured
    dirForm.gemini_api_key = ''
    notif.pushToast('Configuración institucional guardada', 'success')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

// ---------------- TAB 2: DEPARTAMENTOS ----------------
const deptos = ref<Departamento[]>([])
const deptoMeta = reactive({ page: 1, page_size: 10, total: 0, total_pages: 1, search: '' })
const deptoModal = ref(false)
const editingDepto = ref<Departamento | null>(null)
const deletingDepto = ref<Departamento | null>(null)
const deptoForm = reactive({ codigo: '', nombre: '', siglas: '', jefe_grado: '', jefe_nombre: '', descripcion: '' })

async function loadDeptos() {
  const { data } = await api.get<PaginatedResponse<Departamento>>('/organizacion/departamentos', {
    params: { search: deptoMeta.search || undefined, page: deptoMeta.page, page_size: deptoMeta.page_size },
  })
  deptos.value = data.items
  deptoMeta.total = data.total
  deptoMeta.total_pages = data.total_pages
}

function openDeptoModal(d?: Departamento) {
  editingDepto.value = d || null
  deptoForm.codigo = d?.codigo || ''
  deptoForm.nombre = d?.nombre || ''
  deptoForm.siglas = d?.siglas || ''
  deptoForm.jefe_grado = d?.jefe_grado || ''
  deptoForm.jefe_nombre = d?.jefe_nombre || ''
  deptoForm.descripcion = d?.descripcion || ''
  deptoModal.value = true
}

async function saveDepto() {
  saving.value = true
  try {
    if (editingDepto.value) {
      await api.put(`/organizacion/departamentos/${editingDepto.value.id}`, {
        nombre: deptoForm.nombre,
        siglas: deptoForm.siglas,
        jefe_grado: deptoForm.jefe_grado || null,
        jefe_nombre: deptoForm.jefe_nombre || null,
        descripcion: deptoForm.descripcion || null,
      })
      notif.pushToast('Departamento actualizado', 'success')
    } else {
      await api.post('/organizacion/departamentos', {
        codigo: deptoForm.codigo,
        nombre: deptoForm.nombre,
        siglas: deptoForm.siglas,
        jefe_grado: deptoForm.jefe_grado || null,
        jefe_nombre: deptoForm.jefe_nombre || null,
        descripcion: deptoForm.descripcion || null,
      })
      notif.pushToast('Departamento creado', 'success')
    }
    deptoModal.value = false
    await Promise.all([loadDeptos(), store.loadCatalogs()])
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

async function confirmDeleteDepto() {
  if (!deletingDepto.value) return
  saving.value = true
  try {
    await api.delete(`/organizacion/departamentos/${deletingDepto.value.id}`)
    notif.pushToast('Departamento eliminado', 'warning')
    deletingDepto.value = null
    await Promise.all([loadDeptos(), store.loadCatalogs()])
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

// ---------------- TAB 3: CARGOS ----------------
const cargos = ref<Cargo[]>([])
const cargoMeta = reactive({ page: 1, page_size: 10, total: 0, total_pages: 1, search: '', departamento_id: '', aplica_a: '' })
const cargoModal = ref(false)
const editingCargo = ref<Cargo | null>(null)
const deletingCargo = ref<Cargo | null>(null)
const cargoForm = reactive({
  departamento_id: '',
  nombre: '',
  codigo: '',
  es_jefatura: false,
  nivel_mando: 3,
  aplica_a: 'ambos' as 'militar' | 'no_militar' | 'ambos',
  descripcion: '',
})

async function loadCargos() {
  const { data } = await api.get<PaginatedResponse<Cargo>>('/organizacion/cargos', {
    params: {
      departamento_id: cargoMeta.departamento_id || undefined,
      aplica_a: cargoMeta.aplica_a || undefined,
      search: cargoMeta.search || undefined,
      page: cargoMeta.page,
      page_size: cargoMeta.page_size,
    },
  })
  cargos.value = data.items
  cargoMeta.total = data.total
  cargoMeta.total_pages = data.total_pages
}

function openCargoModal(c?: Cargo) {
  editingCargo.value = c || null
  cargoForm.departamento_id = c?.departamento_id || store.departamentos[0]?.id || ''
  cargoForm.nombre = c?.nombre || ''
  cargoForm.codigo = c?.codigo || ''
  cargoForm.es_jefatura = c?.es_jefatura || false
  cargoForm.nivel_mando = c?.nivel_mando || 3
  cargoForm.aplica_a = c?.aplica_a || 'ambos'
  cargoForm.descripcion = c?.descripcion || ''
  cargoModal.value = true
}

async function saveCargo() {
  saving.value = true
  try {
    const payload = {
      departamento_id: cargoForm.departamento_id,
      nombre: cargoForm.nombre,
      codigo: cargoForm.codigo || null,
      es_jefatura: cargoForm.es_jefatura,
      nivel_mando: Number(cargoForm.nivel_mando),
      aplica_a: cargoForm.aplica_a,
      descripcion: cargoForm.descripcion || null,
    }
    if (editingCargo.value) {
      await api.put(`/organizacion/cargos/${editingCargo.value.id}`, payload)
      notif.pushToast('Cargo actualizado', 'success')
    } else {
      await api.post('/organizacion/cargos', payload)
      notif.pushToast('Cargo creado', 'success')
    }
    cargoModal.value = false
    await Promise.all([loadCargos(), store.loadCatalogs()])
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

async function confirmDeleteCargo() {
  if (!deletingCargo.value) return
  saving.value = true
  try {
    await api.delete(`/organizacion/cargos/${deletingCargo.value.id}`)
    notif.pushToast('Cargo eliminado', 'warning')
    deletingCargo.value = null
    await Promise.all([loadCargos(), store.loadCatalogs()])
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

// ---------------- TAB 4: USUARIOS Y PERMISOS GRANULARES ----------------
const users = ref<UserProfile[]>([])
const permsCatalog = ref<PermissionCatalogItem[]>([])
const userModal = ref(false)
const editingUser = ref<UserProfile | null>(null)
const userSearch = ref('')
const userForm = reactive({
  email: '',
  password: '',
  apellidos_nombres: '',
  cedula: '',
  grado: '',
  cargo: '',
  role: 'operador' as UserRole,
  dependencia_id: '',
  departamento_id: '',
  activo: true,
  custom_permissions: [] as string[],
})

const groupedPerms = computed(() => {
  const map: Record<string, PermissionCatalogItem[]> = {}
  for (const p of permsCatalog.value) {
    if (!map[p.modulo]) map[p.modulo] = []
    map[p.modulo].push(p)
  }
  return map
})

const filteredUsers = computed(() => {
  const q = userSearch.value.trim().toLowerCase()
  if (!q) return users.value
  return users.value.filter(
    (u) => u.apellidos_nombres.toLowerCase().includes(q) || u.email.toLowerCase().includes(q) || (u.cedula || '').includes(q),
  )
})

async function loadUsersAndCatalog() {
  const [catRes, usrRes] = await Promise.all([
    api.get<{ permissions: PermissionCatalogItem[] }>('/organizacion/permisos-catalogo'),
    can('users:manage') ? api.get<UserProfile[]>('/settings/users') : Promise.resolve({ data: [] as UserProfile[] }),
  ])
  permsCatalog.value = catRes.data.permissions || []
  users.value = usrRes.data
}

function openUserModal(u?: UserProfile) {
  editingUser.value = u || null
  userForm.email = u?.email || ''
  userForm.password = ''
  userForm.apellidos_nombres = u?.apellidos_nombres || ''
  userForm.cedula = u?.cedula || ''
  userForm.grado = u?.grado || ''
  userForm.cargo = u?.cargo || ''
  userForm.role = u?.role || 'operador'
  userForm.dependencia_id = u?.dependencia_id || store.dependencias[0]?.id || ''
  userForm.departamento_id = u?.departamento_id || ''
  userForm.activo = u ? u.activo : true
  userForm.custom_permissions = [...(u?.custom_permissions || [])]
  userModal.value = true
}

function togglePerm(key: string) {
  const idx = userForm.custom_permissions.indexOf(key)
  if (idx >= 0) userForm.custom_permissions.splice(idx, 1)
  else userForm.custom_permissions.push(key)
}

async function saveUser() {
  saving.value = true
  try {
    if (editingUser.value) {
      await api.put(`/settings/users/${editingUser.value.id}`, {
        role: userForm.role,
        dependencia_id: userForm.dependencia_id || null,
        departamento_id: userForm.departamento_id || null,
        cargo: userForm.cargo || null,
        activo: userForm.activo,
        custom_permissions: userForm.custom_permissions,
      })
      notif.pushToast('Usuario y permisos actualizados', 'success')
    } else {
      await api.post('/settings/users', {
        email: userForm.email,
        password: userForm.password,
        apellidos_nombres: userForm.apellidos_nombres,
        cedula: userForm.cedula || null,
        grado: userForm.grado || null,
        cargo: userForm.cargo || null,
        role: userForm.role,
        dependencia_id: userForm.dependencia_id || null,
        departamento_id: userForm.departamento_id || null,
        custom_permissions: userForm.custom_permissions,
      })
      notif.pushToast('Usuario operativo creado en tu Dirección', 'success')
    }
    userModal.value = false
    await loadUsersAndCatalog()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

watch(() => [deptoMeta.search, deptoMeta.page_size], () => { deptoMeta.page = 1; loadDeptos() })
watch(() => [cargoMeta.search, cargoMeta.departamento_id, cargoMeta.aplica_a, cargoMeta.page_size], () => { cargoMeta.page = 1; loadCargos() })

onMounted(async () => {
  await store.loadCatalogs()
  await Promise.all([loadDireccion(), loadDeptos(), loadCargos(), loadUsersAndCatalog()])
})
</script>

<template>
  <div class="space-y-5">
    <!-- Selector de Tabs -->
    <div class="flex flex-wrap gap-2 p-1.5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
      <button
        type="button"
        class="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition"
        :class="activeTab === 'direccion' ? 'bg-emerald-600 text-white shadow' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'"
        @click="activeTab = 'direccion'"
      >
        <Building2 class="w-4 h-4" /> Nivel 1 · Dirección y Membrete
      </button>
      <button
        type="button"
        class="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition"
        :class="activeTab === 'departamentos' ? 'bg-emerald-600 text-white shadow' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'"
        @click="activeTab = 'departamentos'"
      >
        <Layers class="w-4 h-4" /> Nivel 2 · Departamentos ({{ deptoMeta.total }})
      </button>
      <button
        type="button"
        class="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition"
        :class="activeTab === 'cargos' ? 'bg-emerald-600 text-white shadow' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'"
        @click="activeTab = 'cargos'"
      >
        <Briefcase class="w-4 h-4" /> Nivel 3 · Cargos ({{ cargoMeta.total }})
      </button>
      <button
        v-if="can('users:manage')"
        type="button"
        class="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-bold transition"
        :class="activeTab === 'usuarios' ? 'bg-emerald-600 text-white shadow' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'"
        @click="activeTab = 'usuarios'"
      >
        <Users class="w-4 h-4" /> Usuarios y Permisos ({{ users.length }})
      </button>
    </div>

    <!-- TAB 1: DIRECCIÓN -->
    <div v-if="activeTab === 'direccion'" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 sm:p-6 shadow-sm space-y-6">
      <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
        <div>
          <h2 class="font-bold text-base">Configuración de Dirección / Unidad Superior</h2>
          <p class="text-xs text-slate-500">Estos datos alimentan automáticamente Boletas de Permiso, Roles de Guardia, Orden del Día y Afiches.</p>
        </div>
        <button
          v-if="can('organizacion:manage')"
          type="button"
          :disabled="saving"
          class="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow disabled:opacity-50"
          @click="saveDireccion"
        >
          <Save class="w-4 h-4" /> {{ saving ? 'Guardando...' : 'Guardar Configuración' }}
        </button>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label class="block text-xs font-semibold mb-1">Nombre Oficial de la Dirección</label>
          <input v-model="dirForm.nombre" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-semibold mb-1">Siglas</label>
            <input v-model="dirForm.siglas" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm uppercase" />
          </div>
          <div>
            <label class="block text-xs font-semibold mb-1">Guarnición / Ubicación</label>
            <input v-model="dirForm.guarnicion" type="text" class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
          </div>
        </div>

        <!-- Membrete Oficial 4 líneas -->
        <div class="md:col-span-2 grid grid-cols-1 sm:grid-cols-2 gap-3 p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-800">
          <p class="sm:col-span-2 text-xs font-bold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">Membrete Oficial (4 líneas)</p>
          <input v-model="dirForm.membrete_linea1" type="text" placeholder="Línea 1" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs" />
          <input v-model="dirForm.membrete_linea2" type="text" placeholder="Línea 2" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs" />
          <input v-model="dirForm.membrete_linea3" type="text" placeholder="Línea 3" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs" />
          <input v-model="dirForm.membrete_linea4" type="text" placeholder="Línea 4 (Dirección)" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs" />
        </div>

        <!-- Cadena de Mando Superior -->
        <div class="md:col-span-2 grid grid-cols-1 md:grid-cols-3 gap-4">
          <div class="p-4 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2.5">
            <p class="text-xs font-bold uppercase text-amber-600 dark:text-amber-400">Director (Vo.Bo / Decisión)</p>
            <select v-model="dirForm.director_grado" class="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
              <option value="">Grado...</option>
              <option v-for="g in ALL_GRADOS_WITH_CIVIL" :key="g" :value="g">{{ g }}</option>
            </select>
            <input v-model="dirForm.director_nombre" type="text" placeholder="Apellidos y Nombres" class="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs uppercase" />
            <input v-model="dirForm.director_cargo" type="text" placeholder="Cargo oficial" class="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
          </div>

          <div class="p-4 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2.5">
            <p class="text-xs font-bold uppercase text-sky-600 dark:text-sky-400">Subdirector (Revisado por)</p>
            <select v-model="dirForm.subdirector_grado" class="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
              <option value="">Grado...</option>
              <option v-for="g in ALL_GRADOS_WITH_CIVIL" :key="g" :value="g">{{ g }}</option>
            </select>
            <input v-model="dirForm.subdirector_nombre" type="text" placeholder="Apellidos y Nombres" class="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs uppercase" />
            <input v-model="dirForm.subdirector_cargo" type="text" placeholder="Cargo oficial" class="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
          </div>

          <div class="p-4 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2.5">
            <p class="text-xs font-bold uppercase text-emerald-600 dark:text-emerald-400">Jefe de Personal (Elaborado por)</p>
            <select v-model="dirForm.jefe_personal_grado" class="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
              <option value="">Grado...</option>
              <option v-for="g in ALL_GRADOS_WITH_CIVIL" :key="g" :value="g">{{ g }}</option>
            </select>
            <input v-model="dirForm.jefe_personal_nombre" type="text" placeholder="Apellidos y Nombres" class="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs uppercase" />
            <input v-model="dirForm.jefe_personal_cargo" type="text" placeholder="Cargo oficial" class="w-full px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
          </div>
        </div>

        <!-- Logos / Escudos + Gemini API Key -->
        <div class="p-4 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center gap-4">
          <div class="h-16 w-16 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-100 dark:bg-slate-800 flex items-center justify-center overflow-hidden shrink-0">
            <img v-if="dirForm.escudo_url" :src="dirForm.escudo_url" alt="Escudo" class="h-full w-full object-contain" />
            <Camera v-else class="w-6 h-6 text-slate-400" />
          </div>
          <div class="space-y-1.5">
            <p class="text-xs font-bold">Escudo / Emblema de la Dirección</p>
            <p class="text-[11px] text-slate-500">Se inserta como insignia y marca de agua en Afiches y Esquelas.</p>
            <label class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600/15 text-emerald-700 dark:text-emerald-300 text-xs font-semibold cursor-pointer">
              <Camera class="w-3.5 h-3.5" /> Subir Escudo PNG/JPG
              <input type="file" accept="image/*" class="hidden" @change="(e) => onUploadBrand(e, 'escudo_url')" />
            </label>
          </div>
        </div>

        <div class="p-4 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2">
          <div class="flex items-center justify-between">
            <p class="text-xs font-bold flex items-center gap-1.5"><KeyRound class="w-4 h-4 text-amber-500" /> Gemini API Key (IA para Afiches y Esquelas)</p>
            <span class="text-[10px] font-bold px-2 py-0.5 rounded-full" :class="geminiConfigured ? 'bg-emerald-500/15 text-emerald-600' : 'bg-slate-200 dark:bg-slate-800 text-slate-500'">
              {{ geminiConfigured ? 'Configurada' : 'Usa plantilla oficial' }}
            </span>
          </div>
          <input
            v-model="dirForm.gemini_api_key"
            type="password"
            placeholder="AIza... (opcional; deja vacío para mantener la actual)"
            class="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs"
          />
        </div>
      </div>
    </div>

    <!-- TAB 2: DEPARTAMENTOS -->
    <div v-if="activeTab === 'departamentos'" class="space-y-4">
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-wrap items-center justify-between gap-3">
        <div class="relative flex-1 min-w-[200px] max-w-sm">
          <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input v-model="deptoMeta.search" type="text" placeholder="Buscar departamento..." class="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
        </div>
        <button
          v-if="can('organizacion:manage')"
          type="button"
          class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold"
          @click="openDeptoModal()"
        >
          <Plus class="w-4 h-4" /> Nuevo Departamento
        </button>
      </div>

      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs sm:text-sm">
            <thead class="bg-slate-100 dark:bg-slate-800/90 text-[11px] uppercase text-slate-600 dark:text-slate-300">
              <tr>
                <th class="px-4 py-3">Código / Siglas</th>
                <th class="px-4 py-3">Nombre del Departamento / GT</th>
                <th class="px-4 py-3">Jefe de Departamento</th>
                <th class="px-4 py-3 text-center">Cargos</th>
                <th class="px-4 py-3 text-center">Efectivos</th>
                <th class="px-4 py-3 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 dark:divide-slate-800/70">
              <tr v-if="!deptos.length"><td colspan="6" class="px-4 py-8 text-center text-slate-400">Aún no hay departamentos registrados en esta Dirección.</td></tr>
              <tr v-for="d in deptos" :key="d.id" class="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                <td class="px-4 py-2.5"><span class="font-mono font-bold text-emerald-600 dark:text-emerald-400">{{ d.siglas }}</span><p class="text-[10px] text-slate-400">{{ d.codigo }}</p></td>
                <td class="px-4 py-2.5"><p class="font-semibold">{{ d.nombre }}</p><p v-if="d.descripcion" class="text-[11px] text-slate-500">{{ d.descripcion }}</p></td>
                <td class="px-4 py-2.5 text-xs">{{ d.jefe_nombre ? `${d.jefe_grado || ''} ${d.jefe_nombre}` : 'Sin asignar' }}</td>
                <td class="px-4 py-2.5 text-center font-bold">{{ d.cargos_count }}</td>
                <td class="px-4 py-2.5 text-center font-bold">{{ d.personal_count }}</td>
                <td class="px-4 py-2.5 text-right whitespace-nowrap">
                  <button v-if="can('organizacion:manage')" type="button" class="p-1.5 rounded-lg text-sky-500 hover:bg-sky-500/10 mr-1" @click="openDeptoModal(d)"><Pencil class="w-4 h-4" /></button>
                  <button v-if="can('organizacion:manage')" type="button" class="p-1.5 rounded-lg text-rose-500 hover:bg-rose-500/10" @click="deletingDepto = d"><Trash2 class="w-4 h-4" /></button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <PaginationBar
          :page="deptoMeta.page"
          :total-pages="deptoMeta.total_pages"
          :total="deptoMeta.total"
          :page-size="deptoMeta.page_size"
          @update:page="(p) => { deptoMeta.page = p; loadDeptos() }"
          @update:page-size="(s) => { deptoMeta.page_size = s }"
        />
      </div>
    </div>

    <!-- TAB 3: CARGOS -->
    <div v-if="activeTab === 'cargos'" class="space-y-4">
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap items-center gap-2 flex-1">
          <div class="relative min-w-[180px] flex-1 max-w-xs">
            <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input v-model="cargoMeta.search" type="text" placeholder="Buscar cargo..." class="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
          </div>
          <select v-model="cargoMeta.departamento_id" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
            <option value="">Todos los departamentos</option>
            <option v-for="dp in store.departamentos" :key="dp.id" :value="dp.id">{{ dp.nombre }}</option>
          </select>
          <select v-model="cargoMeta.aplica_a" class="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs">
            <option value="">Aplica a: Todos</option>
            <option value="militar">Solo Militar</option>
            <option value="no_militar">Solo No Militar</option>
          </select>
        </div>
        <button
          v-if="can('organizacion:manage')"
          type="button"
          class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold"
          @click="openCargoModal()"
        >
          <Plus class="w-4 h-4" /> Nuevo Cargo
        </button>
      </div>

      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs sm:text-sm">
            <thead class="bg-slate-100 dark:bg-slate-800/90 text-[11px] uppercase text-slate-600 dark:text-slate-300">
              <tr>
                <th class="px-4 py-3">Cargo</th>
                <th class="px-4 py-3">Departamento</th>
                <th class="px-4 py-3">Aplica a</th>
                <th class="px-4 py-3 text-center">Nivel Mando</th>
                <th class="px-4 py-3 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 dark:divide-slate-800/70">
              <tr v-if="!cargos.length"><td colspan="5" class="px-4 py-8 text-center text-slate-400">Sin cargos registrados.</td></tr>
              <tr v-for="c in cargos" :key="c.id" class="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                <td class="px-4 py-2.5">
                  <span class="font-semibold">{{ c.nombre }}</span>
                  <span v-if="c.es_jefatura" class="ml-2 px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-500/15 text-amber-600">Jefatura</span>
                </td>
                <td class="px-4 py-2.5 text-xs text-slate-500">{{ c.departamento_nombre }}</td>
                <td class="px-4 py-2.5 text-xs uppercase">{{ c.aplica_a }}</td>
                <td class="px-4 py-2.5 text-center font-mono">{{ c.nivel_mando }}</td>
                <td class="px-4 py-2.5 text-right whitespace-nowrap">
                  <button v-if="can('organizacion:manage')" type="button" class="p-1.5 rounded-lg text-sky-500 hover:bg-sky-500/10 mr-1" @click="openCargoModal(c)"><Pencil class="w-4 h-4" /></button>
                  <button v-if="can('organizacion:manage')" type="button" class="p-1.5 rounded-lg text-rose-500 hover:bg-rose-500/10" @click="deletingCargo = c"><Trash2 class="w-4 h-4" /></button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <PaginationBar
          :page="cargoMeta.page"
          :total-pages="cargoMeta.total_pages"
          :total="cargoMeta.total"
          :page-size="cargoMeta.page_size"
          @update:page="(p) => { cargoMeta.page = p; loadCargos() }"
          @update:page-size="(s) => { cargoMeta.page_size = s }"
        />
      </div>
    </div>

    <!-- TAB 4: USUARIOS Y PERMISOS GRANULARES -->
    <div v-if="activeTab === 'usuarios'" class="space-y-4">
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 flex flex-wrap items-center justify-between gap-3">
        <div class="relative flex-1 min-w-[200px] max-w-sm">
          <Search class="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input v-model="userSearch" type="text" placeholder="Buscar usuario operativo..." class="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs" />
        </div>
        <button
          type="button"
          class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold"
          @click="openUserModal()"
        >
          <UserPlus class="w-4 h-4" /> Crear Usuario en Dirección
        </button>
      </div>

      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs sm:text-sm">
            <thead class="bg-slate-100 dark:bg-slate-800/90 text-[11px] uppercase text-slate-600 dark:text-slate-300">
              <tr>
                <th class="px-4 py-3">Usuario</th>
                <th class="px-4 py-3">Rol Base</th>
                <th class="px-4 py-3">Departamento / Dependencia</th>
                <th class="px-4 py-3">Permisos Extra</th>
                <th class="px-4 py-3 text-center">Estado</th>
                <th class="px-4 py-3 text-right">Editar</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 dark:divide-slate-800/70">
              <tr v-for="u in filteredUsers" :key="u.id" class="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                <td class="px-4 py-2.5">
                  <p class="font-semibold">{{ u.grado ? `${u.grado} ` : '' }}{{ u.apellidos_nombres }}</p>
                  <p class="text-[11px] text-slate-500">{{ u.email }}</p>
                </td>
                <td class="px-4 py-2.5">
                  <span class="px-2 py-0.5 rounded-full text-[10px] font-bold border" :class="ROLE_META[u.role]?.badgeClass">
                    {{ ROLE_META[u.role]?.label || u.role }}
                  </span>
                </td>
                <td class="px-4 py-2.5 text-xs">
                  <p>{{ u.departamento_nombre || 'Todos / Sin depto' }}</p>
                  <p class="text-[11px] text-slate-500">{{ u.dependencia_siglas || '—' }}</p>
                </td>
                <td class="px-4 py-2.5 text-xs">
                  <span class="font-mono font-bold text-emerald-600">+{{ u.custom_permissions?.length || 0 }}</span> granulares
                </td>
                <td class="px-4 py-2.5 text-center">
                  <span class="px-2 py-0.5 rounded-full text-[10px] font-bold" :class="u.activo ? 'bg-emerald-500/15 text-emerald-600' : 'bg-rose-500/15 text-rose-500'">
                    {{ u.activo ? 'Activo' : 'Inactivo' }}
                  </span>
                </td>
                <td class="px-4 py-2.5 text-right">
                  <button type="button" class="p-1.5 rounded-lg text-sky-500 hover:bg-sky-500/10" @click="openUserModal(u)">
                    <ShieldCheck class="w-4 h-4" />
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Modal Departamento -->
    <Teleport to="body">
      <div v-if="deptoModal" class="fixed inset-0 z-[105] bg-slate-950/65 backdrop-blur-sm flex items-center justify-center p-4" @click.self="deptoModal = false">
        <div class="w-full max-w-lg rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
          <div class="flex items-center justify-between"><h3 class="font-bold">{{ editingDepto ? 'Editar Departamento' : 'Nuevo Departamento / GT' }}</h3><button type="button" @click="deptoModal = false"><X class="w-5 h-5" /></button></div>
          <form class="grid grid-cols-2 gap-3" @submit.prevent="saveDepto">
            <div><label class="block text-xs font-semibold mb-1">Código *</label><input v-model="deptoForm.codigo" :disabled="Boolean(editingDepto)" required class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm uppercase" placeholder="GT-PERS" /></div>
            <div><label class="block text-xs font-semibold mb-1">Siglas *</label><input v-model="deptoForm.siglas" required class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm uppercase" placeholder="GTP" /></div>
            <div class="col-span-2"><label class="block text-xs font-semibold mb-1">Nombre *</label><input v-model="deptoForm.nombre" required class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" placeholder="Ej. Ingeniería y Desarrollo" /></div>
            <div><label class="block text-xs font-semibold mb-1">Grado Jefe</label><select v-model="deptoForm.jefe_grado" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"><option value="">—</option><option v-for="g in ALL_GRADOS_WITH_CIVIL" :key="g" :value="g">{{ g }}</option></select></div>
            <div><label class="block text-xs font-semibold mb-1">Nombre Jefe</label><input v-model="deptoForm.jefe_nombre" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm uppercase" /></div>
            <div class="col-span-2"><label class="block text-xs font-semibold mb-1">Descripción</label><textarea v-model="deptoForm.descripcion" rows="2" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
            <div class="col-span-2 flex justify-end gap-2 pt-2">
              <button type="button" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold" @click="deptoModal = false">Cancelar</button>
              <button type="submit" :disabled="saving" class="px-5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-bold">Guardar</button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>

    <!-- Modal Cargo -->
    <Teleport to="body">
      <div v-if="cargoModal" class="fixed inset-0 z-[105] bg-slate-950/65 backdrop-blur-sm flex items-center justify-center p-4" @click.self="cargoModal = false">
        <div class="w-full max-w-lg rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
          <div class="flex items-center justify-between"><h3 class="font-bold">{{ editingCargo ? 'Editar Cargo' : 'Nuevo Cargo Dinámico' }}</h3><button type="button" @click="cargoModal = false"><X class="w-5 h-5" /></button></div>
          <form class="grid grid-cols-2 gap-3" @submit.prevent="saveCargo">
            <div class="col-span-2">
              <label class="block text-xs font-semibold mb-1">Departamento *</label>
              <select v-model="cargoForm.departamento_id" required class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
                <option v-for="dp in store.departamentos" :key="dp.id" :value="dp.id">{{ dp.nombre }}</option>
              </select>
            </div>
            <div class="col-span-2"><label class="block text-xs font-semibold mb-1">Nombre del Cargo *</label><input v-model="cargoForm.nombre" required class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" placeholder="Ej. Jefe de Servidores, Webmaster" /></div>
            <div><label class="block text-xs font-semibold mb-1">Aplica a</label><select v-model="cargoForm.aplica_a" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"><option value="ambos">Ambos</option><option value="militar">Solo Militar</option><option value="no_militar">Solo No Militar</option></select></div>
            <div><label class="block text-xs font-semibold mb-1">Nivel Mando (1-10)</label><input v-model.number="cargoForm.nivel_mando" type="number" min="1" max="10" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
            <label class="col-span-2 flex items-center gap-2 text-xs font-semibold cursor-pointer">
              <input v-model="cargoForm.es_jefatura" type="checkbox" class="rounded text-emerald-600" /> Es cargo de Jefatura (aparece en cadena de mando)
            </label>
            <div class="col-span-2 flex justify-end gap-2 pt-2">
              <button type="button" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold" @click="cargoModal = false">Cancelar</button>
              <button type="submit" :disabled="saving" class="px-5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-bold">Guardar</button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>

    <!-- Modal Usuario + Permisos Granulares -->
    <Teleport to="body">
      <div v-if="userModal" class="fixed inset-0 z-[105] bg-slate-950/65 backdrop-blur-sm flex items-center justify-center p-4" @click.self="userModal = false">
        <div class="w-full max-w-2xl max-h-[92vh] overflow-y-auto rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
          <div class="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
            <h3 class="font-bold">{{ editingUser ? `Permisos de ${editingUser.apellidos_nombres}` : 'Nuevo Usuario Operativo' }}</h3>
            <button type="button" @click="userModal = false"><X class="w-5 h-5" /></button>
          </div>
          <form class="space-y-4" @submit.prevent="saveUser">
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <template v-if="!editingUser">
                <div class="sm:col-span-2"><label class="block text-xs font-semibold mb-1">Apellidos y Nombres *</label><input v-model="userForm.apellidos_nombres" required class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm uppercase" /></div>
                <div><label class="block text-xs font-semibold mb-1">Correo *</label><input v-model="userForm.email" type="email" required class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
                <div><label class="block text-xs font-semibold mb-1">Contraseña Segura *</label><input v-model="userForm.password" type="password" required placeholder="Min 8 car, Mayús, núm" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
                <div><label class="block text-xs font-semibold mb-1">Cédula</label><input v-model="userForm.cedula" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" /></div>
                <div><label class="block text-xs font-semibold mb-1">Grado</label><select v-model="userForm.grado" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"><option value="">—</option><option v-for="g in ALL_GRADOS_WITH_CIVIL" :key="g" :value="g">{{ g }}</option></select></div>
              </template>

              <div>
                <label class="block text-xs font-semibold mb-1">Rol Base *</label>
                <select v-model="userForm.role" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
                  <option value="super_admin">Administrador General</option>
                  <option value="comandante">Comandante de Unidad</option>
                  <option value="jefe_dependencia">Jefe de Dependencia</option>
                  <option value="operador">Operador de Personal</option>
                  <option value="consulta">Solo Consulta</option>
                </select>
              </div>
              <div>
                <label class="block text-xs font-semibold mb-1">Departamento Asignado</label>
                <select v-model="userForm.departamento_id" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
                  <option value="">Todos / General</option>
                  <option v-for="dp in store.departamentos" :key="dp.id" :value="dp.id">{{ dp.nombre }}</option>
                </select>
              </div>
              <div>
                <label class="block text-xs font-semibold mb-1">Dependencia</label>
                <select v-model="userForm.dependencia_id" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
                  <option v-for="d in store.dependencias" :key="d.id" :value="d.id">{{ d.siglas }} — {{ d.nombre }}</option>
                </select>
              </div>
              <div>
                <label class="block text-xs font-semibold mb-1">Cargo</label>
                <input v-model="userForm.cargo" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
              </div>
              <label v-if="editingUser" class="sm:col-span-2 flex items-center gap-2 text-xs font-semibold">
                <input v-model="userForm.activo" type="checkbox" /> Usuario activo (puede iniciar sesión)
              </label>
            </div>

            <!-- Permisos Granulares -->
            <div class="rounded-xl border border-slate-200 dark:border-slate-800 p-4 space-y-3">
              <p class="text-xs font-bold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">Permisos Granulares Adicionales por Módulo</p>
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-60 overflow-y-auto pr-1">
                <div v-for="(items, mod) in groupedPerms" :key="mod" class="rounded-xl bg-slate-50 dark:bg-slate-800/50 p-2.5 space-y-1.5">
                  <p class="text-[11px] font-bold uppercase text-slate-500">{{ mod }}</p>
                  <button
                    v-for="perm in items"
                    :key="perm.key"
                    type="button"
                    class="w-full flex items-center gap-2 text-left text-xs px-2 py-1 rounded-lg transition"
                    :class="userForm.custom_permissions.includes(perm.key) ? 'bg-emerald-600/15 text-emerald-700 dark:text-emerald-300 font-semibold' : 'text-slate-600 dark:text-slate-400 hover:bg-slate-200/50 dark:hover:bg-slate-700/50'"
                    @click="togglePerm(perm.key)"
                  >
                    <span class="h-4 w-4 rounded border flex items-center justify-center shrink-0" :class="userForm.custom_permissions.includes(perm.key) ? 'bg-emerald-600 border-emerald-600 text-white' : 'border-slate-400'">
                      <Check v-if="userForm.custom_permissions.includes(perm.key)" class="w-3 h-3" />
                    </span>
                    <span class="truncate">{{ perm.label }}</span>
                  </button>
                </div>
              </div>
            </div>

            <div class="flex justify-end gap-2">
              <button type="button" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-semibold" @click="userModal = false">Cancelar</button>
              <button type="submit" :disabled="saving" class="px-5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-bold">{{ saving ? 'Guardando...' : 'Guardar Usuario' }}</button>
            </div>
          </form>
        </div>
      </div>
    </Teleport>

    <ConfirmModal :open="Boolean(deletingDepto)" title="Eliminar Departamento" :message="`¿Eliminar el departamento ${deletingDepto?.nombre}?`" danger :loading="saving" @cancel="deletingDepto = null" @confirm="confirmDeleteDepto" />
    <ConfirmModal :open="Boolean(deletingCargo)" title="Eliminar Cargo" :message="`¿Eliminar el cargo ${deletingCargo?.nombre}?`" danger :loading="saving" @cancel="deletingCargo = null" @confirm="confirmDeleteCargo" />
  </div>
</template>

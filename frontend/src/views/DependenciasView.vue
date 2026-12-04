<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { Building2, Plus, ShieldCheck, Users } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useNotificationsStore } from '@/stores/notifications'
import { usePermissions } from '@/composables/usePermissions'
import { dependenciaSchema, extractZodErrors } from '@/utils/validators'
import { ROLE_META } from '@/utils/rbac'
import type { Dependencia, UserProfile, UserRole } from '@/types'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'

const notif = useNotificationsStore()
const { can } = usePermissions()

const dependencias = ref<Dependencia[]>([])
const users = ref<UserProfile[]>([])
const loading = ref(true)
const showCreateModal = ref(false)
const saving = ref(false)
const errors = ref<Record<string, string>>({})

const form = reactive({
  codigo: '',
  nombre: '',
  siglas: '',
  parent_id: '',
  nivel: 2,
  descripcion: '',
})

const roleOptions: UserRole[] = ['super_admin', 'comandante', 'jefe_dependencia', 'operador', 'consulta']

async function loadData() {
  loading.value = true
  try {
    const depRes = await api.get<Dependencia[]>('/dependencias')
    dependencias.value = depRes.data
    if (can('users:view')) {
      const uRes = await api.get<UserProfile[]>('/settings/users')
      users.value = uRes.data
    }
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    loading.value = false
  }
}

async function createDependencia() {
  errors.value = {}
  const parsed = dependenciaSchema.safeParse({
    ...form,
    parent_id: form.parent_id || null,
    nivel: Number(form.nivel),
  })
  if (!parsed.success) {
    errors.value = extractZodErrors(parsed.error)
    return
  }
  saving.value = true
  try {
    await api.post('/dependencias', parsed.data)
    notif.pushToast('Dependencia creada correctamente', 'success')
    showCreateModal.value = false
    Object.assign(form, { codigo: '', nombre: '', siglas: '', parent_id: '', nivel: 2, descripcion: '' })
    await loadData()
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

async function updateUserAccess(user: UserProfile, changes: { role?: UserRole; dependencia_id?: string; activo?: boolean }) {
  try {
    const { data } = await api.put<UserProfile>(`/settings/users/${user.id}`, changes)
    const idx = users.value.findIndex((u) => u.id === user.id)
    if (idx !== -1) users.value[idx] = data
    notif.pushToast(`Acceso actualizado para ${user.apellidos_nombres}`, 'success')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
    await loadData()
  }
}

onMounted(loadData)
</script>

<template>
  <div class="space-y-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 class="text-lg font-bold">Estructura de Dependencias y Control de Acceso (RBAC)</h2>
        <p class="text-xs text-slate-500">Define qué usuarios pueden ver o modificar cada dependencia (respaldado por PostgreSQL RLS).</p>
      </div>
      <button
        v-if="can('dependencias:manage')"
        type="button"
        class="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold"
        @click="showCreateModal = true"
      >
        <Plus class="w-4 h-4" /> Nueva Dependencia
      </button>
    </div>

    <SkeletonLoader v-if="loading" variant="cards" :rows="4" />

    <template v-else>
      <div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        <div
          v-for="dep in dependencias"
          :key="dep.id"
          class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm space-y-3"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="flex items-center gap-2.5">
              <div class="p-2.5 rounded-xl bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                <Building2 class="w-5 h-5" />
              </div>
              <div>
                <h3 class="font-bold text-sm">{{ dep.nombre }}</h3>
                <p class="text-[11px] font-mono text-slate-500">{{ dep.codigo }} · {{ dep.siglas }} · Nivel {{ dep.nivel }}</p>
              </div>
            </div>
            <span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
              Activa
            </span>
          </div>
          <p class="text-xs text-slate-500 dark:text-slate-400">{{ dep.descripcion || 'Sin descripción registrada.' }}</p>
          <div class="flex items-center gap-4 pt-2 border-t border-slate-100 dark:border-slate-800 text-xs font-semibold">
            <span class="flex items-center gap-1"><Users class="w-3.5 h-3.5 text-sky-500" /> {{ dep.personal_count || 0 }} efectivos</span>
            <span class="flex items-center gap-1"><ShieldCheck class="w-3.5 h-3.5 text-purple-500" /> {{ dep.usuarios_count || 0 }} usuarios</span>
          </div>
        </div>
      </div>

      <!-- Gestión de Roles por Dependencia -->
      <div v-if="can('users:view')" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden shadow-sm">
        <div class="px-5 py-4 border-b border-slate-200 dark:border-slate-800">
          <h3 class="font-bold text-sm sm:text-base">Usuarios y Permisos por Dependencia</h3>
          <p class="text-xs text-slate-500">Solo el Administrador General puede cambiar roles, dependencias o desactivar cuentas.</p>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 uppercase">
              <tr>
                <th class="px-4 py-3">Usuario</th>
                <th class="px-4 py-3">Correo</th>
                <th class="px-4 py-3">Rol Asignado</th>
                <th class="px-4 py-3">Dependencia</th>
                <th class="px-4 py-3">Estado</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
              <tr v-for="u in users" :key="u.id">
                <td class="px-4 py-3 font-semibold">{{ u.grado ? `${u.grado} ` : '' }}{{ u.apellidos_nombres }}</td>
                <td class="px-4 py-3 font-mono text-slate-500">{{ u.email }}</td>
                <td class="px-4 py-3">
                  <select
                    v-if="can('users:manage')"
                    :value="u.role"
                    class="px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs font-semibold"
                    @change="updateUserAccess(u, { role: ($event.target as HTMLSelectElement).value as UserRole })"
                  >
                    <option v-for="r in roleOptions" :key="r" :value="r">{{ ROLE_META[r].label }}</option>
                  </select>
                  <span v-else class="px-2 py-0.5 rounded-full border text-[11px] font-semibold" :class="ROLE_META[u.role].badgeClass">
                    {{ ROLE_META[u.role].label }}
                  </span>
                </td>
                <td class="px-4 py-3">
                  <select
                    v-if="can('users:manage')"
                    :value="u.dependencia_id || ''"
                    class="px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs"
                    @change="updateUserAccess(u, { dependencia_id: ($event.target as HTMLSelectElement).value })"
                  >
                    <option v-for="d in dependencias" :key="d.id" :value="d.id">{{ d.siglas }} — {{ d.nombre }}</option>
                  </select>
                  <span v-else>{{ u.dependencia_siglas || '—' }}</span>
                </td>
                <td class="px-4 py-3">
                  <button
                    v-if="can('users:manage')"
                    type="button"
                    class="px-2.5 py-1 rounded-full text-[11px] font-bold"
                    :class="u.activo ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400' : 'bg-rose-500/15 text-rose-500'"
                    @click="updateUserAccess(u, { activo: !u.activo })"
                  >
                    {{ u.activo ? 'Activo' : 'Inactivo' }}
                  </button>
                  <span v-else>{{ u.activo ? 'Activo' : 'Inactivo' }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>

    <!-- Modal Nueva Dependencia -->
    <Teleport to="body">
      <div
        v-if="showCreateModal"
        class="fixed inset-0 z-[105] bg-slate-950/65 backdrop-blur-sm flex items-center justify-center p-4"
        @click.self="showCreateModal = false"
      >
        <form class="w-full max-w-md rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4 shadow-2xl" @submit.prevent="createDependencia">
          <h3 class="font-bold text-lg">Registrar Nueva Dependencia</h3>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold mb-1">Código *</label>
              <input v-model="form.codigo" type="text" placeholder="DIR-COM" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm uppercase" />
              <p v-if="errors.codigo" class="text-xs text-rose-500 mt-1">{{ errors.codigo }}</p>
            </div>
            <div>
              <label class="block text-xs font-semibold mb-1">Siglas *</label>
              <input v-model="form.siglas" type="text" placeholder="COM" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm uppercase" />
            </div>
          </div>
          <div>
            <label class="block text-xs font-semibold mb-1">Nombre completo *</label>
            <input v-model="form.nombre" type="text" placeholder="Dirección de Comunicaciones" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
            <p v-if="errors.nombre" class="text-xs text-rose-500 mt-1">{{ errors.nombre }}</p>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold mb-1">Dependencia superior</label>
              <select v-model="form.parent_id" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
                <option value="">Ninguna (Raíz)</option>
                <option v-for="d in dependencias" :key="d.id" :value="d.id">{{ d.siglas }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold mb-1">Nivel jerárquico</label>
              <input v-model.number="form.nivel" type="number" min="1" max="6" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
            </div>
          </div>
          <div>
            <label class="block text-xs font-semibold mb-1">Descripción</label>
            <textarea v-model="form.descripcion" rows="2" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
          </div>
          <div class="flex justify-end gap-2">
            <button type="button" class="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-sm" @click="showCreateModal = false">Cancelar</button>
            <button type="submit" :disabled="saving" class="px-4 py-2 rounded-xl bg-emerald-600 text-white text-sm font-bold">
              {{ saving ? 'Guardando...' : 'Crear' }}
            </button>
          </div>
        </form>
      </div>
    </Teleport>
  </div>
</template>

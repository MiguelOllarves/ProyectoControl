<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { Camera, KeyRound, ShieldCheck, Smartphone } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useNotificationsStore } from '@/stores/notifications'
import { ALL_GRADOS, changePasswordSchema, extractZodErrors, profileSchema } from '@/utils/validators'
import { ROLE_META } from '@/utils/rbac'
import { formatDateTime, getInitials } from '@/utils/formatters'
import type { AuditActivity, UserProfile } from '@/types'
import SkeletonLoader from '@/components/common/SkeletonLoader.vue'
import ActivityFeed from '@/components/activities/ActivityFeed.vue'

const auth = useAuthStore()
const notif = useNotificationsStore()

const loading = ref(true)
const savingProfile = ref(false)
const savingPwd = ref(false)
const profileErrors = ref<Record<string, string>>({})
const pwdErrors = ref<Record<string, string>>({})
const recentOwn = ref<AuditActivity[]>([])
const pushDevices = ref<Array<{ id: string; label: string; created_at: string }>>([])

const form = reactive({
  apellidos_nombres: '',
  cedula: '',
  grado: '',
  cargo: '',
  telefono: '',
  avatar_url: '',
})

const pwdForm = reactive({
  current_password: '',
  new_password: '',
  confirm_password: '',
})

async function loadSummary() {
  loading.value = true
  try {
    const { data } = await api.get<{
      profile: UserProfile
      dispositivos_push: Array<{ id: string; label: string; created_at: string }>
      actividad_reciente: AuditActivity[]
    }>('/profile/summary')
    auth.setUser(data.profile)
    form.apellidos_nombres = data.profile.apellidos_nombres
    form.cedula = data.profile.cedula || ''
    form.grado = data.profile.grado || ''
    form.cargo = data.profile.cargo || ''
    form.telefono = data.profile.telefono || ''
    form.avatar_url = data.profile.avatar_url || ''
    pushDevices.value = data.dispositivos_push
    recentOwn.value = data.actividad_reciente
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    loading.value = false
  }
}

function onAvatarUpload(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  if (file.size > 300 * 1024) {
    notif.pushToast('La imagen debe pesar máximo 300 KB', 'error')
    return
  }
  const reader = new FileReader()
  reader.onload = () => {
    form.avatar_url = String(reader.result || '')
  }
  reader.readAsDataURL(file)
}

async function saveProfile() {
  profileErrors.value = {}
  const parsed = profileSchema.safeParse(form)
  if (!parsed.success) {
    profileErrors.value = extractZodErrors(parsed.error)
    return
  }
  savingProfile.value = true
  try {
    const { data } = await api.put<UserProfile>('/profile', {
      ...parsed.data,
      avatar_url: form.avatar_url || null,
    })
    auth.setUser(data)
    notif.pushToast('Perfil actualizado correctamente', 'success')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    savingProfile.value = false
  }
}

async function changePassword() {
  pwdErrors.value = {}
  const parsed = changePasswordSchema.safeParse(pwdForm)
  if (!parsed.success) {
    pwdErrors.value = extractZodErrors(parsed.error)
    return
  }
  savingPwd.value = true
  try {
    await api.post('/profile/change-password', {
      current_password: parsed.data.current_password,
      new_password: parsed.data.new_password,
    })
    Object.assign(pwdForm, { current_password: '', new_password: '', confirm_password: '' })
    notif.pushToast('Contraseña actualizada con éxito', 'success')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    savingPwd.value = false
  }
}

onMounted(loadSummary)
</script>

<template>
  <SkeletonLoader v-if="loading" variant="profile" />

  <div v-else class="grid grid-cols-1 lg:grid-cols-3 gap-6">
    <!-- Tarjeta Identidad + Permisos -->
    <div class="space-y-6">
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 text-center space-y-4 shadow-sm">
        <div class="relative inline-block">
          <img
            v-if="form.avatar_url"
            :src="form.avatar_url"
            alt="Avatar"
            class="h-24 w-24 rounded-full object-cover ring-4 ring-emerald-500/30 mx-auto"
          />
          <div
            v-else
            class="h-24 w-24 rounded-full bg-gradient-to-br from-emerald-500 to-cyan-600 text-white text-2xl font-extrabold flex items-center justify-center mx-auto ring-4 ring-emerald-500/20"
          >
            {{ getInitials(auth.user?.apellidos_nombres) }}
          </div>
          <label class="absolute bottom-0 right-0 p-2 rounded-full bg-emerald-600 hover:bg-emerald-500 text-white cursor-pointer shadow-lg" title="Cambiar foto">
            <Camera class="w-4 h-4" />
            <input type="file" accept="image/*" class="hidden" @change="onAvatarUpload" />
          </label>
        </div>

        <div>
          <h2 class="font-bold text-base">{{ auth.user?.grado ? `${auth.user.grado} ` : '' }}{{ auth.user?.apellidos_nombres }}</h2>
          <p class="text-xs text-slate-500">{{ auth.user?.email }}</p>
          <span
            class="inline-block mt-2 px-3 py-1 rounded-full border text-xs font-bold"
            :class="ROLE_META[auth.user?.role || 'consulta'].badgeClass"
          >
            {{ ROLE_META[auth.user?.role || 'consulta'].label }}
          </span>
        </div>

        <div class="text-left rounded-xl bg-slate-50 dark:bg-slate-800/60 p-3.5 text-xs space-y-1.5">
          <div class="flex justify-between">
            <span class="text-slate-500">Dependencia:</span>
            <span class="font-bold">{{ auth.user?.dependencia_nombre || '—' }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-slate-500">Alcance visibles:</span>
            <span class="font-bold">{{ auth.user?.accessible_dependencias.length || 0 }} dep(s)</span>
          </div>
          <div class="flex justify-between">
            <span class="text-slate-500">Último acceso:</span>
            <span class="font-medium">{{ formatDateTime(auth.user?.ultimo_acceso) }}</span>
          </div>
        </div>
      </div>

      <!-- Permisos RBAC activos -->
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3 shadow-sm">
        <div class="flex items-center gap-2 font-bold text-sm">
          <ShieldCheck class="w-4 h-4 text-emerald-500" />
          Permisos Activos de tu Rol
        </div>
        <div class="flex flex-wrap gap-1.5">
          <span
            v-for="perm in auth.user?.permissions || []"
            :key="perm"
            class="px-2 py-0.5 rounded-md bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 text-[10px] font-mono font-semibold"
          >
            {{ perm }}
          </span>
        </div>
      </div>

      <!-- Dispositivos Push -->
      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3 shadow-sm">
        <div class="flex items-center gap-2 font-bold text-sm">
          <Smartphone class="w-4 h-4 text-sky-500" />
          Dispositivos Push Vinculados ({{ pushDevices.length }})
        </div>
        <p v-if="!pushDevices.length" class="text-xs text-slate-500">Ningún dispositivo suscrito aún. Actívalo en Ajustes.</p>
        <div v-for="d in pushDevices" :key="d.id" class="text-xs p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60">
          <p class="font-semibold">{{ d.label }}</p>
          <p class="text-[10px] text-slate-500">Vinculado: {{ formatDateTime(d.created_at) }}</p>
        </div>
      </div>
    </div>

    <!-- Edición Perfil + Seguridad + Actividad Propia -->
    <div class="lg:col-span-2 space-y-6">
      <form class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4 shadow-sm" @submit.prevent="saveProfile">
        <h3 class="font-bold text-base">Información Personal y Profesional</h3>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div class="sm:col-span-2">
            <label class="block text-xs font-semibold mb-1">Apellidos y Nombres *</label>
            <input v-model="form.apellidos_nombres" type="text" class="w-full px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm uppercase" />
            <p v-if="profileErrors.apellidos_nombres" class="text-xs text-rose-500 mt-1">{{ profileErrors.apellidos_nombres }}</p>
          </div>
          <div>
            <label class="block text-xs font-semibold mb-1">Cédula</label>
            <input v-model="form.cedula" type="text" inputmode="numeric" class="w-full px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
            <p v-if="profileErrors.cedula" class="text-xs text-rose-500 mt-1">{{ profileErrors.cedula }}</p>
          </div>
          <div>
            <label class="block text-xs font-semibold mb-1">Grado</label>
            <select v-model="form.grado" class="w-full px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm">
              <option value="">Sin especificar</option>
              <option v-for="g in ALL_GRADOS" :key="g" :value="g">{{ g }}</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-semibold mb-1">Cargo</label>
            <input v-model="form.cargo" type="text" class="w-full px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
          </div>
          <div>
            <label class="block text-xs font-semibold mb-1">Teléfono</label>
            <input v-model="form.telefono" type="tel" placeholder="+58 412 ..." class="w-full px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
          </div>
        </div>
        <div class="flex justify-end">
          <button type="submit" :disabled="savingProfile" class="px-5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-bold disabled:opacity-50">
            {{ savingProfile ? 'Guardando...' : 'Guardar Perfil' }}
          </button>
        </div>
      </form>

      <form class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4 shadow-sm" @submit.prevent="changePassword">
        <div class="flex items-center gap-2">
          <KeyRound class="w-4 h-4 text-amber-500" />
          <h3 class="font-bold text-base">Seguridad y Cambio de Contraseña</h3>
        </div>
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label class="block text-xs font-semibold mb-1">Contraseña actual</label>
            <input v-model="pwdForm.current_password" type="password" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
            <p v-if="pwdErrors.current_password" class="text-xs text-rose-500 mt-1">{{ pwdErrors.current_password }}</p>
          </div>
          <div>
            <label class="block text-xs font-semibold mb-1">Nueva contraseña</label>
            <input v-model="pwdForm.new_password" type="password" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
            <p v-if="pwdErrors.new_password" class="text-xs text-rose-500 mt-1">{{ pwdErrors.new_password }}</p>
          </div>
          <div>
            <label class="block text-xs font-semibold mb-1">Confirmar nueva</label>
            <input v-model="pwdForm.confirm_password" type="password" class="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm" />
            <p v-if="pwdErrors.confirm_password" class="text-xs text-rose-500 mt-1">{{ pwdErrors.confirm_password }}</p>
          </div>
        </div>
        <div class="flex justify-end">
          <button type="submit" :disabled="savingPwd" class="px-5 py-2 rounded-xl bg-slate-900 dark:bg-amber-500 dark:text-slate-950 text-white text-sm font-bold disabled:opacity-50">
            {{ savingPwd ? 'Actualizando...' : 'Actualizar Contraseña' }}
          </button>
        </div>
      </form>

      <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-3 shadow-sm">
        <h3 class="font-bold text-base">Tu Actividad Reciente</h3>
        <ActivityFeed :items="recentOwn" />
      </div>
    </div>
  </div>
</template>

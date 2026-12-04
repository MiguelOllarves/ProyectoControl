<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Shield, UserPlus } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useNotificationsStore } from '@/stores/notifications'
import { ALL_GRADOS, extractZodErrors, registerSchema } from '@/utils/validators'

const router = useRouter()
const auth = useAuthStore()
const notif = useNotificationsStore()

const dependencias = ref<Array<{ id: string; nombre: string; siglas: string }>>([])
const errors = ref<Record<string, string>>({})

const form = reactive({
  apellidos_nombres: '',
  cedula: '',
  grado: '',
  cargo: '',
  dependencia_id: '',
  email: '',
  password: '',
  confirmPassword: '',
})

onMounted(async () => {
  try {
    const { data } = await api.get('/auth/public-dependencias')
    dependencias.value = data
    if (data.length) form.dependencia_id = data[0].id
  } catch {
    dependencias.value = []
  }
})

async function handleRegister() {
  errors.value = {}
  const parsed = registerSchema.safeParse(form)
  if (!parsed.success) {
    errors.value = extractZodErrors(parsed.error)
    return
  }

  try {
    await auth.register({
      email: parsed.data.email,
      password: parsed.data.password,
      apellidos_nombres: parsed.data.apellidos_nombres,
      cedula: parsed.data.cedula,
      grado: parsed.data.grado || undefined,
      cargo: parsed.data.cargo || undefined,
      dependencia_id: parsed.data.dependencia_id,
    })
    notif.pushToast('Cuenta registrada correctamente (rol inicial: Consulta)', 'success')
    router.push('/dashboard')
  } catch (err) {
    notif.pushToast(extractApiError(err, 'No se pudo completar el registro'), 'error')
  }
}
</script>

<template>
  <div class="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-950 via-slate-900 to-emerald-950 p-4">
    <div class="w-full max-w-xl rounded-3xl border border-slate-800 bg-slate-900/90 backdrop-blur-xl shadow-2xl p-6 sm:p-8 space-y-5 text-slate-100">
      <div class="flex items-center gap-3">
        <div class="h-12 w-12 rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-700 flex items-center justify-center">
          <Shield class="w-6 h-6 text-white" />
        </div>
        <div>
          <h1 class="text-xl font-extrabold">Registro de Nuevo Usuario</h1>
          <p class="text-xs text-slate-400">Validación estricta de identidad y asignación de dependencia</p>
        </div>
      </div>

      <form class="grid grid-cols-1 sm:grid-cols-2 gap-4" novalidate @submit.prevent="handleRegister">
        <div class="sm:col-span-2">
          <label class="block text-xs font-semibold text-slate-300 mb-1">Apellidos y Nombres *</label>
          <input
            v-model="form.apellidos_nombres"
            type="text"
            placeholder="APELLIDOS Y NOMBRES"
            class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/70 border text-sm uppercase"
            :class="errors.apellidos_nombres ? 'border-rose-500' : 'border-slate-700'"
          />
          <p v-if="errors.apellidos_nombres" class="text-xs text-rose-400 mt-1">{{ errors.apellidos_nombres }}</p>
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1">Cédula *</label>
          <input
            v-model="form.cedula"
            type="text"
            inputmode="numeric"
            placeholder="Ej. 24567890"
            class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/70 border text-sm"
            :class="errors.cedula ? 'border-rose-500' : 'border-slate-700'"
            @input="form.cedula = form.cedula.replace(/[^0-9]/g, '')"
          />
          <p v-if="errors.cedula" class="text-xs text-rose-400 mt-1">{{ errors.cedula }}</p>
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1">Grado (Opcional)</label>
          <select v-model="form.grado" class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/70 border border-slate-700 text-sm">
            <option value="">Sin especificar</option>
            <option v-for="g in ALL_GRADOS" :key="g" :value="g">{{ g }}</option>
          </select>
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1">Dependencia *</label>
          <select
            v-model="form.dependencia_id"
            class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/70 border text-sm"
            :class="errors.dependencia_id ? 'border-rose-500' : 'border-slate-700'"
          >
            <option value="">Seleccione...</option>
            <option v-for="d in dependencias" :key="d.id" :value="d.id">{{ d.siglas }} — {{ d.nombre }}</option>
          </select>
          <p v-if="errors.dependencia_id" class="text-xs text-rose-400 mt-1">{{ errors.dependencia_id }}</p>
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1">Cargo</label>
          <input v-model="form.cargo" type="text" placeholder="Ej. Oficial de Personal" class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/70 border border-slate-700 text-sm" />
        </div>

        <div class="sm:col-span-2">
          <label class="block text-xs font-semibold text-slate-300 mb-1">Correo Electrónico *</label>
          <input
            v-model="form.email"
            type="email"
            placeholder="correo@dominio.mil.ve"
            class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/70 border text-sm"
            :class="errors.email ? 'border-rose-500' : 'border-slate-700'"
          />
          <p v-if="errors.email" class="text-xs text-rose-400 mt-1">{{ errors.email }}</p>
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1">Contraseña Segura *</label>
          <input
            v-model="form.password"
            type="password"
            placeholder="Min 8 car, Mayús, minús, núm"
            class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/70 border text-sm"
            :class="errors.password ? 'border-rose-500' : 'border-slate-700'"
          />
          <p v-if="errors.password" class="text-xs text-rose-400 mt-1">{{ errors.password }}</p>
        </div>

        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1">Confirmar Contraseña *</label>
          <input
            v-model="form.confirmPassword"
            type="password"
            placeholder="Repite tu contraseña"
            class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/70 border text-sm"
            :class="errors.confirmPassword ? 'border-rose-500' : 'border-slate-700'"
          />
          <p v-if="errors.confirmPassword" class="text-xs text-rose-400 mt-1">{{ errors.confirmPassword }}</p>
        </div>

        <div class="sm:col-span-2 pt-2">
          <button
            type="submit"
            :disabled="auth.loading"
            class="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-sm flex items-center justify-center gap-2 transition disabled:opacity-50"
          >
            <UserPlus class="w-4 h-4" />
            {{ auth.loading ? 'Registrando...' : 'Crear Cuenta' }}
          </button>
        </div>
      </form>

      <p class="text-center text-xs text-slate-400">
        ¿Ya tienes cuenta?
        <RouterLink to="/login" class="text-emerald-400 font-semibold hover:underline">Iniciar sesión</RouterLink>
      </p>
    </div>
  </div>
</template>

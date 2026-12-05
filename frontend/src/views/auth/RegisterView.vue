<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Building2, Shield, UserPlus, Users } from 'lucide-vue-next'
import { api, extractApiError } from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useNotificationsStore } from '@/stores/notifications'
import { ALL_GRADOS_WITH_CIVIL, extractZodErrors, registerSchema } from '@/utils/validators'

const router = useRouter()
const auth = useAuthStore()
const notif = useNotificationsStore()

const dependencias = ref<Array<{ id: string; nombre: string; siglas: string }>>([])
const errors = ref<Record<string, string>>({})

const form = reactive({
  crear_nueva_direccion: true,
  nueva_direccion_nombre: '',
  nueva_direccion_siglas: '',
  nueva_direccion_guarnicion: 'Fuerte Tiuna',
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
      dependencia_id: parsed.data.crear_nueva_direccion ? undefined : parsed.data.dependencia_id || undefined,
      crear_nueva_direccion: parsed.data.crear_nueva_direccion,
      nueva_direccion_nombre: parsed.data.crear_nueva_direccion ? parsed.data.nueva_direccion_nombre : undefined,
      nueva_direccion_siglas: parsed.data.crear_nueva_direccion ? parsed.data.nueva_direccion_siglas : undefined,
      nueva_direccion_guarnicion: parsed.data.crear_nueva_direccion ? parsed.data.nueva_direccion_guarnicion : undefined,
    })
    notif.pushToast(
      parsed.data.crear_nueva_direccion
        ? 'Nueva Dirección creada en entorno aislado (Rol: Administrador General)'
        : 'Cuenta registrada correctamente (Rol inicial: Consulta)',
      'success',
    )
    router.push(parsed.data.crear_nueva_direccion ? '/organizacion' : '/dashboard')
  } catch (err) {
    notif.pushToast(extractApiError(err, 'No se pudo completar el registro'), 'error')
  }
}
</script>

<template>
  <div class="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-950 via-slate-900 to-emerald-950 p-4">
    <div class="w-full max-w-2xl rounded-3xl border border-slate-800 bg-slate-900/90 backdrop-blur-xl shadow-2xl p-6 sm:p-8 space-y-5 text-slate-100">
      <div class="flex items-center gap-3">
        <div class="h-12 w-12 rounded-2xl bg-gradient-to-br from-emerald-500 to-teal-700 flex items-center justify-center">
          <Shield class="w-6 h-6 text-white" />
        </div>
        <div>
          <h1 class="text-xl font-extrabold">Registro en ProyectoControl v1.0</h1>
          <p class="text-xs text-slate-400">Multi-Dirección aislada · Ejército Bolivariano</p>
        </div>
      </div>

      <!-- Selector de Modo Multi-Tenant -->
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5 p-1.5 rounded-2xl bg-slate-950/70 border border-slate-800">
        <button
          type="button"
          class="flex items-center gap-2.5 p-3 rounded-xl text-left transition border"
          :class="
            form.crear_nueva_direccion
              ? 'bg-emerald-600/20 border-emerald-500/50 text-emerald-200'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          "
          @click="form.crear_nueva_direccion = true"
        >
          <Building2 class="w-5 h-5 shrink-0 text-emerald-400" />
          <div>
            <p class="text-xs font-bold">Registrar Nueva Dirección / Unidad</p>
            <p class="text-[10px] opacity-80">Entorno 100% vacío y aislado (Administrador)</p>
          </div>
        </button>

        <button
          type="button"
          class="flex items-center gap-2.5 p-3 rounded-xl text-left transition border"
          :class="
            !form.crear_nueva_direccion
              ? 'bg-sky-600/20 border-sky-500/50 text-sky-200'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          "
          @click="form.crear_nueva_direccion = false"
        >
          <Users class="w-5 h-5 shrink-0 text-sky-400" />
          <div>
            <p class="text-xs font-bold">Unirme a Unidad Existente</p>
            <p class="text-[10px] opacity-80">Cuenta operativa en una unidad registrada</p>
          </div>
        </button>
      </div>

      <form class="grid grid-cols-1 sm:grid-cols-2 gap-4" novalidate @submit.prevent="handleRegister">
        <!-- Campos exclusivos para Nueva Dirección -->
        <template v-if="form.crear_nueva_direccion">
          <div class="sm:col-span-2 rounded-2xl border border-emerald-500/30 bg-emerald-950/20 p-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div class="sm:col-span-2">
              <label class="block text-xs font-semibold text-emerald-300 mb-1">Nombre Oficial de la Dirección / Unidad *</label>
              <input
                v-model="form.nueva_direccion_nombre"
                type="text"
                placeholder="Ej. Dirección de Tecnología de la Información y las Comunicaciones"
                class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/80 border text-sm"
                :class="errors.nueva_direccion_nombre ? 'border-rose-500' : 'border-slate-700'"
              />
              <p v-if="errors.nueva_direccion_nombre" class="text-xs text-rose-400 mt-1">{{ errors.nueva_direccion_nombre }}</p>
            </div>
            <div>
              <label class="block text-xs font-semibold text-emerald-300 mb-1">Siglas Oficiales *</label>
              <input
                v-model="form.nueva_direccion_siglas"
                type="text"
                placeholder="Ej. DTIC-EB, DIM, 31BRIG"
                class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/80 border text-sm uppercase"
                :class="errors.nueva_direccion_siglas ? 'border-rose-500' : 'border-slate-700'"
              />
              <p v-if="errors.nueva_direccion_siglas" class="text-xs text-rose-400 mt-1">{{ errors.nueva_direccion_siglas }}</p>
            </div>
            <div>
              <label class="block text-xs font-semibold text-emerald-300 mb-1">Guarnición / Ubicación</label>
              <input
                v-model="form.nueva_direccion_guarnicion"
                type="text"
                placeholder="Ej. Fuerte Tiuna, Caracas"
                class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/80 border border-slate-700 text-sm"
              />
            </div>
          </div>
        </template>

        <div class="sm:col-span-2">
          <label class="block text-xs font-semibold text-slate-300 mb-1">Apellidos y Nombres del Administrador / Usuario *</label>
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
            <option v-for="g in ALL_GRADOS_WITH_CIVIL" :key="g" :value="g">{{ g }}</option>
          </select>
        </div>

        <div v-if="!form.crear_nueva_direccion">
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

        <div :class="form.crear_nueva_direccion ? 'sm:col-span-2' : ''">
          <label class="block text-xs font-semibold text-slate-300 mb-1">Cargo</label>
          <input
            v-model="form.cargo"
            type="text"
            :placeholder="form.crear_nueva_direccion ? 'Ej. Jefe del GT de Personal / Director' : 'Ej. Oficial de Personal'"
            class="w-full px-3.5 py-2.5 rounded-xl bg-slate-950/70 border border-slate-700 text-sm"
          />
        </div>

        <div class="sm:col-span-2">
          <label class="block text-xs font-semibold text-slate-300 mb-1">Correo Electrónico *</label>
          <input
            v-model="form.email"
            type="email"
            placeholder="correo@ejercito.mil.ve"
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
            {{ auth.loading ? 'Creando entorno...' : form.crear_nueva_direccion ? 'Crear Dirección y Cuenta Administradora' : 'Crear Cuenta de Usuario' }}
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

<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Eye, EyeOff, Lock, Mail, Shield } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'
import { useNotificationsStore } from '@/stores/notifications'
import { extractApiError } from '@/services/api'
import { extractZodErrors, loginSchema } from '@/utils/validators'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const notif = useNotificationsStore()

const email = ref('')
const password = ref('')
const showPwd = ref(false)
const errors = ref<Record<string, string>>({})

const demoAccounts = [
  { label: 'Admin General (Todas)', email: 'admin@partenumerico.mil.ve', pass: 'Admin1234!' },
  { label: 'Comandante (Sub-unidad)', email: 'comandante@partenumerico.mil.ve', pass: 'Comandante123!' },
  { label: 'Jefe Ayudantía', email: 'ayudantia@partenumerico.mil.ve', pass: 'Jefe1234!' },
  { label: 'Operador OPS', email: 'operador@partenumerico.mil.ve', pass: 'Operador123!' },
  { label: 'Consulta LOG', email: 'consulta@partenumerico.mil.ve', pass: 'Consulta123!' },
]

function fillDemo(acc: { email: string; pass: string }) {
  email.value = acc.email
  password.value = acc.pass
  errors.value = {}
}

async function handleSubmit() {
  errors.value = {}
  const parsed = loginSchema.safeParse({ email: email.value, password: password.value })
  if (!parsed.success) {
    errors.value = extractZodErrors(parsed.error)
    return
  }

  try {
    await auth.login(parsed.data.email, parsed.data.password)
    notif.pushToast(`Bienvenido, ${auth.user?.apellidos_nombres}`, 'success')
    const redirect = (route.query.redirect as string) || '/dashboard'
    router.push(redirect)
  } catch (err) {
    notif.pushToast(extractApiError(err, 'Error al iniciar sesión'), 'error')
  }
}
</script>

<template>
  <div class="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-950 via-slate-900 to-emerald-950 p-4">
    <div class="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900/90 backdrop-blur-xl shadow-2xl p-6 sm:p-8 space-y-6 text-slate-100">
      <div class="text-center space-y-2">
        <div class="mx-auto h-14 w-14 rounded-2xl bg-gradient-to-br from-emerald-400 to-teal-700 flex items-center justify-center text-white shadow-lg shadow-emerald-600/30">
          <Shield class="w-8 h-8" />
        </div>
        <h1 class="text-2xl font-extrabold tracking-tight">Sistema Parte Numérico</h1>
        <p class="text-xs text-slate-400">Acceso seguro por dependencia · Control Operativo</p>
      </div>

      <div v-if="route.query.expired" class="rounded-xl bg-amber-500/15 border border-amber-500/30 px-3.5 py-2.5 text-xs text-amber-300">
        Tu sesión expiró por seguridad. Inicia sesión nuevamente.
      </div>

      <form class="space-y-4" novalidate @submit.prevent="handleSubmit">
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1.5" for="login-email">Correo institucional</label>
          <div class="relative">
            <Mail class="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              id="login-email"
              v-model="email"
              type="email"
              autocomplete="email"
              placeholder="usuario@partenumerico.mil.ve"
              class="w-full pl-10 pr-3.5 py-2.5 rounded-xl bg-slate-950/70 border text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
              :class="errors.email ? 'border-rose-500' : 'border-slate-700'"
            />
          </div>
          <p v-if="errors.email" class="text-xs text-rose-400 mt-1">{{ errors.email }}</p>
        </div>

        <div>
          <div class="flex items-center justify-between mb-1.5">
            <label class="text-xs font-semibold text-slate-300" for="login-pass">Contraseña</label>
            <RouterLink to="/forgot-password" class="text-xs text-emerald-400 hover:underline">¿Olvidaste tu clave?</RouterLink>
          </div>
          <div class="relative">
            <Lock class="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              id="login-pass"
              v-model="password"
              :type="showPwd ? 'text' : 'password'"
              autocomplete="current-password"
              placeholder="••••••••"
              class="w-full pl-10 pr-10 py-2.5 rounded-xl bg-slate-950/70 border text-sm focus:outline-none focus:ring-2 focus:ring-emerald-500"
              :class="errors.password ? 'border-rose-500' : 'border-slate-700'"
            />
            <button type="button" class="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-200" @click="showPwd = !showPwd">
              <EyeOff v-if="showPwd" class="w-4 h-4" />
              <Eye v-else class="w-4 h-4" />
            </button>
          </div>
          <p v-if="errors.password" class="text-xs text-rose-400 mt-1">{{ errors.password }}</p>
        </div>

        <button
          type="submit"
          :disabled="auth.loading"
          class="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-sm shadow-lg shadow-emerald-600/25 transition disabled:opacity-50"
        >
          {{ auth.loading ? 'Validando credenciales...' : 'Ingresar al Sistema' }}
        </button>
      </form>

      <div class="pt-2 border-t border-slate-800 space-y-2">
        <p class="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Acceso rápido de prueba por rol:</p>
        <div class="flex flex-wrap gap-1.5">
          <button
            v-for="acc in demoAccounts"
            :key="acc.email"
            type="button"
            class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-200 transition"
            @click="fillDemo(acc)"
          >
            {{ acc.label }}
          </button>
        </div>
      </div>

      <p class="text-center text-xs text-slate-400">
        ¿No tienes cuenta?
        <RouterLink to="/register" class="text-emerald-400 font-semibold hover:underline">Solicitar registro</RouterLink>
      </p>
    </div>
  </div>
</template>

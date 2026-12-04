<script setup lang="ts">
import { ref } from 'vue'
import { ArrowLeft, Mail } from 'lucide-vue-next'
import { z } from 'zod'
import { api, extractApiError } from '@/services/api'
import { useNotificationsStore } from '@/stores/notifications'

const notif = useNotificationsStore()
const email = ref('')
const error = ref('')
const sent = ref(false)
const loading = ref(false)

async function submit() {
  error.value = ''
  const res = z.string().trim().email('Ingresa un correo electrónico válido').safeParse(email.value)
  if (!res.success) {
    error.value = res.error.issues[0].message
    return
  }
  loading.value = true
  try {
    await api.post('/auth/forgot-password', { email: res.data })
    sent.value = true
    notif.pushToast('Solicitud procesada correctamente', 'info')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-950 via-slate-900 to-emerald-950 p-4 text-slate-100">
    <div class="w-full max-w-md rounded-3xl border border-slate-800 bg-slate-900/90 p-7 space-y-5 shadow-2xl">
      <div>
        <h1 class="text-xl font-extrabold">Recuperar Contraseña</h1>
        <p class="text-xs text-slate-400 mt-1">Compatible con Supabase Auth Recovery y verificación institucional.</p>
      </div>

      <div v-if="sent" class="rounded-2xl bg-emerald-500/15 border border-emerald-500/30 p-4 text-sm text-emerald-300">
        Si el correo está registrado, recibirás un enlace para restablecer tu contraseña.
      </div>

      <form v-else class="space-y-4" @submit.prevent="submit">
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1.5">Correo registrado</label>
          <div class="relative">
            <Mail class="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              v-model="email"
              type="email"
              placeholder="usuario@partenumerico.mil.ve"
              class="w-full pl-10 pr-3.5 py-2.5 rounded-xl bg-slate-950/70 border border-slate-700 text-sm"
            />
          </div>
          <p v-if="error" class="text-xs text-rose-400 mt-1">{{ error }}</p>
        </div>

        <button
          type="submit"
          :disabled="loading"
          class="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-sm disabled:opacity-50"
        >
          {{ loading ? 'Enviando...' : 'Enviar enlace de recuperación' }}
        </button>
      </form>

      <RouterLink to="/login" class="inline-flex items-center gap-1.5 text-xs text-emerald-400 hover:underline">
        <ArrowLeft class="w-3.5 h-3.5" />
        Volver al inicio de sesión
      </RouterLink>
    </div>
  </div>
</template>

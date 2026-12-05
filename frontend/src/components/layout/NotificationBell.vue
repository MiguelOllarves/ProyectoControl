<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Activity, ArrowRight, Bell, CheckCheck, Send } from 'lucide-vue-next'
import { useNotificationsStore } from '@/stores/notifications'
import { formatRelativeTime } from '@/utils/formatters'
import { api, extractApiError } from '@/services/api'
import { showLocalBrowserNotification } from '@/services/push'

const router = useRouter()
const notifStore = useNotificationsStore()
const open = ref(false)
const sendingTest = ref(false)

async function toggleOpen() {
  open.value = !open.value
  if (open.value) {
    notifStore.fetchNotifications().catch(() => {})
  }
}

async function openNotification(id: string, url: string | null) {
  try {
    await notifStore.markRead(id)
  } catch {
    // Continuar navegación aunque falle marcar leída
  }
  open.value = false
  router.push(url || '/actividades')
}

function goToActivities() {
  open.value = false
  router.push('/actividades')
}

async function triggerTestPush() {
  sendingTest.value = true
  try {
    await api.post('/notifications/push/test')
    await notifStore.fetchNotifications()
    showLocalBrowserNotification('Sistema Parte Numérico', 'Prueba de notificación push ejecutada.')
    notifStore.pushToast('Notificación de prueba enviada', 'success')
  } catch (err) {
    notifStore.pushToast(extractApiError(err), 'error')
  } finally {
    sendingTest.value = false
  }
}
</script>

<template>
  <div class="relative">
    <button
      type="button"
      aria-label="Centro de notificaciones"
      class="relative p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
      @click="toggleOpen"
    >
      <Bell class="w-5 h-5" />
      <span
        v-if="notifStore.unreadCount > 0"
        class="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 rounded-full bg-rose-600 text-white text-[10px] font-bold flex items-center justify-center ring-2 ring-white dark:ring-slate-900"
      >
        {{ notifStore.unreadCount > 99 ? '99+' : notifStore.unreadCount }}
      </span>
    </button>

    <div v-if="open" class="fixed inset-0 z-40" @click="open = false" />

    <div
      v-if="open"
      class="absolute right-0 mt-2 w-80 sm:w-96 z-50 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-2xl overflow-hidden"
    >
      <div class="px-4 py-3 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
        <div>
          <h3 class="font-bold text-sm text-slate-900 dark:text-white">Notificaciones</h3>
          <p class="text-[11px] text-slate-500">{{ notifStore.unreadCount }} sin leer</p>
        </div>
        <div class="flex items-center gap-1.5">
          <button
            type="button"
            :disabled="sendingTest"
            title="Enviar notificación de prueba"
            class="p-1.5 rounded-lg text-xs text-emerald-600 dark:text-emerald-400 hover:bg-emerald-500/10"
            @click="triggerTestPush"
          >
            <Send class="w-4 h-4" />
          </button>
          <button
            v-if="notifStore.unreadCount > 0"
            type="button"
            title="Marcar todas como leídas"
            class="p-1.5 rounded-lg text-xs text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
            @click="notifStore.markAllRead()"
          >
            <CheckCheck class="w-4 h-4" />
          </button>
        </div>
      </div>

      <div class="max-h-80 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800/70">
        <div v-if="notifStore.items.length === 0" class="p-6 text-center text-xs text-slate-500">
          Sin notificaciones recientes.
        </div>
        <button
          v-for="item in notifStore.items"
          :key="item.id"
          type="button"
          class="w-full text-left px-4 py-3 hover:bg-slate-50 dark:hover:bg-slate-800/60 transition flex gap-3"
          :class="!item.leida ? 'bg-emerald-500/5' : ''"
          @click="openNotification(item.id, item.url_accion)"
        >
          <span
            class="mt-1.5 h-2.5 w-2.5 rounded-full shrink-0"
            :class="{
              'bg-rose-500': item.tipo === 'danger',
              'bg-amber-500': item.tipo === 'warning',
              'bg-emerald-500': item.tipo === 'success',
              'bg-sky-500': item.tipo === 'info',
            }"
          />
          <div class="min-w-0 flex-1">
            <p class="text-xs font-semibold text-slate-900 dark:text-slate-100 truncate">{{ item.titulo }}</p>
            <p class="text-xs text-slate-600 dark:text-slate-400 line-clamp-2 mt-0.5">{{ item.mensaje }}</p>
            <span class="text-[10px] text-slate-400 mt-1 block">{{ formatRelativeTime(item.created_at) }}</span>
          </div>
        </button>
      </div>

      <button
        type="button"
        class="w-full px-4 py-2.5 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800/50 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-semibold text-emerald-600 dark:text-emerald-400 flex items-center justify-between transition"
        @click="goToActivities"
      >
        <span class="inline-flex items-center gap-1.5">
          <Activity class="w-3.5 h-3.5" />
          Ir al módulo de Actividades
        </span>
        <ArrowRight class="w-3.5 h-3.5" />
      </button>
    </div>
  </div>
</template>

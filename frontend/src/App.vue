<script setup lang="ts">
import { onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppShell from '@/components/layout/AppShell.vue'
import ToastContainer from '@/components/common/ToastContainer.vue'
import OfflineBanner from '@/components/common/OfflineBanner.vue'
import { useAuthStore } from '@/stores/auth'
import { usePreferencesStore } from '@/stores/preferences'
import { useNotificationsStore } from '@/stores/notifications'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const prefsStore = usePreferencesStore()
const notifStore = useNotificationsStore()

onMounted(async () => {
  // Escucha mensajes del Service Worker (ej. clic en notificación Push)
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.addEventListener('message', (event) => {
      if (event.data?.type === 'NAVIGATE' && event.data?.url) {
        router.push(event.data.url)
      }
    })
  }

  if (auth.token && !auth.initialized) {
    await auth.fetchMe()
  }
})

watch(
  () => auth.isAuthenticated,
  async (loggedIn) => {
    if (loggedIn) {
      await Promise.allSettled([prefsStore.loadPreferences(), notifStore.fetchNotifications()])
    }
  },
  { immediate: true },
)
</script>

<template>
  <OfflineBanner />
  <AppShell v-if="auth.isAuthenticated && !route.meta.guestOnly">
    <RouterView />
  </AppShell>
  <RouterView v-else />
  <ToastContainer />
</template>

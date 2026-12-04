import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '@/services/api'
import type { NotificationItem } from '@/types'

export interface ToastMessage {
  id: number
  text: string
  type: 'success' | 'error' | 'warning' | 'info'
}

let toastSeq = 0

export const useNotificationsStore = defineStore('notifications', () => {
  const items = ref<NotificationItem[]>([])
  const unreadCount = ref(0)
  const loading = ref(false)
  const toasts = ref<ToastMessage[]>([])

  function pushToast(text: string, type: ToastMessage['type'] = 'success', durationMs = 3800) {
    const id = ++toastSeq
    toasts.value.push({ id, text, type })
    window.setTimeout(() => {
      dismissToast(id)
    }, durationMs)
  }

  function dismissToast(id: number) {
    toasts.value = toasts.value.filter((t) => t.id !== id)
  }

  async function fetchNotifications() {
    loading.value = true
    try {
      const { data } = await api.get<{ unread_count: number; items: NotificationItem[] }>('/notifications')
      items.value = data.items
      unreadCount.value = data.unread_count
    } finally {
      loading.value = false
    }
  }

  async function markRead(id: string) {
    await api.post(`/notifications/${id}/read`)
    const found = items.value.find((n) => n.id === id)
    if (found && !found.leida) {
      found.leida = true
      unreadCount.value = Math.max(0, unreadCount.value - 1)
    }
  }

  async function markAllRead() {
    await api.post('/notifications/read-all')
    items.value.forEach((n) => (n.leida = true))
    unreadCount.value = 0
  }

  return {
    items,
    unreadCount,
    loading,
    toasts,
    pushToast,
    dismissToast,
    fetchNotifications,
    markRead,
    markAllRead,
  }
})

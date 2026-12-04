import { api } from './api'

function urlBase64ToUint8Array(base64String: string): Uint8Array {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4)
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/')
  const rawData = window.atob(base64)
  const outputArray = new Uint8Array(rawData.length)
  for (let i = 0; i < rawData.length; ++i) {
    outputArray[i] = rawData.charCodeAt(i)
  }
  return outputArray
}

export function isPushSupported(): boolean {
  return 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window
}

export async function subscribeToWebPush(deviceLabel?: string): Promise<{ subscribed: boolean; mode: 'vapid' | 'in-app' }> {
  if (!isPushSupported()) {
    throw new Error('Este navegador no soporta Notificaciones Push Web.')
  }

  const permission = await Notification.requestPermission()
  if (permission !== 'granted') {
    throw new Error('Permiso de notificaciones denegado por el usuario.')
  }

  const { data } = await api.get<{ public_key: string | null; configured: boolean }>('/notifications/vapid-public-key')
  const vapidKey = data.public_key || (import.meta.env.VITE_VAPID_PUBLIC_KEY as string | undefined)

  if (!vapidKey) {
    // Modo local sin llaves VAPID: habilita notificaciones nativas locales + centro in-app
    return { subscribed: true, mode: 'in-app' }
  }

  const registration = await navigator.serviceWorker.ready
  let subscription = await registration.pushManager.getSubscription()
  if (!subscription) {
    subscription = await registration.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(vapidKey) as unknown as BufferSource,
    })
  }

  const json = subscription.toJSON()
  if (!json.endpoint || !json.keys?.p256dh || !json.keys?.auth) {
    throw new Error('No se pudieron extraer las claves de suscripción Push.')
  }

  await api.post('/notifications/push/subscribe', {
    endpoint: json.endpoint,
    keys: {
      p256dh: json.keys.p256dh,
      auth: json.keys.auth,
    },
    device_label: deviceLabel || navigator.platform || 'Dispositivo PWA',
  })

  return { subscribed: true, mode: 'vapid' }
}

export async function unsubscribeFromWebPush(): Promise<void> {
  if (!isPushSupported()) return
  const registration = await navigator.serviceWorker.ready
  const subscription = await registration.pushManager.getSubscription()
  if (subscription) {
    const endpoint = subscription.endpoint
    await subscription.unsubscribe()
    await api.delete('/notifications/push/unsubscribe', { params: { endpoint } })
  }
}

export function showLocalBrowserNotification(title: string, body: string) {
  if ('Notification' in window && Notification.permission === 'granted') {
    new Notification(title, {
      body,
      icon: '/icons/icon-192x192.png',
    })
  }
}

/// <reference lib="webworker" />
import { clientsClaim } from 'workbox-core'
import { ExpirationPlugin } from 'workbox-expiration'
import { cleanupOutdatedCaches, precacheAndRoute } from 'workbox-precaching'
import { registerRoute } from 'workbox-routing'
import { NetworkFirst, StaleWhileRevalidate } from 'workbox-strategies'

declare let self: ServiceWorkerGlobalScope & {
  __WB_MANIFEST: Array<{ url: string; revision: string | null }>
}

self.skipWaiting()
clientsClaim()
cleanupOutdatedCaches()

// Precarga de assets generados por Vite
precacheAndRoute(self.__WB_MANIFEST)

// Estrategia NetworkFirst para llamadas GET de la API (soporte offline con fallback a caché)
registerRoute(
  ({ url, request }) => request.method === 'GET' && url.pathname.startsWith('/api/'),
  new NetworkFirst({
    cacheName: 'parte-api-cache',
    networkTimeoutSeconds: 5,
    plugins: [
      new ExpirationPlugin({
        maxEntries: 60,
        maxAgeSeconds: 60 * 60 * 12,
      }),
    ],
  }),
)

// Assets estáticos e imágenes
registerRoute(
  ({ request }) => ['image', 'font', 'style'].includes(request.destination),
  new StaleWhileRevalidate({
    cacheName: 'parte-assets-cache',
    plugins: [new ExpirationPlugin({ maxEntries: 80, maxAgeSeconds: 60 * 60 * 24 * 30 })],
  }),
)

// Recepción de Notificaciones Push (Web Push API)
self.addEventListener('push', (event: PushEvent) => {
  let payload = {
    title: 'Sistema Parte Numérico',
    body: 'Tienes una nueva notificación operativa.',
    url: '/dashboard',
    tag: 'parte-numerico-push',
  }

  if (event.data) {
    try {
      payload = { ...payload, ...event.data.json() }
    } catch {
      payload.body = event.data.text()
    }
  }

  event.waitUntil(
    self.registration.showNotification(payload.title, {
      body: payload.body,
      icon: '/icons/icon-192x192.png',
      badge: '/icons/icon-192x192.png',
      tag: payload.tag,
      data: { url: payload.url || '/dashboard' },
    }),
  )
})

// Apertura directa de la ruta correspondiente al tocar la notificación
self.addEventListener('notificationclick', (event: NotificationEvent) => {
  event.notification.close()
  const targetUrl = (event.notification.data as { url?: string } | null)?.url || '/dashboard'

  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clientList) => {
      for (const client of clientList) {
        if ('focus' in client) {
          client.postMessage({ type: 'NAVIGATE', url: targetUrl })
          return client.focus()
        }
      }
      return self.clients.openWindow(targetUrl)
    }),
  )
})

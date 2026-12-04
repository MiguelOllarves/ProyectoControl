import { onMounted, onUnmounted, ref } from 'vue'

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed' }>
}

export function usePwaInstall() {
  const deferredPrompt = ref<BeforeInstallPromptEvent | null>(null)
  const canInstall = ref(false)
  const isInstalled = ref(false)
  const isIos = ref(false)
  const dismissed = ref(localStorage.getItem('pn_pwa_banner_dismissed') === '1')

  function handleBeforeInstall(e: Event) {
    e.preventDefault()
    deferredPrompt.value = e as BeforeInstallPromptEvent
    canInstall.value = true
  }

  function handleInstalled() {
    isInstalled.value = true
    canInstall.value = false
    deferredPrompt.value = null
  }

  async function triggerInstall() {
    if (!deferredPrompt.value) return
    await deferredPrompt.value.prompt()
    const choice = await deferredPrompt.value.userChoice
    if (choice.outcome === 'accepted') {
      isInstalled.value = true
    }
    canInstall.value = false
    deferredPrompt.value = null
  }

  function dismissBanner() {
    dismissed.value = true
    localStorage.setItem('pn_pwa_banner_dismissed', '1')
  }

  onMounted(() => {
    const standalone =
      window.matchMedia('(display-mode: standalone)').matches ||
      Boolean((navigator as unknown as { standalone?: boolean }).standalone)
    isInstalled.value = standalone
    isIos.value = /iPad|iPhone|iPod/.test(navigator.userAgent) && !standalone

    window.addEventListener('beforeinstallprompt', handleBeforeInstall)
    window.addEventListener('appinstalled', handleInstalled)
  })

  onUnmounted(() => {
    window.removeEventListener('beforeinstallprompt', handleBeforeInstall)
    window.removeEventListener('appinstalled', handleInstalled)
  })

  return { canInstall, isInstalled, isIos, dismissed, triggerInstall, dismissBanner }
}

<script setup lang="ts">
import { WifiOff } from 'lucide-vue-next'
import { useOnlineStatus } from '@/composables/useOnlineStatus'

const { isOnline } = useOnlineStatus()
</script>

<template>
  <div
    v-if="!isOnline"
    class="sticky top-0 z-[130] bg-amber-500 text-slate-950 text-xs font-semibold px-4 py-2 flex items-center justify-center gap-2 shadow"
  >
    <WifiOff class="w-4 h-4" />
    <span>Sin conexión a Internet — Modo PWA Offline (mostrando datos en caché local)</span>
  </div>
</template>

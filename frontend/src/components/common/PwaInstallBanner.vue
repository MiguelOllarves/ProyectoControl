<script setup lang="ts">
import { Download, Smartphone, X } from 'lucide-vue-next'
import { usePwaInstall } from '@/composables/usePwaInstall'

const { canInstall, isInstalled, isIos, dismissed, triggerInstall, dismissBanner } = usePwaInstall()
</script>

<template>
  <div
    v-if="!isInstalled && !dismissed && (canInstall || isIos)"
    class="mb-4 rounded-2xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 flex flex-wrap items-center justify-between gap-3"
  >
    <div class="flex items-center gap-3">
      <div class="p-2 rounded-xl bg-emerald-500/20 text-emerald-600 dark:text-emerald-400">
        <Smartphone class="w-5 h-5" />
      </div>
      <div class="text-sm">
        <p class="font-semibold text-slate-900 dark:text-white">Instala Parte Numérico como App (PWA)</p>
        <p v-if="canInstall" class="text-xs text-slate-600 dark:text-slate-300">
          Acceso directo en tu móvil o escritorio, soporte offline y notificaciones Push nativas.
        </p>
        <p v-else class="text-xs text-slate-600 dark:text-slate-300">
          En iOS Safari toca <strong>Compartir</strong> y luego <strong>"Agregar a pantalla de inicio"</strong>.
        </p>
      </div>
    </div>
    <div class="flex items-center gap-2">
      <button
        v-if="canInstall"
        type="button"
        class="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-sm"
        @click="triggerInstall"
      >
        <Download class="w-4 h-4" />
        Instalar App
      </button>
      <button type="button" class="p-1.5 rounded-lg text-slate-500 hover:bg-slate-200/60 dark:hover:bg-slate-800" @click="dismissBanner">
        <X class="w-4 h-4" />
      </button>
    </div>
  </div>
</template>

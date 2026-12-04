<script setup lang="ts">
import { CheckCircle2, AlertTriangle, XCircle, Info, X } from 'lucide-vue-next'
import { useNotificationsStore } from '@/stores/notifications'

const store = useNotificationsStore()

const styles: Record<string, string> = {
  success: 'bg-emerald-600 text-white border-emerald-500',
  error: 'bg-rose-600 text-white border-rose-500',
  warning: 'bg-amber-500 text-slate-950 border-amber-400',
  info: 'bg-slate-800 text-white border-slate-700',
}
</script>

<template>
  <div class="fixed bottom-20 lg:bottom-5 right-4 z-[120] flex flex-col gap-2 max-w-sm w-[calc(100vw-2rem)] pointer-events-none">
    <TransitionGroup name="toast">
      <div
        v-for="t in store.toasts"
        :key="t.id"
        :class="[styles[t.type] || styles.info]"
        class="pointer-events-auto flex items-center gap-3 px-4 py-3 rounded-xl border shadow-xl backdrop-blur-md text-sm font-medium"
      >
        <CheckCircle2 v-if="t.type === 'success'" class="w-5 h-5 shrink-0" />
        <XCircle v-else-if="t.type === 'error'" class="w-5 h-5 shrink-0" />
        <AlertTriangle v-else-if="t.type === 'warning'" class="w-5 h-5 shrink-0" />
        <Info v-else class="w-5 h-5 shrink-0" />
        <span class="flex-1 leading-snug">{{ t.text }}</span>
        <button type="button" class="opacity-80 hover:opacity-100 p-0.5" @click="store.dismissToast(t.id)">
          <X class="w-4 h-4" />
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-enter-active,
.toast-leave-active {
  transition: all 0.25s ease;
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(12px) scale(0.97);
}
</style>

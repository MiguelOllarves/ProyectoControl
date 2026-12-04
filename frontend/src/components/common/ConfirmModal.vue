<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { AlertTriangle, X } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    open: boolean
    title: string
    message: string
    confirmText?: string
    danger?: boolean
    loading?: boolean
  }>(),
  {
    confirmText: 'Confirmar',
    danger: false,
    loading: false,
  },
)

const emit = defineEmits<{
  (e: 'confirm'): void
  (e: 'cancel'): void
}>()

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && props.open) emit('cancel')
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      role="dialog"
      aria-modal="true"
      class="fixed inset-0 z-[110] flex items-center justify-center bg-slate-950/65 backdrop-blur-sm p-4"
      @click.self="emit('cancel')"
    >
      <div class="w-full max-w-md rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-2xl p-6 space-y-4">
        <div class="flex items-start justify-between gap-3">
          <div class="flex items-center gap-3">
            <div
              class="p-2.5 rounded-xl"
              :class="danger ? 'bg-rose-500/15 text-rose-500' : 'bg-amber-500/15 text-amber-500'"
            >
              <AlertTriangle class="w-5 h-5" />
            </div>
            <h3 class="font-bold text-lg text-slate-900 dark:text-white">{{ title }}</h3>
          </div>
          <button type="button" class="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200" @click="emit('cancel')">
            <X class="w-5 h-5" />
          </button>
        </div>
        <p class="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{{ message }}</p>
        <div class="flex justify-end gap-2 pt-2">
          <button
            type="button"
            class="px-4 py-2 rounded-xl text-sm font-medium bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200"
            @click="emit('cancel')"
          >
            Cancelar
          </button>
          <button
            type="button"
            :disabled="loading"
            class="px-4 py-2 rounded-xl text-sm font-semibold text-white transition disabled:opacity-50"
            :class="danger ? 'bg-rose-600 hover:bg-rose-700' : 'bg-emerald-600 hover:bg-emerald-700'"
            @click="emit('confirm')"
          >
            {{ loading ? 'Procesando...' : confirmText }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

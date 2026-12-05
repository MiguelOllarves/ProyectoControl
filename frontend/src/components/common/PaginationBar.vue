<script setup lang="ts">
import { computed } from 'vue'
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    page: number
    totalPages: number
    total: number
    pageSize: number
    pageSizeOptions?: number[]
  }>(),
  {
    pageSizeOptions: () => [10, 20, 50, 100],
  },
)

const emit = defineEmits<{
  (e: 'update:page', page: number): void
  (e: 'update:pageSize', size: number): void
}>()

const visiblePages = computed(() => {
  const max = Math.max(1, props.totalPages)
  const cur = props.page
  const pages: number[] = []
  const start = Math.max(1, cur - 2)
  const end = Math.min(max, cur + 2)
  for (let i = start; i <= end; i++) pages.push(i)
  return pages
})

const rangeLabel = computed(() => {
  if (props.total === 0) return '0 registros'
  const from = (props.page - 1) * props.pageSize + 1
  const to = Math.min(props.total, props.page * props.pageSize)
  return `Mostrando ${from}–${to} de ${props.total}`
})
</script>

<template>
  <div class="flex flex-wrap items-center justify-between gap-3 px-4 py-3 border-t border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/60 text-xs">
    <div class="flex items-center gap-3 text-slate-500 dark:text-slate-400">
      <span class="font-medium">{{ rangeLabel }}</span>
      <select
        :value="pageSize"
        class="px-2 py-1 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-xs"
        @change="emit('update:pageSize', Number(($event.target as HTMLSelectElement).value))"
      >
        <option v-for="opt in pageSizeOptions" :key="opt" :value="opt">{{ opt }} / pág.</option>
      </select>
    </div>

    <div class="flex items-center gap-1">
      <button
        type="button"
        :disabled="page <= 1"
        class="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 hover:bg-slate-100 dark:hover:bg-slate-700 disabled:opacity-40"
        @click="emit('update:page', page - 1)"
      >
        <ChevronLeft class="w-4 h-4" />
      </button>

      <button
        v-for="p in visiblePages"
        :key="p"
        type="button"
        class="min-w-[30px] px-2 py-1 rounded-lg font-semibold transition"
        :class="
          p === page
            ? 'bg-emerald-600 text-white shadow-sm'
            : 'border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-700'
        "
        @click="emit('update:page', p)"
      >
        {{ p }}
      </button>

      <button
        type="button"
        :disabled="page >= totalPages"
        class="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 hover:bg-slate-100 dark:hover:bg-slate-700 disabled:opacity-40"
        @click="emit('update:page', page + 1)"
      >
        <ChevronRight class="w-4 h-4" />
      </button>
    </div>
  </div>
</template>

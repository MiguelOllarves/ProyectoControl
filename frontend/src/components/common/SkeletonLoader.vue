<script setup lang="ts">
withDefaults(
  defineProps<{
    variant?: 'kpis' | 'chart' | 'table' | 'cards' | 'feed' | 'profile'
    rows?: number
  }>(),
  {
    variant: 'table',
    rows: 6,
  },
)
</script>

<template>
  <!-- KPI Skeleton Grid -->
  <div v-if="variant === 'kpis'" class="grid grid-cols-2 lg:grid-cols-4 gap-4" aria-busy="true" aria-label="Cargando indicadores">
    <div v-for="i in 4" :key="i" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
      <div class="flex items-center justify-between">
        <div class="h-3.5 w-24 rounded skeleton-shimmer" />
        <div class="h-9 w-9 rounded-xl skeleton-shimmer" />
      </div>
      <div class="h-8 w-20 rounded-lg skeleton-shimmer" />
      <div class="h-3 w-32 rounded skeleton-shimmer" />
    </div>
  </div>

  <!-- 3D / Analytics Chart Skeleton -->
  <div v-else-if="variant === 'chart'" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4" aria-busy="true">
    <div class="flex items-center justify-between">
      <div class="space-y-2">
        <div class="h-4 w-48 rounded skeleton-shimmer" />
        <div class="h-3 w-64 rounded skeleton-shimmer" />
      </div>
      <div class="h-8 w-24 rounded-lg skeleton-shimmer" />
    </div>
    <div class="h-72 w-full rounded-xl skeleton-shimmer" />
  </div>

  <!-- Table Skeleton -->
  <div v-else-if="variant === 'table'" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden" aria-busy="true">
    <div class="p-4 border-b border-slate-200 dark:border-slate-800 flex gap-3">
      <div class="h-9 flex-1 max-w-xs rounded-lg skeleton-shimmer" />
      <div class="h-9 w-36 rounded-lg skeleton-shimmer" />
      <div class="h-9 w-32 rounded-lg skeleton-shimmer hidden sm:block" />
    </div>
    <div class="divide-y divide-slate-100 dark:divide-slate-800/70">
      <div v-for="i in rows" :key="i" class="px-4 py-3.5 flex items-center gap-4">
        <div class="h-4 w-8 rounded skeleton-shimmer" />
        <div class="h-6 w-14 rounded-md skeleton-shimmer" />
        <div class="h-4 flex-1 rounded skeleton-shimmer" />
        <div class="h-4 w-24 rounded skeleton-shimmer hidden md:block" />
        <div class="h-7 w-28 rounded-lg skeleton-shimmer" />
      </div>
    </div>
  </div>

  <!-- Cards Grid Skeleton -->
  <div v-else-if="variant === 'cards'" class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4" aria-busy="true">
    <div v-for="i in rows" :key="i" class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
      <div class="flex justify-between items-center">
        <div class="h-5 w-32 rounded skeleton-shimmer" />
        <div class="h-6 w-12 rounded-full skeleton-shimmer" />
      </div>
      <div class="h-3.5 w-full rounded skeleton-shimmer" />
      <div class="h-3.5 w-5/6 rounded skeleton-shimmer" />
      <div class="h-3.5 w-2/3 rounded skeleton-shimmer" />
    </div>
  </div>

  <!-- Activity Feed Skeleton -->
  <div v-else-if="variant === 'feed'" class="space-y-3" aria-busy="true">
    <div v-for="i in rows" :key="i" class="flex items-start gap-3 p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
      <div class="h-9 w-9 rounded-full shrink-0 skeleton-shimmer" />
      <div class="flex-1 space-y-2">
        <div class="h-3.5 w-3/4 rounded skeleton-shimmer" />
        <div class="h-3 w-1/3 rounded skeleton-shimmer" />
      </div>
    </div>
  </div>

  <!-- Profile Skeleton -->
  <div v-else-if="variant === 'profile'" class="grid grid-cols-1 lg:grid-cols-3 gap-6" aria-busy="true">
    <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 flex flex-col items-center gap-4">
      <div class="h-24 w-24 rounded-full skeleton-shimmer" />
      <div class="h-5 w-44 rounded skeleton-shimmer" />
      <div class="h-4 w-32 rounded skeleton-shimmer" />
      <div class="h-20 w-full rounded-xl skeleton-shimmer" />
    </div>
    <div class="lg:col-span-2 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 space-y-4">
      <div class="h-6 w-48 rounded skeleton-shimmer" />
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div v-for="i in 6" :key="i" class="h-11 rounded-xl skeleton-shimmer" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import 'echarts-gl'
import { Box, RotateCw } from 'lucide-vue-next'
import type { DashboardAnalytics } from '@/types'
import { usePreferencesStore } from '@/stores/preferences'

const props = defineProps<{
  analytics: DashboardAnalytics
}>()

const prefsStore = usePreferencesStore()
const chartRef = ref<HTMLDivElement | null>(null)
const viewMode = ref<'categoria_estatus' | 'dependencia_categoria'>('categoria_estatus')
const autoRotate = ref(true)
let instance: echarts.ECharts | null = null

function renderChart() {
  if (!chartRef.value) return
  if (!instance) {
    instance = echarts.init(chartRef.value)
  }

  const dark = prefsStore.isDark
  const textColor = dark ? '#cbd5e1' : '#334155'
  const gridLine = dark ? 'rgba(148,163,184,0.18)' : 'rgba(100,116,139,0.2)'

  const isCatMode = viewMode.value === 'categoria_estatus'
  const source = isCatMode
    ? props.analytics.charts_3d.matrix_categoria_estatus
    : props.analytics.charts_3d.dependencia_categoria

  const xLabels = isCatMode
    ? props.analytics.charts_3d.matrix_categoria_estatus.categorias.map((c) => c.replace('Oficiales ', 'Of. '))
    : props.analytics.charts_3d.dependencia_categoria.dependencias

  const yLabels = isCatMode
    ? props.analytics.charts_3d.matrix_categoria_estatus.estatus
    : props.analytics.charts_3d.dependencia_categoria.categorias.map((c) => c.replace('Oficiales ', 'Of. '))

  const seriesData = isCatMode
    ? props.analytics.charts_3d.matrix_categoria_estatus.data
    : props.analytics.charts_3d.dependencia_categoria.data.map(([d, c, cnt]) => [d, c, cnt])

  if (!prefsStore.prefs.dashboard_3d_activo) {
    // Fallback 2D Heatmap si el usuario desactiva 3D en preferencias
    instance.setOption(
      {
        tooltip: { position: 'top' },
        grid: { height: '68%', top: '8%', left: '16%', right: '6%' },
        xAxis: { type: 'category', data: xLabels, axisLabel: { color: textColor, fontSize: 11 } },
        yAxis: { type: 'category', data: yLabels, axisLabel: { color: textColor, fontSize: 11 } },
        visualMap: {
          min: 0,
          max: Math.max(1, source.max_value),
          calculable: true,
          orient: 'horizontal',
          left: 'center',
          bottom: '2%',
          textStyle: { color: textColor },
          inRange: { color: ['#0f172a', '#0ea5e9', '#10b981', '#f59e0b', '#ef4444'] },
        },
        series: [{ type: 'heatmap', data: seriesData, label: { show: true, color: '#fff' } }],
      },
      true,
    )
    return
  }

  instance.setOption(
    {
      tooltip: {
        formatter: (params: any) => {
          const [xi, yi, val] = params.value
          return `<div style="font-size:12px"><strong>${xLabels[xi] || ''}</strong><br/>${yLabels[yi] || ''}: <b>${val}</b> efectivos</div>`
        },
      },
      visualMap: {
        max: Math.max(1, source.max_value),
        min: 0,
        dimension: 2,
        textStyle: { color: textColor, fontSize: 10 },
        inRange: {
          color: ['#1e3a8a', '#0284c7', '#10b981', '#eab308', '#f97316', '#ef4444'],
        },
      },
      xAxis3D: {
        type: 'category',
        data: xLabels,
        name: isCatMode ? 'Categoría' : 'Dependencia',
        nameTextStyle: { color: textColor, fontSize: 11 },
        axisLabel: { color: textColor, fontSize: 10 },
      },
      yAxis3D: {
        type: 'category',
        data: yLabels,
        name: isCatMode ? 'Estatus' : 'Categoría',
        nameTextStyle: { color: textColor, fontSize: 11 },
        axisLabel: { color: textColor, fontSize: 10 },
      },
      zAxis3D: {
        type: 'value',
        name: 'Efectivos',
        nameTextStyle: { color: textColor, fontSize: 11 },
        axisLabel: { color: textColor, fontSize: 10 },
      },
      grid3D: {
        boxWidth: 165,
        boxDepth: 115,
        boxHeight: 85,
        axisLine: { lineStyle: { color: gridLine } },
        splitLine: { lineStyle: { color: gridLine } },
        viewControl: {
          autoRotate: autoRotate.value,
          autoRotateSpeed: 8,
          distance: 230,
          alpha: 26,
          beta: 38,
        },
        light: {
          main: { intensity: 1.25, shadow: true },
          ambient: { intensity: 0.45 },
        },
      },
      series: [
        {
          type: 'bar3D',
          data: seriesData.map(([x, y, z]) => ({ value: [x, y, z] })),
          shading: 'lambert',
          bevelSize: 0.25,
          label: { show: false },
          emphasis: {
            label: { show: true, fontSize: 12, color: '#ffffff' },
            itemStyle: { color: '#34d399' },
          },
        },
      ],
    },
    true,
  )
}

function onResize() {
  instance?.resize()
}

onMounted(() => {
  renderChart()
  window.addEventListener('resize', onResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', onResize)
  instance?.dispose()
})

watch(() => [props.analytics, prefsStore.isDark, prefsStore.prefs.dashboard_3d_activo, viewMode.value, autoRotate.value], renderChart, {
  deep: true,
})
</script>

<template>
  <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
    <div class="flex flex-wrap items-center justify-between gap-3 mb-3">
      <div>
        <div class="flex items-center gap-2">
          <Box class="w-4 h-4 text-emerald-500" />
          <h3 class="font-bold text-sm sm:text-base">Matriz Volumétrica 3D de Fuerza</h3>
        </div>
        <p class="text-xs text-slate-500 dark:text-slate-400">
          Arrastra para rotar · Zoom con rueda · Relación tridimensional en tiempo real
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <div class="inline-flex rounded-xl bg-slate-100 dark:bg-slate-800 p-1 text-xs">
          <button
            type="button"
            class="px-2.5 py-1 rounded-lg font-medium transition"
            :class="viewMode === 'categoria_estatus' ? 'bg-white dark:bg-slate-700 shadow text-emerald-600 dark:text-emerald-400' : 'text-slate-500'"
            @click="viewMode = 'categoria_estatus'"
          >
            Cat × Estatus
          </button>
          <button
            type="button"
            class="px-2.5 py-1 rounded-lg font-medium transition"
            :class="viewMode === 'dependencia_categoria' ? 'bg-white dark:bg-slate-700 shadow text-emerald-600 dark:text-emerald-400' : 'text-slate-500'"
            @click="viewMode = 'dependencia_categoria'"
          >
            Dep × Categoría
          </button>
        </div>
        <button
          type="button"
          class="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
          :class="autoRotate ? 'text-emerald-600 dark:text-emerald-400 border-emerald-500/40' : 'text-slate-500'"
          @click="autoRotate = !autoRotate"
        >
          <RotateCw class="w-3.5 h-3.5" :class="autoRotate ? 'animate-spin' : ''" style="animation-duration: 6s" />
          Rotar
        </button>
      </div>
    </div>
    <div ref="chartRef" class="w-full h-[340px] sm:h-[380px]" />
  </div>
</template>

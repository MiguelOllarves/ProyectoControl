<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import { TrendingUp } from 'lucide-vue-next'
import type { DashboardAnalytics } from '@/types'
import { usePreferencesStore } from '@/stores/preferences'

const props = defineProps<{
  analytics: DashboardAnalytics
}>()

const prefsStore = usePreferencesStore()
const chartRef = ref<HTMLDivElement | null>(null)
let instance: echarts.ECharts | null = null

function renderChart() {
  if (!chartRef.value) return
  if (!instance) instance = echarts.init(chartRef.value)

  const dark = prefsStore.isDark
  const textColor = dark ? '#cbd5e1' : '#334155'
  const gridColor = dark ? 'rgba(148,163,184,0.12)' : 'rgba(100,116,139,0.15)'
  const hist = props.analytics.historico

  instance.setOption(
    {
      tooltip: { trigger: 'axis' },
      legend: { data: ['Disponibles', 'Faltas', 'Disponibilidad %'], textStyle: { color: textColor }, top: 0 },
      grid: { left: 42, right: 48, top: 38, bottom: 28 },
      xAxis: {
        type: 'category',
        data: hist.map((h) => h.fecha.slice(5)),
        axisLabel: { color: textColor, fontSize: 11 },
      },
      yAxis: [
        { type: 'value', name: 'Personal', axisLabel: { color: textColor }, splitLine: { lineStyle: { color: gridColor } } },
        { type: 'value', name: '%', min: 0, max: 100, axisLabel: { color: textColor, formatter: '{value}%' }, splitLine: { show: false } },
      ],
      series: [
        {
          name: 'Disponibles',
          type: 'bar',
          stack: 'total',
          data: hist.map((h) => h.disponibles),
          itemStyle: { color: '#10b981', borderRadius: [0, 0, 0, 0] },
        },
        {
          name: 'Faltas',
          type: 'bar',
          stack: 'total',
          data: hist.map((h) => h.faltas),
          itemStyle: { color: '#f43f5e', borderRadius: [4, 4, 0, 0] },
        },
        {
          name: 'Disponibilidad %',
          type: 'line',
          yAxisIndex: 1,
          smooth: true,
          data: hist.map((h) => h.disponibilidad_pct),
          lineStyle: { width: 3, color: '#38bdf8' },
          itemStyle: { color: '#38bdf8' },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(56,189,248,0.28)' },
              { offset: 1, color: 'rgba(56,189,248,0.01)' },
            ]),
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

watch(() => [props.analytics, prefsStore.isDark], renderChart, { deep: true })
</script>

<template>
  <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
    <div class="flex flex-wrap items-center justify-between gap-2 mb-3">
      <div>
        <div class="flex items-center gap-2">
          <TrendingUp class="w-4 h-4 text-sky-500" />
          <h3 class="font-bold text-sm sm:text-base">Evolución Histórica y Tendencia Operativa</h3>
        </div>
        <p class="text-xs text-slate-500 dark:text-slate-400">
          Pendiente diaria: <strong>{{ analytics.estadisticas_avanzadas.tendencia_pendiente_diaria }}%/día</strong> ·
          Pronóstico próximo cierre: <strong>{{ analytics.estadisticas_avanzadas.pronostico_disponibilidad_siguiente }}%</strong>
        </p>
      </div>
    </div>
    <div ref="chartRef" class="w-full h-72" />
  </div>
</template>

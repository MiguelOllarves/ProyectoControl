<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import 'echarts-gl'
import { Layers } from 'lucide-vue-next'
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
  const gridLine = dark ? 'rgba(148,163,184,0.18)' : 'rgba(100,116,139,0.2)'
  const src = props.analytics.charts_3d.seniority_grado_cohorte

  if (!prefsStore.prefs.dashboard_3d_activo) {
    instance.setOption(
      {
        tooltip: { trigger: 'axis' },
        xAxis: { type: 'category', data: props.analytics.distribucion_grados.map((g) => g.grado), axisLabel: { color: textColor } },
        yAxis: { type: 'value', axisLabel: { color: textColor } },
        series: [
          { name: 'Disponibles', type: 'bar', stack: 't', data: props.analytics.distribucion_grados.map((g) => g.disponibles), itemStyle: { color: '#10b981' } },
          { name: 'Faltas', type: 'bar', stack: 't', data: props.analytics.distribucion_grados.map((g) => g.faltas), itemStyle: { color: '#ef4444' } },
        ],
      },
      true,
    )
    return
  }

  instance.setOption(
    {
      tooltip: {
        formatter: (params: any) => {
          const [gi, ci, total, disp] = params.value
          const pct = total ? ((disp / total) * 100).toFixed(1) : '0.0'
          return `<div style="font-size:12px"><strong>${src.grados[gi] || ''} · Cohorte ${src.cohortes[ci] || ''}</strong><br/>Total: <b>${total}</b> · Disponibles: <b>${disp}</b> (${pct}%)</div>`
        },
      },
      visualMap: {
        max: Math.max(1, src.max_value),
        min: 0,
        dimension: 2,
        textStyle: { color: textColor, fontSize: 10 },
        inRange: {
          color: ['#06b6d4', '#10b981', '#84cc16', '#f59e0b', '#ec4899'],
          symbolSize: [10, 30],
        },
      },
      xAxis3D: {
        type: 'category',
        data: src.grados,
        name: 'Grado',
        nameTextStyle: { color: textColor, fontSize: 11 },
        axisLabel: { color: textColor, fontSize: 10 },
      },
      yAxis3D: {
        type: 'category',
        data: src.cohortes,
        name: 'Antigüedad',
        nameTextStyle: { color: textColor, fontSize: 11 },
        axisLabel: { color: textColor, fontSize: 10 },
      },
      zAxis3D: {
        type: 'value',
        name: 'Cantidad',
        nameTextStyle: { color: textColor, fontSize: 11 },
        axisLabel: { color: textColor, fontSize: 10 },
      },
      grid3D: {
        boxWidth: 165,
        boxDepth: 110,
        boxHeight: 80,
        axisLine: { lineStyle: { color: gridLine } },
        splitLine: { lineStyle: { color: gridLine } },
        viewControl: {
          autoRotate: false,
          distance: 230,
          alpha: 24,
          beta: -35,
        },
      },
      series: [
        {
          type: 'scatter3D',
          data: src.data,
          itemStyle: { opacity: 0.9 },
          emphasis: {
            itemStyle: { color: '#ffffff' },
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

watch(() => [props.analytics, prefsStore.isDark, prefsStore.prefs.dashboard_3d_activo], renderChart, { deep: true })
</script>

<template>
  <div class="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm">
    <div class="flex items-center justify-between mb-3">
      <div>
        <div class="flex items-center gap-2">
          <Layers class="w-4 h-4 text-cyan-500" />
          <h3 class="font-bold text-sm sm:text-base">Dispersión 3D: Grado × Cohorte de Antigüedad</h3>
        </div>
        <p class="text-xs text-slate-500 dark:text-slate-400">
          Tamaño y altura por volumen de efectivos · Desglose de operatividad por promoción
        </p>
      </div>
    </div>
    <div ref="chartRef" class="w-full h-[340px] sm:h-[380px]" />
  </div>
</template>

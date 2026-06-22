<template>
  <div class="fermentation-chart">
    <div v-if="abvInfo" class="chart-abv-card">
      <div class="abv-item">
        <div class="abv-label">原麦汁浓度 (OG)</div>
        <div class="abv-value">{{ abvInfo.og?.toFixed(3) || '—' }}</div>
      </div>
      <div class="abv-item">
        <div class="abv-label">终了浓度 (FG)</div>
        <div class="abv-value">{{ abvInfo.fg?.toFixed(3) || '—' }}</div>
      </div>
      <div class="abv-item">
        <div class="abv-label">实际发酵度</div>
        <div class="abv-value">{{ abvInfo.attenuation?.toFixed(1) || '—' }}%</div>
      </div>
      <div class="abv-item abv-highlight">
        <div class="abv-label">酒精度 (ABV)</div>
        <div class="abv-value">{{ abvInfo.abv?.toFixed(2) || '—' }}%</div>
      </div>
    </div>
    <div ref="chartRef" class="chart-container">
      <v-chart v-if="hasData" :option="chartOption" autoresize class="chart-canvas" />
      <el-empty v-else description="暂无发酵数据" :image-size="80" />
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { use } from 'echarts/core'
import VChart from 'vue-echarts'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import {
  GridComponent,
  TooltipComponent,
  MarkLineComponent,
  DataZoomComponent,
} from 'echarts/components'
import dayjs from 'dayjs'

use([
  CanvasRenderer,
  LineChart,
  GridComponent,
  TooltipComponent,
  MarkLineComponent,
  DataZoomComponent,
])

const props = defineProps({
  dataPoints: {
    type: Array,
    default: () => [],
  },
})

const chartRef = ref(null)

const sortedPoints = computed(() => {
  const points = props.dataPoints || []
  return [...points].sort((a, b) => dayjs(a.date).valueOf() - dayjs(b.date).valueOf())
})

const hasData = computed(() => sortedPoints.value.length > 0)

const abvInfo = computed(() => {
  if (sortedPoints.value.length < 2) return null
  const og = sortedPoints.value[0]?.gravity
  const fg = sortedPoints.value[sortedPoints.value.length - 1]?.gravity
  if (!og || !fg) return null
  const abv = (og - fg) * 131.25
  const attenuation = og > 1 ? ((og - fg) / (og - 1)) * 100 : 0
  return { og, fg, abv, attenuation }
})

const chartOption = computed(() => {
  const data = sortedPoints.value.map(p => ({
    name: dayjs(p.date).format('MM-DD HH:mm'),
    value: [dayjs(p.date).valueOf(), p.gravity],
  }))

  const typicalAttenuation = 0.75
  const startGravity = sortedPoints.value[0]?.gravity || 1.050
  const endGravity = sortedPoints.value[0]?.gravity
    ? 1 + (sortedPoints.value[0].gravity - 1) * (1 - typicalAttenuation)
    : 1.012

  const typicalLinePoints = sortedPoints.value.length >= 2
    ? [
        [sortedPoints.value[0].date ? dayjs(sortedPoints.value[0].date).valueOf() : Date.now(), startGravity],
        [sortedPoints.value[sortedPoints.value.length - 1].date ? dayjs(sortedPoints.value[sortedPoints.value.length - 1].date).valueOf() : Date.now() + 7 * 86400000, endGravity],
      ]
    : []

  return {
    backgroundColor: 'transparent',
    grid: {
      left: 50,
      right: 20,
      top: 30,
      bottom: 50,
    },
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#fff',
      borderColor: '#d4b48a',
      borderWidth: 1,
      textStyle: {
        color: '#5d3a1a',
      },
      formatter: (params) => {
        const p = params[0]
        if (!p) return ''
        const date = dayjs(p.value[0]).format('YYYY-MM-DD HH:mm')
        const gravity = p.value[1]?.toFixed(3)
        return `<div style="font-weight:600;margin-bottom:4px">${date}</div>
                <div>比重: <span style="font-weight:700;color:#8b5e3c">${gravity}</span> SG</div>`
      },
    },
    xAxis: {
      type: 'time',
      axisLine: {
        lineStyle: { color: '#d4b48a' },
      },
      axisLabel: {
        color: '#7a4f2e',
        formatter: (val) => dayjs(val).format('MM-DD'),
      },
      splitLine: {
        lineStyle: { color: '#f0dfc8', type: 'dashed' },
      },
    },
    yAxis: {
      type: 'value',
      min: 1.000,
      max: 1.080,
      interval: 0.010,
      axisLine: {
        lineStyle: { color: '#d4b48a' },
      },
      axisLabel: {
        color: '#7a4f2e',
        formatter: (val) => val.toFixed(3),
      },
      splitLine: {
        lineStyle: { color: '#f0dfc8', type: 'dashed' },
      },
    },
    dataZoom: [
      {
        type: 'inside',
        xAxisIndex: 0,
        start: 0,
        end: 100,
      },
    ],
    series: [
      {
        name: '发酵曲线',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: {
          width: 3,
          color: '#8b5e3c',
        },
        itemStyle: {
          color: '#8b5e3c',
          borderColor: '#fff',
          borderWidth: 2,
        },
        areaStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: 'rgba(139, 94, 60, 0.35)' },
              { offset: 1, color: 'rgba(212, 180, 138, 0.05)' },
            ],
          },
        },
        data,
        markLine: typicalLinePoints.length === 2 ? {
          silent: true,
          symbol: 'none',
          lineStyle: {
            color: '#c49a6c',
            type: 'dashed',
            width: 2,
          },
          label: {
            formatter: '典型发酵度 (75%)',
            color: '#a67c52',
            fontSize: 11,
          },
          data: [
            typicalLinePoints,
          ],
        } : undefined,
      },
    ],
  }
})
</script>

<style scoped>
.fermentation-chart {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.chart-abv-card {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 12px;
}

.abv-item {
  background: #fff;
  border-radius: 10px;
  padding: 14px 16px;
  border-top: 3px solid #d4b48a;
  box-shadow: 0 2px 6px rgba(93, 58, 26, 0.06);
}

.abv-highlight {
  border-top-color: #8b5e3c;
}

.abv-label {
  font-size: 12px;
  color: #a67c52;
  margin-bottom: 6px;
  font-weight: 500;
}

.abv-value {
  font-size: 22px;
  font-weight: 700;
  color: #5d3a1a;
}

.abv-highlight .abv-value {
  color: #8b5e3c;
}

.chart-container {
  background: #fff;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
  min-height: 320px;
}

.chart-canvas {
  width: 100%;
  height: 340px;
}
</style>

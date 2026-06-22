<template>
  <div class="tasting-radar-chart">
    <v-chart v-if="hasData" :option="chartOption" autoresize class="radar-canvas" />
    <el-empty v-else description="暂无品鉴数据" :image-size="80" />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { use } from 'echarts/core'
import VChart from 'vue-echarts'
import { CanvasRenderer } from 'echarts/renderers'
import { RadarChart } from 'echarts/charts'
import {
  RadarComponent,
  TooltipComponent,
  LegendComponent,
} from 'echarts/components'

use([
  CanvasRenderer,
  RadarChart,
  RadarComponent,
  TooltipComponent,
  LegendComponent,
])

const props = defineProps({
  tastingData: {
    type: Array,
    default: () => [],
  },
  expectedData: {
    type: Array,
    default: () => [],
  },
})

const RADAR_KEYS = ['appearance', 'aroma', 'flavor', 'mouthfeel', 'overall']
const RADAR_LABELS = ['外观', '香气', '风味', '口感', '综合']

const hasData = computed(() => props.tastingData.length > 0)

const averageData = computed(() => {
  if (props.tastingData.length === 0) return []
  const result = RADAR_KEYS.map((key) => {
    const values = props.tastingData
      .map((d) => d[key])
      .filter((v) => typeof v === 'number' && !isNaN(v))
    if (values.length === 0) return 0
    return values.reduce((a, b) => a + b, 0) / values.length
  })
  return result
})

const chartOption = computed(() => {
  const indicator = RADAR_LABELS.map((name) => ({ name, max: 5 }))

  const series = [
    {
      name: '实际评分',
      type: 'radar',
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
          type: 'radial',
          x: 0.5,
          y: 0.5,
          r: 0.5,
          colorStops: [
            { offset: 0, color: 'rgba(139, 94, 60, 0.45)' },
            { offset: 1, color: 'rgba(212, 180, 138, 0.15)' },
          ],
        },
      },
      data: [
        {
          value: averageData.value,
          name: '实际评分',
        },
      ],
    },
  ]

  if (props.expectedData && props.expectedData.length > 0) {
    series.push({
      name: '预期评分',
      type: 'radar',
      symbol: 'diamond',
      symbolSize: 8,
      lineStyle: {
        width: 2,
        type: 'dashed',
        color: '#c49a6c',
      },
      itemStyle: {
        color: '#c49a6c',
        borderColor: '#fff',
        borderWidth: 2,
      },
      areaStyle: {
        color: 'rgba(196, 154, 108, 0.15)',
      },
      data: [
        {
          value: props.expectedData,
          name: '预期评分',
        },
      ],
    })
  }

  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: '#fff',
      borderColor: '#d4b48a',
      borderWidth: 1,
      textStyle: {
        color: '#5d3a1a',
      },
    },
    legend: {
      show: props.expectedData && props.expectedData.length > 0,
      data: ['实际评分', '预期评分'],
      textStyle: {
        color: '#7a4f2e',
      },
      bottom: 0,
    },
    radar: {
      indicator,
      shape: 'polygon',
      splitNumber: 5,
      axisName: {
        color: '#5d3a1a',
        fontSize: 13,
        fontWeight: 500,
      },
      splitLine: {
        lineStyle: {
          color: '#d4b48a',
        },
      },
      splitArea: {
        show: true,
        areaStyle: {
          color: ['rgba(247, 239, 226, 0.6)', 'rgba(255, 255, 255, 0.3)'],
        },
      },
      axisLine: {
        lineStyle: {
          color: '#d4b48a',
        },
      },
    },
    series,
  }
})
</script>

<style scoped>
.tasting-radar-chart {
  background: #fff;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
  min-height: 320px;
}

.radar-canvas {
  width: 100%;
  height: 360px;
}
</style>

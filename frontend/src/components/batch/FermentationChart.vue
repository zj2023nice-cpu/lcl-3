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

const recentPointsForPrediction = computed(() => {
  const points = sortedPoints.value
  if (points.length < 2) return []
  const lastDate = dayjs(points[points.length - 1].date)
  const threeDaysAgo = lastDate.subtract(3, 'day')
  const recent = points.filter(p => dayjs(p.date).isAfter(threeDaysAgo))
  if (recent.length < 2) {
    return points.slice(-Math.min(5, points.length))
  }
  return recent
})

const predictionData = computed(() => {
  const points = recentPointsForPrediction.value
  if (points.length < 2) return null

  const n = points.length
  let sumX = 0
  let sumY = 0
  let sumXY = 0
  let sumXX = 0

  const baseTime = dayjs(points[0].date).valueOf()

  for (const p of points) {
    const x = (dayjs(p.date).valueOf() - baseTime) / (1000 * 60 * 60 * 24)
    const y = p.gravity
    sumX += x
    sumY += y
    sumXY += x * y
    sumXX += x * x
  }

  const denominator = n * sumXX - sumX * sumX

  let slope = 0
  let intercept = sumY / n

  if (Math.abs(denominator) > 1e-10) {
    slope = (n * sumXY - sumX * sumY) / denominator
    intercept = (sumY - slope * sumX) / n
  }

  const lastDate = dayjs(points[points.length - 1].date)
  const lastGravity = points[points.length - 1].gravity

  const forecastPoints = []
  for (let i = 1; i <= 3; i++) {
    const forecastDate = lastDate.add(i, 'day')
    const daysFromBase = (forecastDate.valueOf() - baseTime) / (1000 * 60 * 60 * 24)
    let forecastGravity = intercept + slope * daysFromBase

    if (forecastGravity < 1.000) forecastGravity = 1.000
    if (forecastGravity > lastGravity) forecastGravity = lastGravity

    forecastPoints.push({
      date: forecastDate.valueOf(),
      gravity: forecastGravity,
      dayOffset: i,
    })
  }

  const firstDate = dayjs(points[0].date)
  const lastPointDate = dayjs(points[points.length - 1].date)
  const daysSpan = lastPointDate.diff(firstDate, 'day', true)
  const gravityChange = lastGravity - points[0].gravity
  const dailyChange = daysSpan > 0.001 ? gravityChange / daysSpan : 0

  return {
    forecastPoints,
    slope,
    intercept,
    dailyChange,
    usedPoints: points.length,
    startDate: points[0].date,
    endDate: points[points.length - 1].date,
    startGravity: points[0].gravity,
    endGravity: lastGravity,
  }
})

const predictionLineData = computed(() => {
  if (!predictionData.value) return []
  const lastActual = sortedPoints.value[sortedPoints.value.length - 1]
  const points = [
    {
      name: dayjs(lastActual.date).format('MM-DD HH:mm'),
      value: [dayjs(lastActual.date).valueOf(), lastActual.gravity],
      isPrediction: false,
    },
    ...predictionData.value.forecastPoints.map(p => ({
      name: dayjs(p.date).format('MM-DD HH:mm'),
      value: [p.date, p.gravity],
      isPrediction: true,
      dayOffset: p.dayOffset,
    })),
  ]
  return points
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
        if (!params || params.length === 0) return ''

        const actualParam = params.find(p => p.seriesName === '发酵曲线')
        const predParam = params.find(p => p.seriesName === '趋势预测')

        const date = dayjs(params[0].value[0]).format('YYYY-MM-DD HH:mm')

        let html = `<div style="font-weight:600;margin-bottom:6px">${date}</div>`

        if (actualParam) {
          const gravity = actualParam.value[1]?.toFixed(3)
          html += `<div style="display:flex;align-items:center;gap:6px;margin-bottom:4px">
            <span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#8b5e3c"></span>
            <span>实际比重: <span style="font-weight:700;color:#8b5e3c">${gravity}</span> SG</span>
          </div>`
        }

        if (predParam && predParam.data?.isPrediction) {
          const gravity = predParam.value[1]?.toFixed(3)
          const dayOffset = predParam.data.dayOffset
          html += `<div style="display:flex;align-items:center;gap:6px;margin-bottom:6px">
            <span style="display:inline-block;width:14px;height:2px;border-top:2px dashed #c49a6c;vertical-align:middle"></span>
            <span>预测比重 (第${dayOffset}天): <span style="font-weight:700;color:#a67c52">${gravity}</span> SG</span>
          </div>`
        }

        if (predictionData.value) {
          const { dailyChange, usedPoints, startGravity, endGravity, forecastPoints } = predictionData.value
          const changeStr = dailyChange < 0 ? dailyChange.toFixed(4) : '+' + dailyChange.toFixed(4)
          html += `<div style="border-top:1px solid #f0dfc8;padding-top:6px;margin-top:4px;font-size:12px;color:#7a4f2e">
            <div style="margin-bottom:4px;font-weight:600;color:#8b5e3c">📈 趋势预测依据</div>
            <div style="margin-bottom:2px">• 基于最近 <strong>${usedPoints}</strong> 个数据点线性回归</div>
            <div style="margin-bottom:2px">• 日均变化: <span style="color:${dailyChange < 0 ? '#67c23a' : '#f56c6c'};font-weight:600">${changeStr}</span> SG/天</div>
            <div style="margin-bottom:2px">• 起始: ${startGravity?.toFixed(3)} → 最新: ${endGravity?.toFixed(3)}</div>
            <div style="margin:4px 0 2px;color:#8b5e3c;font-weight:500">未来三天预测:</div>
            <div style="margin-left:8px">`
          forecastPoints.forEach((p, i) => {
            const dayLabel = dayjs(p.date).format('MM-DD')
            html += `<div>• ${dayLabel}: <strong>${p.gravity.toFixed(3)}</strong> SG</div>`
          })
          html += `</div>
            <div style="margin-top:6px;color:#a67c52;font-style:italic;font-size:11px">* 预测仅供参考，实际发酵可能受温度、酵母活性等因素影响</div>
          </div>`
        }

        return html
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
      predictionLineData.value.length > 0 ? {
        name: '趋势预测',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 7,
        lineStyle: {
          width: 2.5,
          color: '#c49a6c',
          type: 'dashed',
          dashOffset: 0,
        },
        itemStyle: {
          color: '#fff',
          borderColor: '#c49a6c',
          borderWidth: 2,
        },
        data: predictionLineData.value,
        z: 10,
      } : undefined,
    ].filter(Boolean),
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

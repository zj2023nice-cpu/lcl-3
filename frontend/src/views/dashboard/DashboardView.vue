<template>
  <div class="dashboard-view">
    <div class="page-header">
      <h2 class="page-title">数据看板</h2>
    </div>

    <div class="stat-cards">
      <el-card class="stat-card">
        <div class="stat-card-body">
          <div class="stat-label">总批次数</div>
          <div class="stat-value">{{ stats.total || 0 }}</div>
        </div>
      </el-card>
      <el-card class="stat-card">
        <div class="stat-card-body">
          <div class="stat-label">成功率</div>
          <div class="stat-value">{{ (stats.success_rate || 0).toFixed(1) }}%</div>
        </div>
      </el-card>
      <el-card class="stat-card">
        <div class="stat-card-body">
          <div class="stat-label">进行中批次</div>
          <div class="stat-value">{{ stats.active_count || 0 }}</div>
        </div>
      </el-card>
      <el-card class="stat-card warning">
        <div class="stat-card-body">
          <div class="stat-label">停滞预警</div>
          <div class="stat-value">{{ stats.stalled_count || 0 }}</div>
        </div>
      </el-card>
    </div>

    <el-row :gutter="20" class="chart-row">
      <el-col :span="12">
        <div class="chart-card">
          <div class="chart-title">近12个月批次统计</div>
          <v-chart :option="batchStatsOption" autoresize class="chart-canvas" />
        </div>
      </el-col>
      <el-col :span="12">
        <div class="chart-card">
          <div class="chart-title">酿造最多配方 TOP 10</div>
          <v-chart :option="topRecipesOption" autoresize class="chart-canvas" />
        </div>
      </el-col>
    </el-row>

    <div class="chart-card">
      <div class="chart-title">原料消耗趋势</div>
      <v-chart :option="consumptionOption" autoresize class="chart-canvas" />
    </div>

    <div v-if="stalledBatches.length > 0" class="warning-panel">
      <div class="warning-title">
        <el-icon><WarningFilled /></el-icon>
        停滞批次预警
      </div>
      <el-alert
        v-for="batch in stalledBatches"
        :key="batch.id"
        :title="`批次 ${batch.batch_number} - ${statusLabel(batch.status)}`"
        type="warning"
        show-icon
        :closable="false"
        class="stalled-alert"
      >
        <template #default>
          <div class="stalled-info">
            <span>{{ batch.recipe_name || '—' }}</span>
            <el-button
              link
              type="warning"
              @click="router.push(`/batches/${batch.id}`)"

            >
              查看详情
            </el-button>
          </div>
        </template>
      </el-alert>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { use } from 'echarts/core'
import VChart from 'vue-echarts'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import {
  GridComponent,
  TooltipComponent,
  LegendComponent,
  DataZoomComponent,
} from 'echarts/components'
import { WarningFilled } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { getStats, getConsumption, getTopRecipes, getStalledBatches } from '@/api/dashboard'

use([
  CanvasRenderer,
  BarChart,
  LineChart,
  PieChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  DataZoomComponent,
])

const router = useRouter()

const stats = ref({})
const consumptionData = ref([])
const topRecipes = ref([])
const stalledBatches = ref([])
const monthlyData = ref([])

const STATUS_MAP = {
  planned: '已计划',
  mashing: '糖化中',
  boiling: '煮沸中',
  fermenting: '发酵中',
  conditioning: '调理中',
  packaging: '包装中',
  completed: '已完成',
  archived: '已归档',
}

const statusLabel = (status) => STATUS_MAP[status] || status || '—'

const batchStatsOption = computed(() => {
  const months = []
  const counts = []
  const successRates = []
  for (let i = 11; i >= 0; i--) {
    const d = dayjs().subtract(i, 'month')
    const label = d.format('YYYY-MM')
    months.push(label)
    const m = monthlyData.value.find((x) => (x.label || x.month) === label)
    counts.push(m?.total || m?.count || 0)
    successRates.push(m?.success_rate || 0)
  }
  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#fff',
      borderColor: '#d4b48a',
      borderWidth: 1,
      textStyle: {
        color: '#5d3a1a',
      },
    },
    legend: {
      data: ['批次数', '成功率'],
      textStyle: { color: '#7a4f2e' },
    },
    grid: {
      left: 50,
      right: 50,
      top: 50,
      bottom: 50,
    },
    xAxis: {
      type: 'category',
      data: months,
      axisLine: { lineStyle: { color: '#d4b48a' } },
      axisLabel: {
        color: '#7a4f2e',
        formatter: (val) => val.slice(5),
      },
      splitLine: { lineStyle: { color: '#f0dfc8', type: 'dashed' } },
    },
    yAxis: [
      {
        type: 'value',
        name: '批次数',
        axisLine: { lineStyle: { color: '#d4b48a' } },
        axisLabel: { color: '#7a4f2e' },
        splitLine: { lineStyle: { color: '#f0dfc8', type: 'dashed' } },
      },
      {
        type: 'value',
        name: '成功率(%)',
        max: 100,
        axisLine: { lineStyle: { color: '#d4b48a' } },
        axisLabel: { color: '#7a4f2e', formatter: '{value}%' },
        splitLine: { show: false },
      },
    ],
    series: [
      {
        name: '批次数',
        type: 'bar',
        data: counts,
        barWidth: '50%',
        itemStyle: {
          color: {
            type: 'linear',
            x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [
              { offset: 0, color: '#8b5e3c' },
              { offset: 1, color: '#d4b48a' },
            ],
          },
          borderRadius: [4, 4, 0, 0],
        },
      },
      {
        name: '成功率',
        type: 'line',
        yAxisIndex: 1,
        smooth: true,
        data: successRates,
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: { width: 3, color: '#c49a6c' },
        itemStyle: {
          color: '#c49a6c',
          borderColor: '#fff',
          borderWidth: 2,
        },
      },
    ],
  }
})

const topRecipesOption = computed(() => {
  const data = topRecipes.value.slice(0, 10).map((r) => ({
    name: r.recipe_name || r.name,
    value: r.batch_count || r.count || 0,
  }))
  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      backgroundColor: '#fff',
      borderColor: '#d4b48a',
      borderWidth: 1,
      textStyle: { color: '#5d3a1a' },
    },
    legend: {
      type: 'scroll',
      orient: 'vertical',
      right: 10,
      top: 'center',
      textStyle: { color: '#7a4f2e' },
    },
    color: ['#8b5e3c', '#a67c52', '#c49a6c', '#d4b48a', '#e0c197', '#5d3a1a', '#7a4f2e', '#b8860b', '#d2691e', '#cd853f'],
    series: [
      {
        name: '酿造次数',
        type: 'pie',
        radius: ['40%', '70%'],
        center: ['35%', '50%'],
      avoidLabelOverlap: false,
      itemStyle: {
        borderRadius: 6,
        borderColor: '#fff',
        borderWidth: 2,
      },
      label: {
        show: false,
      },
      emphasis: {
        label: {
          show: true,
          fontSize: 14,
          fontWeight: 'bold',
          color: '#5d3a1a',
        },
      },
      data,
    },
  ],
  }
})

const consumptionOption = computed(() => {
  const data = consumptionData.value
  if (!data || !data.length) {
    return { backgroundColor: 'transparent' }
  }
  const hasTimeSeries = data[0]?.month || data[0]?.date
  if (hasTimeSeries) {
    const categories = data.map((c) => c.date || c.month || '').filter(Boolean)
    const malt = data.map((c) => c.malt || 0)
    const hop = data.map((c) => c.hop || 0)
    const yeast = data.map((c) => c.yeast || 0)
    return buildConsumptionTimeSeries(categories, malt, hop, yeast)
  }
  const categories = data.map((c) => {
    const typeMap = { malt: '麦芽', hop: '酒花', yeast: '酵母', adjunct: '辅料' }
    return typeMap[c.type] || c.type || ''
  })
  const values = data.map((c) => c.total_quantity || c.quantity || 0)
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#fff', borderColor: '#d4b48a', borderWidth: 1, textStyle: { color: '#5d3a1a' } },
    grid: { left: 50, right: 30, top: 30, bottom: 50 },
    xAxis: { type: 'category', data: categories, axisLine: { lineStyle: { color: '#d4b48a' } }, axisLabel: { color: '#7a4f2e' } },
    yAxis: { type: 'value', axisLine: { lineStyle: { color: '#d4b48a' } }, axisLabel: { color: '#7a4f2e' }, splitLine: { lineStyle: { color: '#f0dfc8', type: 'dashed' } } },
    series: [{
      name: '库存量',
      type: 'bar',
      data: values,
      barWidth: '50%',
      itemStyle: {
        color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: '#8b5e3c' }, { offset: 1, color: '#d4b48a' }] },
        borderRadius: [4, 4, 0, 0],
      },
    }],
  }
})

function buildConsumptionTimeSeries(categories, malt, hop, yeast) {
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', backgroundColor: '#fff', borderColor: '#d4b48a', borderWidth: 1, textStyle: { color: '#5d3a1a' } },
    legend: { data: ['麦芽', '酒花', '酵母'], textStyle: { color: '#7a4f2e' } },
    grid: { left: 50, right: 30, top: 50, bottom: 50 },
    xAxis: { type: 'category', boundaryGap: false, data: categories, axisLine: { lineStyle: { color: '#d4b48a' } }, axisLabel: { color: '#7a4f2e' }, splitLine: { lineStyle: { color: '#f0dfc8', type: 'dashed' } } },
    yAxis: { type: 'value', axisLine: { lineStyle: { color: '#d4b48a' } }, axisLabel: { color: '#7a4f2e' }, splitLine: { lineStyle: { color: '#f0dfc8', type: 'dashed' } } },
    dataZoom: [{ type: 'inside', xAxisIndex: 0, start: 0, end: 100 }],
    series: [
      { name: '麦芽', type: 'line', smooth: true, symbol: 'circle', symbolSize: 8, lineStyle: { width: 3, color: '#8b5e3c' }, itemStyle: { color: '#8b5e3c', borderColor: '#fff', borderWidth: 2 }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: 'rgba(139, 94, 60, 0.35)' }, { offset: 1, color: 'rgba(212, 180, 138, 0.05)' }] } }, data: malt },
      { name: '酒花', type: 'line', smooth: true, symbol: 'circle', symbolSize: 8, lineStyle: { width: 3, color: '#6b8e23' }, itemStyle: { color: '#6b8e23', borderColor: '#fff', borderWidth: 2 }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: 'rgba(107, 142, 35, 0.35)' }, { offset: 1, color: 'rgba(154, 170, 100, 0.05)' }] } }, data: hop },
      { name: '酵母', type: 'line', smooth: true, symbol: 'circle', symbolSize: 8, lineStyle: { width: 3, color: '#c49a6c' }, itemStyle: { color: '#c49a6c', borderColor: '#fff', borderWidth: 2 }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: 'rgba(196, 154, 108, 0.35)' }, { offset: 1, color: 'rgba(224, 193, 151, 0.05)' }] } }, data: yeast },
    ],
  }
}

const fetchAll = async () => {
  try {
    const [s, c, r, b] = await Promise.all([
      getStats(),
      getConsumption(),
      getTopRecipes(),
      getStalledBatches(),
    ])
    stats.value = s || {}
    monthlyData.value = s?.monthly || []
    consumptionData.value = c?.items || c?.data || c || []
    topRecipes.value = r?.items || r?.data || r || []
    stalledBatches.value = b?.items || b?.data || b || []
  } catch {
    // silently fail
  }
}

onMounted(fetchAll)
</script>

<style scoped>
.dashboard-view {
  padding: 0;
}

.page-header {
  margin-bottom: 24px;
}

.page-title {
  font-size: 22px;
  font-weight: 700;
  color: #5d3a1a;
  margin: 0;
}

.stat-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  border: none;
  border-radius: 12px;
  border-top: 4px solid #d4b48a;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
}

.stat-card.warning {
  border-top-color: #e6a23c;
}

.stat-card-body {
  padding: 8px 4px;
}

.stat-label {
  font-size: 13px;
  color: #a67c52;
  margin-bottom: 8px;
  font-weight: 500;
}

.stat-value {
  font-size: 32px;
  font-weight: 700;
  color: #5d3a1a;
  margin-bottom: 6px;
}

.stat-change {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #67c23a;
  font-weight: 500;
}

.stat-change.negative {
  color: #f56c6c;
}

.chart-row {
  margin-bottom: 24px;
}

.chart-card {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
  margin-bottom: 24px;
}

.chart-title {
  font-size: 16px;
  font-weight: 600;
  color: #5d3a1a;
  margin-bottom: 16px;
}

.chart-canvas {
  width: 100%;
  height: 320px;
}

.warning-panel {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
}

.warning-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #e6a23c;
  margin-bottom: 16px;
}

.stalled-alert {
  margin-bottom: 12px;
  border-radius: 8px;
}

.stalled-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>

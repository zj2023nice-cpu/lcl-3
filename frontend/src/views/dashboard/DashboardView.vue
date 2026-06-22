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
      <el-card class="stat-card">
        <div class="stat-card-body">
          <div class="stat-label">品鉴总次数</div>
          <div class="stat-value">{{ tastingStats.total_count || 0 }}</div>
        </div>
      </el-card>
      <el-card class="stat-card warning" v-if="anomalySummary.counts?.total > 0">
        <div class="stat-card-body">
          <div class="stat-label">异常评分</div>
          <div class="stat-value">{{ anomalySummary.counts?.total || 0 }}</div>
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

    <div class="chart-card tasting-section">
      <div class="section-header">
        <div class="chart-title">
          <el-icon class="section-icon"><DataAnalysis /></el-icon>
          品鉴评分趋势分析
        </div>
        <div class="section-controls">
          <el-select v-model="trendMonths" size="small" style="width: 120px" @change="fetchTastingData">
            <el-option label="近3个月" :value="3" />
            <el-option label="近6个月" :value="6" />
            <el-option label="近12个月" :value="12" />
            <el-option label="近24个月" :value="24" />
          </el-select>
        </div>
      </div>
      <v-chart
        :option="tastingTrendOption"
        autoresize
        class="chart-canvas"
        @click="handleTrendClick"
      />
      <div class="tasting-stats-grid" v-if="tastingStats.categories">
        <div
          v-for="(s, key) in tastingStats.categories"
          :key="key"
          class="tasting-stat-item"
        >
          <div class="ts-label">{{ CATEGORY_LABELS[key] }}</div>
          <div class="ts-value">{{ s.mean || '-' }}</div>
          <div class="ts-range">
            <span class="ts-min">最低 {{ s.min || '-' }}</span>
            <span class="ts-max">最高 {{ s.max || '-' }}</span>
          </div>
        </div>
      </div>
    </div>

    <el-row :gutter="20" class="chart-row">
      <el-col :span="12">
        <div class="chart-card tasting-section">
          <div class="section-header">
            <div class="chart-title">
              <el-icon class="section-icon warning-icon"><WarningFilled /></el-icon>
              异常评分检测
            </div>
            <div class="section-controls">
              <el-slider
                v-model="zThreshold"
                :min="1"
                :max="4"
                :step="0.1"
                size="small"
                style="width: 140px"
                show-input
                :input-size="28"
                @change="fetchAnomalies"
              />
            </div>
          </div>
          <div class="anomaly-summary" v-if="anomalySummary.counts">
            <div class="as-item danger">
              <span class="as-num">{{ anomalySummary.counts.low || 0 }}</span>
              <span class="as-text">偏低异常</span>
            </div>
            <div class="as-item success">
              <span class="as-num">{{ anomalySummary.counts.high || 0 }}</span>
              <span class="as-text">偏高异常</span>
            </div>
            <div class="as-item">
              <span class="as-num">{{ anomalySummary.severity?.severe || 0 }}</span>
              <span class="as-text">严重</span>
            </div>
            <div class="as-item">
              <span class="as-num">{{ anomalySummary.severity?.moderate || 0 }}</span>
              <span class="as-text">中等</span>
            </div>
            <div class="as-item">
              <span class="as-num">{{ anomalySummary.severity?.mild || 0 }}</span>
              <span class="as-text">轻微</span>
            </div>
          </div>
          <el-table
            :data="anomalies"
            size="small"
            max-height="340"
            stripe
            @row-click="handleAnomalyClick"
            style="cursor: pointer"
          >
            <el-table-column prop="date" label="日期" width="100" />
            <el-table-column prop="batch_number" label="批次号" width="100" />
            <el-table-column label="维度" width="80">
              <template #default="{ row }">
                <el-tag size="small" :type="categoryTagType(row.category)">
                  {{ CATEGORY_LABELS[row.category] }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="score" label="评分" width="70" />
            <el-table-column label="偏离" width="90">
              <template #default="{ row }">
                <span :class="row.z_score < 0 ? 'z-neg' : 'z-pos'">
                  {{ row.z_score > 0 ? '+' : '' }}{{ row.z_score }}σ
                </span>
              </template>
            </el-table-column>
            <el-table-column label="级别" width="70">
              <template #default="{ row }">
                <el-tag size="small" :type="severityTagType(row.severity)" effect="dark">
                  {{ SEVERITY_LABELS[row.severity] }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="70">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click.stop="goToTasting(row)">
                  详情
                </el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!anomalies.length" description="暂无异常评分" :image-size="80" />
        </div>
      </el-col>
      <el-col :span="12">
        <div class="chart-card tasting-section">
          <div class="section-header">
            <div class="chart-title">
              <el-icon class="section-icon insight-icon"><TrendCharts /></el-icon>
              品质关联因素分析
            </div>
            <div class="section-controls">
              <el-select v-model="corrCategory" size="small" style="width: 110px" @change="fetchCorrelation">
                <el-option label="外观" value="appearance" />
                <el-option label="香气" value="aroma" />
                <el-option label="风味" value="flavor" />
                <el-option label="口感" value="mouthfeel" />
                <el-option label="综合" value="overall" />
              </el-select>
            </div>
          </div>
          <div class="sample-info">
            <el-tag type="info" effect="plain">样本量: {{ corrResult.sample_size || 0 }}</el-tag>
          </div>
          <el-table
            :data="corrResult.correlations"
            size="small"
            max-height="220"
            stripe
          >
            <el-table-column label="因素名称" prop="factor_name" min-width="140" />
            <el-table-column label="类型" width="70">
              <template #default="{ row }">
                <el-tag size="small" :type="row.factor_category === '原料' ? '' : 'warning'" effect="plain">
                  {{ row.factor_category }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="相关系数" width="100">
              <template #default="{ row }">
                <span :class="row.correlation < 0 ? 'corr-neg' : 'corr-pos'">
                  {{ row.correlation > 0 ? '+' : '' }}{{ row.correlation }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="方向" width="70">
              <template #default="{ row }">
                <span :class="row.direction === '正相关' ? 'dir-pos' : 'dir-neg'">
                  {{ row.direction }}
                </span>
              </template>
            </el-table-column>
            <el-table-column label="强度" width="80">
              <template #default="{ row }">
                <el-tag
                  size="small"
                  :type="strengthTagType(row.strength)"
                  effect="dark"
                >
                  {{ STRENGTH_LABELS[row.strength] }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!corrResult.correlations?.length" description="数据不足，暂无分析结果" :image-size="70" />
          <div class="insight-box" v-if="corrResult.insights?.length">
            <div class="insight-title">
              <el-icon><LightBulb /></el-icon>
              分析洞察
            </div>
            <ul class="insight-list">
              <li v-for="(ins, idx) in corrResult.insights" :key="idx">
                {{ ins }}
              </li>
            </ul>
          </div>
        </div>
      </el-col>
    </el-row>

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

    <el-dialog
      v-model="detailVisible"
      title="品鉴详情"
      width="560px"
      :close-on-click-modal="true"
    >
      <div v-if="currentDetail" class="detail-content">
        <div class="detail-row">
          <span class="detail-label">批次号：</span>
          <span class="detail-value">
            <el-button link type="primary" @click="goToBatch(currentDetail.batch_id)">
              {{ currentDetail.batch_number }}
            </el-button>
          </span>
        </div>
        <div class="detail-row">
          <span class="detail-label">品鉴日期：</span>
          <span class="detail-value">{{ currentDetail.date || currentDetail.tasted_at || '-' }}</span>
        </div>
        <div class="detail-row" v-if="currentDetail.category">
          <span class="detail-label">异常维度：</span>
          <el-tag :type="categoryTagType(currentDetail.category)">
            {{ CATEGORY_LABELS[currentDetail.category] }}
          </el-tag>
        </div>
        <div class="detail-row" v-if="currentDetail.score !== undefined">
          <span class="detail-label">该维度评分：</span>
          <span class="detail-value highlight">{{ currentDetail.score }}</span>
          <span class="detail-sub">
            (均值 {{ currentDetail.mean }}，偏离 {{ currentDetail.z_score > 0 ? '+' : '' }}{{ currentDetail.z_score }}σ)
          </span>
        </div>
        <div class="score-grid" v-if="!currentDetail.category">
          <div class="sg-item">
            <div class="sg-label">外观</div>
            <div class="sg-value">{{ currentDetail.appearance ?? '-' }}</div>
          </div>
          <div class="sg-item">
            <div class="sg-label">香气</div>
            <div class="sg-value">{{ currentDetail.aroma ?? '-' }}</div>
          </div>
          <div class="sg-item">
            <div class="sg-label">风味</div>
            <div class="sg-value">{{ currentDetail.flavor ?? '-' }}</div>
          </div>
          <div class="sg-item">
            <div class="sg-label">口感</div>
            <div class="sg-value">{{ currentDetail.mouthfeel ?? '-' }}</div>
          </div>
          <div class="sg-item full">
            <div class="sg-label">综合</div>
            <div class="sg-value">{{ currentDetail.overall ?? '-' }}</div>
          </div>
        </div>
        <div class="comment-box" v-if="currentDetail.comment">
          <div class="comment-label">品鉴备注：</div>
          <div class="comment-text">{{ currentDetail.comment }}</div>
        </div>
      </div>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
        <el-button type="primary" v-if="currentDetail?.batch_id" @click="goToBatch(currentDetail.batch_id)">
          查看批次详情
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { use } from 'echarts/core'
import VChart from 'vue-echarts'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, LineChart, PieChart, ScatterChart } from 'echarts/charts'
import {
  GridComponent,
  TooltipComponent,
  LegendComponent,
  DataZoomComponent,
  VisualMapComponent,
  MarkLineComponent,
} from 'echarts/components'
import {
  WarningFilled, DataAnalysis, TrendCharts, LightBulb,
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import {
  getStats, getConsumption, getTopRecipes, getStalledBatches,
  getTastingTrend, getTastingAnomalies, getTastingCorrelation,
} from '@/api/dashboard'

use([
  CanvasRenderer,
  BarChart,
  LineChart,
  PieChart,
  ScatterChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  DataZoomComponent,
  VisualMapComponent,
  MarkLineComponent,
])

const router = useRouter()

const CATEGORY_LABELS = {
  appearance: '外观',
  aroma: '香气',
  flavor: '风味',
  mouthfeel: '口感',
  overall: '综合',
}
const CATEGORY_COLORS = {
  appearance: '#8b5e3c',
  aroma: '#c49a6c',
  flavor: '#6b8e23',
  mouthfeel: '#b8860b',
  overall: '#d2691e',
}
const SEVERITY_LABELS = {
  mild: '轻微',
  moderate: '中等',
  severe: '严重',
}
const STRENGTH_LABELS = {
  strong: '强',
  moderate: '中',
  weak: '弱',
  negligible: '微',
}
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
const categoryTagType = (c) =>
  ({ appearance: '', aroma: 'success', flavor: 'warning', mouthfeel: 'info', overall: 'danger' }[c] || '')
const severityTagType = (s) =>
  ({ mild: 'info', moderate: 'warning', severe: 'danger' }[s] || '')
const strengthTagType = (s) =>
  ({ strong: 'danger', moderate: 'warning', weak: 'success', negligible: 'info' }[s] || '')

const stats = ref({})
const consumptionData = ref([])
const topRecipes = ref([])
const stalledBatches = ref([])
const monthlyData = ref([])

const trendMonths = ref(6)
const zThreshold = ref(2.0)
const corrCategory = ref('overall')

const tastingTrend = ref([])
const tastingStats = ref({})
const anomalies = ref([])
const anomalySummary = ref({})
const corrResult = reactive({
  correlations: [],
  sample_size: 0,
  insights: [],
})

const detailVisible = ref(false)
const currentDetail = ref(null)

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
      textStyle: { color: '#5d3a1a' },
    },
    legend: {
      data: ['批次数', '成功率'],
      textStyle: { color: '#7a4f2e' },
    },
    grid: { left: 50, right: 50, top: 50, bottom: 50 },
    xAxis: {
      type: 'category',
      data: months,
      axisLine: { lineStyle: { color: '#d4b48a' } },
      axisLabel: { color: '#7a4f2e', formatter: (val) => val.slice(5) },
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
            type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
            colorStops: [{ offset: 0, color: '#8b5e3c' }, { offset: 1, color: '#d4b48a' }],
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
        itemStyle: { color: '#c49a6c', borderColor: '#fff', borderWidth: 2 },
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
    series: [{
      name: '酿造次数',
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['35%', '50%'],
      avoidLabelOverlap: false,
      itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
      label: { show: false },
      emphasis: { label: { show: true, fontSize: 14, fontWeight: 'bold', color: '#5d3a1a' } },
      data,
    }],
  }
})

const consumptionOption = computed(() => {
  const data = consumptionData.value
  if (!data || !data.length) return { backgroundColor: 'transparent' }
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

const tastingTrendOption = computed(() => {
  const trend = tastingTrend.value || []
  if (!trend.length) {
    return {
      backgroundColor: 'transparent',
      title: { text: '暂无品鉴数据', left: 'center', top: 'center', textStyle: { color: '#a67c52', fontSize: 14, fontWeight: 'normal' } },
    }
  }
  const dates = [...new Set(trend.map((t) => t.date))].sort()
  const categories = ['appearance', 'aroma', 'flavor', 'mouthfeel', 'overall']
  const series = categories.map((cat) => {
    const data = dates.map((d) => {
      const items = trend.filter((t) => t.date === d)
      const vals = items.map((t) => t[cat]).filter((v) => v !== null && v !== undefined)
      if (!vals.length) return null
      const avg = vals.reduce((a, b) => a + b, 0) / vals.length
      return {
        value: [d, Number(avg.toFixed(2))],
        raw: items[0],
        itemStyle: { opacity: 1 },
      }
    })
    return {
      name: CATEGORY_LABELS[cat],
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 8,
      connectNulls: true,
      lineStyle: { width: 3, color: CATEGORY_COLORS[cat] },
      itemStyle: {
        color: CATEGORY_COLORS[cat],
        borderColor: '#fff',
        borderWidth: 2,
      },
      emphasis: { focus: 'series' },
      data,
    }
  })
  const markLines = []
  categories.forEach((cat) => {
    const s = tastingStats.value.categories?.[cat]
    if (s?.mean) {
      markLines.push({
        type: 'line',
        xAxis: 0,
        yAxis: s.mean,
        lineStyle: { color: CATEGORY_COLORS[cat], type: 'dashed', width: 1, opacity: 0.5 },
        silent: true,
      })
    }
  })
  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      backgroundColor: '#fff',
      borderColor: '#d4b48a',
      borderWidth: 1,
      textStyle: { color: '#5d3a1a' },
      formatter: (params) => {
        if (!params.length) return ''
        const d = params[0].axisValue
        let html = `<div style="font-weight:600;margin-bottom:6px">${d}</div>`
        params.forEach((p) => {
          if (p.value === null || p.value === undefined) return
          html += `<div style="display:flex;justify-content:space-between;gap:16px">
            <span>${p.marker} ${p.seriesName}</span>
            <span style="font-weight:600">${p.value[1] ?? '-'}</span>
          </div>`
        })
        html += `<div style="margin-top:6px;font-size:11px;color:#a67c52">点击数据点查看详情</div>`
        return html
      },
    },
    legend: {
      data: categories.map((c) => CATEGORY_LABELS[c]),
      textStyle: { color: '#7a4f2e' },
      top: 0,
    },
    grid: { left: 50, right: 30, top: 40, bottom: 60 },
    xAxis: {
      type: 'category',
      data: dates,
      axisLine: { lineStyle: { color: '#d4b48a' } },
      axisLabel: { color: '#7a4f2e', rotate: dates.length > 12 ? 30 : 0 },
      splitLine: { lineStyle: { color: '#f0dfc8', type: 'dashed' } },
    },
    yAxis: {
      type: 'value',
      name: '评分',
      min: 0,
      max: 50,
      axisLine: { lineStyle: { color: '#d4b48a' } },
      axisLabel: { color: '#7a4f2e' },
      splitLine: { lineStyle: { color: '#f0dfc8', type: 'dashed' } },
    },
    dataZoom: [{ type: 'inside', xAxisIndex: 0, start: 0, end: 100 }, { type: 'slider', xAxisIndex: 0, start: 0, end: 100, height: 20, bottom: 10 }],
    graphic: markLines,
    series,
  }
})

function handleTrendClick(params) {
  if (!params?.data?.raw) return
  currentDetail.value = { ...params.data.raw }
  detailVisible.value = true
}

function handleAnomalyClick(row) {
  currentDetail.value = { ...row }
  detailVisible.value = true
}

function goToTasting(row) {
  if (row?.batch_id) goToBatch(row.batch_id)
}

function goToBatch(batchId) {
  if (!batchId) return
  detailVisible.value = false
  router.push(`/batches/${batchId}`)
}

const fetchTastingData = async () => {
  try {
    const res = await getTastingTrend({ months: trendMonths.value })
    tastingTrend.value = res?.trend || []
    tastingStats.value = res?.stats || {}
  } catch (e) {
    tastingTrend.value = []
    tastingStats.value = {}
  }
}

const fetchAnomalies = async () => {
  try {
    const res = await getTastingAnomalies({ months: trendMonths.value, z_threshold: zThreshold.value })
    anomalies.value = res?.anomalies || []
    anomalySummary.value = res?.summary || {}
  } catch (e) {
    anomalies.value = []
    anomalySummary.value = {}
  }
}

const fetchCorrelation = async () => {
  try {
    const res = await getTastingCorrelation({ target_category: corrCategory.value, months: 12 })
    corrResult.correlations = res?.correlations || []
    corrResult.sample_size = res?.sample_size || 0
    corrResult.insights = res?.insights || []
  } catch (e) {
    corrResult.correlations = []
    corrResult.sample_size = 0
    corrResult.insights = []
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
  await Promise.all([fetchTastingData(), fetchAnomalies(), fetchCorrelation()])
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
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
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
  font-size: 28px;
  font-weight: 700;
  color: #5d3a1a;
  margin-bottom: 6px;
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

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
  flex-wrap: wrap;
  gap: 12px;
}

.section-header .chart-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 0;
}

.section-icon {
  font-size: 18px;
  color: #8b5e3c;
}

.warning-icon {
  color: #e6a23c;
}

.insight-icon {
  color: #67c23a;
}

.section-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}

.chart-canvas {
  width: 100%;
  height: 320px;
}

.tasting-section {
  border-top: 3px solid #d4b48a;
}

.tasting-stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
  gap: 12px;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px dashed #e8d8c3;
}

.tasting-stat-item {
  background: linear-gradient(135deg, #faf6f1, #f5ebe0);
  border-radius: 8px;
  padding: 12px;
  text-align: center;
}

.ts-label {
  font-size: 13px;
  color: #a67c52;
  font-weight: 500;
  margin-bottom: 4px;
}

.ts-value {
  font-size: 24px;
  font-weight: 700;
  color: #5d3a1a;
}

.ts-range {
  display: flex;
  justify-content: space-between;
  margin-top: 6px;
  font-size: 11px;
  color: #c49a6c;
}

.anomaly-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
  padding: 12px;
  background: linear-gradient(135deg, #fff9f0, #fdf4e3);
  border-radius: 8px;
}

.as-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 64px;
  padding: 4px 12px;
  border-radius: 6px;
  background: #fff;
  box-shadow: 0 1px 4px rgba(93, 58, 26, 0.06);
}

.as-num {
  font-size: 20px;
  font-weight: 700;
  color: #5d3a1a;
}

.as-text {
  font-size: 11px;
  color: #a67c52;
}

.as-item.danger .as-num { color: #f56c6c; }
.as-item.success .as-num { color: #67c23a; }

.z-neg { color: #f56c6c; font-weight: 600; }
.z-pos { color: #67c23a; font-weight: 600; }
.corr-neg { color: #f56c6c; font-weight: 600; }
.corr-pos { color: #67c23a; font-weight: 600; }
.dir-pos { color: #67c23a; font-weight: 500; }
.dir-neg { color: #f56c6c; font-weight: 500; }

.sample-info {
  margin-bottom: 12px;
}

.insight-box {
  margin-top: 16px;
  padding: 12px 16px;
  background: linear-gradient(135deg, #f0f9e8, #e8f7d8);
  border-radius: 8px;
  border-left: 4px solid #8bc34a;
}

.insight-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  font-weight: 600;
  color: #558b2f;
  margin-bottom: 8px;
}

.insight-list {
  margin: 0;
  padding-left: 20px;
}

.insight-list li {
  font-size: 13px;
  color: #5d3a1a;
  margin-bottom: 4px;
  line-height: 1.5;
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

.detail-content {
  padding: 0 8px;
}

.detail-row {
  display: flex;
  align-items: center;
  margin-bottom: 12px;
  flex-wrap: wrap;
  gap: 8px;
}

.detail-label {
  font-size: 14px;
  color: #a67c52;
  min-width: 84px;
}

.detail-value {
  font-size: 14px;
  color: #5d3a1a;
  font-weight: 500;
}

.detail-value.highlight {
  font-size: 18px;
  font-weight: 700;
  color: #c49a6c;
}

.detail-sub {
  font-size: 12px;
  color: #c49a6c;
  margin-left: 8px;
}

.score-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin: 16px 0;
  padding: 12px;
  background: #faf6f1;
  border-radius: 8px;
}

.sg-item {
  text-align: center;
  padding: 8px;
  background: #fff;
  border-radius: 6px;
}

.sg-item.full {
  grid-column: span 4;
}

.sg-label {
  font-size: 12px;
  color: #a67c52;
  margin-bottom: 4px;
}

.sg-value {
  font-size: 20px;
  font-weight: 700;
  color: #5d3a1a;
}

.comment-box {
  margin-top: 12px;
  padding: 12px;
  background: #faf6f1;
  border-radius: 8px;
}

.comment-label {
  font-size: 13px;
  color: #a67c52;
  margin-bottom: 6px;
}

.comment-text {
  font-size: 14px;
  color: #5d3a1a;
  line-height: 1.6;
}
</style>

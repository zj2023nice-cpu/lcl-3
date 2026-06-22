<template>
  <div class="schedule-check-panel">
    <div class="check-header">
      <div class="check-status" :class="{ 'has-conflict': recommendation?.has_conflict }">
        <el-icon v-if="checking" class="loading"><Loading /></el-icon>
        <el-icon v-else-if="recommendation?.has_conflict" class="warning"><Warning /></el-icon>
        <el-icon v-else class="success"><CircleCheck /></el-icon>
        <span class="status-text">
          {{ checking ? '正在检测排期冲突...' : (recommendation?.has_conflict ? '检测到排期冲突' : '排期无冲突') }}
        </span>
      </div>
    </div>

    <div v-if="recommendation?.has_conflict && recommendation.conflicts.length > 0" class="conflict-list">
      <div class="section-title">
        <el-icon><WarningFilled /></el-icon>
        <span>冲突详情</span>
      </div>
      <div
        v-for="(conflict, idx) in recommendation.conflicts"
        :key="idx"
        class="conflict-item"
      >
        <div class="conflict-header">
          <el-tag :type="getConflictTagType(conflict.conflict_type)" size="small">
            {{ getConflictTypeName(conflict.conflict_type) }}
          </el-tag>
          <span class="conflict-batch" v-if="conflict.batch_id > 0">
            与批次 {{ conflict.batch_number }} 冲突
          </span>
        </div>
        <div class="conflict-details">
          <div class="detail-row" v-if="conflict.recipe_name">
            <span class="label">配方:</span>
            <span class="value">{{ conflict.recipe_name }}</span>
          </div>
          <div class="detail-row">
            <span class="label">时间:</span>
            <span class="value">
              {{ formatDateTime(conflict.scheduled_start) }} ~ {{ formatDateTime(conflict.scheduled_end) }}
            </span>
          </div>
          <div class="detail-row">
            <span class="label">产量:</span>
            <span class="value">{{ conflict.target_volume_liters }}L</span>
          </div>
        </div>
      </div>
    </div>

    <div v-if="recommendation?.alternatives && recommendation.alternatives.length > 0" class="alternatives-section">
      <div class="section-title">
        <el-icon><Promotion /></el-icon>
        <span>推荐的备选方案</span>
        <span class="subtitle">(共 {{ recommendation.alternatives.length }} 个可用空档)</span>
      </div>

      <div class="alternatives-list">
        <div
          v-for="(alt, idx) in recommendation.alternatives"
          :key="idx"
          class="alternative-card"
          :class="{ 'is-optimal': idx === 0, 'is-selected': selectedAlternativeIdx === idx }"
          @click="selectAlternative(idx)"
        >
          <div class="alternative-header">
            <div class="alt-rank">
              <el-badge :value="idx === 0 ? '最优' : idx + 1" :type="idx === 0 ? 'success' : 'primary'" />
            </div>
            <div class="alt-equipment">
              <div class="eq-name">{{ alt.equipment_name }}</div>
              <el-tag size="small" :type="getEquipmentTagType(alt.equipment_type)">
                {{ getEquipmentTypeName(alt.equipment_type) }}
              </el-tag>
            </div>
            <div class="alt-score">
              <div class="score-value">{{ alt.score }}</div>
              <div class="score-label">匹配度</div>
            </div>
          </div>

          <div class="alternative-body">
            <div class="alt-time">
              <div class="time-label">开始</div>
              <div class="time-value">{{ formatDateTime(alt.scheduled_start) }}</div>
            </div>
            <div class="alt-arrow">
              <el-icon><ArrowRight /></el-icon>
            </div>
            <div class="alt-time">
              <div class="time-label">结束</div>
              <div class="time-value">{{ formatDateTime(alt.scheduled_end) }}</div>
            </div>
          </div>

          <div class="alternative-footer">
            <div class="alt-meta">
              <span class="meta-item">
                <el-icon><Van /></el-icon>
                {{ alt.capacity_liters }}L / {{ alt.utilization_percent }}%
              </span>
              <span class="meta-item" v-if="alt.wait_hours > 0">
                <el-icon><Clock /></el-icon>
                等待 {{ alt.wait_hours.toFixed(1) }} 小时
              </span>
              <span class="meta-item immediate" v-else>
                <el-icon><CircleCheckFilled /></el-icon>
                可立即开始
              </span>
            </div>
            <el-button
              size="small"
              :type="selectedAlternativeIdx === idx ? 'primary' : 'default'"
              @click.stop="selectAlternative(idx)"
            >
              {{ selectedAlternativeIdx === idx ? '已选择' : '选择此方案' }}
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <div v-if="!recommendation?.has_conflict && recommendation?.optimal_schedule" class="optimal-schedule">
      <div class="section-title success">
        <el-icon><CircleCheckFilled /></el-icon>
        <span>排期可行</span>
      </div>
      <div class="optimal-info">
        <div class="info-row">
          <span class="label">设备:</span>
          <span class="value">{{ recommendation.optimal_schedule.equipment_name }}</span>
        </div>
        <div class="info-row">
          <span class="label">时间:</span>
          <span class="value">
            {{ formatDateTime(recommendation.optimal_schedule.scheduled_start) }} ~
            {{ formatDateTime(recommendation.optimal_schedule.scheduled_end) }}
          </span>
        </div>
        <div class="info-row">
          <span class="label">设备利用率:</span>
          <span class="value">{{ recommendation.optimal_schedule.utilization_percent }}%</span>
        </div>
      </div>
    </div>

    <div v-if="showCapacityForecast && capacityForecast" class="capacity-section">
      <div class="section-title">
        <el-icon><DataAnalysis /></el-icon>
        <span>未来一周产能预测</span>
      </div>

      <div class="capacity-summary">
        <div class="summary-card">
          <div class="summary-value">{{ capacityForecast.overall_utilization }}%</div>
          <div class="summary-label">整体利用率</div>
        </div>
        <div class="summary-card">
          <div class="summary-value">{{ capacityForecast.peak_utilization }}%</div>
          <div class="summary-label">峰值利用率</div>
        </div>
        <div class="summary-card bottleneck" v-if="capacityForecast.bottlenecks.filter(b => b.is_bottleneck).length > 0">
          <div class="summary-value">{{ capacityForecast.bottlenecks.filter(b => b.is_bottleneck).length }}</div>
          <div class="summary-label">瓶颈预警</div>
        </div>
      </div>

      <div class="capacity-recommendations" v-if="capacityForecast.recommendations.length > 0">
        <div class="rec-title">智能建议:</div>
        <ul class="rec-list">
          <li v-for="(rec, idx) in capacityForecast.recommendations" :key="idx">
            {{ rec }}
          </li>
        </ul>
      </div>

      <div class="capacity-chart">
        <div class="chart-title">设备利用率趋势</div>
        <div class="chart-bars">
          <div
            v-for="(day, idx) in dailyUtilization"
            :key="idx"
            class="bar-group"
          >
            <div class="bar-date">{{ day.date }}</div>
            <div class="bar-container">
              <div
                class="bar-fill"
                :style="{ height: `${day.utilization}%` }"
                :class="{ 'is-bottleneck': day.is_bottleneck }"
              />
            </div>
            <div class="bar-value">{{ day.utilization }}%</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import {
  Loading, Warning, CircleCheck, WarningFilled, Promotion,
  ArrowRight, Van, Clock, CircleCheckFilled, DataAnalysis
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { checkSchedule, getCapacityForecast } from '@/api/batch'

const props = defineProps({
  recipeVersionId: {
    type: Number,
    default: null
  },
  equipmentId: {
    type: Number,
    default: null
  },
  targetVolume: {
    type: Number,
    default: 50
  },
  scheduledStart: {
    type: Date,
    default: null
  },
  scheduledEnd: {
    type: Date,
    default: null
  },
  excludeBatchId: {
    type: Number,
    default: null
  },
  autoCheck: {
    type: Boolean,
    default: true
  },
  showCapacityForecast: {
    type: Boolean,
    default: true
  }
})

const emit = defineEmits(['conflict-detected', 'alternative-selected', 'check-complete'])

const checking = ref(false)
const recommendation = ref(null)
const capacityForecast = ref(null)
const selectedAlternativeIdx = ref(null)

const dailyUtilization = computed(() => {
  if (!capacityForecast.value?.bottlenecks) return []

  const grouped = {}
  capacityForecast.value.bottlenecks.forEach(b => {
    const date = new Date(b.date).toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
    if (!grouped[date]) {
      grouped[date] = { date, utilization: 0, count: 0, is_bottleneck: false }
    }
    grouped[date].utilization += b.utilization_percent
    grouped[date].count++
    if (b.is_bottleneck) {
      grouped[date].is_bottleneck = true
    }
  })

  return Object.values(grouped).map(g => ({
    ...g,
    utilization: Math.round(g.utilization / g.count)
  })).slice(0, 7)
})

const getConflictTypeName = (type) => {
  const types = {
    time_overlap: '时间重叠',
    capacity_exceeded: '容量不足',
    equipment_unavailable: '设备不可用'
  }
  return types[type] || type
}

const getConflictTagType = (type) => {
  const types = {
    time_overlap: 'danger',
    capacity_exceeded: 'warning',
    equipment_unavailable: 'info'
  }
  return types[type] || 'warning'
}

const getEquipmentTypeName = (type) => {
  const types = {
    fermenter: '发酵罐',
    bright_tank: '清酒罐',
    brew_house: '酿造系统',
    keg: ' keg',
    other: '其他'
  }
  return types[type] || type
}

const getEquipmentTagType = (type) => {
  const tags = {
    fermenter: '',
    bright_tank: 'success',
    brew_house: 'warning',
    keg: 'info',
    other: 'info'
  }
  return tags[type] || 'info'
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const performCheck = async () => {
  if (!props.recipeVersionId || !props.targetVolume) {
    recommendation.value = null
    return
  }

  checking.value = true
  try {
    const request = {
      recipe_version_id: props.recipeVersionId,
      target_volume_liters: props.targetVolume,
    }
    if (props.equipmentId) {
      request.equipment_id = props.equipmentId
    }
    if (props.scheduledStart) {
      request.scheduled_start = props.scheduledStart.toISOString()
    }
    if (props.scheduledEnd) {
      request.scheduled_end = props.scheduledEnd.toISOString()
    }
    if (props.excludeBatchId) {
      request.exclude_batch_id = props.excludeBatchId
    }

    recommendation.value = await checkSchedule(request)

    if (recommendation.value.has_conflict) {
      emit('conflict-detected', recommendation.value)
    }

    emit('check-complete', recommendation.value)

    if (props.showCapacityForecast) {
      capacityForecast.value = await getCapacityForecast({ forecast_days: 7 })
    }
  } catch (e) {
    console.error('Schedule check failed:', e)
    ElMessage.error('排期检测失败')
  } finally {
    checking.value = false
  }
}

const selectAlternative = (idx) => {
  selectedAlternativeIdx.value = idx
  if (recommendation.value?.alternatives[idx]) {
    emit('alternative-selected', recommendation.value.alternatives[idx])
  }
}

const getSelectedAlternative = () => {
  if (selectedAlternativeIdx.value !== null && recommendation.value?.alternatives[selectedAlternativeIdx.value]) {
    return recommendation.value.alternatives[selectedAlternativeIdx.value]
  }
  if (!recommendation.value?.has_conflict && recommendation.value?.optimal_schedule) {
    return recommendation.value.optimal_schedule
  }
  return null
}

watch(
  () => [props.recipeVersionId, props.equipmentId, props.targetVolume, props.scheduledStart, props.scheduledEnd],
  () => {
    if (props.autoCheck && props.recipeVersionId) {
      selectedAlternativeIdx.value = null
      performCheck()
    }
  },
  { deep: true }
)

onMounted(() => {
  if (props.autoCheck && props.recipeVersionId) {
    performCheck()
  }
})

defineExpose({
  performCheck,
  getSelectedAlternative
})
</script>

<style scoped>
.schedule-check-panel {
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
}

.check-header {
  padding: 16px;
  background: #fafafa;
  border-bottom: 1px solid #e4e7ed;
}

.check-status {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 500;
  color: #67c23a;
}

.check-status.has-conflict {
  color: #f56c6c;
}

.check-status .loading {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.status-text {
  font-size: 15px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: #303133;
  font-size: 14px;
  margin-bottom: 12px;
}

.section-title.success {
  color: #67c23a;
}

.section-title .subtitle {
  font-weight: normal;
  color: #909399;
  font-size: 12px;
}

.conflict-list {
  padding: 16px;
}

.conflict-item {
  background: #fef0f0;
  border: 1px solid #fbc4c4;
  border-radius: 6px;
  padding: 12px;
  margin-bottom: 10px;
}

.conflict-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.conflict-batch {
  font-size: 13px;
  color: #f56c6c;
  font-weight: 500;
}

.conflict-details {
  font-size: 12px;
  color: #606266;
}

.detail-row {
  display: flex;
  gap: 8px;
  margin-top: 4px;
}

.detail-row .label {
  color: #909399;
  min-width: 40px;
}

.detail-row .value {
  color: #303133;
}

.alternatives-section {
  padding: 16px;
  background: #f5f7fa;
  border-top: 1px solid #e4e7ed;
}

.alternatives-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.alternative-card {
  background: #fff;
  border: 2px solid #e4e7ed;
  border-radius: 8px;
  padding: 14px;
  cursor: pointer;
  transition: all 0.3s;
}

.alternative-card:hover {
  border-color: #409eff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.15);
}

.alternative-card.is-optimal {
  border-color: #67c23a;
}

.alternative-card.is-selected {
  border-color: #409eff;
  background: #ecf5ff;
}

.alternative-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.alt-rank {
  flex-shrink: 0;
}

.alt-equipment {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
}

.eq-name {
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.alt-score {
  text-align: center;
  flex-shrink: 0;
}

.score-value {
  font-size: 20px;
  font-weight: 700;
  color: #409eff;
  line-height: 1;
}

.score-label {
  font-size: 11px;
  color: #909399;
  margin-top: 2px;
}

.alternative-body {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 6px;
  margin-bottom: 12px;
}

.alt-time {
  flex: 1;
}

.time-label {
  font-size: 11px;
  color: #909399;
  margin-bottom: 2px;
}

.time-value {
  font-size: 13px;
  color: #303133;
  font-weight: 500;
}

.alt-arrow {
  color: #c0c4cc;
  flex-shrink: 0;
}

.alternative-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.alt-meta {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #606266;
}

.meta-item.immediate {
  color: #67c23a;
}

.optimal-schedule {
  padding: 16px;
}

.optimal-info {
  background: #f0f9eb;
  border: 1px solid #c2e7b0;
  border-radius: 6px;
  padding: 14px;
}

.info-row {
  display: flex;
  gap: 8px;
  margin-top: 6px;
}

.info-row:first-child {
  margin-top: 0;
}

.info-row .label {
  color: #909399;
  min-width: 70px;
}

.info-row .value {
  color: #303133;
  font-weight: 500;
}

.capacity-section {
  padding: 16px;
  border-top: 1px solid #e4e7ed;
  background: #fafafa;
}

.capacity-summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.summary-card {
  background: #fff;
  border-radius: 6px;
  padding: 12px;
  text-align: center;
}

.summary-card.bottleneck {
  background: #fef0f0;
}

.summary-value {
  font-size: 24px;
  font-weight: 700;
  color: #409eff;
  line-height: 1.2;
}

.summary-card.bottleneck .summary-value {
  color: #f56c6c;
}

.summary-label {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.capacity-recommendations {
  background: #ecf5ff;
  border-radius: 6px;
  padding: 12px 16px;
  margin-bottom: 16px;
}

.rec-title {
  font-weight: 600;
  color: #409eff;
  font-size: 13px;
  margin-bottom: 6px;
}

.rec-list {
  margin: 0;
  padding-left: 20px;
  font-size: 12px;
  color: #606266;
  line-height: 1.8;
}

.capacity-chart {
  background: #fff;
  border-radius: 6px;
  padding: 12px;
}

.chart-title {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
}

.chart-bars {
  display: flex;
  gap: 8px;
  align-items: flex-end;
  height: 120px;
}

.bar-group {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 100%;
}

.bar-date {
  font-size: 10px;
  color: #909399;
  margin-bottom: 4px;
}

.bar-container {
  flex: 1;
  width: 100%;
  background: #f0f2f5;
  border-radius: 3px;
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: flex-end;
}

.bar-fill {
  width: 100%;
  background: linear-gradient(180deg, #409eff 0%, #66b1ff 100%);
  border-radius: 3px 3px 0 0;
  transition: height 0.5s;
  min-height: 2px;
}

.bar-fill.is-bottleneck {
  background: linear-gradient(180deg, #f56c6c 0%, #f78989 100%);
}

.bar-value {
  font-size: 10px;
  color: #606266;
  margin-top: 4px;
  font-weight: 500;
}
</style>

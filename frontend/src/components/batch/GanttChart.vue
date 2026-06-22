<template>
  <div class="gantt-chart">
    <div class="gantt-header">
      <div class="gantt-controls">
        <el-button-group>
          <el-button :type="viewMode === 'day' ? 'primary' : 'default'" size="small" @click="viewMode = 'day'">日视图</el-button>
          <el-button :type="viewMode === 'week' ? 'primary' : 'default'" size="small" @click="viewMode = 'week'">周视图</el-button>
        </el-button-group>
        <el-button-group>
          <el-button size="small" @click="navigate(-1)">
            <el-icon><ArrowLeft /></el-icon>
          </el-button>
          <el-button size="small" @click="resetToToday">今天</el-button>
          <el-button size="small" @click="navigate(1)">
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </el-button-group>
        <span class="current-range">{{ currentRangeText }}</span>
      </div>
    </div>

    <div class="gantt-container" ref="ganttContainer">
      <div class="gantt-body">
        <div class="gantt-sidebar">
          <div class="sidebar-header">设备 / 资源</div>
          <div class="sidebar-content">
            <div
              v-for="resource in resources"
              :key="resource.id"
              class="resource-row"
              :class="{ 'has-conflict': hasResourceConflict(resource) }"
            >
              <div class="resource-info">
                <div class="resource-name">{{ resource.name }}</div>
                <div class="resource-meta">
                  <el-tag :type="getEquipmentTypeTag(resource.type)" size="small">
                    {{ getEquipmentTypeName(resource.type) }}
                  </el-tag>
                  <span class="capacity">{{ resource.capacity_liters }}L</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="gantt-timeline" ref="timelineRef">
          <div class="timeline-header">
            <div
              v-for="(day, idx) in timelineDays"
              :key="idx"
              class="timeline-day-header"
              :style="{ width: `${dayWidth}px` }"
              :class="{ 'is-today': day.isToday, 'is-weekend': day.isWeekend }"
            >
              <div class="day-date">{{ day.date }}</div>
              <div class="day-weekday">{{ day.weekday }}</div>
            </div>
          </div>
          <div class="timeline-body">
            <div
              v-for="resource in resources"
              :key="resource.id"
              class="timeline-row"
            >
              <div class="timeline-grid">
                <div
                  v-for="(day, idx) in timelineDays"
                  :key="idx"
                  class="grid-cell"
                  :style="{ width: `${dayWidth}px` }"
                  :class="{ 'is-today': day.isToday, 'is-weekend': day.isWeekend }"
                />
              </div>
              <div class="timeline-tasks">
                <div
                  v-for="task in resource.tasks"
                  :key="task.id"
                  class="gantt-task"
                  :style="getTaskStyle(task)"
                  :class="getTaskClass(task)"
                  @mouseenter="showTooltip($event, task)"
                  @mouseleave="hideTooltip"
                >
                  <div class="task-content">
                    <span class="task-name">{{ task.batch_number }}</span>
                    <span class="task-volume" v-if="task.target_volume_liters">
                      {{ task.target_volume_liters }}L
                    </span>
                  </div>
                  <div class="task-progress" v-if="task.progress > 0">
                    <div class="progress-bar" :style="{ width: `${task.progress}%` }" />
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="gantt-legend">
      <div class="legend-item">
        <span class="legend-color status-planned" />
        <span>计划中</span>
      </div>
      <div class="legend-item">
        <span class="legend-color status-fermenting" />
        <span>发酵中</span>
      </div>
      <div class="legend-item">
        <span class="legend-color status-completed" />
        <span>已完成</span>
      </div>
      <div class="legend-item">
        <span class="legend-color status-conflict" />
        <span>冲突</span>
      </div>
    </div>

    <div
      v-if="tooltipVisible"
      class="gantt-tooltip"
      :style="{ left: tooltipX + 'px', top: tooltipY + 'px' }"
    >
      <div class="tooltip-title">{{ tooltipTask?.batch_number }}</div>
      <div class="tooltip-row" v-if="tooltipTask?.recipe_name">
        <span class="label">配方:</span>
        <span class="value">{{ tooltipTask.recipe_name }}</span>
      </div>
      <div class="tooltip-row">
        <span class="label">设备:</span>
        <span class="value">{{ tooltipTask?.equipment_name }}</span>
      </div>
      <div class="tooltip-row">
        <span class="label">开始:</span>
        <span class="value">{{ formatDateTime(tooltipTask?.start) }}</span>
      </div>
      <div class="tooltip-row">
        <span class="label">结束:</span>
        <span class="value">{{ formatDateTime(tooltipTask?.end) }}</span>
      </div>
      <div class="tooltip-row">
        <span class="label">产量:</span>
        <span class="value">{{ tooltipTask?.target_volume_liters }}L</span>
      </div>
      <div class="tooltip-row">
        <span class="label">进度:</span>
        <span class="value">{{ tooltipTask?.progress }}%</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import { ArrowLeft, ArrowRight } from '@element-plus/icons-vue'

const props = defineProps({
  data: {
    type: Object,
    default: () => ({ resources: [], time_start: null, time_end: null })
  },
  highlightBatchId: {
    type: Number,
    default: null
  },
  conflictTaskIds: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['task-click'])

const viewMode = ref('day')
const currentDate = ref(new Date())
const dayWidth = ref(120)
const tooltipVisible = ref(false)
const tooltipX = ref(0)
const tooltipY = ref(0)
const tooltipTask = ref(null)
const ganttContainer = ref(null)
const timelineRef = ref(null)

const resources = computed(() => props.data?.resources || [])

const timelineDays = computed(() => {
  const days = []
  const start = new Date(currentDate.value)
  const daysToShow = viewMode.value === 'week' ? 14 : 7

  if (viewMode.value === 'week') {
    const dayOfWeek = start.getDay()
    start.setDate(start.getDate() - dayOfWeek)
  }

  const today = new Date()
  today.setHours(0, 0, 0, 0)

  for (let i = 0; i < daysToShow; i++) {
    const d = new Date(start)
    d.setDate(start.getDate() + i)
    const isToday = d.toDateString() === today.toDateString()
    const isWeekend = d.getDay() === 0 || d.getDay() === 6
    days.push({
      date: `${d.getMonth() + 1}/${d.getDate()}`,
      weekday: ['周日', '周一', '周二', '周三', '周四', '周五', '周六'][d.getDay()],
      fullDate: d,
      isToday,
      isWeekend
    })
  }
  return days
})

const currentRangeText = computed(() => {
  if (timelineDays.value.length === 0) return ''
  const start = timelineDays.value[0].fullDate
  const end = timelineDays.value[timelineDays.value.length - 1].fullDate
  return `${start.getFullYear()}年${start.getMonth() + 1}月${start.getDate()}日 - ${end.getMonth() + 1}月${end.getDate()}日`
})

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

const getEquipmentTypeTag = (type) => {
  const tags = {
    fermenter: '',
    bright_tank: 'success',
    brew_house: 'warning',
    keg: 'info',
    other: 'info'
  }
  return tags[type] || 'info'
}

const getTaskStyle = (task) => {
  if (!task.start || !task.end) return {}

  const startDate = new Date(task.start)
  const endDate = new Date(task.end)
  const viewStart = timelineDays.value[0]?.fullDate
  const viewEnd = timelineDays.value[timelineDays.value.length - 1]?.fullDate
  if (!viewStart || !viewEnd) return {}

  viewEnd.setHours(23, 59, 59, 999)

  const totalDuration = viewEnd.getTime() - viewStart.getTime()
  const taskStart = Math.max(startDate.getTime(), viewStart.getTime())
  const taskEnd = Math.min(endDate.getTime(), viewEnd.getTime())

  if (taskEnd < viewStart.getTime() || taskStart > viewEnd.getTime()) {
    return { display: 'none' }
  }

  const left = ((taskStart - viewStart.getTime()) / totalDuration) * 100
  const width = Math.max(2, ((taskEnd - taskStart) / totalDuration) * 100)

  return {
    left: `${left}%`,
    width: `${width}%`
  }
}

const getTaskClass = (task) => {
  const classes = []
  if (task.status) {
    classes.push(`status-${task.status}`)
  }
  if (props.highlightBatchId === task.batch_id) {
    classes.push('highlighted')
  }
  if (props.conflictTaskIds.includes(task.id)) {
    classes.push('conflict')
  }
  return classes
}

const hasResourceConflict = (resource) => {
  return resource.tasks?.some(t => props.conflictTaskIds.includes(t.id))
}

const showTooltip = (event, task) => {
  tooltipTask.value = task
  tooltipX.value = event.clientX + 10
  tooltipY.value = event.clientY + 10
  tooltipVisible.value = true
}

const hideTooltip = () => {
  tooltipVisible.value = false
  tooltipTask.value = null
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const navigate = (direction) => {
  const days = viewMode.value === 'week' ? 7 : 1
  currentDate.value.setDate(currentDate.value.getDate() + direction * days)
  currentDate.value = new Date(currentDate.value)
}

const resetToToday = () => {
  currentDate.value = new Date()
}

watch(() => props.data, () => {
  nextTick(() => {
    if (timelineRef.value) {
      const now = new Date()
      const viewStart = timelineDays.value[0]?.fullDate
      if (viewStart) {
        const totalDuration = timelineDays.value.length * 24 * 60 * 60 * 1000
        const nowPosition = ((now.getTime() - viewStart.getTime()) / totalDuration) * 100
        if (nowPosition > 20 && nowPosition < 80) {
          const scrollLeft = (nowPosition / 100) * timelineRef.value.scrollWidth - 300
          timelineRef.value.scrollLeft = Math.max(0, scrollLeft)
        }
      }
    }
  })
}, { deep: true })

onMounted(() => {
  nextTick(() => {
    if (timelineRef.value) {
      const now = new Date()
      const viewStart = timelineDays.value[0]?.fullDate
      if (viewStart) {
        const totalDuration = timelineDays.value.length * 24 * 60 * 60 * 1000
        const nowPosition = ((now.getTime() - viewStart.getTime()) / totalDuration) * 100
        if (nowPosition > 20 && nowPosition < 80) {
          const scrollLeft = (nowPosition / 100) * timelineRef.value.scrollWidth - 300
          timelineRef.value.scrollLeft = Math.max(0, scrollLeft)
        }
      }
    }
  })
})
</script>

<style scoped>
.gantt-chart {
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  overflow: hidden;
}

.gantt-header {
  padding: 16px;
  border-bottom: 1px solid #e4e7ed;
  background: #fafafa;
}

.gantt-controls {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.current-range {
  font-size: 14px;
  color: #606266;
  font-weight: 500;
}

.gantt-container {
  overflow-x: auto;
}

.gantt-body {
  display: flex;
  min-width: 100%;
}

.gantt-sidebar {
  width: 200px;
  flex-shrink: 0;
  border-right: 1px solid #e4e7ed;
  background: #fafafa;
}

.sidebar-header {
  height: 60px;
  padding: 0 12px;
  display: flex;
  align-items: center;
  font-weight: 600;
  color: #303133;
  border-bottom: 1px solid #e4e7ed;
  background: #f0f2f5;
}

.sidebar-content {
  min-height: 400px;
}

.resource-row {
  height: 60px;
  padding: 8px 12px;
  border-bottom: 1px solid #f0f2f5;
  display: flex;
  align-items: center;
  transition: background 0.2s;
}

.resource-row:hover {
  background: #f5f7fa;
}

.resource-row.has-conflict {
  background: #fef0f0;
}

.resource-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
  overflow: hidden;
}

.resource-name {
  font-weight: 500;
  color: #303133;
  font-size: 13px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.resource-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.capacity {
  color: #909399;
}

.gantt-timeline {
  flex: 1;
  min-width: 600px;
  overflow-x: auto;
}

.timeline-header {
  display: flex;
  height: 60px;
  border-bottom: 1px solid #e4e7ed;
  background: #f0f2f5;
  position: sticky;
  top: 0;
  z-index: 10;
}

.timeline-day-header {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-right: 1px solid #e4e7ed;
  font-size: 12px;
}

.timeline-day-header.is-today {
  background: #ecf5ff;
}

.timeline-day-header.is-weekend {
  background: #f5f7fa;
}

.day-date {
  font-weight: 600;
  color: #303133;
  font-size: 13px;
}

.day-weekday {
  color: #909399;
  font-size: 11px;
}

.timeline-day-header.is-today .day-date {
  color: #409eff;
}

.timeline-body {
  position: relative;
}

.timeline-row {
  height: 60px;
  border-bottom: 1px solid #f0f2f5;
  position: relative;
}

.timeline-grid {
  display: flex;
  height: 100%;
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
}

.grid-cell {
  flex-shrink: 0;
  height: 100%;
  border-right: 1px solid #f0f2f5;
}

.grid-cell.is-weekend {
  background: #fafafa;
}

.grid-cell.is-today {
  background: #f0f9ff;
}

.timeline-tasks {
  position: absolute;
  top: 8px;
  left: 0;
  right: 0;
  height: 44px;
}

.gantt-task {
  position: absolute;
  top: 0;
  height: 44px;
  border-radius: 6px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  overflow: hidden;
  min-width: 40px;
}

.gantt-task:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  z-index: 5;
}

.gantt-task.status-planned {
  background: linear-gradient(135deg, #909399 0%, #606266 100%);
}

.gantt-task.status-mashing,
.gantt-task.status-boiling {
  background: linear-gradient(135deg, #e6a23c 0%, #b88230 100%);
}

.gantt-task.status-fermenting,
.gantt-task.status-conditioning {
  background: linear-gradient(135deg, #409eff 0%, #337ecc 100%);
}

.gantt-task.status-packaging {
  background: linear-gradient(135deg, #67c23a 0%, #529b2e 100%);
}

.gantt-task.status-completed {
  background: linear-gradient(135deg, #a8abb2 0%, #73767a 100%);
}

.gantt-task.conflict {
  background: linear-gradient(135deg, #f56c6c 0%, #c45656 100%) !important;
  animation: pulse 2s infinite;
}

.gantt-task.highlighted {
  box-shadow: 0 0 0 3px rgba(64, 158, 255, 0.5);
  z-index: 10;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

.task-content {
  padding: 6px 10px;
  color: #fff;
  font-size: 11px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 4px;
  height: 28px;
}

.task-name {
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.task-volume {
  font-size: 10px;
  opacity: 0.9;
  flex-shrink: 0;
}

.task-progress {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: rgba(255, 255, 255, 0.3);
}

.progress-bar {
  height: 100%;
  background: rgba(255, 255, 255, 0.8);
  transition: width 0.3s;
}

.gantt-legend {
  padding: 12px 16px;
  border-top: 1px solid #e4e7ed;
  display: flex;
  gap: 24px;
  flex-wrap: wrap;
  background: #fafafa;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #606266;
}

.legend-color {
  width: 16px;
  height: 16px;
  border-radius: 4px;
}

.legend-color.status-planned {
  background: #606266;
}

.legend-color.status-fermenting {
  background: #409eff;
}

.legend-color.status-completed {
  background: #909399;
}

.legend-color.status-conflict {
  background: #f56c6c;
}

.gantt-tooltip {
  position: fixed;
  z-index: 1000;
  background: rgba(0, 0, 0, 0.9);
  color: #fff;
  padding: 12px 16px;
  border-radius: 8px;
  font-size: 12px;
  pointer-events: none;
  min-width: 200px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
}

.tooltip-title {
  font-weight: 600;
  font-size: 14px;
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.2);
}

.tooltip-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: 4px;
}

.tooltip-row .label {
  color: rgba(255, 255, 255, 0.7);
}

.tooltip-row .value {
  font-weight: 500;
}
</style>

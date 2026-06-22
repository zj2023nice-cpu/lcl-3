<template>
  <div class="recipe-compare" ref="compareRef">
    <div class="compare-header">
      <div class="header-left">
        <h3>版本对比</h3>
        <span class="version-label">
          版本 {{ compareData.version_a_number }} → 版本 {{ compareData.version_b_number }}
        </span>
      </div>
      <div class="header-right">
        <el-button size="small" type="primary" plain @click="exportImage">
          <el-icon><Picture /></el-icon>
          导出图片
        </el-button>
        <el-button size="small" type="success" plain @click="exportCSV">
          <el-icon><Document /></el-icon>
          导出表格
        </el-button>
        <el-button size="small" text @click="$emit('close')">
          <el-icon><Close /></el-icon>
        </el-button>
      </div>
    </div>

    <div class="compare-summary">
      <div class="summary-item">
        <span class="summary-label">目标产量</span>
        <span class="summary-value" :class="getChangeClass(compareData.target_volume?.change_type)">
          {{ compareData.target_volume?.value_a }} L
          <el-icon v-if="compareData.target_volume?.change_type !== 'unchanged'" class="diff-icon">
            {{ compareData.target_volume?.diff > 0 ? 'ArrowUp' : 'ArrowDown' }}
          </el-icon>
          <span v-if="compareData.target_volume?.change_type !== 'unchanged'" class="diff-text">
            ({{ formatDiff(compareData.target_volume?.diff) }} L)
          </span>
          → {{ compareData.target_volume?.value_b }} L
        </span>
      </div>
    </div>

    <div class="compare-section">
      <h4 class="section-title">
        <el-icon><Food /></el-icon>
        麦芽用量对比
      </h4>
      <el-table :data="compareData.malt_bill_compare || []" border stripe size="small" class="compare-table">
        <el-table-column prop="name" label="麦芽名称" min-width="160">
          <template #default="{ row }">
            <span :class="getRowClass(row.change_type)">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column label="版本 A (kg)" width="120" align="right">
          <template #default="{ row }">
            <span :class="getValueClass(row.change_type, 'a')">{{ row.value_a || '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="版本 B (kg)" width="120" align="right">
          <template #default="{ row }">
            <span :class="getValueClass(row.change_type, 'b')">{{ row.value_b || '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="变化" width="140" align="right">
          <template #default="{ row }">
            <span v-if="row.change_type === 'unchanged'" class="change-unchanged">
              <el-icon><Minus /></el-icon>
              不变
            </span>
            <span v-else-if="row.change_type === 'added'" class="change-added">
              <el-icon><Plus /></el-icon>
              新增
            </span>
            <span v-else-if="row.change_type === 'removed'" class="change-removed">
              <el-icon><Close /></el-icon>
              移除
            </span>
            <span v-else :class="row.diff > 0 ? 'change-increase' : 'change-decrease'">
              <el-icon>{{ row.diff > 0 ? 'Top' : 'Bottom' }}</el-icon>
              {{ formatDiff(row.diff) }} kg
            </span>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div class="compare-section">
      <h4 class="section-title">
        <el-icon><Warning /></el-icon>
        酒花用量与时间对比
      </h4>
      <el-table :data="compareData.hop_schedule_compare || []" border stripe size="small" class="compare-table">
        <el-table-column prop="name" label="酒花名称" min-width="140">
          <template #default="{ row }">
            <span :class="getRowClass(row.weight_change)">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column label="用量 A (g)" width="100" align="right">
          <template #default="{ row }">
            <span :class="getValueClass(row.weight_change, 'a')">{{ row.weight_a || '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="用量 B (g)" width="100" align="right">
          <template #default="{ row }">
            <span :class="getValueClass(row.weight_change, 'b')">{{ row.weight_b || '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="用量变化" width="110" align="right">
          <template #default="{ row }">
            <span v-if="row.weight_change === 'unchanged'" class="change-unchanged">
              <el-icon><Minus /></el-icon>
              不变
            </span>
            <span v-else-if="row.weight_change === 'added'" class="change-added">
              <el-icon><Plus /></el-icon>
              新增
            </span>
            <span v-else-if="row.weight_change === 'removed'" class="change-removed">
              <el-icon><Close /></el-icon>
              移除
            </span>
            <span v-else :class="row.weight_diff > 0 ? 'change-increase' : 'change-decrease'">
              <el-icon>{{ row.weight_diff > 0 ? 'Top' : 'Bottom' }}</el-icon>
              {{ formatDiff(row.weight_diff) }} g
            </span>
          </template>
        </el-table-column>
        <el-table-column label="时间 A (min)" width="100" align="right">
          <template #default="{ row }">
            <span :class="getValueClass(row.time_change, 'a')">{{ row.time_a ?? '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="时间 B (min)" width="100" align="right">
          <template #default="{ row }">
            <span :class="getValueClass(row.time_change, 'b')">{{ row.time_b ?? '—' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="时间变化" width="110" align="right">
          <template #default="{ row }">
            <span v-if="row.time_change === 'unchanged'" class="change-unchanged">
              <el-icon><Minus /></el-icon>
              不变
            </span>
            <span v-else-if="row.time_change === 'added'" class="change-added">
              <el-icon><Plus /></el-icon>
              新增
            </span>
            <span v-else-if="row.time_change === 'removed'" class="change-removed">
              <el-icon><Close /></el-icon>
              移除
            </span>
            <span v-else :class="row.time_diff > 0 ? 'change-increase' : 'change-decrease'">
              <el-icon>{{ row.time_diff > 0 ? 'Top' : 'Bottom' }}</el-icon>
              {{ formatDiff(row.time_diff) }} min
            </span>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div class="compare-section">
      <h4 class="section-title">
        <el-icon><HotWater /></el-icon>
        水化学参数对比
      </h4>
      <el-table :data="waterCompareRows" border stripe size="small" class="compare-table">
        <el-table-column prop="ion" label="离子" width="120">
          <template #default="{ row }">
            <span :class="getRowClass(row.change_type)">{{ row.ion }}</span>
          </template>
        </el-table-column>
        <el-table-column label="版本 A (ppm)" width="120" align="right">
          <template #default="{ row }">
            <span :class="getValueClass(row.change_type, 'a')">{{ row.value_a }}</span>
          </template>
        </el-table-column>
        <el-table-column label="版本 B (ppm)" width="120" align="right">
          <template #default="{ row }">
            <span :class="getValueClass(row.change_type, 'b')">{{ row.value_b }}</span>
          </template>
        </el-table-column>
        <el-table-column label="变化" width="130" align="right">
          <template #default="{ row }">
            <span v-if="row.change_type === 'unchanged'" class="change-unchanged">
              <el-icon><Minus /></el-icon>
              不变
            </span>
            <span v-else :class="row.diff > 0 ? 'change-increase' : 'change-decrease'">
              <el-icon>{{ row.diff > 0 ? 'Top' : 'Bottom' }}</el-icon>
              {{ formatDiff(row.diff) }} ppm
            </span>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div class="compare-legend">
      <span class="legend-title">图例：</span>
      <span class="legend-item">
        <span class="legend-dot increase"></span>
        增加
      </span>
      <span class="legend-item">
        <span class="legend-dot decrease"></span>
        减少
      </span>
      <span class="legend-item">
        <span class="legend-dot unchanged"></span>
        不变
      </span>
      <span class="legend-item">
        <span class="legend-dot added"></span>
        新增项
      </span>
      <span class="legend-item">
        <span class="legend-dot removed"></span>
        移除项
      </span>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Picture, Document, Close, Food, Warning, HotWater,
  ArrowUp, ArrowDown, Minus, Plus, Top, Bottom
} from '@element-plus/icons-vue'
import html2canvas from 'html2canvas'

const props = defineProps({
  compareData: {
    type: Object,
    required: true,
  },
  recipeName: {
    type: String,
    default: '配方',
  },
})

defineEmits(['close'])

const compareRef = ref(null)

const ION_LABELS = {
  source_ca: 'Ca²⁺',
  source_mg: 'Mg²⁺',
  source_na: 'Na⁺',
  source_so4: 'SO₄²⁻',
  source_cl: 'Cl⁻',
  source_hco3: 'HCO₃⁻',
}

const waterCompareRows = computed(() => {
  const water = props.compareData?.water_profile_compare || {}
  return Object.entries(ION_LABELS).map(([key, label]) => {
    const item = water[key] || { value_a: 0, value_b: 0, change_type: 'unchanged', diff: 0 }
    return {
      ion: label,
      key,
      value_a: item.value_a,
      value_b: item.value_b,
      change_type: item.change_type,
      diff: item.diff,
    }
  })
})

const formatDiff = (val) => {
  if (val === undefined || val === null) return '0'
  const num = Number(val)
  const sign = num > 0 ? '+' : ''
  return sign + num.toFixed(2)
}

const getChangeClass = (changeType) => {
  const map = {
    unchanged: 'val-unchanged',
    added: 'val-added',
    removed: 'val-removed',
    changed: 'val-changed',
  }
  return map[changeType] || ''
}

const getRowClass = (changeType) => {
  const map = {
    unchanged: '',
    added: 'row-added',
    removed: 'row-removed',
    changed: '',
  }
  return map[changeType] || ''
}

const getValueClass = (changeType, version) => {
  if (changeType === 'unchanged') return 'val-unchanged'
  if (changeType === 'added' && version === 'b') return 'val-added'
  if (changeType === 'removed' && version === 'a') return 'val-removed'
  if (changeType === 'changed') return version === 'b' ? 'val-changed' : ''
  return ''
}

const exportImage = async () => {
  if (!compareRef.value) {
    ElMessage.error('无法获取对比区域')
    return
  }
  try {
    const canvas = await html2canvas(compareRef.value, {
      backgroundColor: '#ffffff',
      scale: 2,
      useCORS: true,
      logging: false,
    })
    const link = document.createElement('a')
    link.download = `${props.recipeName}_版本对比_v${props.compareData.version_a_number}-v${props.compareData.version_b_number}.png`
    link.href = canvas.toDataURL('image/png')
    link.click()
    ElMessage.success('图片导出成功')
  } catch (err) {
    console.error('导出图片失败:', err)
    ElMessage.error('导出图片失败')
  }
}

const exportCSV = () => {
  const rows = []
  const va = props.compareData.version_a_number
  const vb = props.compareData.version_b_number

  rows.push(['配方版本对比表'])
  rows.push([`配方: ${props.recipeName}`])
  rows.push([`对比: 版本 ${va} → 版本 ${vb}`])
  rows.push([])

  rows.push(['【麦芽用量对比】'])
  rows.push(['麦芽名称', `版本A (kg)`, `版本B (kg)`, '变化量 (kg)', '变化类型'])
  const maltData = props.compareData.malt_bill_compare || []
  for (const m of maltData) {
    rows.push([
      m.name || '',
      m.value_a || 0,
      m.value_b || 0,
      m.diff?.toFixed?.(2) || m.diff || 0,
      changeTypeLabel(m.change_type),
    ])
  }
  rows.push([])

  rows.push(['【酒花用量与时间对比】'])
  rows.push(['酒花名称', `用量A (g)`, `用量B (g)`, '用量变化 (g)', '用量变化类型', `时间A (min)`, `时间B (min)`, '时间变化 (min)', '时间变化类型'])
  const hopData = props.compareData.hop_schedule_compare || []
  for (const h of hopData) {
    rows.push([
      h.name || '',
      h.weight_a || 0,
      h.weight_b || 0,
      h.weight_diff?.toFixed?.(2) || h.weight_diff || 0,
      changeTypeLabel(h.weight_change),
      h.time_a ?? 0,
      h.time_b ?? 0,
      h.time_diff?.toFixed?.(2) || h.time_diff || 0,
      changeTypeLabel(h.time_change),
    ])
  }
  rows.push([])

  rows.push(['【水化学参数对比】'])
  rows.push(['离子', `版本A (ppm)`, `版本B (ppm)`, '变化量 (ppm)', '变化类型'])
  for (const w of waterCompareRows.value) {
    rows.push([
      w.ion,
      w.value_a,
      w.value_b,
      w.diff?.toFixed?.(2) || w.diff || 0,
      changeTypeLabel(w.change_type),
    ])
  }

  const csvContent = '\uFEFF' + rows.map(row =>
    row.map(cell => {
      const str = String(cell)
      if (str.includes(',') || str.includes('"') || str.includes('\n')) {
        return `"${str.replace(/"/g, '""')}"`
      }
      return str
    }).join(',')
  ).join('\n')

  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = `${props.recipeName}_版本对比_v${va}-v${vb}.csv`
  link.click()
  URL.revokeObjectURL(link.href)
  ElMessage.success('表格导出成功')
}

const changeTypeLabel = (type) => {
  const map = {
    unchanged: '不变',
    added: '新增',
    removed: '移除',
    changed: '变化',
  }
  return map[type] || type || '未知'
}
</script>

<style scoped>
.recipe-compare {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}

.compare-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #eee;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-left h3 {
  font-size: 18px;
  font-weight: 700;
  color: #5d3a1a;
  margin: 0;
}

.version-label {
  font-size: 13px;
  color: #a67c52;
  background: #f7efe2;
  padding: 4px 10px;
  border-radius: 4px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.compare-summary {
  background: #fafafa;
  border-radius: 8px;
  padding: 12px 16px;
  margin-bottom: 20px;
}

.summary-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.summary-label {
  font-size: 14px;
  color: #666;
}

.summary-value {
  font-size: 14px;
  font-weight: 500;
  display: flex;
  align-items: center;
  gap: 4px;
}

.diff-icon {
  font-size: 14px;
}

.diff-text {
  font-size: 12px;
}

.compare-section {
  margin-bottom: 24px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #5d3a1a;
  margin: 0 0 12px 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.section-title .el-icon {
  color: #a67c52;
}

.compare-table {
  width: 100%;
}

.compare-table :deep(.el-table__header th) {
  background: #f7efe2;
  color: #5d3a1a;
  font-weight: 600;
}

.compare-table :deep(.el-table__row:hover > td) {
  background: #faf5ed !important;
}

.row-added {
  color: #67c23a;
  font-weight: 500;
}

.row-removed {
  color: #f56c6c;
  text-decoration: line-through;
}

.val-unchanged {
  color: #909399;
}

.val-added {
  color: #67c23a;
  font-weight: 600;
}

.val-removed {
  color: #f56c6c;
  text-decoration: line-through;
}

.val-changed {
  color: #e6a23c;
  font-weight: 600;
}

.change-increase {
  color: #67c23a;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.change-decrease {
  color: #f56c6c;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.change-unchanged {
  color: #909399;
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.change-added {
  color: #67c23a;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.change-removed {
  color: #f56c6c;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.compare-legend {
  display: flex;
  align-items: center;
  gap: 16px;
  padding-top: 16px;
  border-top: 1px solid #eee;
  font-size: 13px;
  color: #666;
}

.legend-title {
  font-weight: 500;
  color: #5d3a1a;
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.legend-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
}

.legend-dot.increase {
  background: #67c23a;
}

.legend-dot.decrease {
  background: #f56c6c;
}

.legend-dot.unchanged {
  background: #dcdfe6;
}

.legend-dot.added {
  background: #67c23a;
  border: 2px solid #67c23a;
}

.legend-dot.removed {
  background: #f56c6c;
}
</style>

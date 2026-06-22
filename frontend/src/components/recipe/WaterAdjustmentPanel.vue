<template>
  <div class="water-panel">
    <el-table :data="ionRows" border stripe size="small" class="ion-table">
      <el-table-column prop="ion" label="离子" width="100" />
      <el-table-column label="水源含量" width="120">
        <template #default="{ row }">
          {{ row.value }} {{ row.unit }}
        </template>
      </el-table-column>
      <el-table-column label="目标下限" width="120">
        <template #default="{ row }">
          {{ row.targetMin }} {{ row.targetMin !== '—' ? row.unit : '' }}
        </template>
      </el-table-column>
      <el-table-column label="目标上限" width="120">
        <template #default="{ row }">
          {{ row.targetMax }} {{ row.targetMax !== '—' ? row.unit : '' }}
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="row.statusType" size="small">{{ row.statusText }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="建议调整" min-width="160">
        <template #default="{ row }">
          <span v-if="row.adjustment" :class="row.statusClass">{{ row.adjustment }}</span>
          <span v-else class="status-ok">—</span>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const STYLE_PROFILES = {
  pale_ale: { name: '淡色艾尔', ranges: { ca: [50, 150], mg: [10, 30], na: [0, 100], so4: [100, 300], cl: [50, 150], hco3: [0, 50] } },
  ipa: { name: 'IPA', ranges: { ca: [50, 150], mg: [10, 30], na: [0, 100], so4: [150, 400], cl: [20, 80], hco3: [0, 40] } },
  stout: { name: '世涛', ranges: { ca: [50, 150], mg: [10, 30], na: [0, 100], so4: [30, 100], cl: [100, 300], hco3: [100, 200] } },
  pilsner: { name: '皮尔森', ranges: { ca: [30, 80], mg: [5, 20], na: [0, 50], so4: [20, 60], cl: [10, 40], hco3: [0, 30] } },
  wheat: { name: '小麦啤酒', ranges: { ca: [50, 150], mg: [10, 30], na: [0, 100], so4: [30, 80], cl: [50, 150], hco3: [50, 150] } },
}

const ION_META = {
  ca: { label: 'Ca²⁺', unit: 'ppm' },
  mg: { label: 'Mg²⁺', unit: 'ppm' },
  na: { label: 'Na⁺', unit: 'ppm' },
  so4: { label: 'SO₄²⁻', unit: 'ppm' },
  cl: { label: 'Cl⁻', unit: 'ppm' },
  hco3: { label: 'HCO₃⁻', unit: 'ppm' },
}

const props = defineProps({
  waterProfile: {
    type: Object,
    default: () => ({}),
  },
  targetStyle: {
    type: String,
    default: '',
  },
})

const profile = computed(() => {
  const keys = Object.keys(ION_META)
  const result = {}
  for (const k of keys) {
    result[k] = props.waterProfile?.[k] ?? 0
  }
  return result
})

const styleProfile = computed(() => STYLE_PROFILES[props.targetStyle] || null)

const ionRows = computed(() => {
  return Object.entries(ION_META).map(([key, meta]) => {
    const value = profile.value[key] ?? 0
    const range = styleProfile.value?.ranges?.[key]
    const targetMin = range ? range[0] : '—'
    const targetMax = range ? range[1] : '—'

    let statusType = 'info'
    let statusText = '未知'
    let statusClass = ''
    let adjustment = ''

    if (range) {
      if (value >= range[0] && value <= range[1]) {
        statusType = 'success'
        statusText = '达标'
        statusClass = 'status-ok'
      } else if (value < range[0] * 0.7 || value > range[1] * 1.3) {
        statusType = 'danger'
        statusText = '偏差大'
        statusClass = 'status-danger'
        const diff = value < range[0] ? range[0] - value : value - range[1]
        adjustment = value < range[0] ? `需增加约 ${diff} ppm` : `需减少约 ${diff} ppm`
      } else {
        statusType = 'warning'
        statusText = '微调'
        statusClass = 'status-warn'
        const diff = value < range[0] ? range[0] - value : value - range[1]
        adjustment = value < range[0] ? `建议增加 ${diff} ppm` : `建议减少 ${diff} ppm`
      }
    }

    return {
      ion: meta.label,
      value,
      unit: meta.unit,
      targetMin,
      targetMax,
      statusType,
      statusText,
      statusClass,
      adjustment,
    }
  })
})
</script>

<style scoped>
.water-panel {
  width: 100%;
}

.ion-table :deep(.el-table__header th) {
  background: #f7efe2;
  color: #5d3a1a;
  font-weight: 600;
}

.ion-table :deep(.el-table__row:hover > td) {
  background: #f7efe2 !important;
}

.status-ok {
  color: #67c23a;
}

.status-warn {
  color: #e6a23c;
}

.status-danger {
  color: #f56c6c;
  font-weight: 500;
}
</style>

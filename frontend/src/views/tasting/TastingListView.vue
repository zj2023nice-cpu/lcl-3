<template>
  <div class="tasting-list">
    <div class="page-header">
      <h2 class="page-title">品鉴记录</h2>
      <el-button
        type="primary"
        min-height="44px"
        @click="createDialogVisible = true"
      >
        <el-icon><Plus /></el-icon>
        新建品鉴
      </el-button>
    </div>

    <div class="filter-bar">
      <el-select
        v-model="filterBatchId"
        placeholder="按批次筛选"
        clearable
        filterable
        class="filter-select"
        @change="fetchTastings"
      >
        <el-option
          v-for="b in batchOptions"
          :key="b.id"
          :label="b.batch_number"
          :value="b.id"
        />
      </el-select>
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        range-separator="至"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        value-format="YYYY-MM-DD"
        class="filter-date"
        @change="fetchTastings"
      />
      <el-button type="primary" plain @click="fetchTastings">查询</el-button>
    </div>

    <el-table
      :data="tastings"
      v-loading="loading"
      stripe
      class="tasting-table"
      @row-click="openDetailDialog"
    >
      <el-table-column prop="batch_number" label="批次号" width="140">
        <template #default="{ row }">
          <span class="batch-number">{{ row.batch_number || row.batch?.batch_number || '—' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="外观" width="110" align="center">
        <template #default="{ row }">
          <el-rate
            :model-value="row.appearance"
            disabled
            :max="5"
            :colors="rateColors"
            size="small"
          />
        </template>
      </el-table-column>
      <el-table-column label="香气" width="110" align="center">
        <template #default="{ row }">
          <el-rate
            :model-value="row.aroma"
            disabled
            :max="5"
            :colors="rateColors"
            size="small"
          />
        </template>
      </el-table-column>
      <el-table-column label="风味" width="110" align="center">
        <template #default="{ row }">
          <el-rate
            :model-value="row.flavor"
            disabled
            :max="5"
            :colors="rateColors"
            size="small"
          />
        </template>
      </el-table-column>
      <el-table-column label="口感" width="110" align="center">
        <template #default="{ row }">
          <el-rate
            :model-value="row.mouthfeel"
            disabled
            :max="5"
            :colors="rateColors"
            size="small"
          />
        </template>
      </el-table-column>
      <el-table-column label="综合" width="110" align="center">
        <template #default="{ row }">
          <el-rate
            :model-value="row.overall"
            disabled
            :max="5"
            :colors="rateColors"
            size="small"
          />
        </template>
      </el-table-column>
      <el-table-column label="风味标签" min-width="180">
        <template #default="{ row }">
          <el-tag
            v-for="tag in (row.flavor_tags || []).slice(0, 3)"
            :key="tag"
            size="small"
            type="warning"
            effect="light"
            class="flavor-tag"
          >
            {{ tag }}
          </el-tag>
          <span v-if="(row.flavor_tags || []).length > 3" class="more-tags">
            +{{ row.flavor_tags.length - 3 }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="comment" label="笔记" min-width="200" show-overflow-tooltip />
      <el-table-column prop="tasted_at" label="品鉴时间" width="170">
        <template #default="{ row }">{{ formatDateTime(row.tasted_at) }}</template>
      </el-table-column>
      <el-table-column prop="created_by" label="品鉴人" width="120" />
    </el-table>

    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        background
        @size-change="fetchTastings"
        @current-change="fetchTastings"
      />
    </div>

    <el-dialog
      v-model="detailDialogVisible"
      title="品鉴详情"
      width="720px"
    >
      <div v-if="currentTasting" class="detail-content">
        <div class="detail-header">
          <div class="detail-batch">
            <span class="label">批次号：</span>
            <span class="batch-number">{{ currentTasting.batch_number || currentTasting.batch?.batch_number || '—' }}</span>
          </div>
          <div class="detail-meta">
            <span>{{ formatDateTime(currentTasting.tasted_at) }}</span>
            <span class="separator">·</span>
            <span>{{ currentTasting.created_by || '—' }}</span>
          </div>
        </div>

        <div class="detail-radar">
          <TastingRadarChart :tastingData="[currentTasting]" />
        </div>

        <div class="detail-scores">
          <div class="score-item" v-for="key in scoreKeys" :key="key.key">
            <span class="score-label">{{ key.label }}</span>
            <el-rate
              :model-value="currentTasting[key.key]"
              disabled
              :max="5"
              :colors="rateColors"
            />
            <span class="score-value">{{ currentTasting[key.key] || 0 }}/5</span>
          </div>
        </div>

        <div v-if="(currentTasting.flavor_tags || []).length > 0" class="detail-tags">
          <span class="section-label">风味标签：</span>
          <el-tag
            v-for="tag in currentTasting.flavor_tags"
            :key="tag"
            size="small"
            type="warning"
            effect="light"
            class="flavor-tag"
          >
            {{ tag }}
          </el-tag>
        </div>

        <div v-if="currentTasting.comment" class="detail-comment">
          <span class="section-label">品鉴笔记：</span>
          <p class="comment-text">{{ currentTasting.comment }}</p>
        </div>
      </div>
    </el-dialog>

    <TastingCreateDialog
      v-model="createDialogVisible"
      @success="handleCreateSuccess"
    />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { getTastingNotes } from '@/api/tasting'
import { getBatches } from '@/api/batch'
import TastingRadarChart from '@/components/tasting/TastingRadarChart.vue'
import TastingCreateDialog from './TastingCreateDialog.vue'

const tastings = ref([])
const loading = ref(false)
const filterBatchId = ref(null)
const dateRange = ref(null)
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const batchOptions = ref([])

const detailDialogVisible = ref(false)
const currentTasting = ref(null)
const createDialogVisible = ref(false)

const rateColors = ['#f56c6c', '#e6a23c', '#8b5e3c']

const scoreKeys = [
  { key: 'appearance', label: '外观' },
  { key: 'aroma', label: '香气' },
  { key: 'flavor', label: '风味' },
  { key: 'mouthfeel', label: '口感' },
  { key: 'overall', label: '综合' },
]

const formatDateTime = (val) => val ? dayjs(val).format('YYYY-MM-DD HH:mm') : '—'

const fetchTastings = async () => {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize.value }
    if (filterBatchId.value) params.batch_id = filterBatchId.value
    if (dateRange.value && dateRange.value.length === 2) {
      params.start_date = dateRange.value[0]
      params.end_date = dateRange.value[1]
    }
    const res = await getTastingNotes(params)
    tastings.value = res.items || res.data || []
    total.value = res.total || tastings.value.length
  } catch {
    ElMessage.error('获取品鉴记录失败')
  } finally {
    loading.value = false
  }
}

const fetchBatches = async () => {
  try {
    const res = await getBatches({ page: 1, page_size: 100 })
    batchOptions.value = res.items || res.data || []
  } catch {
    batchOptions.value = []
  }
}

const openDetailDialog = (row) => {
  currentTasting.value = row
  detailDialogVisible.value = true
}

const handleCreateSuccess = () => {
  fetchTastings()
}

onMounted(() => {
  fetchTastings()
  fetchBatches()
})
</script>

<style scoped>
.tasting-list {
  padding: 0;
}

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}

.page-title {
  font-size: 22px;
  font-weight: 700;
  color: #5d3a1a;
  margin: 0;
}

.page-header .el-button {
  min-height: 44px;
}

.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  flex-wrap: wrap;
  align-items: center;
}

.filter-select {
  width: 200px;
}

.filter-date {
  width: 280px;
}

.filter-bar .el-button {
  min-height: 44px;
}

.tasting-table {
  border-radius: 8px;
  overflow: hidden;
}

.tasting-table :deep(.el-table__header th) {
  background: #f7efe2;
  color: #5d3a1a;
  font-weight: 600;
}

.tasting-table :deep(.el-table__row) {
  cursor: pointer;
}

.tasting-table :deep(.el-table__row:hover > td) {
  background: #f7efe2 !important;
}

.batch-number {
  font-weight: 600;
  color: #7a4f2e;
  font-family: monospace;
}

.flavor-tag {
  margin-right: 4px;
  margin-bottom: 4px;
}

.more-tags {
  color: #a67c52;
  font-size: 12px;
  margin-left: 4px;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}

.detail-content {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0dfc8;
}

.detail-batch .label {
  color: #a67c52;
  margin-right: 4px;
}

.detail-batch .batch-number {
  font-size: 18px;
}

.detail-meta {
  color: #7a4f2e;
  font-size: 13px;
}

.detail-meta .separator {
  margin: 0 8px;
  color: #d4b48a;
}

.detail-scores {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 12px;
}

.score-item {
  display: flex;
  align-items: center;
  gap: 8px;
  background: #faf6f0;
  padding: 10px 14px;
  border-radius: 8px;
}

.score-label {
  width: 40px;
  color: #5d3a1a;
  font-weight: 500;
}

.score-value {
  color: #8b5e3c;
  font-weight: 600;
  font-size: 13px;
}

.detail-tags,
.detail-comment {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.section-label {
  color: #a67c52;
  font-weight: 500;
  flex-shrink: 0;
}

.comment-text {
  margin: 0;
  color: #5d3a1a;
  line-height: 1.7;
  white-space: pre-wrap;
}
</style>

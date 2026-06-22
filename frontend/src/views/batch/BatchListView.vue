<template>
  <div class="batch-list">
    <div class="page-header">
      <h2 class="page-title">酿造批次</h2>
      <el-button
        v-if="canCreate"
        type="primary"
        min-height="44px"
        @click="createDialogVisible = true"
      >
        <el-icon><Plus /></el-icon>
        创建批次
      </el-button>
    </div>

    <div class="filter-bar">
      <el-select
        v-model="filterStatus"
        placeholder="状态筛选"
        clearable
        class="filter-select"
        @change="fetchBatches"
      >
        <el-option
          v-for="s in statusOptions"
          :key="s.value"
          :label="s.label"
          :value="s.value"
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
        @change="fetchBatches"
      />
      <el-button type="primary" plain @click="fetchBatches">查询</el-button>
    </div>

    <el-table
      :data="batches"
      v-loading="loading"
      stripe
      class="batch-table"
      @row-click="handleRowClick"
    >
      <el-table-column prop="batch_number" label="批次号" width="140">
        <template #default="{ row }">
          <span class="batch-number">{{ row.batch_number }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="recipe_name" label="配方名称" min-width="180">
        <template #default="{ row }">
          <span class="recipe-link">{{ row.recipe_name || row.recipe?.name || '—' }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="target_volume_liters" label="目标产量 (L)" width="130" align="right">
        <template #default="{ row }">{{ row.target_volume_liters ?? '—' }}</template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="120" align="center">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)" size="small" effect="dark">
            {{ statusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="assigned_to" label="负责人" width="120" />
      <el-table-column prop="created_at" label="创建时间" width="180">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click.stop="router.push(`/batches/${row.id}`)">详情</el-button>
          <el-button v-if="canCreate" link type="warning" @click.stop="handleEdit(row)">编辑</el-button>
          <el-button v-if="canCreate" link type="success" @click.stop="handleCopy(row)">复制</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        background
        @size-change="fetchBatches"
        @current-change="fetchBatches"
      />
    </div>

    <BatchCreateDialog
      v-model="createDialogVisible"
      @created="handleBatchCreated"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import { getBatches, copyBatch } from '@/api/batch'
import { useUserStore } from '@/store/user'
import { hasPermission, ROLES } from '@/utils/roles'
import BatchCreateDialog from '@/components/batch/BatchCreateDialog.vue'

const router = useRouter()
const userStore = useUserStore()

const batches = ref([])
const loading = ref(false)
const filterStatus = ref('')
const dateRange = ref(null)
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const createDialogVisible = ref(false)

const canCreate = computed(() => hasPermission(userStore.userRole, ROLES.brewer))

const STATUS_MAP = {
  planned: { label: '已计划', tag: 'info' },
  mashing: { label: '糖化中', tag: 'warning' },
  boiling: { label: '煮沸中', tag: 'warning' },
  fermenting: { label: '发酵中', tag: 'danger' },
  conditioning: { label: '调理中', tag: 'primary' },
  packaging: { label: '包装中', tag: 'success' },
  completed: { label: '已完成', tag: 'success' },
  archived: { label: '已归档', tag: 'info' },
}

const statusOptions = Object.entries(STATUS_MAP).map(([value, { label }]) => ({ label, value }))

const statusTagType = (status) => STATUS_MAP[status]?.tag || 'info'
const statusLabel = (status) => STATUS_MAP[status]?.label || status || '—'
const formatDate = (val) => val ? dayjs(val).format('YYYY-MM-DD HH:mm') : '—'

const fetchBatches = async () => {
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value,
    }
    if (filterStatus.value) params.status = filterStatus.value
    if (dateRange.value && dateRange.value.length === 2) {
      params.start_date = dateRange.value[0]
      params.end_date = dateRange.value[1]
    }
    const res = await getBatches(params)
    batches.value = res.items || res.data || []
    total.value = res.total || batches.value.length
  } catch {
    ElMessage.error('获取批次列表失败')
  } finally {
    loading.value = false
  }
}

const handleRowClick = (row) => {
  router.push(`/batches/${row.id}`)
}

const handleEdit = (row) => {
  router.push(`/batches/${row.id}?edit=1`)
}

const handleCopy = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要复制批次「${row.batch_number}」吗？\n将创建一个新批次，包含相同的配方和基本信息，状态重置为「已计划」。`,
      '复制批次',
      {
        confirmButtonText: '确定复制',
        cancelButtonText: '取消',
        type: 'info',
      }
    )
  } catch {
    return
  }
  try {
    const res = await copyBatch(row.id)
    ElMessage.success(`批次复制成功，新批次号：${res.batch_number}`)
    fetchBatches()
  } catch (e) {
    const msg = e?.response?.data?.detail || '复制失败'
    ElMessage.error(typeof msg === 'string' ? msg : '复制失败')
  }
}

const handleBatchCreated = () => {
  fetchBatches()
}

onMounted(fetchBatches)
</script>

<style scoped>
.batch-list {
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
  width: 160px;
}

.filter-date {
  width: 280px;
}

.filter-bar .el-button {
  min-height: 44px;
}

.batch-table {
  border-radius: 8px;
  overflow: hidden;
}

.batch-table :deep(.el-table__header th) {
  background: #f7efe2;
  color: #5d3a1a;
  font-weight: 600;
}

.batch-table :deep(.el-table__row) {
  cursor: pointer;
}

.batch-table :deep(.el-table__row:hover > td) {
  background: #f7efe2 !important;
}

.batch-number {
  font-weight: 600;
  color: #7a4f2e;
  font-family: monospace;
}

.recipe-link {
  font-weight: 500;
  color: #7a4f2e;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}
</style>

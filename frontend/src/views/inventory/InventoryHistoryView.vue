<template>
  <div class="inventory-history">
    <div class="page-header">
      <h2 class="page-title">出入库记录</h2>
      <el-button @click="goBack">
        <el-icon><ArrowLeft /></el-icon>
        返回库存
      </el-button>
    </div>

    <div class="filter-bar">
      <el-select v-model="filters.operation_type" placeholder="操作类型" clearable style="width: 140px" @change="fetchHistory">
        <el-option label="入库" value="stock_in" />
        <el-option label="出库" value="stock_out" />
        <el-option label="调整" value="adjust" />
        <el-option label="盘点" value="check" />
      </el-select>
      <el-input v-model="filters.handler" placeholder="经办人" clearable style="width: 140px" @clear="fetchHistory" @keyup.enter="fetchHistory" />
      <el-select v-model="filters.is_abnormal" placeholder="异常标记" clearable style="width: 120px" @change="fetchHistory">
        <el-option label="正常" :value="false" />
        <el-option label="异常" :value="true" />
      </el-select>
      <el-select v-model="filters.approval_status" placeholder="审批状态" clearable style="width: 120px" @change="fetchHistory">
        <el-option label="待审批" value="pending" />
        <el-option label="已通过" value="approved" />
        <el-option label="已拒绝" value="rejected" />
      </el-select>
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        range-separator="至"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        value-format="YYYY-MM-DD"
        style="width: 260px"
        @change="onDateChange"
      />
      <el-button type="primary" @click="fetchHistory">查询</el-button>
      <el-button @click="resetFilters">重置</el-button>
    </div>

    <div v-if="itemId" class="fifo-panel">
      <el-descriptions title="FIFO成本核算" :column="4" border size="small" class="fifo-desc">
        <el-descriptions-item label="当前库存">{{ fifoData.current_quantity }} {{ fifoData.unit }}</el-descriptions-item>
        <el-descriptions-item label="加权平均成本">{{ fifoData.weighted_avg_cost ? `¥${fifoData.weighted_avg_cost}/${fifoData.unit}` : '—' }}</el-descriptions-item>
        <el-descriptions-item label="库存总价值">{{ fifoData.total_value ? `¥${fifoData.total_value}` : '—' }}</el-descriptions-item>
        <el-descriptions-item label="成本批次">{{ fifoData.cost_batches?.length || 0 }} 批</el-descriptions-item>
      </el-descriptions>
      <el-table v-if="fifoData.cost_batches?.length" :data="fifoData.cost_batches" size="small" class="fifo-table">
        <el-table-column type="index" label="#" width="50" />
        <el-table-column prop="quantity_remaining" label="剩余数量" width="120" />
        <el-table-column prop="unit_cost" label="单位成本" width="120">
          <template #default="{ row }">¥{{ row.unit_cost }}</template>
        </el-table-column>
        <el-table-column prop="received_at" label="入库时间">
          <template #default="{ row }">{{ formatDate(row.received_at) }}</template>
        </el-table-column>
      </el-table>
    </div>

    <el-table :data="records" v-loading="loading" stripe class="history-table" :row-class-name="rowClassName">
      <el-table-column label="时间" width="170">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column prop="item_name" label="原料名称" min-width="140" />
      <el-table-column label="操作类型" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="opTagType(row.operation_type)" size="small" effect="dark">
            {{ opLabel(row.operation_type) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="变动数量" width="120" align="right">
        <template #default="{ row }">
          <span :class="{ 'change-positive': row.quantity_change > 0, 'change-negative': row.quantity_change < 0 }">
            {{ row.quantity_change > 0 ? '+' : '' }}{{ row.quantity_change }} {{ row.item_unit }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="变动后" width="120" align="right">
        <template #default="{ row }">{{ row.quantity_after }} {{ row.item_unit }}</template>
      </el-table-column>
      <el-table-column prop="unit_cost" label="单位成本" width="100" align="right">
        <template #default="{ row }">{{ row.unit_cost != null ? `¥${row.unit_cost}` : '—' }}</template>
      </el-table-column>
      <el-table-column prop="total_cost" label="总成本" width="100" align="right">
        <template #default="{ row }">{{ row.total_cost != null ? `¥${row.total_cost}` : '—' }}</template>
      </el-table-column>
      <el-table-column prop="handler" label="经办人" width="90" />
      <el-table-column prop="reason" label="原因" min-width="140" show-overflow-tooltip />
      <el-table-column prop="batch_number" label="关联批次" width="120" />
      <el-table-column label="异常" width="80" align="center">
        <template #default="{ row }">
          <el-tag v-if="row.is_abnormal" type="danger" size="small" effect="dark">异常</el-tag>
          <span v-else>—</span>
        </template>
      </el-table-column>
      <el-table-column label="审批" width="100" align="center">
        <template #default="{ row }">
          <el-tag v-if="row.approval_status === 'pending'" type="warning" size="small">待审批</el-tag>
          <el-tag v-else-if="row.approval_status === 'approved'" type="success" size="small">已通过</el-tag>
          <el-tag v-else-if="row.approval_status === 'rejected'" type="danger" size="small">已拒绝</el-tag>
          <span v-else>—</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <template v-if="row.approval_status === 'pending' && canApprove">
            <el-button link type="success" @click="handleApprove(row, 'approved')">通过</el-button>
            <el-button link type="danger" @click="handleApprove(row, 'rejected')">拒绝</el-button>
          </template>
          <template v-else>
            <el-button link type="primary" @click="showDetail(row)">详情</el-button>
          </template>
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
        @size-change="fetchHistory"
        @current-change="fetchHistory"
      />
    </div>

    <el-dialog v-model="detailVisible" title="记录详情" width="520px">
      <el-descriptions v-if="detailRecord" :column="2" border>
        <el-descriptions-item label="原料">{{ detailRecord.item_name }}</el-descriptions-item>
        <el-descriptions-item label="操作类型">{{ opLabel(detailRecord.operation_type) }}</el-descriptions-item>
        <el-descriptions-item label="变动数量">{{ detailRecord.quantity_change }} {{ detailRecord.item_unit }}</el-descriptions-item>
        <el-descriptions-item label="变动后">{{ detailRecord.quantity_after }} {{ detailRecord.item_unit }}</el-descriptions-item>
        <el-descriptions-item label="单位成本">{{ detailRecord.unit_cost != null ? `¥${detailRecord.unit_cost}` : '—' }}</el-descriptions-item>
        <el-descriptions-item label="总成本">{{ detailRecord.total_cost != null ? `¥${detailRecord.total_cost}` : '—' }}</el-descriptions-item>
        <el-descriptions-item label="经办人">{{ detailRecord.handler || '—' }}</el-descriptions-item>
        <el-descriptions-item label="关联批次">{{ detailRecord.batch_number || '—' }}</el-descriptions-item>
        <el-descriptions-item label="原因" :span="2">{{ detailRecord.reason || '—' }}</el-descriptions-item>
        <el-descriptions-item label="异常标记">{{ detailRecord.is_abnormal ? '是' : '否' }}</el-descriptions-item>
        <el-descriptions-item label="审批状态">{{ approvalLabel(detailRecord.approval_status) }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ detailRecord.notes || '—' }}</el-descriptions-item>
        <el-descriptions-item label="时间" :span="2">{{ formatDateTime(detailRecord.created_at) }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { getHistoryList, getFifoCost, approveHistory } from '@/api/inventory'
import { useUserStore } from '@/store/user'
import { hasPermission, ROLES } from '@/utils/roles'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const canApprove = computed(() => hasPermission(userStore.userRole, ROLES.brewery_admin))

const itemId = computed(() => route.query.item_id ? Number(route.query.item_id) : null)

const records = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const filters = ref({
  operation_type: '',
  handler: '',
  is_abnormal: null,
  approval_status: '',
})
const dateRange = ref(null)

const fifoData = ref({
  current_quantity: 0,
  unit: '',
  weighted_avg_cost: null,
  total_value: null,
  cost_batches: [],
})

const detailVisible = ref(false)
const detailRecord = ref(null)

const opLabel = (type) => {
  const map = { stock_in: '入库', stock_out: '出库', adjust: '调整', check: '盘点' }
  return map[type] || type
}

const opTagType = (type) => {
  const map = { stock_in: 'success', stock_out: 'danger', adjust: 'warning', check: 'info' }
  return map[type] || ''
}

const approvalLabel = (status) => {
  const map = { none: '无需审批', pending: '待审批', approved: '已通过', rejected: '已拒绝' }
  return map[status] || status
}

const formatDate = (val) => val ? dayjs(val).format('YYYY-MM-DD') : '—'
const formatDateTime = (val) => val ? dayjs(val).format('YYYY-MM-DD HH:mm') : '—'

const rowClassName = ({ row }) => {
  if (row.is_abnormal) return 'abnormal-row'
  return ''
}

const onDateChange = () => {
  fetchHistory()
}

const fetchHistory = async () => {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize.value }
    if (itemId.value) params.item_id = itemId.value
    if (filters.value.operation_type) params.operation_type = filters.value.operation_type
    if (filters.value.handler) params.handler = filters.value.handler
    if (filters.value.is_abnormal !== null && filters.value.is_abnormal !== '') params.is_abnormal = filters.value.is_abnormal
    if (filters.value.approval_status) params.approval_status = filters.value.approval_status
    if (dateRange.value && dateRange.value[0]) params.start_date = dateRange.value[0]
    if (dateRange.value && dateRange.value[1]) params.end_date = dateRange.value[1]
    const res = await getHistoryList(params)
    records.value = res.items || []
    total.value = res.total || 0
  } catch {
    ElMessage.error('获取记录失败')
  } finally {
    loading.value = false
  }
}

const fetchFifo = async () => {
  if (!itemId.value) return
  try {
    const res = await getFifoCost(itemId.value)
    fifoData.value = res || {}
  } catch {
    fifoData.value = { current_quantity: 0, unit: '', weighted_avg_cost: null, total_value: null, cost_batches: [] }
  }
}

const resetFilters = () => {
  filters.value = { operation_type: '', handler: '', is_abnormal: null, approval_status: '' }
  dateRange.value = null
  page.value = 1
  fetchHistory()
}

const goBack = () => {
  router.push('/inventory')
}

const showDetail = (row) => {
  detailRecord.value = row
  detailVisible.value = true
}

const handleApprove = async (row, status) => {
  const label = status === 'approved' ? '通过' : '拒绝'
  try {
    await ElMessageBox.confirm(`确认${label}此异常变动记录？`, '审批确认', {
      confirmButtonText: label,
      cancelButtonText: '取消',
      type: 'warning',
    })
    await approveHistory(row.id, { approval_status: status })
    ElMessage.success(`已${label}`)
    fetchHistory()
  } catch {
    // cancelled or error
  }
}

onMounted(() => {
  fetchHistory()
  fetchFifo()
})
</script>

<style scoped>
.inventory-history {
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

.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 20px;
  align-items: center;
}

.fifo-panel {
  margin-bottom: 20px;
  padding: 16px;
  background: #faf6f0;
  border-radius: 8px;
  border: 1px solid #e8d5be;
}

.fifo-desc {
  margin-bottom: 12px;
}

.fifo-desc :deep(.el-descriptions__title) {
  color: #5d3a1a;
  font-size: 15px;
}

.fifo-table {
  border-radius: 6px;
}

.history-table {
  border-radius: 8px;
  overflow: hidden;
}

.history-table :deep(.el-table__header th) {
  background: #f7efe2;
  color: #5d3a1a;
  font-weight: 600;
}

.history-table :deep(.abnormal-row) {
  background-color: #fff0f0 !important;
}

.history-table :deep(.abnormal-row:hover > td) {
  background-color: #ffe8e8 !important;
}

.change-positive {
  color: #67c23a;
  font-weight: 600;
}

.change-negative {
  color: #f56c6c;
  font-weight: 600;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}
</style>

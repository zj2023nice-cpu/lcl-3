<template>
  <div class="inventory-list">
    <div class="page-header">
      <h2 class="page-title">原料库存</h2>
      <div class="header-actions">
        <el-button @click="goHistory">
          <el-icon><List /></el-icon>
          出入库记录
        </el-button>
        <el-button
          v-if="canCreate"
          type="primary"
          min-height="44px"
          @click="openCreateDialog"
        >
          <el-icon><Plus /></el-icon>
          新建原料
        </el-button>
      </div>
    </div>

    <div v-if="stockAlerts.length > 0" class="alert-area">
      <el-alert
        v-for="(alert, index) in stockAlerts"
        :key="index"
        :title="`${alert.name}：库存 ${alert.quantity}${alert.unit}，低于最低值 ${alert.min_stock}${alert.unit}`"
        type="error"
        show-icon
        :closable="false"
        class="stock-alert"
      />
    </div>

    <el-tabs v-model="activeType" class="type-tabs" @tab-change="fetchItems">
      <el-tab-pane label="全部" name="" />
      <el-tab-pane label="麦芽" name="malt" />
      <el-tab-pane label="酒花" name="hop" />
      <el-tab-pane label="酵母" name="yeast" />
      <el-tab-pane label="辅料" name="adjunct" />
    </el-tabs>

    <el-table
      :data="items"
      v-loading="loading"
      stripe
      class="inventory-table"
    >
      <el-table-column label="类型" width="90" align="center">
        <template #default="{ row }">
          <span class="type-icon">{{ typeIcon(row.type) }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="name" label="名称" min-width="140" />
      <el-table-column label="数量" width="130" align="right">
        <template #default="{ row }">
          <span :class="{ 'low-stock': isLowStock(row) }">
            {{ row.quantity }} {{ row.unit }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="特性" width="150">
        <template #default="{ row }">
          <span v-if="row.type === 'malt'">{{ row.potential_yield }}%</span>
          <span v-else-if="row.type === 'hop'" :class="{ 'aa-decayed': isAADecayed(row) }">
            {{ currentAA(row)?.toFixed(1) }}%
          </span>
          <span v-else>—</span>
        </template>
      </el-table-column>
      <el-table-column label="储存信息" min-width="140">
        <template #default="{ row }">
          <span v-if="row.type === 'hop'">
            {{ row.harvest_year || '—' }} · {{ row.storage_temp ? row.storage_temp + '°C' : '—' }}
          </span>
          <span v-else-if="row.type === 'yeast'">
            {{ row.storage_temp ? row.storage_temp + '°C' : '—' }}
          </span>
          <span v-else>—</span>
        </template>
      </el-table-column>
      <el-table-column prop="expiry_date" label="有效期" width="130">
        <template #default="{ row }">{{ formatDate(row.expiry_date) }}</template>
      </el-table-column>
      <el-table-column label="最低库存" width="110" align="right">
        <template #default="{ row }">{{ row.min_stock }} {{ row.unit }}</template>
      </el-table-column>
      <el-table-column label="状态" width="110" align="center">
        <template #default="{ row }">
          <el-tag v-if="isLowStock(row)" type="danger" size="small" effect="dark">
            库存不足
          </el-tag>
          <el-tag v-else type="success" size="small">正常</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="280" fixed="right">
        <template #default="{ row }">
          <el-button v-if="canCreate" link type="success" @click="openStockInDialog(row)">入库</el-button>
          <el-button v-if="canCreate" link type="danger" @click="openStockOutDialog(row)">出库</el-button>
          <el-button v-if="canCreate" link type="info" @click="openCheckDialog(row)">盘点</el-button>
          <el-button v-if="canCreate" link type="warning" @click="openAdjustDialog(row)">调整</el-button>
          <el-button link type="primary" @click="goItemHistory(row)">记录</el-button>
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
        @size-change="fetchItems"
        @current-change="fetchItems"
      />
    </div>

    <el-dialog
      v-model="formDialogVisible"
      :title="editingItem ? '编辑原料' : '新建原料'"
      width="560px"
      @close="resetForm"
    >
      <el-form :model="formData" :rules="formRules" ref="formRef" label-width="120px">
        <el-form-item label="类型" prop="type">
          <el-select v-model="formData.type" style="width: 100%" @change="onTypeChange">
            <el-option label="麦芽" value="malt" />
            <el-option label="酒花" value="hop" />
            <el-option label="酵母" value="yeast" />
            <el-option label="辅料" value="adjunct" />
          </el-select>
        </el-form-item>
        <el-form-item label="名称" prop="name">
          <el-input v-model="formData.name" />
        </el-form-item>
        <el-form-item label="数量" prop="quantity">
          <el-input-number v-model="formData.quantity" :min="0" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="单位" prop="unit">
          <el-input v-model="formData.unit" placeholder="如 kg, g, L" />
        </el-form-item>
        <el-form-item v-if="formData.type === 'malt'" label="出糖率 (%)" prop="potential_yield">
          <el-input-number v-model="formData.potential_yield" :min="0" :max="100" :precision="1" style="width: 100%" />
        </el-form-item>
        <el-form-item v-if="formData.type === 'hop'" label="原始α酸 (%)" prop="default_aa">
          <el-input-number v-model="formData.default_aa" :min="0" :max="30" :precision="1" style="width: 100%" />
        </el-form-item>
        <el-form-item v-if="formData.type === 'hop'" label="收获年份" prop="harvest_year">
          <el-input-number v-model="formData.harvest_year" :min="2000" :max="2100" :precision="0" style="width: 100%" />
        </el-form-item>
        <el-form-item v-if="formData.type === 'hop' || formData.type === 'yeast'" label="储存温度 (°C)" prop="storage_temp">
          <el-input-number v-model="formData.storage_temp" :precision="1" style="width: 100%" />
        </el-form-item>
        <el-form-item v-if="formData.type === 'hop'" label="开封日期" prop="opened_date">
          <el-date-picker v-model="formData.opened_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="有效期" prop="expiry_date">
          <el-date-picker v-model="formData.expiry_date" type="date" value-format="YYYY-MM-DD" style="width: 100%" />
        </el-form-item>
        <el-form-item label="最低库存" prop="min_stock">
          <el-input-number v-model="formData.min_stock" :min="0" :precision="2" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formDialogVisible = false">取消</el-button>
        <el-button type="primary" min-height="44px" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="stockInDialogVisible" title="入库" width="480px">
      <el-form :model="stockInData" :rules="stockOpRules" ref="stockInFormRef" label-width="100px">
        <el-form-item label="原料">
          <span>{{ operatingItem?.name }}（当前 {{ operatingItem?.quantity }} {{ operatingItem?.unit }}）</span>
        </el-form-item>
        <el-form-item label="入库数量" prop="quantity">
          <el-input-number v-model="stockInData.quantity" :min="0.01" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="单位成本" prop="unit_cost">
          <el-input-number v-model="stockInData.unit_cost" :min="0" :precision="2" style="width: 100%" placeholder="元" />
        </el-form-item>
        <el-form-item label="经办人" prop="handler">
          <el-input v-model="stockInData.handler" />
        </el-form-item>
        <el-form-item label="原因" prop="reason">
          <el-input v-model="stockInData.reason" placeholder="如：采购入库、退货入库等" />
        </el-form-item>
        <el-form-item label="关联批次">
          <el-input v-model="stockInData.batch_id" placeholder="批次ID（可选）" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="stockInData.notes" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="stockInDialogVisible = false">取消</el-button>
        <el-button type="success" min-height="44px" @click="submitStockIn">确认入库</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="stockOutDialogVisible" title="出库" width="480px">
      <el-form :model="stockOutData" :rules="stockOpRules" ref="stockOutFormRef" label-width="100px">
        <el-form-item label="原料">
          <span>{{ operatingItem?.name }}（当前 {{ operatingItem?.quantity }} {{ operatingItem?.unit }}）</span>
        </el-form-item>
        <el-form-item label="出库数量" prop="quantity">
          <el-input-number v-model="stockOutData.quantity" :min="0.01" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="经办人" prop="handler">
          <el-input v-model="stockOutData.handler" />
        </el-form-item>
        <el-form-item label="原因" prop="reason">
          <el-input v-model="stockOutData.reason" placeholder="如：生产领用、损耗等" />
        </el-form-item>
        <el-form-item label="关联批次">
          <el-input v-model="stockOutData.batch_id" placeholder="批次ID（可选）" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="stockOutData.notes" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="stockOutDialogVisible = false">取消</el-button>
        <el-button type="danger" min-height="44px" @click="submitStockOut">确认出库</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="checkDialogVisible" title="库存盘点" width="480px">
      <el-form :model="checkData" :rules="checkRules" ref="checkFormRef" label-width="100px">
        <el-form-item label="原料">
          <span>{{ operatingItem?.name }}</span>
        </el-form-item>
        <el-form-item label="系统数量">
          <span>{{ operatingItem?.quantity }} {{ operatingItem?.unit }}</span>
        </el-form-item>
        <el-form-item label="实际数量" prop="actual_quantity">
          <el-input-number v-model="checkData.actual_quantity" :min="0" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="经办人" prop="handler">
          <el-input v-model="checkData.handler" />
        </el-form-item>
        <el-form-item label="盘点原因">
          <el-input v-model="checkData.reason" placeholder="如：月度盘点等" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="checkData.notes" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="checkDialogVisible = false">取消</el-button>
        <el-button type="primary" min-height="44px" @click="submitCheck">确认盘点</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="adjustDialogVisible" title="调整数量" width="480px">
      <el-form :model="adjustData" :rules="adjustRules" ref="adjustFormRef" label-width="100px">
        <el-form-item label="当前数量">
          <span>{{ adjustingItem?.quantity }} {{ adjustingItem?.unit }}</span>
        </el-form-item>
        <el-form-item label="调整方式">
          <el-radio-group v-model="adjustData.mode">
            <el-radio value="set">设为</el-radio>
            <el-radio value="add">增加</el-radio>
            <el-radio value="sub">减少</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="数量" prop="amount">
          <el-input-number v-model="adjustData.amount" :min="0" :precision="2" style="width: 100%" />
        </el-form-item>
        <el-form-item label="经办人" prop="handler">
          <el-input v-model="adjustData.handler" />
        </el-form-item>
        <el-form-item label="调整原因" prop="reason">
          <el-input v-model="adjustData.reason" />
        </el-form-item>
        <el-form-item label="关联批次">
          <el-input v-model="adjustData.batch_id" placeholder="批次ID（可选）" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="adjustData.notes" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="adjustDialogVisible = false">取消</el-button>
        <el-button type="primary" min-height="44px" @click="submitAdjust">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, List } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { getItems, createItem, updateItem, getStockAlerts, stockIn, stockOut, inventoryCheck, adjustStock } from '@/api/inventory'
import { useUserStore } from '@/store/user'
import { hasPermission, ROLES } from '@/utils/roles'

const router = useRouter()
const userStore = useUserStore()
const canCreate = computed(() => hasPermission(userStore.userRole, ROLES.brewer))

const items = ref([])
const loading = ref(false)
const stockAlerts = ref([])
const activeType = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)

const formDialogVisible = ref(false)
const editingItem = ref(null)
const formRef = ref(null)
const formData = ref({
  type: 'malt',
  name: '',
  quantity: 0,
  unit: 'kg',
  potential_yield: null,
  default_aa: null,
  harvest_year: null,
  storage_temp: null,
  opened_date: null,
  expiry_date: null,
  min_stock: 0,
})

const formRules = {
  type: [{ required: true, message: '请选择类型', trigger: 'change' }],
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  quantity: [{ required: true, message: '请输入数量', trigger: 'blur' }],
  unit: [{ required: true, message: '请输入单位', trigger: 'blur' }],
}

const operatingItem = ref(null)
const stockInDialogVisible = ref(false)
const stockInFormRef = ref(null)
const stockInData = ref({ quantity: 0, unit_cost: 0, handler: '', reason: '', batch_id: '', notes: '' })

const stockOutDialogVisible = ref(false)
const stockOutFormRef = ref(null)
const stockOutData = ref({ quantity: 0, handler: '', reason: '', batch_id: '', notes: '' })

const stockOpRules = {
  quantity: [{ required: true, message: '请输入数量', trigger: 'blur' }],
  handler: [{ required: true, message: '请输入经办人', trigger: 'blur' }],
}

const checkDialogVisible = ref(false)
const checkFormRef = ref(null)
const checkData = ref({ actual_quantity: 0, handler: '', reason: '', notes: '' })
const checkRules = {
  actual_quantity: [{ required: true, message: '请输入实际数量', trigger: 'blur' }],
  handler: [{ required: true, message: '请输入经办人', trigger: 'blur' }],
}

const adjustDialogVisible = ref(false)
const adjustingItem = ref(null)
const adjustFormRef = ref(null)
const adjustData = ref({ mode: 'set', amount: 0, handler: '', reason: '', batch_id: '', notes: '' })
const adjustRules = {
  amount: [{ required: true, message: '请输入数量', trigger: 'blur' }],
  handler: [{ required: true, message: '请输入经办人', trigger: 'blur' }],
}

const typeIcon = (type) => {
  const map = { malt: '🌾', hop: '🌿', yeast: '🧫', adjunct: '🧪' }
  return map[type] || '📦'
}

const formatDate = (val) => val ? dayjs(val).format('YYYY-MM-DD') : '—'

const isLowStock = (row) => row.quantity <= row.min_stock

const currentAA = (row) => {
  if (row.type !== 'hop' || !row.default_aa) return null
  return row.current_aa ?? row.default_aa
}

const isAADecayed = (row) => {
  const aa = currentAA(row)
  if (!aa || !row.default_aa) return false
  return aa < row.default_aa * 0.85
}

const fetchItems = async () => {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize.value }
    if (activeType.value) params.type = activeType.value
    const res = await getItems(params)
    items.value = res.items || res.data || []
    total.value = res.total || items.value.length
  } catch {
    ElMessage.error('获取库存列表失败')
  } finally {
    loading.value = false
  }
}

const fetchAlerts = async () => {
  try {
    const res = await getStockAlerts()
    stockAlerts.value = res.items || res.data || res || []
  } catch {
    stockAlerts.value = []
  }
}

const openCreateDialog = () => {
  editingItem.value = null
  formData.value = {
    type: 'malt',
    name: '',
    quantity: 0,
    unit: 'kg',
    potential_yield: null,
    default_aa: null,
    harvest_year: null,
    storage_temp: null,
    opened_date: null,
    expiry_date: null,
    min_stock: 0,
  }
  formDialogVisible.value = true
}

const openEditDialog = (row) => {
  editingItem.value = row
  formData.value = {
    type: row.type,
    name: row.name,
    quantity: row.quantity,
    unit: row.unit,
    potential_yield: row.potential_yield,
    default_aa: row.default_aa,
    harvest_year: row.harvest_year,
    storage_temp: row.storage_temp,
    opened_date: row.opened_date,
    expiry_date: row.expiry_date,
    min_stock: row.min_stock,
  }
  formDialogVisible.value = true
}

const onTypeChange = () => {
  formData.value.potential_yield = null
  formData.value.default_aa = null
  formData.value.harvest_year = null
  formData.value.storage_temp = null
  formData.value.opened_date = null
}

const resetForm = () => {
  formRef.value?.resetFields()
}

const submitForm = async () => {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  try {
    if (editingItem.value) {
      await updateItem(editingItem.value.id, formData.value)
      ElMessage.success('更新成功')
    } else {
      await createItem(formData.value)
      ElMessage.success('创建成功')
    }
    formDialogVisible.value = false
    fetchItems()
    fetchAlerts()
  } catch {
    ElMessage.error('保存失败')
  }
}

const openStockInDialog = (row) => {
  operatingItem.value = row
  stockInData.value = { quantity: 0, unit_cost: 0, handler: '', reason: '', batch_id: '', notes: '' }
  stockInDialogVisible.value = true
}

const submitStockIn = async () => {
  try {
    await stockInFormRef.value.validate()
  } catch {
    return
  }
  try {
    const payload = {
      quantity: stockInData.value.quantity,
      unit_cost: stockInData.value.unit_cost || null,
      handler: stockInData.value.handler,
      reason: stockInData.value.reason || null,
      batch_id: stockInData.value.batch_id ? Number(stockInData.value.batch_id) : null,
      notes: stockInData.value.notes || null,
    }
    await stockIn(operatingItem.value.id, payload)
    ElMessage.success('入库成功')
    stockInDialogVisible.value = false
    fetchItems()
    fetchAlerts()
  } catch {
    ElMessage.error('入库失败')
  }
}

const openStockOutDialog = (row) => {
  operatingItem.value = row
  stockOutData.value = { quantity: 0, handler: '', reason: '', batch_id: '', notes: '' }
  stockOutDialogVisible.value = true
}

const submitStockOut = async () => {
  try {
    await stockOutFormRef.value.validate()
  } catch {
    return
  }
  try {
    const payload = {
      quantity: stockOutData.value.quantity,
      handler: stockOutData.value.handler,
      reason: stockOutData.value.reason || null,
      batch_id: stockOutData.value.batch_id ? Number(stockOutData.value.batch_id) : null,
      notes: stockOutData.value.notes || null,
    }
    await stockOut(operatingItem.value.id, payload)
    ElMessage.success('出库成功')
    stockOutDialogVisible.value = false
    fetchItems()
    fetchAlerts()
  } catch {
    ElMessage.error('出库失败，可能库存不足')
  }
}

const openCheckDialog = (row) => {
  operatingItem.value = row
  checkData.value = { actual_quantity: row.quantity, handler: '', reason: '', notes: '' }
  checkDialogVisible.value = true
}

const submitCheck = async () => {
  try {
    await checkFormRef.value.validate()
  } catch {
    return
  }
  try {
    const payload = {
      actual_quantity: checkData.value.actual_quantity,
      handler: checkData.value.handler,
      reason: checkData.value.reason || null,
      notes: checkData.value.notes || null,
    }
    await inventoryCheck(operatingItem.value.id, payload)
    ElMessage.success('盘点完成')
    checkDialogVisible.value = false
    fetchItems()
    fetchAlerts()
  } catch {
    ElMessage.error('盘点失败')
  }
}

const openAdjustDialog = (row) => {
  adjustingItem.value = row
  adjustData.value = { mode: 'set', amount: row.quantity, handler: '', reason: '', batch_id: '', notes: '' }
  adjustDialogVisible.value = true
}

const submitAdjust = async () => {
  try {
    await adjustFormRef.value.validate()
  } catch {
    return
  }
  let newQty = adjustData.value.amount
  if (adjustData.value.mode === 'add') newQty = adjustingItem.value.quantity + adjustData.value.amount
  if (adjustData.value.mode === 'sub') newQty = adjustingItem.value.quantity - adjustData.value.amount
  if (newQty < 0) {
    ElMessage.error('数量不能为负')
    return
  }
  try {
    await adjustStock(adjustingItem.value.id, {
      new_quantity: newQty,
      handler: adjustData.value.handler,
      reason: adjustData.value.reason || null,
      batch_id: adjustData.value.batch_id ? Number(adjustData.value.batch_id) : null,
      notes: adjustData.value.notes || null,
    })
    ElMessage.success('调整成功')
    adjustDialogVisible.value = false
    fetchItems()
    fetchAlerts()
  } catch {
    ElMessage.error('调整失败')
  }
}

const goHistory = () => {
  router.push('/inventory/history')
}

const goItemHistory = (row) => {
  router.push({ path: '/inventory/history', query: { item_id: row.id } })
}

onMounted(() => {
  fetchItems()
  fetchAlerts()
})
</script>

<style scoped>
.inventory-list {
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

.header-actions {
  display: flex;
  gap: 10px;
}

.page-header .el-button {
  min-height: 44px;
}

.alert-area {
  margin-bottom: 20px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.stock-alert {
  border-radius: 8px;
}

.type-tabs {
  margin-bottom: 16px;
}

.type-tabs :deep(.el-tabs__item) {
  color: #7a4f2e;
  height: 44px;
  line-height: 44px;
}

.type-tabs :deep(.el-tabs__item.is-active) {
  color: #8b5e3c;
  font-weight: 600;
}

.type-tabs :deep(.el-tabs__active-bar) {
  background-color: #8b5e3c;
}

.inventory-table {
  border-radius: 8px;
  overflow: hidden;
}

.inventory-table :deep(.el-table__header th) {
  background: #f7efe2;
  color: #5d3a1a;
  font-weight: 600;
}

.type-icon {
  font-size: 22px;
}

.low-stock {
  color: #f56c6c;
  font-weight: 600;
}

.aa-decayed {
  color: #e6a23c;
  font-weight: 600;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}
</style>

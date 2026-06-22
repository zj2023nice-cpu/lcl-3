<template>
  <div class="inventory-list">
    <div class="page-header">
      <h2 class="page-title">原料库存</h2>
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
      <el-table-column prop="name" label="名称" min-width="160" />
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
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button
            v-if="canCreate"
            link
            type="primary"
            @click="openEditDialog(row)"
          >
            编辑
          </el-button>
          <el-button
            v-if="canCreate"
            link
            type="warning"
            @click="openAdjustDialog(row)"
          >
            调整数量
          </el-button>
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

    <el-dialog
      v-model="adjustDialogVisible"
      title="调整数量"
      width="400px"
    >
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
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { getItems, createItem, updateItem, getStockAlerts } from '@/api/inventory'
import { useUserStore } from '@/store/user'
import { hasPermission, ROLES } from '@/utils/roles'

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

const adjustDialogVisible = ref(false)
const adjustingItem = ref(null)
const adjustFormRef = ref(null)
const adjustData = ref({ mode: 'set', amount: 0 })
const adjustRules = {
  amount: [{ required: true, message: '请输入数量', trigger: 'blur' }],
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

const openAdjustDialog = (row) => {
  adjustingItem.value = row
  adjustData.value = { mode: 'set', amount: row.quantity }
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
    await updateItem(adjustingItem.value.id, { quantity: newQty })
    ElMessage.success('调整成功')
    adjustDialogVisible.value = false
    fetchItems()
    fetchAlerts()
  } catch {
    ElMessage.error('调整失败')
  }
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

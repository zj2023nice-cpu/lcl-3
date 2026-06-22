<template>
  <div class="batch-detail" v-loading="loading">
    <div class="detail-top">
      <div class="top-left">
        <el-button text @click="router.push('/batches')">
          <el-icon><ArrowLeft /></el-icon>
          返回批次列表
        </el-button>
        <h2 class="batch-title">
          批次 {{ batch.batch_number || '—' }}
          <span class="batch-recipe-name">{{ batch.recipe_name || batch.recipe?.name || '' }}</span>
        </h2>
      </div>
      <div class="top-right">
        <el-dropdown @command="handleStatusChange" trigger="click">
          <el-button type="warning" plain min-height="44px">
            <el-icon><RefreshRight /></el-icon>
            更新状态
            <el-icon class="arrow"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item
                v-for="s in statusOptions"
                :key="s.value"
                :command="s.value"
                :disabled="batch.status === s.value"
              >
                {{ s.label }}
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <el-button type="primary" plain min-height="44px" @click="logFormVisible = true">
          <el-icon><Plus /></el-icon>
          添加日志
        </el-button>
        <el-button type="danger" plain min-height="44px" @click="handleCheckStalled" :loading="checkingStalled">
          <el-icon><Warning /></el-icon>
          检查发酵停滞
        </el-button>
      </div>
    </div>

    <el-descriptions :column="4" border class="summary-desc" size="default">
      <el-descriptions-item label="批次号">
        <span class="desc-highlight">{{ batch.batch_number || '—' }}</span>
      </el-descriptions-item>
      <el-descriptions-item label="配方">
        {{ batch.recipe_name || batch.recipe?.name || '—' }}
      </el-descriptions-item>
      <el-descriptions-item label="状态">
        <el-tag :type="statusTagType(batch.status)" effect="dark" size="small">
          {{ statusLabel(batch.status) }}
        </el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="目标产量">
        {{ batch.target_volume_liters ? batch.target_volume_liters + ' L' : '—' }}
      </el-descriptions-item>
      <el-descriptions-item label="创建时间">
        {{ formatDate(batch.created_at) }}
      </el-descriptions-item>
      <el-descriptions-item label="负责人">
        {{ batch.assigned_to || '—' }}
      </el-descriptions-item>
      <el-descriptions-item label="实际产量">
        {{ batch.actual_volume ? batch.actual_volume + ' L' : '—' }}
      </el-descriptions-item>
      <el-descriptions-item label="完成时间">
        {{ formatDate(batch.completed_at) }}
      </el-descriptions-item>
    </el-descriptions>

    <div v-if="batch.notes || editMode" class="notes-section">
      <div class="notes-header">
        <span class="notes-title">备注信息</span>
        <el-button v-if="!editMode && canEdit" link type="primary" @click="editMode = true">编辑</el-button>
      </div>
      <el-input
        v-if="editMode"
        v-model="editNotes"
        type="textarea"
        :rows="4"
        placeholder="输入备注信息..."
      />
      <div v-else class="notes-content">{{ batch.notes || '暂无备注' }}</div>
      <div v-if="editMode" class="notes-actions">
        <el-button size="small" @click="cancelEditNotes">取消</el-button>
        <el-button size="small" type="primary" :loading="savingNotes" @click="saveNotes">保存</el-button>
      </div>
    </div>

    <div v-if="metrics" class="metrics-section">
      <div class="calc-card metrics-card" :style="{ borderTopColor: '#8b5e3c' }">
        <div class="calc-label">糖化效率</div>
        <div class="calc-value">{{ metrics.mash_efficiency != null ? metrics.mash_efficiency.toFixed(1) : '—' }}</div>
        <div class="calc-unit">%</div>
      </div>
      <div class="calc-card metrics-card" :style="{ borderTopColor: metrics.actual_abv != null && metrics.actual_abv < 5 ? '#67c23a' : metrics.actual_abv != null && metrics.actual_abv <= 8 ? '#e6a23c' : '#f56c6c' }">
        <div class="calc-label">实际酒精度 (ABV)</div>
        <div class="calc-value">{{ metrics.actual_abv != null ? metrics.actual_abv.toFixed(2) : '—' }}</div>
        <div class="calc-unit">%</div>
      </div>
      <div class="calc-card metrics-card" :style="{ borderTopColor: '#a67c52' }">
        <div class="calc-label">实际发酵度</div>
        <div class="calc-value">{{ metrics.actual_attenuation != null ? metrics.actual_attenuation.toFixed(1) : '—' }}</div>
        <div class="calc-unit">%</div>
      </div>
    </div>

    <el-alert
      v-if="stalledInfo?.stalled"
      type="warning"
      :closable="false"
      class="stalled-alert"
      show-icon
    >
      <template #title>
        <span class="alert-title">⚠️ 检测到发酵可能停滞</span>
      </template>
      <div class="alert-detail">{{ stalledInfo.message || '请检查发酵状态，必要时采取措施。' }}</div>
    </el-alert>

    <div class="detail-tabs">
      <el-tabs v-model="activeTab" type="border-card">
        <el-tab-pane label="酿造流程" name="timeline">
          <div class="tab-toolbar">
            <el-button type="primary" min-height="44px" @click="logFormVisible = true">
              <el-icon><Plus /></el-icon>
              记录当前步骤
            </el-button>
          </div>
          <BrewTimeline :logs="brewLogs" :current-stage="currentBrewStage" />
        </el-tab-pane>

        <el-tab-pane label="发酵曲线" name="fermentation">
          <el-alert
            v-if="stalledInfo?.stalled"
            type="warning"
            :closable="false"
            class="stalled-alert-inline"
            show-icon
          >
            <template #title>发酵可能停滞</template>
            <div>{{ stalledInfo.message || '比重在过去 48 小时内无明显下降。' }}</div>
          </el-alert>
          <FermentationChart :data-points="fermentationPoints" />
        </el-tab-pane>

        <el-tab-pane label="品鉴记录" name="tasting">
          <div class="tab-toolbar">
            <el-button type="primary" plain min-height="44px" @click="openTastingDialog">
              <el-icon><Plus /></el-icon>
              新建品鉴
            </el-button>
          </div>
          <div v-if="tastingNotes.length" class="tasting-list">
            <div v-for="note in tastingNotes" :key="note.id" class="tasting-card">
              <div class="tasting-header">
                <div class="tasting-title">
                  <el-icon><Goblet /></el-icon>
                  <span>{{ formatDate(note.created_at) }}</span>
                </div>
                <el-rate :model-value="note.overall" disabled size="small" />
              </div>
              <div v-if="note.appearance || note.aroma || note.flavor || note.mouthfeel" class="tasting-metrics">
                <div v-if="note.appearance" class="tasting-metric">
                  <span class="tasting-metric-label">外观</span>
                  <span class="tasting-metric-value">{{ note.appearance }}/5</span>
                </div>
                <div v-if="note.aroma" class="tasting-metric">
                  <span class="tasting-metric-label">香气</span>
                  <span class="tasting-metric-value">{{ note.aroma }}/5</span>
                </div>
                <div v-if="note.flavor" class="tasting-metric">
                  <span class="tasting-metric-label">风味</span>
                  <span class="tasting-metric-value">{{ note.flavor }}/5</span>
                </div>
                <div v-if="note.mouthfeel" class="tasting-metric">
                  <span class="tasting-metric-label">口感</span>
                  <span class="tasting-metric-value">{{ note.mouthfeel }}/5</span>
                </div>
              </div>
              <div v-if="note.comment" class="tasting-notes">{{ note.comment }}</div>
              <div v-if="note.flavor_tags && note.flavor_tags.length" class="tasting-tags">
                <el-tag v-for="tag in note.flavor_tags" :key="tag" size="small" type="info" effect="plain" style="margin-right: 4px">{{ tag }}</el-tag>
              </div>
              <div class="tasting-taster">品鉴人：{{ note.created_by || '—' }}</div>
            </div>
          </div>
          <el-empty v-else description="暂无品鉴记录" :image-size="80" />
        </el-tab-pane>

        <el-tab-pane label="配方参考" name="recipe">
          <div v-if="batch.recipe || batch.recipe_version" class="recipe-ref">
            <RecipeCalcPanel
              v-if="recipeCalculation"
              :calculation="recipeCalculation"
              class="recipe-calc-ref"
            />
            <el-descriptions :column="2" border size="small" class="recipe-desc">
              <el-descriptions-item label="配方名称">
                {{ batch.recipe?.name || batch.recipe_version?.name || '—' }}
              </el-descriptions-item>
              <el-descriptions-item label="风格">
                {{ batch.recipe?.style || batch.recipe_version?.style || '—' }}
              </el-descriptions-item>
              <el-descriptions-item label="版本">
                {{ batch.recipe_version?.version_number ? 'v' + batch.recipe_version.version_number : '—' }}
              </el-descriptions-item>
              <el-descriptions-item label="目标体积">
                {{ batch.target_volume_liters ? batch.target_volume_liters + ' L' : '—' }}
              </el-descriptions-item>
            </el-descriptions>

            <h4 class="ref-section-title">麦芽配方</h4>
            <el-table :data="recipeVersionData?.malt_bill || []" stripe size="small">
              <el-table-column prop="name" label="麦芽名称" min-width="160" />
              <el-table-column label="用量 (kg)" width="120" align="right">
                <template #default="{ row }">{{ row.weight_kg || row.weight }} kg</template>
              </el-table-column>
            </el-table>

            <h4 class="ref-section-title">酒花计划</h4>
            <el-table :data="recipeVersionData?.hop_schedule || []" stripe size="small">
              <el-table-column prop="name" label="酒花名称" min-width="140" />
              <el-table-column label="用量 (g)" width="100" align="right">
                <template #default="{ row }">{{ row.weight_g || row.weight }} g</template>
              </el-table-column>
              <el-table-column label="时间 (min)" width="110" align="right">
                <template #default="{ row }">{{ row.add_time_minutes || row.time }} min</template>
              </el-table-column>
              <el-table-column label="投放方式" width="120">
                <template #default="{ row }">
                  <el-tag size="small">{{ hopAdditionLabel(row.addition_type) }}</el-tag>
                </template>
              </el-table-column>
            </el-table>

            <h4 class="ref-section-title">酵母</h4>
            <el-descriptions v-if="recipeVersionData?.yeast_selections?.length" :column="2" border size="small">
              <el-descriptions-item label="酵母菌株">{{ recipeVersionData.yeast_selections[0].strain_name || '—' }}</el-descriptions-item>
              <el-descriptions-item label="投放量">{{ recipeVersionData.yeast_selections[0].pitch_rate || '—' }} 百万/ml/°P</el-descriptions-item>
            </el-descriptions>
            <el-empty v-else description="暂无酵母数据" :image-size="50" />
          </div>
          <el-empty v-else description="暂无配方数据" :image-size="80" />
        </el-tab-pane>
      </el-tabs>
    </div>

    <LogEntryForm
      v-model="logFormVisible"
      :batch-id="Number(batchId)"
      @submitted="handleLogSubmitted"
    />

    <el-dialog
      v-model="tastingDialogVisible"
      title="新建品鉴记录"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form ref="tastingFormRef" :model="tastingForm" :rules="tastingRules" label-width="80px">
        <el-form-item label="总体评分" prop="overall">
          <el-rate v-model="tastingForm.overall" show-text />
        </el-form-item>
        <el-form-item label="外观" prop="appearance">
          <el-rate v-model="tastingForm.appearance" :max="5" />
        </el-form-item>
        <el-form-item label="香气" prop="aroma">
          <el-rate v-model="tastingForm.aroma" :max="5" />
        </el-form-item>
        <el-form-item label="风味" prop="flavor">
          <el-rate v-model="tastingForm.flavor" :max="5" />
        </el-form-item>
        <el-form-item label="口感" prop="mouthfeel">
          <el-rate v-model="tastingForm.mouthfeel" :max="5" />
        </el-form-item>
        <el-form-item label="品鉴笔记" prop="comment">
          <el-input v-model="tastingForm.comment" type="textarea" :rows="4" placeholder="记录您的品鉴感受..." />
        </el-form-item>
        <el-form-item label="风味标签">
          <el-select v-model="tastingForm.flavor_tags" multiple filterable allow-create default-first-option placeholder="选择或输入标签" style="width: 100%">
            <el-option v-for="tag in ['柑橘','松脂','焦糖','咖啡','香蕉','丁香','芒果','葡萄柚','柠檬','橙子','桃子','巧克力','香草','蜂蜜','烟熏']" :key="tag" :label="tag" :value="tag" />
          </el-select>
        </el-form-item>
        <el-form-item label="品鉴时间">
          <el-date-picker v-model="tastingForm.tasted_at" type="datetime" placeholder="选择品鉴时间" value-format="YYYY-MM-DD HH:mm:ss" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="tastingDialogVisible = false" min-height="44px">取消</el-button>
        <el-button type="primary" :loading="tastingSubmitting" @click="handleSubmitTasting" min-height="44px">
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, reactive, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import {
  getBatch,
  updateBatch,
  getFermentationCurve,
  getBatchMetrics,
  checkStalled,
} from '@/api/batch'
import { getBatchTastingNotes, createTastingNote } from '@/api/tasting'
import BrewTimeline from '@/components/batch/BrewTimeline.vue'
import FermentationChart from '@/components/batch/FermentationChart.vue'
import LogEntryForm from '@/components/batch/LogEntryForm.vue'
import RecipeCalcPanel from '@/components/recipe/RecipeCalcPanel.vue'
import { useUserStore } from '@/store/user'
import { hasPermission, ROLES } from '@/utils/roles'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const batchId = computed(() => route.params.id)
const loading = ref(false)
const checkingStalled = ref(false)
const batch = ref({})
const brewLogs = ref([])
const tastingNotes = ref([])
const metrics = ref(null)
const fermentationPoints = ref([])
const activeTab = ref('timeline')
const logFormVisible = ref(false)
const stalledInfo = ref(null)
const recipeVersionData = ref(null)
const recipeCalculation = ref(null)

const editMode = ref(false)
const editNotes = ref('')
const savingNotes = ref(false)
const canEdit = computed(() => hasPermission(userStore.userRole, ROLES.brewer))

const tastingDialogVisible = ref(false)
const tastingSubmitting = ref(false)
const tastingFormRef = ref(null)
const tastingForm = reactive({
  overall: 0,
  appearance: 0,
  aroma: 0,
  flavor: 0,
  mouthfeel: 0,
  comment: '',
  flavor_tags: [],
  tasted_at: dayjs().format('YYYY-MM-DD HH:mm:ss'),
})

const tastingRules = {
  overall: [{ required: true, message: '请给出总体评分', trigger: 'change' }],
}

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

const STATUS_TO_STAGE = {
  planned: 'mash',
  mashing: 'mash',
  boiling: 'boil',
  fermenting: 'primary',
  conditioning: 'dry_hop',
  packaging: 'package',
  completed: 'package',
  archived: 'package',
}

const statusTagType = (status) => STATUS_MAP[status]?.tag || 'info'
const statusLabel = (status) => STATUS_MAP[status]?.label || status || '—'
const formatDate = (val) => val ? dayjs(val).format('YYYY-MM-DD HH:mm') : '—'

const currentBrewStage = computed(() => STATUS_TO_STAGE[batch.value.status] || '')

const hopAdditionLabel = (type) => {
  const map = {
    boil: '煮沸投放',
    whirlpool: '回旋投放',
    dry_hop: '干投',
    first_wort: '头道麦汁投放',
    mash: '糖化投放',
  }
  return map[type] || type || '—'
}

const fetchBatch = async () => {
  loading.value = true
  try {
    const res = await getBatch(batchId.value)
    batch.value = res
    brewLogs.value = res.brew_logs || res.logs || []
    tastingNotes.value = res.tasting_notes || []
    recipeVersionData.value = res.recipe_version || null
    recipeCalculation.value = res.recipe_version?.calculation || null
  } catch {
    ElMessage.error('获取批次详情失败')
  } finally {
    loading.value = false
  }
}

const fetchMetrics = async () => {
  try {
    const res = await getBatchMetrics(batchId.value)
    metrics.value = res
  } catch {
  }
}

const fetchFermentationCurve = async () => {
  try {
    const res = await getFermentationCurve(batchId.value)
    fermentationPoints.value = res.data_points || res.data || res || []
  } catch {
    fermentationPoints.value = []
  }
}

const fetchTastingNotes = async () => {
  try {
    const res = await getBatchTastingNotes(batchId.value)
    tastingNotes.value = res.items || res.data || res || []
  } catch {
  }
}

const handleStatusChange = async (newStatus) => {
  try {
    const res = await updateBatch(batchId.value, { status: newStatus })
    batch.value = { ...batch.value, ...res }
    ElMessage.success(`状态已更新为「${statusLabel(newStatus)}」`)
  } catch {
    ElMessage.error('状态更新失败')
  }
}

const handleCheckStalled = async () => {
  checkingStalled.value = true
  try {
    const res = await checkStalled(batchId.value)
    stalledInfo.value = res
    if (res.stalled) {
      ElMessage.warning(res.message || '检测到发酵可能停滞')
    } else {
      ElMessage.success('发酵状态正常')
    }
  } catch {
    ElMessage.error('检查失败')
  } finally {
    checkingStalled.value = false
  }
}

const handleLogSubmitted = async () => {
  await Promise.all([fetchBatch(), fetchMetrics(), fetchFermentationCurve()])
}

const openTastingDialog = () => {
  tastingForm.overall = 0
  tastingForm.appearance = 0
  tastingForm.aroma = 0
  tastingForm.flavor = 0
  tastingForm.mouthfeel = 0
  tastingForm.comment = ''
  tastingForm.flavor_tags = []
  tastingForm.tasted_at = dayjs().format('YYYY-MM-DD HH:mm:ss')
  tastingDialogVisible.value = true
}

const handleSubmitTasting = async () => {
  const valid = await tastingFormRef.value.validate().catch(() => false)
  if (!valid) return

  tastingSubmitting.value = true
  try {
    await createTastingNote({
      batch_id: Number(batchId.value),
      ...tastingForm,
    })
    ElMessage.success('品鉴记录已保存')
    tastingDialogVisible.value = false
    await fetchTastingNotes()
  } catch {
    ElMessage.error('保存失败')
  } finally {
    tastingSubmitting.value = false
  }
}

const saveNotes = async () => {
  savingNotes.value = true
  try {
    const res = await updateBatch(batchId.value, { notes: editNotes.value })
    batch.value = { ...batch.value, ...res }
    editMode.value = false
    ElMessage.success('备注已保存')
  } catch {
    ElMessage.error('保存失败')
  } finally {
    savingNotes.value = false
  }
}

const cancelEditNotes = () => {
  editMode.value = false
  editNotes.value = batch.value.notes || ''
}

watch(editMode, (val) => {
  if (val) {
    editNotes.value = batch.value.notes || ''
  }
})

onMounted(async () => {
  await fetchBatch()
  await Promise.all([fetchMetrics(), fetchFermentationCurve(), fetchTastingNotes()])
  if (route.query.edit === '1') {
    editMode.value = true
  }
})
</script>

<style scoped>
.batch-detail {
  padding: 0;
}

.detail-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 12px;
}

.top-left {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.batch-title {
  font-size: 22px;
  font-weight: 700;
  color: #5d3a1a;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 12px;
}

.batch-recipe-name {
  font-size: 15px;
  font-weight: 500;
  color: #a67c52;
}

.top-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.top-right .arrow {
  margin-left: 4px;
  font-size: 12px;
}

.summary-desc {
  margin-bottom: 20px;
  background: #fff;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
}

.summary-desc :deep(.el-descriptions__label) {
  background: #f7efe2;
  color: #7a4f2e;
  font-weight: 500;
}

.summary-desc :deep(.el-descriptions__body .el-descriptions__table .el-descriptions__cell) {
  padding: 12px 16px;
}

.desc-highlight {
  font-weight: 700;
  color: #5d3a1a;
  font-family: monospace;
  font-size: 15px;
}

.metrics-section {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 16px;
  margin-bottom: 20px;
}

.metrics-card {
  background: #fff;
  border-radius: 12px;
  padding: 16px 20px;
  border-top: 3px solid #d4b48a;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
}

.metrics-card .calc-label {
  font-size: 13px;
  color: #a67c52;
  margin-bottom: 8px;
  font-weight: 500;
}

.metrics-card .calc-value {
  font-size: 28px;
  font-weight: 700;
  color: #5d3a1a;
  margin-bottom: 2px;
}

.metrics-card .calc-unit {
  font-size: 13px;
  color: #c49a6c;
}

.stalled-alert {
  margin-bottom: 20px;
  border-radius: 10px;
}

.stalled-alert-inline {
  margin-bottom: 16px;
  border-radius: 8px;
}

.alert-title {
  font-weight: 600;
  font-size: 14px;
}

.alert-detail {
  font-size: 13px;
  margin-top: 4px;
  color: #5d3a1a;
}

.detail-tabs {
  margin-top: 20px;
}

.detail-tabs :deep(.el-tabs--border-card) {
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
}

.detail-tabs :deep(.el-tabs__header) {
  background: #f7efe2;
  margin: 0;
}

.detail-tabs :deep(.el-tabs__item.is-active) {
  color: #5d3a1a;
  font-weight: 600;
}

.detail-tabs :deep(.el-tabs__content) {
  padding: 20px;
}

.tab-toolbar {
  margin-bottom: 16px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.tasting-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.tasting-card {
  background: #fff;
  border-radius: 10px;
  padding: 16px 20px;
  border: 1px solid #f0dfc8;
  transition: all 0.2s ease;
}

.tasting-card:hover {
  box-shadow: 0 4px 12px rgba(93, 58, 26, 0.1);
  transform: translateY(-1px);
}

.tasting-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.tasting-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: #5d3a1a;
  font-size: 14px;
}

.tasting-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(90px, 1fr));
  gap: 10px;
  margin-bottom: 10px;
}

.tasting-metric {
  background: #f7efe2;
  border-radius: 6px;
  padding: 8px 10px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.tasting-metric-label {
  font-size: 11px;
  color: #a67c52;
}

.tasting-metric-value {
  font-size: 15px;
  font-weight: 700;
  color: #5d3a1a;
}

.tasting-notes {
  font-size: 13px;
  color: #5d3a1a;
  line-height: 1.6;
  margin-bottom: 8px;
  white-space: pre-wrap;
}

.tasting-taster {
  font-size: 12px;
  color: #a67c52;
}

.recipe-ref {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.recipe-calc-ref {
  margin-bottom: 4px;
}

.recipe-desc {
  background: #fff;
  border-radius: 10px;
  overflow: hidden;
}

.recipe-desc :deep(.el-descriptions__label) {
  background: #f7efe2;
  color: #7a4f2e;
  font-weight: 500;
}

.ref-section-title {
  font-size: 15px;
  font-weight: 600;
  color: #5d3a1a;
  margin: 8px 0 10px;
}

:deep(.el-table--striped .el-table__body tr.el-table__row--striped td.el-table__cell) {
  background: #faf3e7;
}

.notes-section {
  background: #fff;
  border-radius: 12px;
  padding: 16px 20px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
}

.notes-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.notes-title {
  font-size: 15px;
  font-weight: 600;
  color: #5d3a1a;
}

.notes-content {
  font-size: 14px;
  color: #5d3a1a;
  line-height: 1.6;
  white-space: pre-wrap;
  background: #faf3e7;
  padding: 12px 16px;
  border-radius: 8px;
}

.notes-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  margin-top: 12px;
}
</style>

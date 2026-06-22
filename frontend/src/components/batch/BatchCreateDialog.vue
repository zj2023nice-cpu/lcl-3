<template>
  <el-dialog
    v-model="visible"
    title="创建酿造批次"
    width="900px"
    :close-on-click-modal="false"
    @close="handleClose"
  >
    <el-tabs v-model="activeTab" class="batch-tabs">
      <el-tab-pane label="基本信息" name="basic">
        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-width="100px"
          class="batch-form"
        >
          <el-form-item label="选择配方" prop="recipe_version_id">
            <el-select
              v-model="form.recipe_version_id"
              placeholder="请选择配方"
              filterable
              class="full-width"
              @change="handleRecipeChange"
            >
              <el-option-group
                v-for="recipe in recipes"
                :key="recipe.id"
                :label="recipe.name"
              >
                <el-option
                  v-for="v in recipe.versions || []"
                  :key="v.id"
                  :label="`${recipe.name} - v${v.version_number}`"
                  :value="v.id"
                >
                  <span style="float: left">{{ recipe.name }}</span>
                  <span style="float: right; color: #a67c52; font-size: 13px">
                    v{{ v.version_number }} · {{ v.target_volume_liters }}L
                  </span>
                </el-option>
              </el-option-group>
            </el-select>
          </el-form-item>

          <el-form-item label="选择设备" prop="equipment_id">
            <el-select
              v-model="form.equipment_id"
              placeholder="选择设备（可选，将自动推荐）"
              clearable
              filterable
              class="full-width"
              @change="handleEquipmentChange"
            >
              <el-option
                v-for="eq in equipmentList"
                :key="eq.id"
                :label="`${eq.name} (${eq.capacity_liters}L) - ${getEquipmentTypeName(eq.type)}`"
                :value="eq.id"
                :disabled="eq.status !== 'available'"
              >
                <span style="float: left">
                  {{ eq.name }}
                  <el-tag v-if="eq.status !== 'available'" type="danger" size="small" style="margin-left: 8px">
                    {{ getEquipmentStatusName(eq.status) }}
                  </el-tag>
                </span>
                <span style="float: right; color: #a67c52; font-size: 13px">
                  {{ eq.capacity_liters }}L · {{ getEquipmentTypeName(eq.type) }}
                </span>
              </el-option>
            </el-select>
          </el-form-item>

          <el-form-item label="目标产量" prop="target_volume_liters">
            <el-input-number
              v-model="form.target_volume_liters"
              :min="1"
              :max="10000"
              :step="5"
              controls-position="right"
              class="full-width"
              @change="handleVolumeChange"
            />
            <span class="form-suffix">升 (L)</span>
          </el-form-item>

          <el-form-item label="计划开始">
            <el-date-picker
              v-model="form.scheduled_start"
              type="datetime"
              placeholder="选择开始时间（可选）"
              class="full-width"
              :default-time="defaultTime"
              :min-date="minDate"
              @change="handleScheduleChange"
            />
          </el-form-item>

          <el-form-item label="负责人">
            <el-select
              v-model="form.assigned_to"
              placeholder="选择负责人（可选）"
              clearable
              filterable
              class="full-width"
            >
              <el-option
                v-for="u in breweryUsers"
                :key="u.id"
                :label="u.username"
                :value="u.id"
              />
            </el-select>
          </el-form-item>

          <el-form-item label="备注">
            <el-input
              v-model="form.notes"
              type="textarea"
              :rows="3"
              placeholder="输入备注信息（可选）"
            />
          </el-form-item>

          <el-alert
            v-if="selectedVersion"
            :closable="false"
            type="info"
            class="version-info"
            show-icon
          >
            <template #title>配方信息</template>
            <div class="version-meta">
              <span>目标体积: <b>{{ selectedVersion.target_volume_liters }}L</b></span>
              <span v-if="selectedVersion.fermentation_days">
                发酵周期: <b>{{ selectedVersion.fermentation_days }}天</b>
              </span>
              <span v-if="selectedVersion.conditioning_days">
                后熟周期: <b>{{ selectedVersion.conditioning_days }}天</b>
              </span>
              <span v-if="selectedVersion.calculation?.estimated_abv">
                预估 ABV: <b>{{ selectedVersion.calculation.estimated_abv.toFixed(2) }}%</b>
              </span>
              <span v-if="selectedVersion.calculation?.estimated_ibu">
                预估 IBU: <b>{{ selectedVersion.calculation.estimated_ibu.toFixed(0) }}</b>
              </span>
            </div>
          </el-alert>
        </el-form>
      </el-tab-pane>

      <el-tab-pane label="排期检查" name="schedule">
        <ScheduleCheckPanel
          ref="scheduleCheckRef"
          :recipe-version-id="form.recipe_version_id"
          :equipment-id="form.equipment_id"
          :target-volume="form.target_volume_liters"
          :scheduled-start="form.scheduled_start"
          :scheduled-end="form.scheduled_end"
          @conflict-detected="handleConflictDetected"
          @alternative-selected="handleAlternativeSelected"
        />
      </el-tab-pane>

      <el-tab-pane label="设备甘特图" name="gantt">
        <GanttChart
          :data="ganttData"
          :highlight-batch-id="null"
          :conflict-task-ids="conflictTaskIds"
        />
      </el-tab-pane>
    </el-tabs>

    <template #footer>
      <div class="dialog-footer">
        <div v-if="selectedSchedule" class="selected-schedule-info">
          <el-tag type="success" size="small">已选择排期</el-tag>
          <span class="schedule-detail">
            {{ selectedSchedule.equipment_name }} · {{ formatDateTime(selectedSchedule.scheduled_start) }}
          </span>
        </div>
        <div class="footer-buttons">
          <el-button min-height="44px" @click="handleClose">取消</el-button>
          <el-button
            type="primary"
            :loading="submitting"
            :disabled="!canSubmit"
            min-height="44px"
            @click="handleSubmit"
          >
            创建批次
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { getRecipes, getVersion } from '@/api/recipe'
import { getUsers } from '@/api/auth'
import { createBatch, getEquipment, getGanttChart } from '@/api/batch'
import ScheduleCheckPanel from './ScheduleCheckPanel.vue'
import GanttChart from './GanttChart.vue'

const props = defineProps({
  modelValue: Boolean,
})

const emit = defineEmits(['update:modelValue', 'created'])

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const activeTab = ref('basic')
const formRef = ref(null)
const scheduleCheckRef = ref(null)
const submitting = ref(false)
const recipes = ref([])
const breweryUsers = ref([])
const equipmentList = ref([])
const selectedVersion = ref(null)
const selectedSchedule = ref(null)
const ganttData = ref({ resources: [], time_start: null, time_end: null })
const conflictTaskIds = ref([])

const defaultTime = new Date(0, 0, 0, 8, 0, 0)
const minDate = new Date()

const form = reactive({
  recipe_version_id: null,
  equipment_id: null,
  target_volume_liters: 50,
  scheduled_start: null,
  scheduled_end: null,
  assigned_to: null,
  notes: '',
})

const rules = {
  recipe_version_id: [{ required: true, message: '请选择配方版本', trigger: 'change' }],
  target_volume_liters: [{ required: true, message: '请输入目标产量', trigger: 'blur' }],
}

const canSubmit = computed(() => {
  return form.recipe_version_id && form.target_volume_liters > 0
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

const getEquipmentStatusName = (status) => {
  const statuses = {
    available: '可用',
    in_use: '使用中',
    maintenance: '维护中',
    cleaning: '清洁中'
  }
  return statuses[status] || status
}

const formatDateTime = (dateStr) => {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const fetchRecipes = async () => {
  try {
    const res = await getRecipes({ include_versions: true })
    recipes.value = res.items || res.data || res || []
  } catch {
    ElMessage.error('获取配方列表失败')
  }
}

const fetchUsers = async () => {
  try {
    const res = await getUsers()
    breweryUsers.value = res.items || res.data || res || []
  } catch {
    breweryUsers.value = []
  }
}

const fetchEquipment = async () => {
  try {
    const res = await getEquipment()
    equipmentList.value = res || []
  } catch {
    equipmentList.value = []
  }
}

const fetchGanttData = async () => {
  try {
    const res = await getGanttChart()
    ganttData.value = res || { resources: [], time_start: null, time_end: null }
  } catch {
    ganttData.value = { resources: [], time_start: null, time_end: null }
  }
}

const handleRecipeChange = async (versionId) => {
  if (!versionId) {
    selectedVersion.value = null
    return
  }
  try {
    for (const r of recipes.value) {
      const v = (r.versions || []).find((x) => x.id === versionId)
      if (v) {
        selectedVersion.value = v
        if (v.target_volume_liters && !form.target_volume_liters) {
          form.target_volume_liters = v.target_volume_liters
        }
        break
      }
    }
  } catch {
    selectedVersion.value = null
  }
}

const handleEquipmentChange = () => {
  selectedSchedule.value = null
}

const handleVolumeChange = () => {
  selectedSchedule.value = null
}

const handleScheduleChange = () => {
  if (form.scheduled_start && selectedVersion.value) {
    const fermentationDays = selectedVersion.value.fermentation_days || 14
    const conditioningDays = selectedVersion.value.conditioning_days || 7
    const totalDays = fermentationDays + conditioningDays
    const endDate = new Date(form.scheduled_start)
    endDate.setDate(endDate.getDate() + totalDays)
    endDate.setHours(endDate.getHours() + 4)
    form.scheduled_end = endDate
  }
  selectedSchedule.value = null
}

const handleConflictDetected = (recommendation) => {
  activeTab.value = 'schedule'
  conflictTaskIds.value = recommendation.conflicts?.map(c => `batch-${c.batch_id}`) || []
}

const handleAlternativeSelected = (alternative) => {
  form.equipment_id = alternative.equipment_id
  form.scheduled_start = new Date(alternative.scheduled_start)
  form.scheduled_end = new Date(alternative.scheduled_end)
  selectedSchedule.value = alternative
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  if (scheduleCheckRef.value) {
    const alt = scheduleCheckRef.value.getSelectedAlternative()
    if (alt) {
      form.equipment_id = alt.equipment_id
      form.scheduled_start = new Date(alt.scheduled_start)
      form.scheduled_end = new Date(alt.scheduled_end)
    }
  }

  submitting.value = true
  try {
    const data = {
      recipe_version_id: form.recipe_version_id,
      target_volume_liters: form.target_volume_liters,
      assigned_to: form.assigned_to || undefined,
      notes: form.notes || undefined,
    }
    if (form.equipment_id) {
      data.equipment_id = form.equipment_id
    }
    if (form.scheduled_start) {
      data.scheduled_start = form.scheduled_start.toISOString()
    }
    if (form.scheduled_end) {
      data.scheduled_end = form.scheduled_end.toISOString()
    }

    const res = await createBatch(data)
    ElMessage.success('批次创建成功')
    emit('created', res)
    handleClose()
  } catch (e) {
    const msg = e?.response?.data?.detail || '创建失败'
    ElMessage.error(typeof msg === 'string' ? msg : '创建失败')
  } finally {
    submitting.value = false
  }
}

const handleClose = () => {
  visible.value = false
  form.recipe_version_id = null
  form.equipment_id = null
  form.target_volume_liters = 50
  form.scheduled_start = null
  form.scheduled_end = null
  form.assigned_to = null
  form.notes = ''
  selectedVersion.value = null
  selectedSchedule.value = null
  conflictTaskIds.value = []
  activeTab.value = 'basic'
  formRef.value?.resetFields()
}

watch(visible, (val) => {
  if (val) {
    fetchRecipes()
    fetchUsers()
    fetchEquipment()
    fetchGanttData()
  }
})

watch(() => activeTab.value, (val) => {
  if (val === 'gantt') {
    fetchGanttData()
  }
})
</script>

<style scoped>
.batch-tabs {
  margin-top: -16px;
}

.batch-form {
  padding-top: 8px;
}

.full-width {
  width: 100%;
}

.form-suffix {
  margin-left: 8px;
  color: #a67c52;
  font-size: 13px;
}

.version-info {
  margin-top: 8px;
  border-radius: 8px;
}

.version-meta {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 13px;
  color: #5d3a1a;
}

.version-meta b {
  color: #7a4f2e;
}

.dialog-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.selected-schedule-info {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  color: #606266;
}

.schedule-detail {
  font-weight: 500;
  color: #303133;
}

.footer-buttons {
  display: flex;
  gap: 10px;
}

:deep(.el-tabs__header) {
  margin: 0 0 16px 0;
}

:deep(.el-tabs__nav-wrap::after) {
  display: none;
}
</style>

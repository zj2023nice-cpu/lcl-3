<template>
  <el-dialog
    v-model="visible"
    title="创建酿造批次"
    width="560px"
    :close-on-click-modal="false"
    @close="handleClose"
  >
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

      <el-form-item label="目标产量" prop="target_volume_liters">
        <el-input-number
          v-model="form.target_volume_liters"
          :min="1"
          :max="10000"
          :step="5"
          controls-position="right"
          class="full-width"
        />
        <span class="form-suffix">升 (L)</span>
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
          <span v-if="selectedVersion.calculation?.estimated_abv">
            预估 ABV: <b>{{ selectedVersion.calculation.estimated_abv.toFixed(2) }}%</b>
          </span>
          <span v-if="selectedVersion.calculation?.estimated_ibu">
            预估 IBU: <b>{{ selectedVersion.calculation.estimated_ibu.toFixed(0) }}</b>
          </span>
        </div>
      </el-alert>
    </el-form>

    <template #footer>
      <el-button min-height="44px" @click="handleClose">取消</el-button>
      <el-button
        type="primary"
        :loading="submitting"
        min-height="44px"
        @click="handleSubmit"
      >
        创建批次
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getRecipes, getVersion } from '@/api/recipe'
import { getUsers } from '@/api/auth'
import { createBatch } from '@/api/batch'

const props = defineProps({
  modelValue: Boolean,
})

const emit = defineEmits(['update:modelValue', 'created'])

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const formRef = ref(null)
const submitting = ref(false)
const recipes = ref([])
const breweryUsers = ref([])
const selectedVersion = ref(null)

const form = reactive({
  recipe_version_id: null,
  target_volume_liters: 50,
  assigned_to: null,
  notes: '',
})

const rules = {
  recipe_version_id: [{ required: true, message: '请选择配方版本', trigger: 'change' }],
  target_volume_liters: [{ required: true, message: '请输入目标产量', trigger: 'blur' }],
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

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const res = await createBatch({
      recipe_version_id: form.recipe_version_id,
      target_volume_liters: form.target_volume_liters,
      assigned_to: form.assigned_to || undefined,
      notes: form.notes || undefined,
    })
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
  form.target_volume_liters = 50
  form.assigned_to = null
  form.notes = ''
  selectedVersion.value = null
  formRef.value?.resetFields()
}

watch(visible, (val) => {
  if (val) {
    fetchRecipes()
    fetchUsers()
  }
})
</script>

<style scoped>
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
</style>

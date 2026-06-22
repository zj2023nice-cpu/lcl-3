<template>
  <el-dialog
    v-model="visible"
    title="记录酿造日志"
    width="480px"
    :close-on-click-modal="false"
    @closed="handleClosed"
  >
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="80px"
    >
      <el-form-item label="阶段" prop="stage">
        <el-select v-model="form.stage" placeholder="选择酿造阶段" style="width: 100%">
          <el-option
            v-for="s in stageOptions"
            :key="s.value"
            :label="s.label"
            :value="s.value"
          />
        </el-select>
      </el-form-item>

      <el-form-item label="温度" prop="temperature">
        <el-input-number
          v-model="form.temperature"
          :min="0"
          :max="120"
          :precision="1"
          :step="0.5"
          placeholder="°C"
          controls-position="right"
          style="width: 100%"
        />
        <span class="unit-suffix">°C</span>
      </el-form-item>

      <el-form-item label="比重" prop="gravity">
        <el-input-number
          v-model="form.gravity"
          :min="1.000"
          :max="1.200"
          :precision="3"
          :step="0.005"
          placeholder="如 1.050"
          controls-position="right"
          style="width: 100%"
        />
        <span class="unit-suffix">SG</span>
      </el-form-item>

      <el-form-item label="pH" prop="ph">
        <el-input-number
          v-model="form.ph"
          :min="2.0"
          :max="8.0"
          :precision="2"
          :step="0.1"
          placeholder="3 - 6"
          controls-position="right"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="备注" prop="notes">
        <el-input
          v-model="form.notes"
          type="textarea"
          :rows="3"
          placeholder="记录该步骤的观察或备注..."
          maxlength="500"
          show-word-limit
        />
      </el-form-item>

      <el-form-item label="照片" prop="photo">
        <el-upload
          v-model:file-list="fileList"
          :auto-upload="false"
          :limit="1"
          accept="image/*"
          list-type="picture-card"
          :on-preview="handlePreview"
          :on-remove="handleRemove"
          :on-change="handleChange"
        >
          <el-icon><Plus /></el-icon>
        </el-upload>
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="visible = false" min-height="44px">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit" min-height="44px">
        保存记录
      </el-button>
    </template>
  </el-dialog>

  <el-dialog v-model="previewVisible" title="图片预览" width="80%">
    <img :src="previewUrl" style="width: 100%; border-radius: 8px" />
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { addBrewLog } from '@/api/batch'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  batchId: {
    type: Number,
    required: true,
  },
})

const emit = defineEmits(['update:modelValue', 'submitted'])

const visible = ref(props.modelValue)
const submitting = ref(false)
const formRef = ref(null)
const fileList = ref([])
const previewVisible = ref(false)
const previewUrl = ref('')

const stageOptions = [
  { value: 'mash', label: '糖化' },
  { value: 'sparge', label: '过滤' },
  { value: 'boil', label: '煮沸' },
  { value: 'whirlpool', label: '漩沉' },
  { value: 'chill', label: '冷却' },
  { value: 'pitch', label: '接种' },
  { value: 'primary', label: '主发酵' },
  { value: 'dry_hop', label: '干投' },
  { value: 'cold_crash', label: '冷沉' },
  { value: 'package', label: '包装' },
]

const form = reactive({
  stage: '',
  temperature: null,
  gravity: null,
  ph: null,
  notes: '',
})

const rules = {
  stage: [{ required: true, message: '请选择酿造阶段', trigger: 'change' }],
  temperature: [{ type: 'number', min: 0, max: 120, message: '温度范围 0-120°C', trigger: 'blur' }],
  gravity: [{ type: 'number', min: 1, max: 1.2, message: '比重范围 1.000-1.200', trigger: 'blur' }],
  ph: [{ type: 'number', min: 2, max: 8, message: 'pH 范围 2-8', trigger: 'blur' }],
}

watch(() => props.modelValue, (val) => {
  visible.value = val
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const handlePreview = (file) => {
  previewUrl.value = file.url
  previewVisible.value = true
}

const handleRemove = () => {
  form.photo = null
}

const handleChange = (file) => {
  form.photo = file.raw || null
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  submitting.value = true
  try {
    const payload = {
      stage: form.stage,
      temperature: form.temperature,
      gravity: form.gravity,
      ph: form.ph,
      notes: form.notes || undefined,
    }

    const res = await addBrewLog(props.batchId, payload)
    ElMessage.success('日志记录成功')
    emit('submitted', res)
    visible.value = false
  } catch {
    ElMessage.error('记录失败，请重试')
  } finally {
    submitting.value = false
  }
}

const handleClosed = () => {
  formRef.value?.resetFields()
  form.temperature = null
  form.gravity = null
  form.ph = null
  fileList.value = []
}
</script>

<style scoped>
:deep(.el-form-item) {
  margin-bottom: 18px;
}

:deep(.el-input-number) {
  width: 100%;
}

:deep(.el-upload--picture-card) {
  width: 88px;
  height: 88px;
  line-height: 88px;
}

.unit-suffix {
  margin-left: 8px;
  color: #a67c52;
  font-size: 13px;
}
</style>

<template>
  <el-dialog
    v-model="visible"
    title="记录酿造日志"
    width="720px"
    :close-on-click-modal="false"
    @closed="handleClosed"
    destroy-on-close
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

      <el-row :gutter="16">
        <el-col :span="8">
          <el-form-item label="温度" prop="temperature">
            <el-input-number
              v-model="form.temperature"
              :min="0"
              :max="120"
              :precision="1"
              :step="0.5"
              :controls="false"
              placeholder="°C"
              style="width: 100%"
            />
            <div class="hint-text">可从照片自动识别</div>
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="比重" prop="gravity">
            <el-input-number
              v-model="form.gravity"
              :min="1.000"
              :max="1.200"
              :precision="3"
              :step="0.005"
              :controls="false"
              placeholder="1.050"
              style="width: 100%"
            />
            <div class="hint-text">可从照片自动识别</div>
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="pH" prop="ph">
            <el-input-number
              v-model="form.ph"
              :min="2.0"
              :max="8.0"
              :precision="2"
              :step="0.1"
              :controls="false"
              placeholder="3 - 6"
              style="width: 100%"
            />
            <div class="hint-text">可从照片自动识别</div>
          </el-form-item>
        </el-col>
      </el-row>

      <el-form-item label="备注" prop="notes">
        <el-input
          v-model="form.notes"
          type="textarea"
          :rows="2"
          placeholder="记录该步骤的观察或备注..."
          maxlength="500"
          show-word-limit
        />
      </el-form-item>

      <el-form-item label="照片">
        <div class="photo-section">
          <div class="photo-toolbar">
            <el-upload
              ref="uploadRef"
              :auto-upload="false"
              :show-file-list="false"
              multiple
              accept="image/jpeg,image/png"
              :on-change="handleFileSelect"
            >
              <el-button type="primary" size="small">
                <el-icon><Plus /></el-icon>
                上传照片
              </el-button>
            </el-upload>
            <el-checkbox v-model="options.compress" size="small" class="opt-checkbox">
              压缩图片
            </el-checkbox>
            <el-checkbox v-model="options.watermark" size="small" class="opt-checkbox">
              添加水印
            </el-checkbox>
            <el-button
              size="small"
              type="success"
              plain
              :disabled="!hasPendingPhotos"
              :loading="ocrRunning"
              @click="runOcrAll"
            >
              <el-icon><Search /></el-icon>
              识别全部
            </el-button>
            <el-button
              v-if="selectedPhotos.length > 0"
              size="small"
              type="danger"
              plain
              @click="handleBulkDelete"
            >
              <el-icon><Delete /></el-icon>
              删除选中 ({{ selectedPhotos.length }})
            </el-button>
            <el-button
              v-if="photos.length > 0"
              size="small"
              plain
              @click="toggleSelectAll"
            >
              {{ isAllSelected ? '取消全选' : '全选' }}
            </el-button>
          </div>

          <div v-if="photos.length === 0" class="photo-empty">
            <el-empty description="点击上方按钮上传比重计照片，系统将自动识别读数" :image-size="60" />
          </div>

          <div v-else class="photo-grid">
            <div
              v-for="(photo, index) in sortedPhotos"
              :key="photo.id || photo.tmpId"
              class="photo-card"
              :class="{ selected: isPhotoSelected(photo) }"
            >
              <div class="photo-checkbox" @click.stop="togglePhotoSelect(photo)">
                <el-checkbox :model-value="isPhotoSelected(photo)" size="small" />
              </div>
              <div class="photo-preview" @click="handlePreviewPhoto(photo)">
                <img
                  :src="photo.thumbnail_path || photo.file_path || photo.previewUrl"
                  :alt="photo.original_filename"
                  class="photo-img"
                />
                <div v-if="photo.uploading" class="photo-loading">
                  <el-icon class="is-loading" :size="28"><Loading /></el-icon>
                  <div class="loading-text">上传中...</div>
                </div>
              </div>
              <div class="photo-meta">
                <div class="photo-name" :title="photo.original_filename">
                  {{ photo.original_filename?.slice(0, 18) }}{{ photo.original_filename?.length > 18 ? '...' : '' }}
                </div>
                <div class="photo-time">
                  {{ formatPhotoTime(photo.taken_at || photo.created_at) }}
                </div>
                <div class="photo-status">
                  <el-tag
                    v-if="photo.ocr_status === 'success'"
                    type="success"
                    size="small"
                    effect="light"
                  >
                    <el-icon><CircleCheck /></el-icon>
                    识别成功
                  </el-tag>
                  <el-tag
                    v-else-if="photo.ocr_status === 'corrected'"
                    type="warning"
                    size="small"
                    effect="light"
                  >
                    <el-icon><Edit /></el-icon>
                    已校对
                  </el-tag>
                  <el-tag
                    v-else-if="photo.ocr_status === 'processing'"
                    type="info"
                    size="small"
                    effect="light"
                  >
                    <el-icon class="is-loading"><Loading /></el-icon>
                    识别中
                  </el-tag>
                  <el-tag
                    v-else-if="photo.ocr_status === 'failed'"
                    type="danger"
                    size="small"
                    effect="light"
                  >
                    <el-icon><CircleClose /></el-icon>
                    识别失败
                  </el-tag>
                  <el-tag
                    v-else
                    type="info"
                    size="small"
                    effect="plain"
                  >
                    待识别
                  </el-tag>
                </div>
              </div>

              <div class="photo-reading" v-if="getLatestReading(photo)">
                <div class="reading-row">
                  <span class="reading-label">SG:</span>
                  <span class="reading-value gravity">
                    {{ getLatestReading(photo).extracted_gravity?.toFixed(3) || '—' }}
                  </span>
                </div>
                <div class="reading-row">
                  <span class="reading-label">T:</span>
                  <span class="reading-value temp">
                    {{ getLatestReading(photo).extracted_temperature?.toFixed(1) || '—' }}°C
                  </span>
                </div>
                <div class="reading-row" v-if="getLatestReading(photo).extracted_ph">
                  <span class="reading-label">pH:</span>
                  <span class="reading-value ph">
                    {{ getLatestReading(photo).extracted_ph?.toFixed(2) || '—' }}
                  </span>
                </div>
                <div class="reading-confidence" v-if="getLatestReading(photo).confidence != null && !getLatestReading(photo).is_corrected">
                  置信度: {{ (getLatestReading(photo).confidence * 100).toFixed(0) }}%
                </div>
                <div v-if="getLatestReading(photo).is_corrected" class="reading-corrected">
                  <el-icon><EditPen /></el-icon>
                  人工校对
                </div>
              </div>

              <div class="photo-actions">
                <el-button
                  size="small"
                  text
                  type="primary"
                  :disabled="photo.uploading"
                  @click.stop="handleRunOcr(photo, index)"
                >
                  <el-icon><Search /></el-icon>
                  识别
                </el-button>
                <el-button
                  size="small"
                  text
                  type="warning"
                  :disabled="photo.uploading || !photo.id"
                  @click.stop="openCorrectDialog(photo)"
                >
                  <el-icon><EditPen /></el-icon>
                  校对
                </el-button>
                <el-button
                  size="small"
                  text
                  type="success"
                  :disabled="!getLatestReading(photo) || !getLatestReading(photo).extracted_gravity"
                  @click.stop="applyReading(photo)"
                >
                  <el-icon><Top /></el-icon>
                  填入
                </el-button>
                <el-button
                  size="small"
                  text
                  type="danger"
                  :disabled="photo.uploading"
                  @click.stop="handleRemovePhoto(photo, index)"
                >
                  <el-icon><Delete /></el-icon>
                </el-button>
              </div>
            </div>
          </div>
        </div>
      </el-form-item>
    </el-form>

    <template #footer>
      <div class="upload-summary" v-if="photos.length > 0">
        <span>共 {{ photos.length }} 张照片，已识别成功 {{ successCount }} 张</span>
      </div>
      <el-button @click="visible = false" min-height="44px">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit" min-height="44px">
        保存记录
      </el-button>
    </template>
  </el-dialog>

  <el-dialog
    v-model="previewVisible"
    title="图片预览"
    width="80%"
    align-center
    destroy-on-close
  >
    <img
      :src="previewUrl"
      style="width: 100%; border-radius: 8px; display: block; margin: 0 auto; max-height: 70vh; object-fit: contain"
    />
  </el-dialog>

  <el-dialog
    v-model="correctDialogVisible"
    title="校对识别结果"
    width="480px"
    align-center
    destroy-on-close
  >
    <div class="correct-preview">
      <img
        v-if="correctingPhoto"
        :src="correctingPhoto.file_path || correctingPhoto.thumbnail_path || correctingPhoto.previewUrl"
        class="correct-img"
        @click="handlePreviewPhoto(correctingPhoto)"
      />
    </div>
    <el-form :model="correctForm" label-width="100px" class="correct-form">
      <el-form-item label="原始OCR文本">
        <el-input
          v-model="correctForm.raw_text"
          type="textarea"
          :rows="2"
          readonly
          placeholder="无原始文本"
        />
      </el-form-item>
      <el-form-item label="比重 (SG)">
        <el-input-number
          v-model="correctForm.extracted_gravity"
          :min="1.000"
          :max="1.200"
          :precision="3"
          :step="0.001"
          :controls="false"
          placeholder="1.000 - 1.200"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="温度 (°C)">
        <el-input-number
          v-model="correctForm.extracted_temperature"
          :min="0"
          :max="120"
          :precision="1"
          :step="0.5"
          :controls="false"
          placeholder="0 - 120"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="pH">
        <el-input-number
          v-model="correctForm.extracted_ph"
          :min="2.0"
          :max="8.0"
          :precision="2"
          :step="0.1"
          :controls="false"
          placeholder="2.0 - 8.0"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="校对备注">
        <el-input
          v-model="correctForm.correction_notes"
          type="textarea"
          :rows="2"
          placeholder="说明校对原因（可选）..."
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="correctDialogVisible = false">取消</el-button>
      <el-button type="primary" :loading="correctSaving" @click="handleSaveCorrection">
        保存校对
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, computed, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import {
  addBrewLog,
  uploadPhotos,
  deletePhoto,
  deletePhotosBulk,
  runOcrSinglePhoto,
  runOcrOnPhotos,
  correctGravityReading,
} from '@/api/batch'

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
const uploadRef = ref(null)
const previewVisible = ref(false)
const previewUrl = ref('')
const correctDialogVisible = ref(false)
const correctSaving = ref(false)
const correctingPhoto = ref(null)
const correctForm = reactive({
  raw_text: '',
  extracted_gravity: null,
  extracted_temperature: null,
  extracted_ph: null,
  correction_notes: '',
})
const ocrRunning = ref(false)
const selectedPhotos = ref([])
const options = reactive({
  compress: true,
  watermark: true,
})

let tmpCounter = 0

const photos = ref([])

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

const hasPendingPhotos = computed(() =>
  photos.value.some(p => p.ocr_status !== 'success' && p.ocr_status !== 'corrected' && p.id && !p.uploading)
)

const successCount = computed(() =>
  photos.value.filter(p => p.ocr_status === 'success' || p.ocr_status === 'corrected').length
)

const sortedPhotos = computed(() => {
  return [...photos.value].sort((a, b) => {
    const ta = a.taken_at || a.created_at
    const tb = b.taken_at || b.created_at
    if (!ta && !tb) return 0
    if (!ta) return 1
    if (!tb) return -1
    return new Date(ta) - new Date(tb)
  })
})

const isAllSelected = computed(() => {
  const selectable = photos.value.filter(p => !p.uploading)
  return selectable.length > 0 && selectable.every(p => isPhotoSelected(p))
})

watch(() => props.modelValue, (val) => {
  visible.value = val
})

watch(visible, (val) => {
  emit('update:modelValue', val)
})

const genTmpId = () => `tmp_${Date.now()}_${++tmpCounter}`

const formatPhotoTime = (t) => {
  if (!t) return '未知时间'
  return dayjs(t).format('MM-DD HH:mm')
}

const getLatestReading = (photo) => {
  if (!photo || !photo.gravity_readings || photo.gravity_readings.length === 0) return null
  return photo.gravity_readings[photo.gravity_readings.length - 1]
}

const isPhotoSelected = (photo) => {
  const key = photo.id || photo.tmpId
  return selectedPhotos.value.includes(key)
}

const togglePhotoSelect = (photo) => {
  const key = photo.id || photo.tmpId
  const idx = selectedPhotos.value.indexOf(key)
  if (idx >= 0) {
    selectedPhotos.value.splice(idx, 1)
  } else {
    selectedPhotos.value.push(key)
  }
}

const toggleSelectAll = () => {
  if (isAllSelected.value) {
    selectedPhotos.value = []
  } else {
    selectedPhotos.value = photos.value
      .filter(p => !p.uploading)
      .map(p => p.id || p.tmpId)
  }
}

const handlePreviewPhoto = (photo) => {
  previewUrl.value = photo.file_path || photo.thumbnail_path || photo.previewUrl
  previewVisible.value = true
}

const handleFileSelect = async (uploadFile) => {
  const file = uploadFile.raw
  if (!file) return
  if (!file.type.startsWith('image/')) {
    ElMessage.warning('仅支持图片文件')
    return
  }
  if (file.size > 5 * 1024 * 1024) {
    ElMessage.warning('图片大小不能超过 5MB')
    return
  }
  const tmpId = genTmpId()
  const previewUrl = URL.createObjectURL(file)
  const photoEntry = {
    tmpId,
    id: null,
    original_filename: file.name,
    stored_filename: '',
    file_path: '',
    thumbnail_path: '',
    previewUrl,
    file_size: file.size,
    uploading: true,
    upload_progress: 0,
    ocr_status: 'pending',
    taken_at: null,
    created_at: new Date().toISOString(),
    gravity_readings: [],
    _rawFile: file,
  }
  photos.value.push(photoEntry)
  await nextTick()
  await uploadSinglePhoto(photoEntry, file)
}

const uploadSinglePhoto = async (photoEntry, file) => {
  try {
    const formData = new FormData()
    formData.append('files', file, file.name)
    formData.append('apply_compression', options.compress ? 'true' : 'false')
    formData.append('apply_watermark', options.watermark ? 'true' : 'false')
    const result = await uploadPhotos(props.batchId, formData)
    if (result.photos && result.photos.length > 0) {
      const uploaded = result.photos[0]
      const idx = photos.value.findIndex(p => p.tmpId === photoEntry.tmpId)
      if (idx >= 0) {
        photos.value[idx] = {
          ...photos.value[idx],
          ...uploaded,
          uploading: false,
        }
        if (photoEntry.previewUrl) {
          URL.revokeObjectURL(photoEntry.previewUrl)
        }
      }
      if (result.failed && result.failed.length > 0) {
        ElMessage.warning(`部分照片上传失败: ${result.failed[0].error}`)
      }
    } else {
      throw new Error('上传返回空结果')
    }
  } catch (err) {
    const idx = photos.value.findIndex(p => p.tmpId === photoEntry.tmpId)
    if (idx >= 0) {
      photos.value[idx].uploading = false
      photos.value[idx].upload_error = err?.message || '上传失败'
    }
    ElMessage.error(`照片 ${file.name} 上传失败`)
  }
}

const handleRemovePhoto = async (photo, index) => {
  try {
    await ElMessageBox.confirm(`确定删除照片「${photo.original_filename}」？`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  if (photo.id) {
    try {
      await deletePhoto(props.batchId, photo.id)
    } catch (e) {
    }
  }
  const key = photo.id || photo.tmpId
  const selIdx = selectedPhotos.value.indexOf(key)
  if (selIdx >= 0) selectedPhotos.value.splice(selIdx, 1)
  const idx = photos.value.findIndex(p => (p.id || p.tmpId) === key)
  if (idx >= 0) {
    if (photos.value[idx].previewUrl) URL.revokeObjectURL(photos.value[idx].previewUrl)
    photos.value.splice(idx, 1)
  }
  ElMessage.success('已删除')
}

const handleBulkDelete = async () => {
  if (selectedPhotos.value.length === 0) return
  try {
    await ElMessageBox.confirm(
      `确定删除选中的 ${selectedPhotos.value.length} 张照片？此操作不可恢复。`,
      '批量删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  const toDeleteServer = []
  const toDeleteLocal = []
  for (const key of selectedPhotos.value) {
    const p = photos.value.find(x => (x.id || x.tmpId) === key)
    if (p) {
      if (p.id) toDeleteServer.push(p.id)
      toDeleteLocal.push(key)
    }
  }
  if (toDeleteServer.length > 0) {
    try {
      await deletePhotosBulk(props.batchId, toDeleteServer)
    } catch (e) {
    }
  }
  for (const key of toDeleteLocal) {
    const idx = photos.value.findIndex(p => (p.id || p.tmpId) === key)
    if (idx >= 0) {
      if (photos.value[idx].previewUrl) URL.revokeObjectURL(photos.value[idx].previewUrl)
      photos.value.splice(idx, 1)
    }
  }
  selectedPhotos.value = []
  ElMessage.success('批量删除成功')
}

const handleRunOcr = async (photo, index) => {
  if (!photo.id) {
    ElMessage.warning('请等待照片上传完成')
    return
  }
  const actualIdx = photos.value.findIndex(p => (p.id || p.tmpId) === (photo.id || photo.tmpId))
  if (actualIdx >= 0) {
    photos.value[actualIdx].ocr_status = 'processing'
  }
  try {
    const result = await runOcrSinglePhoto(props.batchId, photo.id)
    if (result.status === 'success' && result.gravity_reading) {
      const pIdx = photos.value.findIndex(p => p.id === photo.id)
      if (pIdx >= 0) {
        photos.value[pIdx].ocr_status = 'success'
        if (!photos.value[pIdx].gravity_readings) photos.value[pIdx].gravity_readings = []
        photos.value[pIdx].gravity_readings.push(result.gravity_reading)
        const reading = result.gravity_reading
        if (!form.gravity && reading.extracted_gravity) {
          form.gravity = reading.extracted_gravity
        }
        if (!form.temperature && reading.extracted_temperature) {
          form.temperature = reading.extracted_temperature
        }
        if (!form.ph && reading.extracted_ph) {
          form.ph = reading.extracted_ph
        }
        ElMessage.success('识别成功，已自动填入最佳读数')
      }
    } else {
      const pIdx = photos.value.findIndex(p => p.id === photo.id)
      if (pIdx >= 0) photos.value[pIdx].ocr_status = 'failed'
      ElMessage.warning(`识别失败: ${result.error || '未知错误'}`)
    }
  } catch (err) {
    const pIdx = photos.value.findIndex(p => p.id === photo.id)
    if (pIdx >= 0) photos.value[pIdx].ocr_status = 'failed'
    ElMessage.error('识别请求失败')
  }
}

const runOcrAll = async () => {
  const pending = photos.value.filter(
    p => p.id && (p.ocr_status !== 'success' && p.ocr_status !== 'corrected') && !p.uploading
  )
  if (pending.length === 0) {
    ElMessage.info('没有待识别的照片')
    return
  }
  ocrRunning.value = true
  const ids = pending.map(p => p.id)
  for (const pid of ids) {
    const idx = photos.value.findIndex(p => p.id === pid)
    if (idx >= 0) photos.value[idx].ocr_status = 'processing'
  }
  try {
    const results = await runOcrOnPhotos(props.batchId, ids)
    let filledCount = 0
    for (const result of results) {
      const idx = photos.value.findIndex(p => p.id === result.photo_id)
      if (idx < 0) continue
      if (result.status === 'success' && result.gravity_reading) {
        photos.value[idx].ocr_status = 'success'
        if (!photos.value[idx].gravity_readings) photos.value[idx].gravity_readings = []
        photos.value[idx].gravity_readings.push(result.gravity_reading)
        const reading = result.gravity_reading
        if (!form.gravity && reading.extracted_gravity) {
          form.gravity = reading.extracted_gravity
          filledCount++
        }
        if (!form.temperature && reading.extracted_temperature) {
          form.temperature = reading.extracted_temperature
        }
        if (!form.ph && reading.extracted_ph) {
          form.ph = reading.extracted_ph
        }
      } else {
        photos.value[idx].ocr_status = 'failed'
      }
    }
    const successNum = results.filter(r => r.status === 'success').length
    ElMessage.success(
      `识别完成：成功 ${successNum}/${results.length} 张${filledCount ? `，已自动填入 ${filledCount} 个读数` : ''}`
    )
  } catch (err) {
    ElMessage.error('批量识别失败')
  } finally {
    ocrRunning.value = false
  }
}

const openCorrectDialog = (photo) => {
  correctingPhoto.value = photo
  const reading = getLatestReading(photo)
  correctForm.raw_text = reading?.raw_text || ''
  correctForm.extracted_gravity = reading?.extracted_gravity || null
  correctForm.extracted_temperature = reading?.extracted_temperature || null
  correctForm.extracted_ph = reading?.extracted_ph || null
  correctForm.correction_notes = ''
  correctDialogVisible.value = true
}

const handleSaveCorrection = async () => {
  if (!correctingPhoto.value?.id) return
  correctSaving.value = true
  try {
    const result = await correctGravityReading(props.batchId, correctingPhoto.value.id, {
      extracted_gravity: correctForm.extracted_gravity,
      extracted_temperature: correctForm.extracted_temperature,
      extracted_ph: correctForm.extracted_ph,
      correction_notes: correctForm.correction_notes || undefined,
    })
    const idx = photos.value.findIndex(p => p.id === correctingPhoto.value.id)
    if (idx >= 0) {
      photos.value[idx].ocr_status = 'corrected'
      if (!photos.value[idx].gravity_readings) photos.value[idx].gravity_readings = []
      const existingIdx = photos.value[idx].gravity_readings.findIndex(r => r.id === result.id)
      if (existingIdx >= 0) {
        photos.value[idx].gravity_readings[existingIdx] = result
      } else {
        photos.value[idx].gravity_readings.push(result)
      }
    }
    ElMessage.success('校对结果已保存')
    correctDialogVisible.value = false
  } catch (err) {
    ElMessage.error('保存校对失败')
  } finally {
    correctSaving.value = false
  }
}

const applyReading = (photo) => {
  const reading = getLatestReading(photo)
  if (!reading) return
  let changed = false
  if (reading.extracted_gravity) {
    form.gravity = reading.extracted_gravity
    changed = true
  }
  if (reading.extracted_temperature) {
    form.temperature = reading.extracted_temperature
    changed = true
  }
  if (reading.extracted_ph) {
    form.ph = reading.extracted_ph
    changed = true
  }
  if (changed) {
    ElMessage.success('已填入识别结果')
  }
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  submitting.value = true
  try {
    const photoIds = photos.value
      .filter(p => p.id)
      .map(p => p.id)
    const payload = {
      stage: form.stage,
      temperature: form.temperature,
      gravity: form.gravity,
      ph: form.ph,
      notes: form.notes || undefined,
      photo_ids: photoIds.length > 0 ? photoIds : undefined,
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
  form.stage = ''
  form.notes = ''
  for (const p of photos.value) {
    if (p.previewUrl) URL.revokeObjectURL(p.previewUrl)
  }
  photos.value = []
  selectedPhotos.value = []
  options.compress = true
  options.watermark = true
}
</script>

<style scoped>
:deep(.el-form-item) {
  margin-bottom: 18px;
}

:deep(.el-input-number) {
  width: 100%;
}

.hint-text {
  font-size: 11px;
  color: #a67c52;
  margin-top: 4px;
  line-height: 1;
}

.photo-section {
  width: 100%;
  background: #faf7f2;
  border: 1px dashed #d4b48a;
  border-radius: 10px;
  padding: 14px;
}

.photo-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}

.opt-checkbox {
  margin-left: 6px;
}

.photo-empty {
  padding: 24px 0;
}

.photo-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 14px;
}

.photo-card {
  background: #fff;
  border: 2px solid transparent;
  border-radius: 10px;
  overflow: hidden;
  transition: all 0.2s;
  position: relative;
  box-shadow: 0 1px 4px rgba(93, 58, 26, 0.08);
}

.photo-card.selected {
  border-color: #8b5e3c;
  box-shadow: 0 2px 8px rgba(139, 94, 60, 0.2);
}

.photo-checkbox {
  position: absolute;
  top: 8px;
  left: 8px;
  z-index: 10;
  background: rgba(255, 255, 255, 0.92);
  padding: 2px 4px;
  border-radius: 4px;
  backdrop-filter: blur(2px);
}

.photo-preview {
  width: 100%;
  aspect-ratio: 4 / 3;
  background: #f0e6d6;
  overflow: hidden;
  position: relative;
  cursor: zoom-in;
}

.photo-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 0.2s;
}

.photo-preview:hover .photo-img {
  transform: scale(1.03);
}

.photo-loading {
  position: absolute;
  inset: 0;
  background: rgba(255, 255, 255, 0.85);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #8b5e3c;
}

.loading-text {
  font-size: 12px;
}

.photo-meta {
  padding: 8px 10px 6px;
}

.photo-name {
  font-size: 12px;
  color: #5d3a1a;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.photo-time {
  font-size: 11px;
  color: #a67c52;
  margin-top: 2px;
}

.photo-status {
  margin-top: 6px;
}

.photo-reading {
  padding: 6px 10px;
  background: #faf3e7;
  border-top: 1px solid #f0dfc8;
}

.reading-row {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  line-height: 1.7;
}

.reading-label {
  color: #a67c52;
  font-weight: 600;
  width: 28px;
  flex-shrink: 0;
}

.reading-value {
  font-weight: 600;
  font-family: monospace;
}

.reading-value.gravity {
  color: #8b5e3c;
}

.reading-value.temp {
  color: #e6a23c;
}

.reading-value.ph {
  color: #409eff;
}

.reading-confidence {
  font-size: 10px;
  color: #a67c52;
  margin-top: 2px;
}

.reading-corrected {
  font-size: 10px;
  color: #e6a23c;
  margin-top: 2px;
  display: flex;
  align-items: center;
  gap: 3px;
  font-weight: 500;
}

.photo-actions {
  display: flex;
  padding: 4px 6px 8px;
  gap: 2px;
  border-top: 1px solid #f0dfc8;
}

.photo-actions :deep(.el-button) {
  flex: 1;
  font-size: 11px;
  padding: 4px 2px;
  margin: 0;
  min-height: auto;
}

.upload-summary {
  margin-right: auto;
  color: #a67c52;
  font-size: 13px;
}

.correct-preview {
  margin-bottom: 16px;
  text-align: center;
}

.correct-img {
  max-width: 100%;
  max-height: 260px;
  border-radius: 8px;
  cursor: zoom-in;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.correct-form {
  margin-top: 12px;
}
</style>

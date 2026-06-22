<template>
  <el-dialog
    v-model="visible"
    title="新建品鉴记录"
    width="600px"
    @close="resetForm"
  >
    <el-form :model="formData" :rules="formRules" ref="formRef" label-width="100px">
      <el-form-item v-if="!batchId" label="选择批次" prop="batch_id">
        <el-select v-model="formData.batch_id" placeholder="请选择批次" style="width: 100%" filterable>
          <el-option
            v-for="b in batchOptions"
            :key="b.id"
            :label="b.batch_number"
            :value="b.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="外观" prop="appearance">
        <el-rate v-model="formData.appearance" :max="5" show-score text-color="#8b5e3c" />
      </el-form-item>
      <el-form-item label="香气" prop="aroma">
        <el-rate v-model="formData.aroma" :max="5" show-score text-color="#8b5e3c" />
      </el-form-item>
      <el-form-item label="风味" prop="flavor">
        <el-rate v-model="formData.flavor" :max="5" show-score text-color="#8b5e3c" />
      </el-form-item>
      <el-form-item label="口感" prop="mouthfeel">
        <el-rate v-model="formData.mouthfeel" :max="5" show-score text-color="#8b5e3c" />
      </el-form-item>
      <el-form-item label="综合" prop="overall">
        <el-rate v-model="formData.overall" :max="5" show-score text-color="#8b5e3c" />
      </el-form-item>
      <el-form-item label="风味标签">
        <el-select
          v-model="formData.flavor_tags"
          multiple
          filterable
          allow-create
          default-first-option
          placeholder="选择或输入风味标签"
          style="width: 100%"
        >
          <el-option
            v-for="tag in flavorTags"
            :key="tag"
            :label="tag"
            :value="tag"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="品鉴笔记">
        <el-input
          v-model="formData.comment"
          type="textarea"
          :rows="4"
          placeholder="描述这款酒的特点..."
        />
      </el-form-item>
      <el-form-item label="品鉴时间" prop="tasted_at">
        <el-date-picker
          v-model="formData.tasted_at"
          type="datetime"
          placeholder="选择品鉴时间"
          value-format="YYYY-MM-DD HH:mm:ss"
          style="width: 100%"
        />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" min-height="44px" @click="submitForm">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import { createTastingNote } from '@/api/tasting'
import { getBatches } from '@/api/batch'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  batchId: {
    type: [String, Number],
    default: null,
  },
})

const emit = defineEmits(['update:modelValue', 'success'])

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

const flavorTags = [
  '柑橘', '松脂', '焦糖', '咖啡', '香蕉', '丁香', '芒果', '葡萄柚',
  '柠檬', '橙子', '桃子', '杏', '苹果', '梨', '菠萝', '百香果',
  '青草', '花香', '香料', '胡椒', '肉桂', '香草', '巧克力', '坚果',
  '面包', '蜂蜜', '烟熏', '霉味', '金属', '其他',
]

const formRef = ref(null)
const formData = ref({
  batch_id: null,
  appearance: 0,
  aroma: 0,
  flavor: 0,
  mouthfeel: 0,
  overall: 0,
  flavor_tags: [],
  comment: '',
  tasted_at: dayjs().format('YYYY-MM-DD HH:mm:ss'),
})

const formRules = {
  batch_id: [{ required: true, message: '请选择批次', trigger: 'change' }],
  appearance: [{ required: true, message: '请评分', trigger: 'change' }],
  aroma: [{ required: true, message: '请评分', trigger: 'change' }],
  flavor: [{ required: true, message: '请评分', trigger: 'change' }],
  mouthfeel: [{ required: true, message: '请评分', trigger: 'change' }],
  overall: [{ required: true, message: '请评分', trigger: 'change' }],
  tasted_at: [{ required: true, message: '请选择品鉴时间', trigger: 'change' }],
}

const batchOptions = ref([])

const fetchBatches = async () => {
  try {
    const res = await getBatches({ page: 1, page_size: 100 })
    batchOptions.value = res.items || res.data || []
  } catch {
    batchOptions.value = []
  }
}

const resetForm = () => {
  formData.value = {
    batch_id: props.batchId,
    appearance: 0,
    aroma: 0,
    flavor: 0,
    mouthfeel: 0,
    overall: 0,
    flavor_tags: [],
    comment: '',
    tasted_at: dayjs().format('YYYY-MM-DD HH:mm:ss'),
  }
  formRef.value?.resetFields()
}

const submitForm = async () => {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  try {
    const payload = { ...formData.value }
    if (props.batchId) payload.batch_id = props.batchId
    await createTastingNote(payload)
    ElMessage.success('品鉴记录创建成功')
    visible.value = false
    emit('success')
    resetForm()
  } catch {
    ElMessage.error('创建失败')
  }
}

watch(visible, (val) => {
  if (val) {
    if (props.batchId) {
      formData.value.batch_id = props.batchId
    } else if (batchOptions.value.length === 0) {
      fetchBatches()
    }
  }
})

onMounted(() => {
  if (props.batchId) {
    formData.value.batch_id = props.batchId
  }
})
</script>

<style scoped>
</style>

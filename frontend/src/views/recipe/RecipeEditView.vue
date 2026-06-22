<template>
  <div class="recipe-edit">
    <div class="edit-header">
      <el-button text @click="router.push('/recipes')">
        <el-icon><ArrowLeft /></el-icon>
        返回配方库
      </el-button>
      <h2 class="edit-title">{{ isEdit ? '编辑配方' : '新建配方' }}</h2>
    </div>

    <div class="edit-body">
      <div class="edit-form-area">
        <el-steps :active="currentStep" finish-status="success" class="edit-steps" align-center>
          <el-step title="基本信息" />
          <el-step title="麦芽配方" />
          <el-step title="酒花计划" />
          <el-step title="酵母选择" />
          <el-step title="水化学" />
        </el-steps>

        <div class="step-content">
          <div v-show="currentStep === 0">
            <el-form :model="form" label-width="100px" label-position="right">
              <el-form-item label="配方名称" required>
                <el-input v-model="form.name" placeholder="请输入配方名称" />
              </el-form-item>
              <el-form-item label="目标产量">
                <el-input-number v-model="form.target_volume" :min="1" :max="10000" :step="1" />
                <span class="unit-label">L</span>
              </el-form-item>
            </el-form>
          </div>

          <div v-show="currentStep === 1">
            <div class="dynamic-header">
              <span class="section-label">麦芽配方</span>
              <el-button type="primary" size="small" @click="addMaltRow">
                <el-icon><Plus /></el-icon>
                添加麦芽
              </el-button>
            </div>
            <el-table :data="form.malt_bill" border size="small" class="edit-table">
              <el-table-column label="麦芽名称" min-width="160">
                <template #default="{ row, $index }">
                  <el-input v-model="row.name" placeholder="麦芽名称" size="small" />
                </template>
              </el-table-column>
              <el-table-column label="用量 (kg)" width="140">
                <template #default="{ row }">
                  <el-input-number v-model="row.weight" :min="0" :step="0.1" size="small" controls-position="right" />
                </template>
              </el-table-column>
              <el-table-column label="潜在出糖率 (%)" width="140">
                <template #default="{ row }">
                  <el-input-number v-model="row.potential_yield" :min="0" :max="100" :step="1" size="small" controls-position="right" />
                </template>
              </el-table-column>
              <el-table-column label="操作" width="70" align="center">
                <template #default="{ $index }">
                  <el-button link type="danger" size="small" @click="removeMaltRow($index)">
                    <el-icon><Delete /></el-icon>
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>

          <div v-show="currentStep === 2">
            <div class="dynamic-header">
              <span class="section-label">酒花计划</span>
              <el-button type="primary" size="small" @click="addHopRow">
                <el-icon><Plus /></el-icon>
                添加酒花
              </el-button>
            </div>
            <el-table :data="form.hop_schedule" border size="small" class="edit-table">
              <el-table-column label="酒花名称" min-width="130">
                <template #default="{ row }">
                  <el-input v-model="row.name" placeholder="酒花名称" size="small" />
                </template>
              </el-table-column>
              <el-table-column label="用量 (g)" width="120">
                <template #default="{ row }">
                  <el-input-number v-model="row.weight" :min="0" :step="1" size="small" controls-position="right" />
                </template>
              </el-table-column>
              <el-table-column label="α-酸 (%)" width="120">
                <template #default="{ row }">
                  <el-input-number v-model="row.alpha_acid" :min="0" :max="30" :step="0.1" :precision="1" size="small" controls-position="right" />
                </template>
              </el-table-column>
              <el-table-column label="时间 (min)" width="120">
                <template #default="{ row }">
                  <el-input-number v-model="row.time" :min="0" :step="5" size="small" controls-position="right" />
                </template>
              </el-table-column>
              <el-table-column label="投放方式" width="130">
                <template #default="{ row }">
                  <el-select v-model="row.addition_type" placeholder="投放方式" size="small">
                    <el-option label="煮沸投放" value="boil" />
                    <el-option label="回旋投放" value="whirlpool" />
                    <el-option label="干投" value="dry_hop" />
                    <el-option label="头道麦汁" value="first_wort" />
                    <el-option label="糖化投放" value="mash" />
                  </el-select>
                </template>
              </el-table-column>
              <el-table-column label="操作" width="70" align="center">
                <template #default="{ $index }">
                  <el-button link type="danger" size="small" @click="removeHopRow($index)">
                    <el-icon><Delete /></el-icon>
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>

          <div v-show="currentStep === 3">
            <el-form :model="form.yeast" label-width="100px" label-position="right">
              <el-form-item label="酵母菌株">
                <el-input v-model="form.yeast.strain_name" placeholder="例如: Wyeast 1056" />
              </el-form-item>
              <el-form-item label="投放率">
                <el-input-number v-model="form.yeast.pitch_rate" :min="0" :step="0.1" :precision="2" controls-position="right" />
                <span class="unit-label">百万/ml/°P</span>
              </el-form-item>
              <el-form-item label="细胞数量">
                <el-input-number v-model="form.yeast.cell_count" :min="0" :step="10" controls-position="right" />
                <span class="unit-label">亿</span>
              </el-form-item>
            </el-form>
          </div>

          <div v-show="currentStep === 4">
            <el-form :model="form.water_profile" label-width="100px" label-position="right">
              <el-form-item label="目标风格">
                <el-select v-model="form.target_style" placeholder="选择目标风格" style="width: 260px">
                  <el-option label="淡色艾尔" value="pale_ale" />
                  <el-option label="IPA" value="ipa" />
                  <el-option label="世涛" value="stout" />
                  <el-option label="皮尔森" value="pilsner" />
                  <el-option label="小麦啤酒" value="wheat" />
                </el-select>
              </el-form-item>
              <el-form-item label="Ca²⁺">
                <el-input-number v-model="form.water_profile.ca" :min="0" :step="5" controls-position="right" />
                <span class="unit-label">ppm</span>
              </el-form-item>
              <el-form-item label="Mg²⁺">
                <el-input-number v-model="form.water_profile.mg" :min="0" :step="5" controls-position="right" />
                <span class="unit-label">ppm</span>
              </el-form-item>
              <el-form-item label="Na⁺">
                <el-input-number v-model="form.water_profile.na" :min="0" :step="5" controls-position="right" />
                <span class="unit-label">ppm</span>
              </el-form-item>
              <el-form-item label="SO₄²⁻">
                <el-input-number v-model="form.water_profile.so4" :min="0" :step="5" controls-position="right" />
                <span class="unit-label">ppm</span>
              </el-form-item>
              <el-form-item label="Cl⁻">
                <el-input-number v-model="form.water_profile.cl" :min="0" :step="5" controls-position="right" />
                <span class="unit-label">ppm</span>
              </el-form-item>
              <el-form-item label="HCO₃⁻">
                <el-input-number v-model="form.water_profile.hco3" :min="0" :step="5" controls-position="right" />
                <span class="unit-label">ppm</span>
              </el-form-item>
            </el-form>
            <div class="water-preview">
              <h4 class="preview-title">水质调整建议</h4>
              <WaterAdjustmentPanel :water-profile="form.water_profile" :target-style="form.target_style" />
            </div>
          </div>
        </div>

        <div class="step-actions">
          <el-button v-if="currentStep > 0" @click="currentStep--">上一步</el-button>
          <el-button v-if="currentStep < 4" type="primary" @click="currentStep++">下一步</el-button>
          <div v-if="currentStep === 4" class="save-actions">
            <el-button @click="handleCancel">取消</el-button>
            <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
          </div>
        </div>
      </div>

      <div class="calc-preview">
        <h4 class="preview-heading">实时计算预览</h4>
        <RecipeCalcPanel :calculation="previewCalc" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getRecipe, getVersion, getVersions, createRecipe, updateRecipe, createVersion, calculateRecipe } from '@/api/recipe'
import RecipeCalcPanel from '@/components/recipe/RecipeCalcPanel.vue'
import WaterAdjustmentPanel from '@/components/recipe/WaterAdjustmentPanel.vue'

const route = useRoute()
const router = useRouter()

const recipeId = computed(() => route.params.id)
const isNewVersion = computed(() => route.query.new_version === '1')
const isEdit = computed(() => !!recipeId.value)

const currentStep = ref(0)
const saving = ref(false)

const form = reactive({
  name: '',
  target_volume: 20,
  malt_bill: [],
  hop_schedule: [],
  yeast: {
    strain_name: '',
    pitch_rate: 0.75,
    cell_count: 0,
  },
  water_profile: {
    ca: 0,
    mg: 0,
    na: 0,
    so4: 0,
    cl: 0,
    hco3: 0,
  },
  target_style: '',
})

const previewCalc = computed(() => {
  const malt = form.malt_bill
  const hops = form.hop_schedule
  const volume = form.target_volume || 20

  let totalGrainPts = 0
  for (const m of malt) {
    const yieldPts = (m.potential_yield || 0) / 100 * 46
    totalGrainPts += yieldPts * (m.weight || 0)
  }
  const og = volume > 0 ? 1 + totalGrainPts / volume / 1000 : 1
  const fg = og > 1 ? og - (og - 1) * 0.75 : 1
  const abv = (og - fg) * 131.25

  let ibu = 0
  for (const h of hops) {
    if (h.addition_type === 'dry_hop') continue
    const utilization = Math.max(0, Math.min(0.3, h.time / 120 * 0.3))
    ibu += (h.weight || 0) * (h.alpha_acid || 0) * utilization * 1000 / (volume * 1.001 - (og - 1) * 0.005)
  }

  let srm = 0
  for (const m of malt) {
    srm += (m.weight || 0) * 3 / (volume || 20)
  }
  srm = Math.min(srm, 40)

  return {
    og: Math.max(1, og),
    fg: Math.max(1, fg),
    abv: Math.max(0, abv),
    ibu: Math.max(0, ibu),
    srm: Math.max(0, srm),
  }
})

const addMaltRow = () => {
  form.malt_bill.push({ name: '', weight: 0, potential_yield: 75 })
}

const removeMaltRow = (index) => {
  form.malt_bill.splice(index, 1)
}

const addHopRow = () => {
  form.hop_schedule.push({ name: '', weight: 0, alpha_acid: 0, time: 60, addition_type: 'boil' })
}

const removeHopRow = (index) => {
  form.hop_schedule.splice(index, 1)
}

const loadRecipeData = async () => {
  if (!recipeId.value) return
  try {
    const res = await getRecipe(recipeId.value)
    form.name = res.name || ''

    const verRes = await getVersions(recipeId.value)
    const vers = verRes.items || verRes.data || verRes || []
    if (vers.length) {
      const latest = vers[vers.length - 1]
      const vData = await getVersion(recipeId.value, latest.id)
      form.target_volume = vData.target_volume_liters || vData.target_volume || 20
      form.malt_bill = (vData.malt_bill || []).map(m => ({
        name: m.name || '',
        weight: m.weight_kg || m.weight || 0,
        potential_yield: m.potential_yield || 75,
      }))
      form.hop_schedule = (vData.hop_schedule || []).map(h => ({
        name: h.name || '',
        weight: h.weight_g || h.weight || 0,
        alpha_acid: h.aa_percent || h.alpha_acid || 0,
        time: h.add_time_minutes || h.time || 60,
        addition_type: h.addition_type || 'boil',
      }))
      if (vData.yeast_selections && vData.yeast_selections.length) {
        const y = vData.yeast_selections[0]
        form.yeast = {
          strain_name: y.strain_name,
          pitch_rate: y.pitch_rate || 0.75,
          cell_count: y.cell_count || 0,
        }
      }
      if (vData.water_profiles && vData.water_profiles.length) {
        const w = vData.water_profiles[0]
        form.water_profile = {
          ca: w.source_ca || 0,
          mg: w.source_mg || 0,
          na: w.source_na || 0,
          so4: w.source_so4 || 0,
          cl: w.source_cl || 0,
          hco3: w.source_hco3 || 0,
        }
        form.target_style = w.target_style || ''
      }
    }
  } catch {
    ElMessage.error('加载配方数据失败')
  }
}

const handleSave = async () => {
  if (!form.name) {
    ElMessage.warning('请输入配方名称')
    currentStep.value = 0
    return
  }

  saving.value = true
  try {
    const versionPayload = {
      name: form.name,
      target_volume_liters: form.target_volume,
      malt_bill: form.malt_bill.map(m => ({
        name: m.name,
        weight_kg: m.weight || m.weight_kg || 0,
        potential_yield: m.potential_yield,
      })),
      hop_schedule: form.hop_schedule.map(h => ({
        name: h.name,
        weight_g: h.weight || h.weight_g || 0,
        aa_percent: h.alpha_acid || h.aa_percent,
        add_time_minutes: h.time || h.add_time_minutes,
        addition_type: h.addition_type || 'boil',
      })),
      yeast: { ...form.yeast },
      water: {
        source_ca: form.water_profile.ca,
        source_mg: form.water_profile.mg,
        source_na: form.water_profile.na,
        source_so4: form.water_profile.so4,
        source_cl: form.water_profile.cl,
        source_hco3: form.water_profile.hco3,
        target_style: form.target_style,
      },
    }

    if (isEdit.value) {
      if (isNewVersion.value) {
        await createVersion(recipeId.value, versionPayload)
        ElMessage.success('新版本已创建')
      } else {
        await updateRecipe(recipeId.value, { name: form.name })
        await createVersion(recipeId.value, versionPayload)
        ElMessage.success('配方已更新')
      }
    } else {
      const res = await createRecipe({ name: form.name })
      await createVersion(res.id, versionPayload)
      ElMessage.success('配方已创建')
      router.replace(`/recipes/${res.id}`)
      return
    }
    router.push(`/recipes/${recipeId.value}`)
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

const handleCancel = () => {
  router.push(isEdit.value ? `/recipes/${recipeId.value}` : '/recipes')
}

onMounted(() => {
  if (isEdit.value) {
    loadRecipeData()
  }
})
</script>

<style scoped>
.recipe-edit {
  padding: 0;
}

.edit-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}

.edit-title {
  font-size: 22px;
  font-weight: 700;
  color: #5d3a1a;
  margin: 0;
}

.edit-body {
  display: flex;
  gap: 24px;
  align-items: flex-start;
}

.edit-form-area {
  flex: 1;
  min-width: 0;
}

.edit-steps {
  margin-bottom: 24px;
}

.edit-steps :deep(.el-step__title) {
  font-size: 13px;
}

.edit-steps :deep(.el-step__head.is-finish) {
  color: #8b5e3c;
  border-color: #8b5e3c;
}

.edit-steps :deep(.el-step__title.is-finish) {
  color: #8b5e3c;
}

.step-content {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
  min-height: 300px;
}

.dynamic-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.section-label {
  font-size: 15px;
  font-weight: 600;
  color: #5d3a1a;
}

.edit-table :deep(.el-table__header th) {
  background: #f7efe2;
  color: #5d3a1a;
  font-weight: 600;
}

.unit-label {
  margin-left: 8px;
  color: #a67c52;
  font-size: 13px;
}

.step-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 20px;
}

.save-actions {
  display: flex;
  gap: 8px;
}

.calc-preview {
  width: 280px;
  flex-shrink: 0;
  position: sticky;
  top: 0;
}

.preview-heading {
  font-size: 14px;
  font-weight: 600;
  color: #5d3a1a;
  margin: 0 0 12px;
}

.water-preview {
  margin-top: 16px;
}

.preview-title {
  font-size: 14px;
  font-weight: 600;
  color: #5d3a1a;
  margin: 0 0 12px;
}
</style>

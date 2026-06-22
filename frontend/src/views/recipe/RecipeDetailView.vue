<template>
  <div class="recipe-detail" v-loading="loading">
    <div class="detail-top">
      <div class="top-left">
        <el-button text @click="router.push('/recipes')">
          <el-icon><ArrowLeft /></el-icon>
          返回配方库
        </el-button>
        <h2 class="recipe-title">{{ recipe.name }}</h2>
      </div>
      <div class="top-right">
        <el-select
          v-model="currentVersionId"
          placeholder="选择版本"
          style="width: 160px"
          @change="handleVersionChange"
        >
          <el-option
            v-for="v in versions"
            :key="v.id"
            :label="`版本 ${v.version_number}`"
            :value="v.id"
          />
        </el-select>
        <el-button v-if="canEdit" type="warning" plain @click="router.push(`/recipes/${recipeId}/edit`)">
          <el-icon><Edit /></el-icon>
          编辑
        </el-button>
        <el-button v-if="canEdit" type="primary" plain @click="handleNewVersion">
          <el-icon><CopyDocument /></el-icon>
          新版本
        </el-button>
        <el-button type="success" plain @click="handleCalculate">
          <el-icon><Cpu /></el-icon>
          计算
        </el-button>
        <el-button v-if="canEdit" type="danger" plain @click="handleDelete">
          <el-icon><Delete /></el-icon>
          删除
        </el-button>
      </div>
    </div>

    <RecipeCalcPanel v-if="calculation" :calculation="calculation" class="calc-section" />

    <div v-if="compareData" class="compare-section">
      <div class="compare-header">
        <h3>版本对比</h3>
        <el-button text @click="compareData = null">关闭对比</el-button>
      </div>
      <div class="compare-grid">
        <div class="compare-col">
          <h4>版本 A</h4>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="目标产量">{{ compareData.version_a?.target_volume_liters || '—' }} L</el-descriptions-item>
            <el-descriptions-item label="麦芽数量">{{ compareData.version_a?.malt_bill?.length || 0 }} 种</el-descriptions-item>
            <el-descriptions-item label="酒花数量">{{ compareData.version_a?.hop_schedule?.length || 0 }} 种</el-descriptions-item>
          </el-descriptions>
        </div>
        <div class="compare-col">
          <h4>版本 B</h4>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="目标产量">{{ compareData.version_b?.target_volume_liters || '—' }} L</el-descriptions-item>
            <el-descriptions-item label="麦芽数量">{{ compareData.version_b?.malt_bill?.length || 0 }} 种</el-descriptions-item>
            <el-descriptions-item label="酒花数量">{{ compareData.version_b?.hop_schedule?.length || 0 }} 种</el-descriptions-item>
          </el-descriptions>
        </div>
      </div>
      <div v-if="compareData.changes && Object.keys(compareData.changes).length" class="compare-changes">
        <h4>变更内容</h4>
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item v-for="(val, key) in compareData.changes" :key="key" :label="key">
            <pre>{{ JSON.stringify(val, null, 2) }}</pre>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </div>

    <div class="detail-body">
      <div class="detail-main">
        <el-tabs v-model="activeTab" type="border-card">
          <el-tab-pane label="麦芽配方" name="malt">
            <el-table :data="versionData?.malt_bill || []" stripe size="small">
              <el-table-column prop="name" label="麦芽名称" min-width="160" />
              <el-table-column label="用量 (kg)" width="120" align="right">
                <template #default="{ row }">{{ row.weight_kg || row.weight }} kg</template>
              </el-table-column>
              <el-table-column prop="potential_yield" label="潜在出糖率" width="120" align="right">
                <template #default="{ row }">{{ row.potential_yield }}%</template>
              </el-table-column>
            </el-table>
          </el-tab-pane>

          <el-tab-pane label="酒花计划" name="hops">
            <el-table :data="versionData?.hop_schedule || []" stripe size="small">
              <el-table-column prop="name" label="酒花名称" min-width="140" />
              <el-table-column label="用量 (g)" width="100" align="right">
                <template #default="{ row }">{{ row.weight_g || row.weight }} g</template>
              </el-table-column>
              <el-table-column label="α-酸 (%)" width="100" align="right">
                <template #default="{ row }">{{ row.aa_percent || row.alpha_acid }}%</template>
              </el-table-column>
              <el-table-column label="时间 (min)" width="110" align="right">
                <template #default="{ row }">{{ row.add_time_minutes || row.time }} min</template>
              </el-table-column>
              <el-table-column prop="addition_type" label="投放方式" width="120">
                <template #default="{ row }">
                  <el-tag size="small">{{ additionTypeLabel(row.addition_type) }}</el-tag>
                </template>
              </el-table-column>
            </el-table>
          </el-tab-pane>

          <el-tab-pane label="酵母" name="yeast">
            <el-descriptions :column="2" border v-if="versionData?.yeast_selections?.length">
              <el-descriptions-item label="酵母菌株">{{ versionData.yeast_selections[0].strain_name || '—' }}</el-descriptions-item>
              <el-descriptions-item label="投放量">{{ versionData.yeast_selections[0].pitch_rate || '—' }} 百万/ml/°P</el-descriptions-item>
              <el-descriptions-item label="细胞数量">{{ versionData.yeast_selections[0].cell_count || '—' }} 亿</el-descriptions-item>
            </el-descriptions>
            <el-empty v-else description="暂无酵母数据" />
          </el-tab-pane>

          <el-tab-pane label="水化学" name="water">
            <WaterAdjustmentPanel
              :water-profile="waterProfileForPanel"
              :target-style="versionData?.water_profiles?.[0]?.target_style || ''"
            />
          </el-tab-pane>
        </el-tabs>
      </div>

      <div class="detail-side">
        <div class="side-compare">
          <h4 class="side-title">版本对比</h4>
          <div class="compare-selects">
            <el-select v-model="compareV1" placeholder="版本1" size="small" style="width: 100%">
              <el-option v-for="v in versions" :key="v.id" :label="`版本 ${v.version_number}`" :value="v.id" />
            </el-select>
            <span class="compare-vs">VS</span>
            <el-select v-model="compareV2" placeholder="版本2" size="small" style="width: 100%">
              <el-option v-for="v in versions" :key="v.id" :label="`版本 ${v.version_number}`" :value="v.id" />
            </el-select>
          </div>
          <el-button type="primary" size="small" plain style="width: 100%; margin-top: 8px" @click="handleCompare">
            对比
          </el-button>
        </div>

        <div class="side-timeline">
          <h4 class="side-title">版本历史</h4>
          <el-timeline v-if="versions.length">
            <el-timeline-item
              v-for="v in versions"
              :key="v.id"
              :timestamp="formatDate(v.created_at)"
              placement="top"
              :type="v.id === currentVersionId ? 'primary' : 'info'"
            >
              <span class="timeline-version" @click="switchVersion(v.id)">
                版本 {{ v.version_number }}
              </span>
              <span v-if="v.created_by" class="timeline-author">{{ v.created_by }}</span>
            </el-timeline-item>
          </el-timeline>
          <el-empty v-else description="暂无版本记录" :image-size="60" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import dayjs from 'dayjs'
import { getRecipe, deleteRecipe, getVersions, getVersion, calculateRecipe, compareVersions } from '@/api/recipe'
import { useUserStore } from '@/store/user'
import { hasPermission, ROLES } from '@/utils/roles'
import RecipeCalcPanel from '@/components/recipe/RecipeCalcPanel.vue'
import WaterAdjustmentPanel from '@/components/recipe/WaterAdjustmentPanel.vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const recipeId = computed(() => route.params.id)
const loading = ref(false)
const recipe = ref({})
const versions = ref([])
const currentVersionId = ref(null)
const versionData = ref(null)
const calculation = ref(null)
const activeTab = ref('malt')

const compareV1 = ref(null)
const compareV2 = ref(null)
const compareData = ref(null)

const canEdit = computed(() => hasPermission(userStore.userRole, ROLES.brewer))

const waterProfileForPanel = computed(() => {
  const w = versionData.value?.water_profiles?.[0]
  if (!w) return {}
  return {
    ca: w.source_ca || 0,
    mg: w.source_mg || 0,
    na: w.source_na || 0,
    so4: w.source_so4 || 0,
    cl: w.source_cl || 0,
    hco3: w.source_hco3 || 0,
  }
})

const ADDITION_TYPES = {
  boil: '煮沸投放',
  whirlpool: '回旋投放',
  dry_hop: '干投',
  first_wort: '头道麦汁投放',
  mash: '糖化投放',
}

const additionTypeLabel = (type) => ADDITION_TYPES[type] || type || '—'
const formatDate = (val) => val ? dayjs(val).format('YYYY-MM-DD HH:mm') : '—'

const fetchRecipe = async () => {
  loading.value = true
  try {
    const res = await getRecipe(recipeId.value)
    recipe.value = res
  } catch {
    ElMessage.error('获取配方失败')
  } finally {
    loading.value = false
  }
}

const fetchVersions = async () => {
  try {
    const res = await getVersions(recipeId.value)
    versions.value = (res.items || res.data || res || []).slice().sort((a, b) => b.version_number - a.version_number)
    if (versions.value.length && !currentVersionId.value) {
      currentVersionId.value = versions.value[0].id
      await fetchVersionData()
    }
  } catch {
    ElMessage.error('获取版本列表失败')
  }
}

const fetchVersionData = async () => {
  if (!currentVersionId.value) return
  try {
    const res = await getVersion(recipeId.value, currentVersionId.value)
    versionData.value = res
    calculation.value = res.calculation || null
  } catch {
    ElMessage.error('获取版本数据失败')
  }
}

const handleVersionChange = () => {
  fetchVersionData()
}

const switchVersion = (vid) => {
  currentVersionId.value = vid
  fetchVersionData()
}

const handleCalculate = async () => {
  try {
    const res = await calculateRecipe(recipeId.value, { version_id: currentVersionId.value })
    calculation.value = {
      og: res.estimated_og,
      fg: res.estimated_fg,
      abv: res.estimated_abv,
      ibu: res.estimated_ibu,
      srm: res.estimated_srm,
    }
    ElMessage.success('计算完成')
  } catch {
    ElMessage.error('计算失败')
  }
}

const handleCompare = async () => {
  if (!compareV1.value || !compareV2.value) {
    ElMessage.warning('请选择两个版本进行对比')
    return
  }
  try {
    const res = await compareVersions(recipeId.value, compareV1.value, compareV2.value)
    compareData.value = res
  } catch {
    ElMessage.error('版本对比失败')
  }
}

const handleNewVersion = () => {
  router.push(`/recipes/${recipeId.value}/edit?new_version=1`)
}

const handleDelete = async () => {
  try {
    await ElMessageBox.confirm('确定要删除此配方吗？此操作不可撤销。', '确认删除', {
      confirmButtonText: '确认',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await deleteRecipe(recipeId.value)
    ElMessage.success('配方已删除')
    router.push('/recipes')
  } catch {
    // cancelled
  }
}

onMounted(async () => {
  await fetchRecipe()
  await fetchVersions()
})
</script>

<style scoped>
.recipe-detail {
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
  align-items: center;
  gap: 12px;
}

.recipe-title {
  font-size: 22px;
  font-weight: 700;
  color: #5d3a1a;
  margin: 0;
}

.top-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.calc-section {
  margin-bottom: 20px;
}

.compare-section {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
}

.compare-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.compare-header h3 {
  font-size: 16px;
  font-weight: 600;
  color: #5d3a1a;
  margin: 0;
}

.compare-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}

.compare-col h4 {
  font-size: 14px;
  font-weight: 600;
  color: #7a4f2e;
  margin: 0 0 8px;
}

.detail-body {
  display: flex;
  gap: 20px;
}

.detail-main {
  flex: 1;
  min-width: 0;
}

.detail-main :deep(.el-tabs--border-card) {
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
}

.detail-main :deep(.el-tabs__header) {
  background: #f7efe2;
}

.detail-main :deep(.el-tabs__item.is-active) {
  color: #5d3a1a;
  font-weight: 600;
}

.detail-side {
  width: 260px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.side-compare,
.side-timeline {
  background: #fff;
  border-radius: 12px;
  padding: 16px;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
}

.side-title {
  font-size: 14px;
  font-weight: 600;
  color: #5d3a1a;
  margin: 0 0 12px;
}

.compare-selects {
  display: flex;
  align-items: center;
  gap: 8px;
}

.compare-vs {
  font-size: 12px;
  font-weight: 700;
  color: #a67c52;
}

.timeline-version {
  font-size: 13px;
  font-weight: 500;
  color: #7a4f2e;
  cursor: pointer;
}

.timeline-version:hover {
  color: #5d3a1a;
  text-decoration: underline;
}

.timeline-author {
  font-size: 12px;
  color: #a67c52;
  margin-left: 6px;
}
</style>

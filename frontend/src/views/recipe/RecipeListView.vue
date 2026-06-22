<template>
  <div class="recipe-list">
    <div class="page-header">
      <h2 class="page-title">配方库</h2>
      <div class="header-actions">
        <el-dropdown trigger="click" @command="handleViewCommand" @visible-change="handleViewDropdownVisible">
          <el-button>
            <el-icon><FolderOpened /></el-icon>
            个人视图
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item
                v-for="view in savedViews"
                :key="view.id"
                :command="{ type: 'apply', view }"
              >
                <span class="view-name">
                  <el-icon v-if="view.is_default" class="default-icon"><Star /></el-icon>
                  {{ view.name }}
                </span>
                <span class="view-actions">
                  <el-button link type="primary" size="small" @click.stop="handleSetDefault(view)">默认</el-button>
                  <el-button link type="danger" size="small" @click.stop="handleDeleteView(view)">删除</el-button>
                </span>
              </el-dropdown-item>
              <el-dropdown-item divided :command="{ type: 'save' }">
                <el-icon><Plus /></el-icon>
                保存当前筛选为视图
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <el-button
          v-if="canCreate"
          type="primary"
          @click="router.push('/recipes/create')"
        >
          <el-icon><Plus /></el-icon>
          新建配方
        </el-button>
      </div>
    </div>

    <div class="advanced-search-card">
      <div class="search-card-header">
        <span class="card-title">高级搜索</span>
        <el-button link type="danger" @click="clearAllFilters">
          <el-icon><RefreshLeft /></el-icon>
          一键清空
        </el-button>
      </div>

      <div class="search-grid">
        <div class="search-item">
          <label>配方名称</label>
          <el-input
            v-model="searchFilters.name"
            placeholder="输入名称搜索"
            clearable
            :prefix-icon="Search"
            @keyup.enter="fetchRecipes"
          />
        </div>

        <div class="search-item">
          <label>拼音首字母</label>
          <el-input
            v-model="searchFilters.name_pinyin"
            placeholder="如: PJL (淡色艾尔)"
            clearable
            maxlength="10"
            @keyup.enter="fetchRecipes"
          />
        </div>

        <div class="search-item">
          <label>啤酒风格</label>
          <el-select
            v-model="searchFilters.style"
            placeholder="选择风格"
            clearable
            filterable
            class="full-width"
          >
            <el-option
              v-for="style in styleOptions"
              :key="style"
              :label="style"
              :value="style"
            />
          </el-select>
        </div>

        <div class="search-item">
          <label>标签筛选</label>
          <el-select
            v-model="searchFilters.tags"
            placeholder="选择标签"
            clearable
            multiple
            filterable
            allow-create
            default-first-option
            class="full-width"
          >
            <el-option
              v-for="tag in tagOptions"
              :key="tag"
              :label="tag"
              :value="tag"
            />
          </el-select>
        </div>

        <div class="search-item">
          <label>标签匹配方式</label>
          <el-radio-group v-model="searchFilters.tag_match">
            <el-radio-button value="any">匹配任意</el-radio-button>
            <el-radio-button value="all">全部匹配</el-radio-button>
          </el-radio-group>
        </div>

        <div class="search-item">
          <label>原料匹配方式</label>
          <el-radio-group v-model="searchFilters.ingredient_match">
            <el-radio-button value="any">匹配任意</el-radio-button>
            <el-radio-button value="all">全部匹配</el-radio-button>
          </el-radio-group>
        </div>

        <div class="search-item span-2">
          <label>麦芽 (多选)</label>
          <el-select
            v-model="searchFilters.malt_names"
            placeholder="输入或选择麦芽名称"
            clearable
            multiple
            filterable
            allow-create
            default-first-option
            class="full-width"
          />
        </div>

        <div class="search-item span-2">
          <label>酒花 (多选)</label>
          <el-select
            v-model="searchFilters.hop_names"
            placeholder="输入或选择酒花名称"
            clearable
            multiple
            filterable
            allow-create
            default-first-option
            class="full-width"
          />
        </div>

        <div class="search-item span-2">
          <label>酵母 (多选)</label>
          <el-select
            v-model="searchFilters.yeast_names"
            placeholder="输入或选择酵母菌株"
            clearable
            multiple
            filterable
            allow-create
            default-first-option
            class="full-width"
          />
        </div>

        <div class="search-item">
          <label>排序字段</label>
          <el-select v-model="sortBy" class="full-width">
            <el-option label="最近修改时间" value="updated_at" />
            <el-option label="平均评分" value="rating" />
            <el-option label="使用次数" value="use_count" />
            <el-option label="创建时间" value="created_at" />
            <el-option label="名称" value="name" />
          </el-select>
        </div>

        <div class="search-item">
          <label>排序方式</label>
          <el-radio-group v-model="sortOrder">
            <el-radio-button value="desc">降序</el-radio-button>
            <el-radio-button value="asc">升序</el-radio-button>
          </el-radio-group>
        </div>
      </div>

      <div class="search-actions">
        <el-button type="primary" @click="fetchRecipes">
          <el-icon><Search /></el-icon>
          查询
        </el-button>
        <el-button @click="clearAllFilters">
          <el-icon><RefreshLeft /></el-icon>
          重置
        </el-button>
      </div>
    </div>

    <div v-if="activeFiltersCount > 0" class="active-filters-bar">
      <span class="active-filters-label">当前筛选条件:</span>
      <el-tag
        v-for="(label, key) in activeFilters"
        :key="key"
        closable
        type="info"
        size="small"
        @close="removeFilter(key)"
      >
        {{ label }}
      </el-tag>
    </div>

    <el-table
      :data="recipes"
      v-loading="loading"
      stripe
      class="recipe-table"
      @row-click="handleRowClick"
    >
      <el-table-column prop="name" label="配方名称" min-width="200">
        <template #default="{ row }">
          <div class="recipe-name-cell">
            <span class="recipe-name">{{ row.name }}</span>
            <el-tag v-if="row.name_pinyin" size="small" type="info" class="pinyin-tag">
              {{ row.name_pinyin }}
            </el-tag>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="style" label="风格" width="120">
        <template #default="{ row }">
          <el-tag v-if="row.style" size="small">{{ row.style }}</el-tag>
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column label="标签" min-width="160">
        <template #default="{ row }">
          <div class="tag-list" v-if="row.tags && row.tags.length">
            <el-tag
              v-for="tag in row.tags.slice(0, 3)"
              :key="tag"
              size="small"
              type="warning"
              effect="light"
            >
              {{ tag }}
            </el-tag>
            <el-tag v-if="row.tags.length > 3" size="small" type="info">
              +{{ row.tags.length - 3 }}
            </el-tag>
          </div>
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column prop="version_count" label="版本" width="70" align="center">
        <template #default="{ row }">
          <el-tag size="small" type="info">{{ row.version_count || 0 }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="use_count" label="使用次数" width="90" align="center" sortable>
        <template #default="{ row }">
          <span class="use-count">{{ row.use_count || 0 }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="avg_rating" label="评分" width="90" align="center" sortable>
        <template #default="{ row }">
          <el-rate
            v-if="row.avg_rating"
            :model-value="row.avg_rating"
            disabled
            show-score
            text-color="#ff9900"
            score-template="{value}"
            size="small"
          />
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column prop="updated_at" label="更新时间" width="160" sortable>
        <template #default="{ row }">
          {{ formatDate(row.updated_at) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click.stop="router.push(`/recipes/${row.id}`)">查看</el-button>
          <el-button v-if="canEdit" link type="warning" @click.stop="router.push(`/recipes/${row.id}/edit`)">编辑</el-button>
          <el-button v-if="canEdit" link type="danger" @click.stop="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        background
        @size-change="fetchRecipes"
        @current-change="fetchRecipes"
      />
    </div>

    <el-dialog
      v-model="deleteDialogVisible"
      title="确认删除"
      width="400px"
      :close-on-click-modal="false"
    >
      <p>确定要删除配方「{{ deleteTarget?.name }}」吗？此操作不可撤销。</p>
      <template #footer>
        <el-button @click="deleteDialogVisible = false">取消</el-button>
        <el-button type="danger" :loading="deleteLoading" @click="confirmDelete">确认删除</el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="saveViewDialogVisible"
      title="保存筛选视图"
      width="420px"
      :close-on-click-modal="false"
    >
      <el-form :model="saveViewForm" label-width="80px">
        <el-form-item label="视图名称">
          <el-input v-model="saveViewForm.name" placeholder="请输入视图名称" maxlength="50" />
        </el-form-item>
        <el-form-item label="设为默认">
          <el-switch v-model="saveViewForm.is_default" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="saveViewDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saveViewLoading" @click="confirmSaveView">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search, Plus, FolderOpened, ArrowDown, Star, RefreshLeft
} from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import {
  searchRecipesAdvanced,
  deleteRecipe,
  getRecipeMetaStyles,
  getRecipeMetaTags,
  getRecipeViews,
  createRecipeView,
  updateRecipeView,
  deleteRecipeView,
} from '@/api/recipe'
import { useUserStore } from '@/store/user'
import { hasPermission, ROLES } from '@/utils/roles'

const router = useRouter()
const userStore = useUserStore()

const recipes = ref([])
const loading = ref(false)
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)

const styleOptions = ref([])
const tagOptions = ref([])
const savedViews = ref([])

const sortBy = ref('updated_at')
const sortOrder = ref('desc')

const searchFilters = reactive({
  name: '',
  name_pinyin: '',
  style: '',
  tags: [],
  tag_match: 'any',
  malt_names: [],
  hop_names: [],
  yeast_names: [],
  ingredient_match: 'any',
})

const deleteDialogVisible = ref(false)
const deleteTarget = ref(null)
const deleteLoading = ref(false)

const saveViewDialogVisible = ref(false)
const saveViewLoading = ref(false)
const saveViewForm = reactive({
  name: '',
  is_default: false,
})

const canCreate = computed(() => hasPermission(userStore.userRole, ROLES.brewer))
const canEdit = computed(() => hasPermission(userStore.userRole, ROLES.brewer))

const formatDate = (val) => val ? dayjs(val).format('YYYY-MM-DD HH:mm') : '—'

const activeFilters = computed(() => {
  const filters = {}
  if (searchFilters.name) filters['name'] = `名称: ${searchFilters.name}`
  if (searchFilters.name_pinyin) filters['name_pinyin'] = `拼音: ${searchFilters.name_pinyin}`
  if (searchFilters.style) filters['style'] = `风格: ${searchFilters.style}`
  if (searchFilters.tags && searchFilters.tags.length) {
    filters['tags'] = `标签: ${searchFilters.tags.join(', ')}`
  }
  if (searchFilters.malt_names && searchFilters.malt_names.length) {
    filters['malt_names'] = `麦芽: ${searchFilters.malt_names.join(', ')}`
  }
  if (searchFilters.hop_names && searchFilters.hop_names.length) {
    filters['hop_names'] = `酒花: ${searchFilters.hop_names.join(', ')}`
  }
  if (searchFilters.yeast_names && searchFilters.yeast_names.length) {
    filters['yeast_names'] = `酵母: ${searchFilters.yeast_names.join(', ')}`
  }
  return filters
})

const activeFiltersCount = computed(() => Object.keys(activeFilters.value).length)

const removeFilter = (key) => {
  if (key === 'tags' || key === 'malt_names' || key === 'hop_names' || key === 'yeast_names') {
    searchFilters[key] = []
  } else {
    searchFilters[key] = ''
  }
  fetchRecipes()
}

const clearAllFilters = () => {
  searchFilters.name = ''
  searchFilters.name_pinyin = ''
  searchFilters.style = ''
  searchFilters.tags = []
  searchFilters.tag_match = 'any'
  searchFilters.malt_names = []
  searchFilters.hop_names = []
  searchFilters.yeast_names = []
  searchFilters.ingredient_match = 'any'
  sortBy.value = 'updated_at'
  sortOrder.value = 'desc'
  page.value = 1
  fetchRecipes()
}

const fetchRecipes = async () => {
  loading.value = true
  try {
    const payload = {
      page: page.value,
      page_size: pageSize.value,
      sort_by: sortBy.value,
      sort_order: sortOrder.value,
      tag_match: searchFilters.tag_match,
      ingredient_match: searchFilters.ingredient_match,
    }
    if (searchFilters.name) payload.name = searchFilters.name
    if (searchFilters.name_pinyin) payload.name_pinyin = searchFilters.name_pinyin
    if (searchFilters.style) payload.style = searchFilters.style
    if (searchFilters.tags && searchFilters.tags.length) payload.tags = searchFilters.tags
    if (searchFilters.malt_names && searchFilters.malt_names.length) {
      payload.malt_names = searchFilters.malt_names
    }
    if (searchFilters.hop_names && searchFilters.hop_names.length) {
      payload.hop_names = searchFilters.hop_names
    }
    if (searchFilters.yeast_names && searchFilters.yeast_names.length) {
      payload.yeast_names = searchFilters.yeast_names
    }
    const res = await searchRecipesAdvanced(payload)
    recipes.value = res.items || res.data?.items || []
    total.value = res.total || recipes.value.length
  } catch {
    ElMessage.error('获取配方列表失败')
  } finally {
    loading.value = false
  }
}

const fetchMeta = async () => {
  try {
    const [styles, tags, views] = await Promise.all([
      getRecipeMetaStyles(),
      getRecipeMetaTags(),
      getRecipeViews(),
    ])
    styleOptions.value = Array.isArray(styles) ? styles : (styles.data || [])
    tagOptions.value = Array.isArray(tags) ? tags : (tags.data || [])
    savedViews.value = Array.isArray(views) ? views : (views.data || [])
    const defaultView = savedViews.value.find(v => v.is_default)
    if (defaultView) {
      applyView(defaultView)
    }
  } catch (e) {
    console.error('Failed to fetch meta:', e)
  }
}

const handleRowClick = (row) => {
  router.push(`/recipes/${row.id}`)
}

const handleDelete = (row) => {
  deleteTarget.value = row
  deleteDialogVisible.value = true
}

const confirmDelete = async () => {
  deleteLoading.value = true
  try {
    await deleteRecipe(deleteTarget.value.id)
    ElMessage.success('配方已删除')
    deleteDialogVisible.value = false
    fetchRecipes()
  } catch {
    ElMessage.error('删除失败')
  } finally {
    deleteLoading.value = false
  }
}

const handleViewDropdownVisible = (visible) => {
  if (visible) {
    fetchSavedViews()
  }
}

const fetchSavedViews = async () => {
  try {
    const res = await getRecipeViews()
    savedViews.value = Array.isArray(res) ? res : (res.data || [])
  } catch {}
}

const handleViewCommand = (cmd) => {
  if (cmd.type === 'apply') {
    applyView(cmd.view)
  } else if (cmd.type === 'save') {
    saveViewForm.name = ''
    saveViewForm.is_default = false
    saveViewDialogVisible.value = true
  }
}

const applyView = (view) => {
  if (view.filters) {
    searchFilters.name = view.filters.name || ''
    searchFilters.name_pinyin = view.filters.name_pinyin || ''
    searchFilters.style = view.filters.style || ''
    searchFilters.tags = view.filters.tags || []
    searchFilters.tag_match = view.filters.tag_match || 'any'
    searchFilters.malt_names = view.filters.malt_names || []
    searchFilters.hop_names = view.filters.hop_names || []
    searchFilters.yeast_names = view.filters.yeast_names || []
    searchFilters.ingredient_match = view.filters.ingredient_match || 'any'
  }
  sortBy.value = view.sort_by || 'updated_at'
  sortOrder.value = view.sort_order || 'desc'
  page.value = 1
  fetchRecipes()
  ElMessage.success(`已应用视图: ${view.name}`)
}

const handleSetDefault = async (view) => {
  try {
    await updateRecipeView(view.id, { is_default: 1 })
    ElMessage.success(`已将「${view.name}」设为默认视图`)
    fetchSavedViews()
  } catch {
    ElMessage.error('设置失败')
  }
}

const handleDeleteView = async (view) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除视图「${view.name}」吗？`,
      '确认删除',
      { type: 'warning' }
    )
    await deleteRecipeView(view.id)
    ElMessage.success('视图已删除')
    fetchSavedViews()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

const confirmSaveView = async () => {
  if (!saveViewForm.name.trim()) {
    ElMessage.warning('请输入视图名称')
    return
  }
  saveViewLoading.value = true
  try {
    const filters = {
      name: searchFilters.name || undefined,
      name_pinyin: searchFilters.name_pinyin || undefined,
      style: searchFilters.style || undefined,
      tags: searchFilters.tags.length ? searchFilters.tags : undefined,
      tag_match: searchFilters.tag_match,
      malt_names: searchFilters.malt_names.length ? searchFilters.malt_names : undefined,
      hop_names: searchFilters.hop_names.length ? searchFilters.hop_names : undefined,
      yeast_names: searchFilters.yeast_names.length ? searchFilters.yeast_names : undefined,
      ingredient_match: searchFilters.ingredient_match,
    }
    await createRecipeView({
      name: saveViewForm.name.trim(),
      filters,
      sort_by: sortBy.value,
      sort_order: sortOrder.value,
      is_default: saveViewForm.is_default ? 1 : 0,
    })
    ElMessage.success('视图保存成功')
    saveViewDialogVisible.value = false
    fetchSavedViews()
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saveViewLoading.value = false
  }
}

onMounted(() => {
  fetchMeta()
  fetchRecipes()
})
</script>

<style scoped>
.recipe-list {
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

.advanced-search-card {
  background: #fff;
  border: 1px solid #ebe5d9;
  border-radius: 10px;
  padding: 20px;
  margin-bottom: 16px;
}

.search-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0ebe0;
}

.card-title {
  font-weight: 600;
  color: #5d3a1a;
  font-size: 15px;
}

.search-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.search-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.search-item.span-2 {
  grid-column: span 2;
}

.search-item label {
  font-size: 13px;
  color: #7a6855;
  font-weight: 500;
}

.full-width {
  width: 100%;
}

.search-actions {
  margin-top: 20px;
  display: flex;
  gap: 10px;
  justify-content: flex-end;
  padding-top: 16px;
  border-top: 1px solid #f0ebe0;
}

.active-filters-bar {
  background: #faf6ee;
  border: 1px solid #ebe5d9;
  border-radius: 8px;
  padding: 10px 14px;
  margin-bottom: 16px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.active-filters-label {
  font-size: 13px;
  color: #7a6855;
  font-weight: 500;
}

.recipe-table {
  border-radius: 8px;
  overflow: hidden;
}

.recipe-table :deep(.el-table__header th) {
  background: #f7efe2;
  color: #5d3a1a;
  font-weight: 600;
}

.recipe-table :deep(.el-table__row) {
  cursor: pointer;
}

.recipe-table :deep(.el-table__row:hover > td) {
  background: #f7efe2 !important;
}

.recipe-name-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.recipe-name {
  font-weight: 500;
  color: #7a4f2e;
}

.pinyin-tag {
  font-family: monospace;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.use-count {
  font-weight: 600;
  color: #5d3a1a;
}

.muted {
  color: #b0a899;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}

.view-name {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.default-icon {
  color: #e6a23c;
}

.view-actions {
  margin-left: auto;
  padding-left: 16px;
}
</style>

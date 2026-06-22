<template>
  <div class="recipe-list">
    <div class="page-header">
      <h2 class="page-title">配方库</h2>
      <el-button
        v-if="canCreate"
        type="primary"
        @click="router.push('/recipes/create')"
      >
        <el-icon><Plus /></el-icon>
        新建配方
      </el-button>
    </div>

    <div class="search-bar">
      <el-input
        v-model="searchName"
        placeholder="搜索配方名称"
        clearable
        :prefix-icon="Search"
        class="search-input"
        @clear="fetchRecipes"
        @keyup.enter="fetchRecipes"
      />
      <el-select
        v-model="filterStyle"
        placeholder="风格筛选"
        clearable
        class="search-select"
        @change="fetchRecipes"
      >
        <el-option label="淡色艾尔" value="pale_ale" />
        <el-option label="IPA" value="ipa" />
        <el-option label="世涛" value="stout" />
        <el-option label="皮尔森" value="pilsner" />
        <el-option label="小麦啤酒" value="wheat" />
      </el-select>
      <el-button type="primary" plain @click="fetchRecipes">查询</el-button>
    </div>

    <el-table
      :data="recipes"
      v-loading="loading"
      stripe
      class="recipe-table"
      @row-click="handleRowClick"
    >
      <el-table-column prop="name" label="配方名称" min-width="180">
        <template #default="{ row }">
          <span class="recipe-name">{{ row.name }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="created_by" label="创建者" width="120" />
      <el-table-column prop="version_count" label="版本数" width="90" align="center">
        <template #default="{ row }">
          <el-tag size="small" type="info">{{ row.version_count || 0 }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="updated_at" label="更新时间" width="180">
        <template #default="{ row }">
          {{ formatDate(row.updated_at) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="220" fixed="right">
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
        :page-sizes="[10, 20, 50]"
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
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Search } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { getRecipes, deleteRecipe } from '@/api/recipe'
import { useUserStore } from '@/store/user'
import { hasPermission, ROLES } from '@/utils/roles'

const router = useRouter()
const userStore = useUserStore()

const recipes = ref([])
const loading = ref(false)
const searchName = ref('')
const filterStyle = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)

const deleteDialogVisible = ref(false)
const deleteTarget = ref(null)
const deleteLoading = ref(false)

const canCreate = computed(() => hasPermission(userStore.userRole, ROLES.brewer))
const canEdit = computed(() => hasPermission(userStore.userRole, ROLES.brewer))

const formatDate = (val) => val ? dayjs(val).format('YYYY-MM-DD HH:mm') : '—'

const fetchRecipes = async () => {
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value,
    }
    if (searchName.value) params.name = searchName.value
    if (filterStyle.value) params.style = filterStyle.value
    const res = await getRecipes(params)
    recipes.value = res.items || res.data || []
    total.value = res.total || recipes.value.length
  } catch {
    ElMessage.error('获取配方列表失败')
  } finally {
    loading.value = false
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

onMounted(fetchRecipes)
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

.search-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

.search-input {
  width: 260px;
}

.search-select {
  width: 160px;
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

.recipe-name {
  font-weight: 500;
  color: #7a4f2e;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}
</style>

<template>
  <div class="brewery-view">
    <div class="page-header">
      <h2 class="page-title">酒坊管理</h2>
    </div>

    <el-tabs v-model="activeTab" class="brewery-tabs">
      <el-tab-pane label="酒坊信息" name="info">
        <div class="section-card">
          <el-form :model="breweryForm" :rules="breweryRules" ref="breweryFormRef" label-width="100px" class="brewery-form">
            <el-form-item label="酒坊名称" prop="name">
              <el-input v-model="breweryForm.name" />
            </el-form-item>
            <el-form-item label="地址" prop="address">
              <el-input v-model="breweryForm.address" type="textarea" :rows="3" />
            </el-form-item>
            <div class="form-actions">
              <el-button type="primary" min-height="44px" @click="saveBrewery" :loading="saving">
                保存
              </el-button>
            </div>
          </el-form>
        </div>
      </el-tab-pane>

      <el-tab-pane v-if="canManageUsers" label="用户管理" name="users">
        <div class="section-card">
          <div class="section-header">
            <div class="section-title">用户列表</div>
            <el-button type="primary" min-height="44px" @click="openCreateUserDialog">
              <el-icon><Plus /></el-icon>
              新建用户
            </el-button>
          </div>

          <el-table :data="users" v-loading="loadingUsers" stripe class="user-table">
            <el-table-column prop="username" label="用户名" width="160" />
            <el-table-column label="角色" width="160">
              <template #default="{ row }">
                <el-tag :type="roleTagType(row.role)" size="small" effect="dark">
                  {{ getRoleLabel(row.role) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="last_login" label="最近登录" width="180">
              <template #default="{ row }">{{ formatDateTime(row.last_login) }}</template>
            </el-table-column>
            <el-table-column label="状态" width="100" align="center">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
                  {{ row.is_active ? '启用' : '禁用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="120" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openEditUserDialog(row)">编辑</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>
    </el-tabs>

    <el-dialog
      v-model="userDialogVisible"
      :title="editingUser ? '编辑用户' : '新建用户'"
      width="520px"
      @close="resetUserForm"
    >
      <el-form :model="userForm" :rules="userRules" ref="userFormRef" label-width="100px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="userForm.username" :disabled="!!editingUser" />
        </el-form-item>
        <el-form-item v-if="!editingUser" label="密码" prop="password">
          <el-input v-model="userForm.password" type="password" show-password />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="userForm.role" style="width: 100%">
            <el-option
              v-for="r in roleOptions"
              :key="r.value"
              :label="r.label"
              :value="r.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item v-if="editingUser" label="状态">
          <el-switch
            v-model="userForm.is_active"
            :active-value="1"
            :inactive-value="0"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="userDialogVisible = false">取消</el-button>
        <el-button type="primary" min-height="44px" @click="submitUser">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { getBreweries, updateBrewery } from '@/api/brewery'
import { getUsers, createUser, updateUser } from '@/api/auth'
import { getRoleLabel, ROLES, hasPermission } from '@/utils/roles'
import { useUserStore } from '@/store/user'

const userStore = useUserStore()
const canManageUsers = computed(() => hasPermission(userStore.userRole, ROLES.brewery_admin))

const activeTab = ref('info')
const saving = ref(false)
const loadingUsers = ref(false)
const users = ref([])

const breweryFormRef = ref(null)
const breweryForm = ref({
  id: null,
  name: '',
  address: '',
})
const breweryRules = {
  name: [{ required: true, message: '请输入酒坊名称', trigger: 'blur' }],
}

const userDialogVisible = ref(false)
const editingUser = ref(null)
const userFormRef = ref(null)
const userForm = ref({
  username: '',
  password: '',
  role: ROLES.operator,
  is_active: 1,
})
const userRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
}

const roleOptions = computed(() => {
  const options = [
    { value: ROLES.operator, label: '操作员' },
    { value: ROLES.brewer, label: '酿酒师' },
    { value: ROLES.brewery_admin, label: '酒厂管理员' },
  ]
  if (hasPermission(userStore.userRole, ROLES.super_admin)) {
    options.push({ value: ROLES.super_admin, label: '超级管理员' })
  }
  options.push({ value: ROLES.guest, label: '访客' })
  return options
})

const roleTagType = (role) => {
  const map = {
    [ROLES.super_admin]: 'danger',
    [ROLES.brewery_admin]: 'warning',
    [ROLES.brewer]: 'primary',
    [ROLES.operator]: 'success',
    [ROLES.guest]: 'info',
  }
  return map[role] || 'info'
}

const formatDateTime = (val) => val ? dayjs(val).format('YYYY-MM-DD HH:mm') : '—'

const fetchBrewery = async () => {
  try {
    const res = await getBreweries()
    const list = res.items || res.data || res || []
    if (list.length > 0) {
      breweryForm.value = {
        id: list[0].id,
        name: list[0].name || '',
        address: list[0].address || '',
      }
    }
  } catch {
    // silently fail
  }
}

const saveBrewery = async () => {
  try {
    await breweryFormRef.value.validate()
  } catch {
    return
  }
  saving.value = true
  try {
    if (breweryForm.value.id) {
      await updateBrewery(breweryForm.value.id, breweryForm.value)
    } else {
      ElMessage.warning('请先创建酒坊')
      return
    }
    ElMessage.success('保存成功')
  } catch {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

const fetchUsers = async () => {
  loadingUsers.value = true
  try {
    const res = await getUsers()
    users.value = Array.isArray(res) ? res : (res.items || res.data || [])
  } catch {
    users.value = []
  } finally {
    loadingUsers.value = false
  }
}

const openCreateUserDialog = () => {
  editingUser.value = null
  userForm.value = {
    username: '',
    password: '',
    role: ROLES.operator,
    is_active: 1,
  }
  userDialogVisible.value = true
}

const openEditUserDialog = (row) => {
  editingUser.value = row
  userForm.value = {
    username: row.username,
    password: '',
    role: row.role,
    is_active: row.is_active,
  }
  userDialogVisible.value = true
}

const resetUserForm = () => {
  userFormRef.value?.resetFields()
}

const submitUser = async () => {
  try {
    await userFormRef.value.validate()
  } catch {
    return
  }
  try {
    if (editingUser.value) {
      const payload = { role: userForm.value.role, is_active: userForm.value.is_active }
      await updateUser(editingUser.value.id, payload)
      ElMessage.success('更新成功')
    } else {
      await createUser(userForm.value)
      ElMessage.success('创建成功')
    }
    userDialogVisible.value = false
    fetchUsers()
  } catch {
    ElMessage.error('保存失败')
  }
}

const toggleUserActive = async (row) => {
  try {
    const newActive = row.is_active ? 0 : 1
    await updateUser(row.id, { is_active: newActive })
    row.is_active = newActive
    ElMessage.success('状态已更新')
  } catch {
    ElMessage.error('更新失败')
  }
}

onMounted(() => {
  fetchBrewery()
  if (canManageUsers.value) fetchUsers()
})
</script>

<style scoped>
.brewery-view {
  padding: 0;
}

.page-header {
  margin-bottom: 20px;
}

.page-title {
  font-size: 22px;
  font-weight: 700;
  color: #5d3a1a;
  margin: 0;
}

.brewery-tabs {
  margin-bottom: 0;
}

.brewery-tabs :deep(.el-tabs__item) {
  color: #7a4f2e;
  height: 44px;
  line-height: 44px;
  font-size: 15px;
}

.brewery-tabs :deep(.el-tabs__item.is-active) {
  color: #8b5e3c;
  font-weight: 600;
}

.brewery-tabs :deep(.el-tabs__active-bar) {
  background-color: #8b5e3c;
}

.section-card {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 8px rgba(93, 58, 26, 0.08);
}

.brewery-form {
  max-width: 520px;
}

.form-actions {
  margin-top: 8px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #5d3a1a;
}

.section-header .el-button {
  min-height: 44px;
}

.user-table {
  border-radius: 8px;
  overflow: hidden;
}

.user-table :deep(.el-table__header th) {
  background: #f7efe2;
  color: #5d3a1a;
  font-weight: 600;
}
</style>

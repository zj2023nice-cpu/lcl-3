export const ROLES = {
  super_admin: 'super_admin',
  brewery_admin: 'brewery_admin',
  brewer: 'brewer',
  operator: 'operator',
  guest: 'guest',
}

const ROLE_HIERARCHY = {
  [ROLES.super_admin]: 5,
  [ROLES.brewery_admin]: 4,
  [ROLES.brewer]: 3,
  [ROLES.operator]: 2,
  [ROLES.guest]: 1,
}

const ROLE_LABELS = {
  [ROLES.super_admin]: '超级管理员',
  [ROLES.brewery_admin]: '酒厂管理员',
  [ROLES.brewer]: '酿酒师',
  [ROLES.operator]: '操作员',
  [ROLES.guest]: '访客',
}

export const hasPermission = (userRole, requiredRole) => {
  const userLevel = ROLE_HIERARCHY[userRole] || 0
  const requiredLevel = ROLE_HIERARCHY[requiredRole] || 0
  return userLevel >= requiredLevel
}

export const getRoleLabel = (role) => ROLE_LABELS[role] || '未知角色'

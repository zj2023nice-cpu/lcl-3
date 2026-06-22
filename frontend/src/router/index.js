import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/store/user'
import { hasPermission, ROLES } from '@/utils/roles'

const routes = [
  {
    path: '/test/fermentation-chart',
    name: 'FermentationChartTest',
    component: () => import('@/views/test/FermentationChartTestView.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/',
    component: () => import('@/views/LayoutView.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        redirect: '/dashboard',
      },
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/dashboard/DashboardView.vue'),
      },
      {
        path: 'recipes',
        name: 'RecipeList',
        component: () => import('@/views/recipe/RecipeListView.vue'),
      },
      {
        path: 'recipes/create',
        name: 'RecipeCreate',
        component: () => import('@/views/recipe/RecipeEditView.vue'),
      },
      {
        path: 'recipes/:id',
        name: 'RecipeDetail',
        component: () => import('@/views/recipe/RecipeDetailView.vue'),
      },
      {
        path: 'recipes/:id/edit',
        name: 'RecipeEdit',
        component: () => import('@/views/recipe/RecipeEditView.vue'),
      },
      {
        path: 'batches',
        name: 'BatchList',
        component: () => import('@/views/batch/BatchListView.vue'),
      },
      {
        path: 'batches/:id',
        name: 'BatchDetail',
        component: () => import('@/views/batch/BatchDetailView.vue'),
      },
      {
        path: 'inventory',
        name: 'InventoryList',
        component: () => import('@/views/inventory/InventoryListView.vue'),
      },
      {
        path: 'inventory/history',
        name: 'InventoryHistory',
        component: () => import('@/views/inventory/InventoryHistoryView.vue'),
      },
      {
        path: 'tasting',
        name: 'TastingList',
        component: () => import('@/views/tasting/TastingListView.vue'),
      },
      {
        path: 'brewery',
        name: 'Brewery',
        component: () => import('@/views/brewery/BreweryView.vue'),
        meta: { requiredRole: ROLES.brewery_admin },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const userStore = useUserStore()

  if (to.meta.requiresAuth === false) {
    if (userStore.isLoggedIn) {
      next('/')
      return
    }
    next()
    return
  }

  if (!userStore.isLoggedIn) {
    next('/login')
    return
  }

  if (to.meta.requiredRole) {
    if (!hasPermission(userStore.userRole, to.meta.requiredRole)) {
      next('/')
      return
    }
  }

  next()
})

export default router

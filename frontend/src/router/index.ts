/**
 * Vue Router configuration
 * 除 /login 外均需登录后访问。
 */

import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import MainLayout from '@/layouts/MainLayout.vue'
import { useAuthStore } from '@/stores/auth'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '登录', public: true },
  },
  {
    path: '/',
    component: MainLayout,
    redirect: '/products',
    meta: { requiresAuth: true },
    children: [
      {
        path: 'products',
        name: 'ProductList',
        component: () => import('@/views/products/ProductList.vue'),
        meta: { title: '产品列表' },
      },
      {
        path: 'products/new',
        name: 'ProductCreate',
        component: () => import('@/views/products/ProductForm.vue'),
        meta: { title: '创建产品' },
      },
      {
        path: 'products/:id',
        name: 'ProductDetail',
        component: () => import('@/views/products/ProductDetail.vue'),
        meta: { title: '产品详情' },
      },
      {
        path: 'products/:id/edit',
        name: 'ProductEdit',
        component: () => import('@/views/products/ProductForm.vue'),
        meta: { title: '编辑产品' },
      },
      {
        path: 'products/:id/features',
        name: 'ProductFeatures',
        component: () => import('@/views/products/ProductFeatures.vue'),
        meta: { title: '产品功能' },
      },
      {
        path: 'admins',
        name: 'AdminList',
        component: () => import('@/views/admins/AdminList.vue'),
        meta: { title: '管理员列表' },
      },
      {
        path: 'marketing-cases',
        name: 'MarketingCaseList',
        component: () => import('@/views/marketing/MarketingCaseList.vue'),
        meta: { title: '营销案例库' },
      },
      {
        path: 'prompts',
        name: 'PromptList',
        component: () => import('@/views/prompts/PromptList.vue'),
        meta: { title: '提示词库' },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, _from, next) => {
  const authStore = useAuthStore()
  const isLoginPage = to.path === '/login'

  if (isLoginPage) {
    if (authStore.isLoggedIn) next('/')
    else next()
    return
  }
  if (!authStore.isLoggedIn) {
    next({ path: '/login', query: { redirect: to.fullPath } })
    return
  }
  const title = to.meta.title as string
  if (title) document.title = `${title} - SparkFlow`
  next()
})

export default router

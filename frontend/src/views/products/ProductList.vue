<template>
  <div class="product-list">
    <!-- Page Header -->
    <div class="page-header">
      <div class="page-title">
        <h1>产品管理</h1>
        <p class="subtitle">管理产品信息</p>
      </div>
      <div class="page-actions">
        <el-button type="primary" @click="handleCreate">
          <el-icon><Plus /></el-icon>
          添加产品
        </el-button>
        <el-button @click="handleRefresh">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <!-- Stats -->
    <el-row :gutter="16" class="stats-row">
      <el-col :span="6">
        <el-card shadow="never" class="stat-card">
          <el-statistic title="产品总数" :value="stats?.total ?? 0" />
        </el-card>
      </el-col>
    </el-row>

    <!-- Filters -->
    <el-card class="filter-card" shadow="never">
      <el-form :model="filters" inline>
        <el-form-item label="产品类型">
          <el-select v-model="filters.type" placeholder="全部" clearable @change="handleSearch">
            <el-option label="小程序" value="mini_program" />
            <el-option label="APP" value="app" />
            <el-option label="网站" value="website" />
            <el-option label="SaaS" value="saas" />
            <el-option label="课程" value="course" />
            <el-option label="实体商品" value="physical" />
            <el-option label="服务" value="service" />
            <el-option label="其他" value="other" />
          </el-select>
        </el-form-item>

        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="全部" clearable @change="handleSearch">
            <el-option label="激活" value="active" />
            <el-option label="未激活" value="inactive" />
            <el-option label="已归档" value="archived" />
          </el-select>
        </el-form-item>

        <el-form-item label="搜索">
          <el-input
            v-model="filters.search"
            placeholder="搜索产品名称或描述"
            clearable
            @clear="handleSearch"
            @keyup.enter="handleSearch"
          >
            <template #append>
              <el-button :icon="Search" @click="handleSearch" />
            </template>
          </el-input>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- Product Table -->
    <el-card class="table-card" shadow="never">
      <el-empty
        v-if="!loading && products.length === 0"
        description="暂无产品，点击「添加产品」创建"
        class="table-empty"
      >
        <el-button type="primary" @click="handleCreate">添加产品</el-button>
      </el-empty>
      <el-table
        v-else
        v-loading="loading"
        :data="products"
        stripe
        @row-click="handleRowClick"
      >
        <el-table-column prop="name" label="产品名称" min-width="180" show-overflow-tooltip />

        <el-table-column prop="type" label="类型" width="100">
          <template #default="{ row }">
            {{ getTypeLabel(row.type) }}
          </template>
        </el-table-column>

        <el-table-column prop="target_audience" label="目标用户" width="120" show-overflow-tooltip />

        <el-table-column prop="category" label="分类" width="100" show-overflow-tooltip />

        <el-table-column prop="current_version" label="最新版本" width="100" show-overflow-tooltip>
          <template #default="{ row }">
            {{ row.current_version || '-' }}
          </template>
        </el-table-column>

        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)">
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="统计" width="150">
          <template #default="{ row }">
            <span class="stats">
              <el-icon><Document /></el-icon>
              {{ row.content_count }}
            </span>
            <span class="stats">
              <el-icon><Promotion /></el-icon>
              {{ row.publish_count }}
            </span>
          </template>
        </el-table-column>

        <el-table-column prop="created_at" label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>

        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" text @click.stop="handleEdit(row)">
              编辑
            </el-button>
            <el-button type="info" size="small" text @click.stop="handleGoFeatures(row)">
              功能
            </el-button>
            <el-button
              v-if="row.status !== 'archived'"
              type="warning"
              size="small"
              text
              @click.stop="handleArchive(row)"
            >
              归档
            </el-button>
            <el-button type="danger" size="small" text @click.stop="handleDelete(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <div v-if="totalProducts > 0" class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50]"
          :total="totalProducts"
          layout="total, sizes, prev, pager, next"
          @size-change="handlePageChange"
          @current-change="handlePageChange"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, Search, Document, Promotion } from '@element-plus/icons-vue'
import { useProductsStore } from '@/stores/products'
import { storeToRefs } from 'pinia'
import type { Product, ProductFilters } from '@/types/product'

const router = useRouter()
const productsStore = useProductsStore()
const { products, loading, totalProducts, stats } = storeToRefs(productsStore)

const pageSize = ref(20)
const page = ref(1)

// Filters
const filters = ref<ProductFilters>({
  type: undefined,
  status: undefined,
  search: '',
})

// Fetch products with pagination
const fetchProducts = async () => {
  try {
    await productsStore.fetchProducts(filters.value, {
      limit: pageSize.value,
      offset: (page.value - 1) * pageSize.value,
    })
  } catch (error) {
    ElMessage.error('加载产品列表失败')
  }
}

const handlePageChange = () => {
  fetchProducts()
}

// Handle search (reset to first page)
const handleSearch = () => {
  page.value = 1
  fetchProducts()
}

// Handle refresh
const handleRefresh = () => {
  fetchProducts()
}

// Handle create
const handleCreate = () => {
  router.push({ name: 'ProductCreate' })
}

// Handle edit
const handleEdit = (product: Product) => {
  router.push({ name: 'ProductEdit', params: { id: product.id } })
}

// 进入产品功能页
const handleGoFeatures = (product: Product) => {
  router.push({ name: 'ProductFeatures', params: { id: product.id } })
}

// Handle row click
const handleRowClick = (product: Product) => {
  router.push({ name: 'ProductDetail', params: { id: product.id } })
}

// Handle archive
const handleArchive = async (product: Product) => {
  try {
    await ElMessageBox.confirm(
      `确定要归档产品"${product.name}"吗？归档后不会在默认列表中显示，可随时在编辑中恢复。`,
      '归档产品',
      { type: 'warning' }
    )
    await productsStore.updateProduct(product.id, { status: 'archived' as any })
    ElMessage.success('已归档')
    await fetchProducts()
    await productsStore.fetchStats()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '归档失败')
    }
  }
}

// Handle delete
const handleDelete = async (product: Product) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除产品"${product.name}"吗？此操作不可恢复。`,
      '删除产品',
      {
        type: 'warning',
        confirmButtonText: '确定',
        cancelButtonText: '取消',
      }
    )

    await productsStore.deleteProduct(product.id)
    ElMessage.success('产品删除成功')
    await fetchProducts()
    await productsStore.fetchStats()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '产品删除失败')
    }
  }
}

// Get type label
const getTypeLabel = (type: string) => {
  const labels: Record<string, string> = {
    mini_program: '小程序',
    app: 'APP',
    website: '网站',
    saas: 'SaaS',
    course: '课程',
    physical: '实体商品',
    service: '服务',
    other: '其他',
  }
  return labels[type] || type
}

// Get status label
const getStatusLabel = (status: string) => {
  const labels: Record<string, string> = {
    active: '激活',
    inactive: '未激活',
    archived: '已归档',
  }
  return labels[status] || status
}

// Get status type for element-plus tag
const getStatusType = (status: string) => {
  const types: Record<string, any> = {
    active: 'success',
    inactive: 'info',
    archived: 'danger',
  }
  return types[status] || 'info'
}

// Format date
const formatDate = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

onMounted(() => {
  productsStore.fetchStats()
  fetchProducts()
})
</script>

<style scoped>
.product-list {
  padding: 0;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.page-title h1 {
  margin: 0;
  font-size: 24px;
  font-weight: 600;
}

.subtitle {
  margin: 4px 0 0;
  color: #666;
  font-size: 14px;
}

.page-actions {
  display: flex;
  gap: 8px;
}

.stats-row {
  margin-bottom: 16px;
}

.stat-card {
  padding: 12px 0;
}

.stat-card :deep(.el-statistic__head) {
  font-size: 13px;
  color: #666;
}

.filter-card {
  margin-bottom: 16px;
}

.table-card {
  margin-bottom: 16px;
}

.table-empty {
  padding: 48px 0;
}

.pagination-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.stats {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-right: 12px;
  font-size: 12px;
  color: #666;
}

.stats .el-icon {
  font-size: 14px;
}

:deep(.el-table__row) {
  cursor: pointer;
}

:deep(.el-table__row:hover) {
  background-color: #f5f7fa;
}
</style>

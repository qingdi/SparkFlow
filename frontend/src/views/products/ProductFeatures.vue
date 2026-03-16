<template>
  <div class="product-features">
    <el-page-header @back="handleBack" class="page-header">
      <template #content>
        <span>产品功能</span>
        <el-tag v-if="productName" type="info" size="small" class="product-name-tag">{{ productName }}</el-tag>
      </template>
    </el-page-header>

    <!-- 从文案解析 -->
    <el-card class="parse-card" shadow="never">
      <template #header>
        <span>从文案解析</span>
      </template>
      <p class="parse-tip">粘贴产品文案，由 AI 整理出功能名称与描述，确认后可批量添加为功能。</p>
      <el-input
        v-model="parseContent"
        type="textarea"
        :rows="5"
        placeholder="粘贴或输入产品介绍、功能说明等文案…"
        class="parse-textarea"
      />
      <div class="parse-actions">
        <el-button type="primary" :loading="parsing" @click="handleParse">
          解析
        </el-button>
      </div>
      <!-- 解析结果预览 + 确认添加 -->
      <div v-if="parsedFeatures.length > 0" class="parsed-preview">
        <el-divider content-position="left">解析结果（{{ parsedFeatures.length }} 条）</el-divider>
        <el-table :data="parsedFeatures" size="small" border stripe max-height="240">
          <el-table-column prop="feature_name" label="功能名称" min-width="140" />
          <el-table-column prop="feature_description" label="描述" min-width="200" show-overflow-tooltip />
        </el-table>
        <el-button type="success" size="small" class="confirm-add-btn" :loading="batchAdding" @click="handleConfirmAdd">
          确认添加
        </el-button>
      </div>
    </el-card>

    <!-- 功能列表 -->
    <el-card class="list-card" shadow="never">
      <template #header>
        <span>功能列表</span>
        <el-tag v-if="features.length > 0" type="info" size="small">{{ features.length }} 条</el-tag>
      </template>
      <el-empty v-if="!listLoading && features.length === 0" description="暂无功能，可在上方从文案解析后添加或下方手动输入" />
      <el-table v-else v-loading="listLoading" :data="features" stripe border>
        <el-table-column prop="name" label="功能名称" min-width="140" />
        <el-table-column prop="description" label="描述" min-width="220" show-overflow-tooltip />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="openEdit(row)">
              <el-icon><EditPen /></el-icon>
            </el-button>
            <el-button type="danger" link size="small" @click="handleDeleteFeature(row)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <!-- 手动输入 -->
      <div class="manual-add">
        <el-divider content-position="left">手动添加</el-divider>
        <el-form :model="manualForm" inline class="manual-form">
          <el-form-item label="功能名称">
            <el-input v-model="manualForm.name" placeholder="功能名称" clearable style="width: 200px" />
          </el-form-item>
          <el-form-item label="描述">
            <el-input v-model="manualForm.description" placeholder="功能描述（选填）" clearable style="width: 280px" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="manualAdding" @click="handleManualAdd">添加</el-button>
          </el-form-item>
        </el-form>
      </div>
    </el-card>

    <!-- 编辑功能弹窗 -->
    <el-dialog v-model="editDialogVisible" title="修改功能" width="480px" destroy-on-close @close="editingFeature = null">
      <el-form v-if="editingFeature" :model="editForm" label-width="80px">
        <el-form-item label="功能名称">
          <el-input v-model="editForm.name" placeholder="功能名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editForm.description" type="textarea" :rows="3" placeholder="功能描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="editSaving" @click="saveEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, EditPen } from '@element-plus/icons-vue'
import { productApi, type ProductFeatureItem, type ParsedFeature } from '@/api/products'
import { useProductsStore } from '@/stores/products'

const route = useRoute()
const router = useRouter()
const productsStore = useProductsStore()

const productId = computed(() => route.params.id as string)
const productName = ref('')
const parseContent = ref('')
const parsing = ref(false)
const parsedFeatures = ref<ParsedFeature[]>([])
const batchAdding = ref(false)
const listLoading = ref(false)
const features = ref<ProductFeatureItem[]>([])
const editDialogVisible = ref(false)
const editingFeature = ref<ProductFeatureItem | null>(null)
const editForm = ref({ name: '', description: '' })
const editSaving = ref(false)
const manualForm = ref({ name: '', description: '' })
const manualAdding = ref(false)

async function loadProduct() {
  try {
    const p = await productsStore.fetchProduct(productId.value)
    productName.value = p?.name ?? ''
  } catch {
    productName.value = ''
  }
}

async function loadFeatures() {
  listLoading.value = true
  try {
    const res = await productApi.listFeatures(productId.value)
    const data = (res as any).data ?? res
    features.value = data?.items ?? []
  } finally {
    listLoading.value = false
  }
}

async function handleParse() {
  const content = parseContent.value?.trim()
  if (!content) {
    ElMessage.warning('请先输入或粘贴产品文案')
    return
  }
  parsing.value = true
  parsedFeatures.value = []
  try {
    const res = await productApi.parseFeatures(productId.value, content)
    const data = (res as any).data ?? res
    const list = data?.features ?? []
    if (!Array.isArray(list) || list.length === 0) {
      ElMessage.info('未解析到功能，请检查文案或提示词配置')
      return
    }
    parsedFeatures.value = list
    ElMessage.success(`已解析 ${list.length} 条功能，请确认后点击「确认添加」`)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '解析失败')
  } finally {
    parsing.value = false
  }
}

async function handleConfirmAdd() {
  if (parsedFeatures.value.length === 0) return
  batchAdding.value = true
  try {
    const payload = parsedFeatures.value.map((f) => ({
      name: f.feature_name,
      description: f.feature_description || undefined,
    }))
    await productApi.batchCreateFeatures(productId.value, payload)
    ElMessage.success(`已添加 ${payload.length} 条功能`)
    parsedFeatures.value = []
    await loadFeatures()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '添加失败')
  } finally {
    batchAdding.value = false
  }
}

async function handleManualAdd() {
  const name = manualForm.value.name?.trim()
  if (!name) {
    ElMessage.warning('请输入功能名称')
    return
  }
  manualAdding.value = true
  try {
    await productApi.batchCreateFeatures(productId.value, [
      { name, description: manualForm.value.description?.trim() || undefined },
    ])
    ElMessage.success('已添加')
    manualForm.value = { name: '', description: '' }
    await loadFeatures()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '添加失败')
  } finally {
    manualAdding.value = false
  }
}

function openEdit(row: ProductFeatureItem) {
  editingFeature.value = row
  editForm.value = { name: row.name, description: row.description ?? '' }
  editDialogVisible.value = true
}

async function saveEdit() {
  if (!editingFeature.value) return
  editSaving.value = true
  try {
    await productApi.updateFeature(productId.value, editingFeature.value.id, {
      name: editForm.value.name,
      description: editForm.value.description || undefined,
    })
    ElMessage.success('已保存')
    editDialogVisible.value = false
    await loadFeatures()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '保存失败')
  } finally {
    editSaving.value = false
  }
}

async function handleDeleteFeature(row: ProductFeatureItem) {
  try {
    await ElMessageBox.confirm(`确定删除功能「${row.name}」吗？`, '删除功能', {
      type: 'warning',
      confirmButtonText: '确定',
      cancelButtonText: '取消',
    })
    await productApi.deleteFeature(productId.value, row.id)
    ElMessage.success('已删除')
    await loadFeatures()
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e?.response?.data?.detail || e?.message || '删除失败')
    }
  }
}

function handleBack() {
  router.back()
}

onMounted(() => {
  loadProduct()
  loadFeatures()
})
</script>

<style scoped>
.product-features {
  padding: 0;
}
.page-header {
  margin-bottom: 20px;
}
.product-name-tag {
  margin-left: 12px;
}
.parse-card {
  margin-bottom: 20px;
}
.parse-tip {
  margin: 0 0 12px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.parse-textarea {
  margin-bottom: 12px;
}
.parse-actions {
  margin-bottom: 16px;
}
.parsed-preview {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--el-border-color-lighter);
}
.confirm-add-btn {
  margin-top: 12px;
}
.list-card :deep(.el-card__header) {
  display: flex;
  align-items: center;
  gap: 8px;
}
.manual-add {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--el-border-color-lighter);
}
.manual-form {
  margin-bottom: 0;
}
</style>

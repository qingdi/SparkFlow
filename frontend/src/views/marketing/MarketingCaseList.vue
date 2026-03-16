<template>
  <div class="marketing-case-list">
    <div class="page-header">
      <div class="page-title">
        <h1>营销案例库</h1>
        <p class="subtitle">管理营销案例，供生成文案时检索参考</p>
      </div>
      <div class="page-actions">
        <el-button type="primary" @click="openDialog()">
          <el-icon><Plus /></el-icon>
          新建案例
        </el-button>
        <el-button @click="fetchList">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <el-card class="filter-card" shadow="never">
      <el-form :inline="true">
        <el-form-item label="分类">
          <el-input v-model="filterCategory" placeholder="按分类筛选" clearable style="width: 160px" @clear="fetchList" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchList">查询</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card class="table-card" shadow="never">
      <el-empty v-if="!loading && items.length === 0" description="暂无营销案例，点击「新建案例」添加" class="table-empty" />
      <el-table v-else v-loading="loading" :data="items" stripe>
        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
        <el-table-column prop="category" label="分类" width="120" />
        <el-table-column prop="tags" label="标签" width="180">
          <template #default="{ row }">
            <el-tag v-for="t in (row.tags || []).slice(0, 3)" :key="t" size="small" style="margin-right: 4px">{{ t }}</el-tag>
            <span v-if="(row.tags || []).length > 3">+{{ (row.tags || []).length - 3 }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="openDialog(row)">编辑</el-button>
            <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @current-change="fetchList"
          @size-change="fetchList"
        />
      </div>
    </el-card>

    <el-dialog
      v-model="dialogVisible"
      :title="editingId ? '编辑案例' : '新建案例'"
      width="640px"
      destroy-on-close
      @close="resetForm"
    >
      <el-form ref="formRef" :model="form" label-width="80px">
        <el-form-item label="标题" required>
          <el-input v-model="form.title" placeholder="案例标题" />
        </el-form-item>
        <el-form-item label="内容" required>
          <el-input v-model="form.content" type="textarea" :rows="6" placeholder="案例正文" />
        </el-form-item>
        <el-form-item label="分类">
          <el-input v-model="form.category" placeholder="如：活动、品牌" />
        </el-form-item>
        <el-form-item label="来源">
          <el-input v-model="form.source" placeholder="可选" />
        </el-form-item>
        <el-form-item label="标签">
          <el-input v-model="tagsText" placeholder="逗号分隔，如：节日,促销,短视频" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh } from '@element-plus/icons-vue'
import {
  listMarketingCases,
  createMarketingCase,
  updateMarketingCase,
  deleteMarketingCase,
  type MarketingCaseItem,
  type MarketingCaseCreate,
} from '@/api/marketingCases'

const loading = ref(false)
const items = ref<MarketingCaseItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const filterCategory = ref('')

const dialogVisible = ref(false)
const editingId = ref<string | null>(null)
const submitting = ref(false)
const formRef = ref()
const form = ref<MarketingCaseCreate & { content: string }>({
  title: '',
  content: '',
  category: '',
  source: '',
  tags: [],
})
const tagsText = computed({
  get: () => (form.value.tags || []).join(','),
  set: (v: string) => {
    form.value.tags = v.split(',').map((s) => s.trim()).filter(Boolean)
  },
})

function formatTime(iso: string) {
  if (!iso) return '-'
  try {
    return new Date(iso).toLocaleString('zh-CN')
  } catch {
    return iso
  }
}

async function fetchList() {
  loading.value = true
  try {
    const res = await listMarketingCases({
      category: filterCategory.value || undefined,
      limit: pageSize.value,
      offset: (page.value - 1) * pageSize.value,
    })
    const data = res.data as { items: MarketingCaseItem[]; total: number }
    items.value = data?.items ?? []
    total.value = data?.total ?? 0
  } finally {
    loading.value = false
  }
}

function openDialog(row?: MarketingCaseItem) {
  editingId.value = row ? row.id : null
  form.value = {
    title: row?.title ?? '',
    content: row?.content ?? '',
    category: row?.category ?? '',
    source: row?.source ?? '',
    tags: row?.tags ? [...row.tags] : [],
  }
  dialogVisible.value = true
}

function resetForm() {
  form.value = { title: '', content: '', category: '', source: '', tags: [] }
  editingId.value = null
}

async function submitForm() {
  if (!form.value.title?.trim()) {
    ElMessage.warning('请输入标题')
    return
  }
  if (!form.value.content?.trim()) {
    ElMessage.warning('请输入内容')
    return
  }
  submitting.value = true
  try {
    if (editingId.value) {
      await updateMarketingCase(editingId.value, {
        title: form.value.title,
        content: form.value.content,
        category: form.value.category || undefined,
        source: form.value.source || undefined,
        tags: form.value.tags,
      })
      ElMessage.success('更新成功')
    } else {
      await createMarketingCase({
        title: form.value.title,
        content: form.value.content,
        category: form.value.category || undefined,
        source: form.value.source || undefined,
        tags: form.value.tags,
      })
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchList()
  } finally {
    submitting.value = false
  }
}

async function handleDelete(row: MarketingCaseItem) {
  await ElMessageBox.confirm(`确定删除「${row.title}」？`, '删除确认', {
    confirmButtonText: '删除',
    cancelButtonText: '取消',
    type: 'warning',
  })
  await deleteMarketingCase(row.id)
  ElMessage.success('已删除')
  fetchList()
}

onMounted(() => {
  fetchList()
})
</script>

<style scoped>
.marketing-case-list {
  padding: 0;
}
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
}
.page-title h1 {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
}
.page-title .subtitle {
  margin: 4px 0 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.filter-card {
  margin-bottom: 16px;
}
.table-card {
  margin-top: 0;
}
.table-empty {
  padding: 40px 0;
}
.pagination-wrap {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>

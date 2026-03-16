<template>
  <div class="prompt-list">
    <div class="page-header">
      <div class="page-title">
        <h1>提示词库</h1>
        <p class="subtitle">管理营销文案等 Agent 使用的提示词模板，按 name 取最新或指定版本</p>
      </div>
      <div class="page-actions">
        <el-button type="primary" @click="openAiGenerateDialog">
          <el-icon><MagicStick /></el-icon>
          AI 生成
        </el-button>
        <el-button type="primary" @click="openDialog()">
          <el-icon><Plus /></el-icon>
          新建提示词
        </el-button>
        <el-button @click="fetchList">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <el-card class="table-card" shadow="never">
      <el-empty v-if="!loading && items.length === 0" description="暂无提示词，点击「新建提示词」添加（如 name=marketing_copywriting 供生成文案使用）" class="table-empty" />
      <el-table v-else v-loading="loading" :data="items" stripe>
        <el-table-column prop="name" label="名称" width="200" />
        <el-table-column prop="version" label="版本" width="80" />
        <el-table-column prop="is_latest" label="最新" width="70">
          <template #default="{ row }">
            <el-tag v-if="row.is_latest" type="success" size="small">是</el-tag>
            <span v-else>—</span>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="说明" min-width="160" show-overflow-tooltip />
        <el-table-column prop="content" label="内容预览" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">{{ (row.content || '').slice(0, 60) }}{{ (row.content || '').length > 60 ? '…' : '' }}</template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="170">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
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

    <!-- AI 生成：输入描述后生成模板内容，并预填到新建表单 -->
    <el-dialog
      v-model="aiGenerateDialogVisible"
      title="AI 生成提示词"
      width="560px"
      destroy-on-close
      @close="aiGenerateDescription = ''"
    >
      <el-input
        v-model="aiGenerateDescription"
        type="textarea"
        :rows="6"
        placeholder="输入需求描述或参考文案，例如：针对儿童教育 App，要偏温情、强调安全；或粘贴一段示例文案"
      />
      <template #footer>
        <el-button @click="aiGenerateDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="aiGenerateLoading" :disabled="!aiGenerateDescription.trim()" @click="doAiGenerate">
          {{ aiGenerateLoading ? '生成中...' : '生成' }}
        </el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="dialogVisible"
      :title="editingId ? '编辑提示词' : '新建提示词'"
      width="720px"
      destroy-on-close
      @close="resetForm"
    >
      <el-form ref="formRef" :model="form" label-width="100px">
        <el-form-item label="名称" required>
          <div class="name-field-row">
            <el-input v-model="form.name" placeholder="先填模板内容后可点右侧 AI 生成名字" :disabled="!!editingId" />
            <el-button
              v-if="!editingId"
              type="primary"
              link
              :loading="aiGenerateNameLoading"
              :disabled="!form.content?.trim()"
              @click="doAiGenerateName"
            >
              <el-icon><MagicStick /></el-icon>
              AI生成提示词名字
            </el-button>
          </div>
        </el-form-item>
        <el-form-item label="版本号">
          <el-input v-model="form.version" placeholder="如 1.0" />
        </el-form-item>
        <el-form-item label="设为最新版">
          <el-switch v-model="form.is_latest" />
        </el-form-item>
        <el-form-item label="模板内容" required>
          <div class="template-content-row">
            <el-input v-model="form.content" type="textarea" :rows="12" placeholder="支持占位符：{{product_name}}、{{version_name}}、{{features}}、{{cases}}" />
            <el-button
              type="primary"
              link
              :disabled="!form.content?.trim()"
              :loading="aiOptimizeLoading"
              @click="openAiOptimizeDialog"
            >
              <el-icon><MagicStick /></el-icon>
              AI 优化
            </el-button>
          </div>
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>

    <!-- AI 优化：基于当前提示词 + 用户修改描述，生成优化后内容并写回表单 -->
    <el-dialog
      v-model="aiOptimizeDialogVisible"
      title="AI 优化提示词"
      width="500px"
      destroy-on-close
      @close="aiOptimizeDescription = ''"
    >
      <p class="optimize-tip">输入你希望如何修改当前提示词，AI 会保持占位符不变并输出优化后的完整内容。</p>
      <el-input
        v-model="aiOptimizeDescription"
        type="textarea"
        :rows="4"
        placeholder="例如：把语气改得更正式；增加对短视频场景的说明；要求文案控制在 80 字以内"
      />
      <template #footer>
        <el-button @click="aiOptimizeDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="aiOptimizeLoading" :disabled="!aiOptimizeDescription.trim()" @click="doAiOptimize">
          {{ aiOptimizeLoading ? '优化中...' : '优化' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { MagicStick, Plus, Refresh } from '@element-plus/icons-vue'
import {
  listPrompts,
  createPrompt,
  updatePrompt,
  deletePrompt,
  aiGeneratePrompt,
  aiGeneratePromptName,
  aiOptimizePrompt,
  type PromptItem,
  type PromptCreate,
  type PromptUpdate,
} from '@/api/prompts'

const loading = ref(false)
const items = ref<PromptItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)

const dialogVisible = ref(false)
const editingId = ref<string | null>(null)
const submitting = ref(false)
const formRef = ref()

const aiGenerateDialogVisible = ref(false)
const aiGenerateDescription = ref('')
const aiGenerateLoading = ref(false)

const aiOptimizeDialogVisible = ref(false)
const aiOptimizeDescription = ref('')
const aiOptimizeLoading = ref(false)

const aiGenerateNameLoading = ref(false)

const form = ref<PromptCreate & { content: string }>({
  name: '',
  content: '',
  version: '1.0',
  is_latest: false,
  description: '',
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
    const res = await listPrompts({ limit: pageSize.value, offset: (page.value - 1) * pageSize.value })
    const data = res.data as { items: PromptItem[]; total: number }
    items.value = data?.items ?? []
    total.value = data?.total ?? 0
  } finally {
    loading.value = false
  }
}

function openDialog(row?: PromptItem) {
  editingId.value = row ? row.id : null
  form.value = {
    name: row?.name ?? '',
    content: row?.content ?? '',
    version: row?.version ?? '1.0',
    is_latest: row?.is_latest ?? false,
    description: row?.description ?? '',
  }
  dialogVisible.value = true
}

function openAiGenerateDialog() {
  aiGenerateDescription.value = ''
  aiGenerateDialogVisible.value = true
}

async function doAiGenerate() {
  const desc = aiGenerateDescription.value?.trim()
  if (!desc) return
  aiGenerateLoading.value = true
  try {
    const res = await aiGeneratePrompt(desc)
    const data = (res as any).data ?? res
    const name = data?.name ?? ''
    const content = data?.content ?? ''
    if (!content && !name) {
      ElMessage.warning('未生成到内容，请重试或更换描述')
      return
    }
    aiGenerateDialogVisible.value = false
    form.value = {
      name: name || '',
      content: content || '',
      version: '1.0',
      is_latest: true,
      description: `AI 根据描述生成：${desc.slice(0, 50)}${desc.length > 50 ? '…' : ''}`,
    }
    editingId.value = null
    dialogVisible.value = true
    ElMessage.success('已生成并填入表单，可编辑后保存')
  } finally {
    aiGenerateLoading.value = false
  }
}

async function doAiGenerateName() {
  const content = form.value.content?.trim()
  if (!content) {
    ElMessage.warning('请先填写模板内容，再使用 AI 生成提示词名字')
    return
  }
  aiGenerateNameLoading.value = true
  try {
    const res = await aiGeneratePromptName(content)
    const data = (res as any).data ?? res
    const name = data?.name ?? ''
    if (name) {
      form.value.name = name
      ElMessage.success('已填入名称')
    } else {
      ElMessage.warning('未生成到名称，请重试')
    }
  } finally {
    aiGenerateNameLoading.value = false
  }
}

function openAiOptimizeDialog() {
  if (!form.value.content?.trim()) {
    ElMessage.warning('请先填写或粘贴提示词内容后再使用 AI 优化')
    return
  }
  aiOptimizeDescription.value = ''
  aiOptimizeDialogVisible.value = true
}

async function doAiOptimize() {
  const desc = aiOptimizeDescription.value?.trim()
  if (!desc) return
  const content = form.value.content?.trim()
  if (!content) return
  aiOptimizeLoading.value = true
  try {
    const res = await aiOptimizePrompt(content, desc)
    const data = (res as any).data ?? res
    const newContent = data?.content ?? ''
    if (!newContent) {
      ElMessage.warning('未得到优化结果，请重试或更换描述')
      return
    }
    form.value.content = newContent
    aiOptimizeDialogVisible.value = false
    ElMessage.success('已填入优化后内容，可继续编辑后保存')
  } finally {
    aiOptimizeLoading.value = false
  }
}

function resetForm() {
  form.value = { name: '', content: '', version: '1.0', is_latest: false, description: '' }
  editingId.value = null
}

async function submitForm() {
  if (!form.value.name?.trim()) {
    ElMessage.warning('请输入名称')
    return
  }
  if (!form.value.content?.trim()) {
    ElMessage.warning('请输入模板内容')
    return
  }
  submitting.value = true
  try {
    if (editingId.value) {
      await updatePrompt(editingId.value, {
        version: form.value.version,
        content: form.value.content,
        is_latest: form.value.is_latest,
        description: form.value.description || undefined,
      })
      ElMessage.success('更新成功')
    } else {
      await createPrompt({
        name: form.value.name,
        content: form.value.content,
        version: form.value.version || '1.0',
        is_latest: form.value.is_latest,
        description: form.value.description || undefined,
      })
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    fetchList()
  } finally {
    submitting.value = false
  }
}

async function handleDelete(row: PromptItem) {
  await ElMessageBox.confirm(`确定删除「${row.name}」v${row.version}？`, '删除确认', {
    confirmButtonText: '删除',
    cancelButtonText: '取消',
    type: 'warning',
  })
  await deletePrompt(row.id)
  ElMessage.success('已删除')
  fetchList()
}

onMounted(() => {
  fetchList()
})
</script>

<style scoped>
.prompt-list {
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

.name-field-row {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}
.name-field-row .el-input {
  flex: 1;
}
.template-content-row {
  width: 100%;
}
.template-content-row .el-button {
  margin-top: 8px;
}
.optimize-tip {
  margin: 0 0 12px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
</style>

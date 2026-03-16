<template>
  <div class="product-form">
    <el-page-header @back="handleBack" class="page-header">
      <template #content>
        {{ isEdit ? '编辑产品' : '创建产品' }}
      </template>
    </el-page-header>

    <!-- 从 App Store 抓取（创建与编辑均可用，编辑时为重新抓取） -->
    <el-card class="scrape-card" shadow="never">
      <template #header>
        <span>{{ isEdit ? '重新从 App Store 抓取' : '从链接抓取产品信息' }}</span>
      </template>
      <p class="scrape-tip">当前仅支持苹果 App Store。可填完整链接或应用 ID（如 6754356697），抓取后自动填充下方表单。</p>
      <p v-if="scrapedCurrentVersion" class="scrape-version-tip">当前抓取版本：<strong>{{ scrapedCurrentVersion }}</strong>，保存时将写入为产品最新版本号。</p>
      <div class="scrape-row">
        <el-input
          v-model="scrapeUrl"
          :placeholder="isEdit ? 'App Store 链接或应用 ID（留空则用当前产品已保存的链接）' : 'App Store 链接或应用 ID，如 https://apps.apple.com/... 或 6754356697'"
          clearable
          class="scrape-input"
        />
        <el-button
          type="primary"
          :loading="scraping"
          @click="handleScrape"
        >
          <el-icon v-if="!scraping"><Download /></el-icon>
          {{ scraping ? '抓取中...' : (isEdit ? '重新抓取' : '抓取') }}
        </el-button>
      </div>
    </el-card>

    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="120px"
      class="form"
      v-loading="loading"
    >
      <!-- 基本信息 -->
      <el-divider content-position="left">基本信息</el-divider>

      <el-form-item label="产品名称" prop="name">
        <el-input v-model="form.name" placeholder="请输入产品名称" />
      </el-form-item>

      <el-form-item label="产品类型" prop="type">
        <el-select v-model="form.type" placeholder="请选择产品类型">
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

      <el-form-item label="产品描述" prop="description">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="4"
          placeholder="请输入产品描述"
        />
      </el-form-item>

      <el-form-item label="目标用户" prop="target_audience">
        <el-input v-model="form.target_audience" placeholder="例如：独立开发者、创业团队" />
      </el-form-item>

      <el-form-item v-if="isEdit" label="当前版本">
        <el-input v-model="form.current_version" placeholder="抓取或手动填写，如 1.2.3" readonly disabled />
        <p class="field-hint">可在上方重新抓取更新，或保存时由抓取结果写入。</p>
      </el-form-item>

      <el-form-item v-if="isEdit" label="状态">
        <el-select v-model="(form as ProductUpdate).status" placeholder="状态" clearable>
          <el-option label="未激活" value="inactive" />
          <el-option label="已归档" value="archived" />
        </el-select>
      </el-form-item>

      <!-- 营销信息 -->
      <el-divider content-position="left">营销信息</el-divider>

      <el-form-item label="产品卖点">
        <el-input
          v-model="sellingPointsText"
          type="textarea"
          :rows="3"
          placeholder="每行一个卖点，例如：&#10;自动内容生成&#10;多平台一键发布&#10;AI智能优化"
        />
      </el-form-item>

      <el-form-item label="官网链接">
        <el-input v-model="form.website_url" placeholder="https://example.com" />
      </el-form-item>

      <el-form-item label="CTA文本">
        <el-input v-model="form.cta_text" placeholder="例如：立即下载、免费试用" />
      </el-form-item>

      <el-form-item label="CTA链接">
        <el-input v-model="form.cta_link" placeholder="点击CTA后跳转的链接" />
      </el-form-item>

      <!-- 平台信息 -->
      <el-divider content-position="left">平台信息</el-divider>

      <el-form-item label="微信AppID" v-if="form.type === 'mini_program'">
        <el-input v-model="form.wechat_appid" placeholder="微信小程序AppID" />
      </el-form-item>

      <el-form-item label="小程序路径" v-if="form.type === 'mini_program'">
        <el-input v-model="form.wechat_path" placeholder="pages/index/index" />
      </el-form-item>

      <el-form-item label="App Store" v-if="form.type === 'app'">
        <el-input v-model="form.app_store_url" placeholder="https://apps.apple.com/..." />
      </el-form-item>

      <!-- 价格信息 -->
      <el-divider content-position="left">价格信息</el-divider>

      <el-form-item label="价格">
        <el-input v-model="form.price" placeholder="例如：￥99/月、免费" />
      </el-form-item>

      <el-form-item label="定价模式">
        <el-select v-model="form.pricing_model" placeholder="请选择定价模式" clearable>
          <el-option label="免费" value="free" />
          <el-option label="一次性付费" value="one_time" />
          <el-option label="订阅制" value="subscription" />
          <el-option label="免费增值" value="freemium" />
        </el-select>
      </el-form-item>

      <!-- 标签 -->
      <el-divider content-position="left">标签</el-divider>

      <el-form-item label="产品分类">
        <el-input v-model="form.category" placeholder="例如：营销工具、教育" />
      </el-form-item>

      <el-form-item label="产品标签">
        <div class="tags-field-row">
          <el-input
            v-model="tagsText"
            placeholder="用逗号分隔，或点击右侧「生成关键词」根据名称与描述生成"
          />
          <el-button
            type="primary"
            link
            :loading="keywordsLoading"
            :disabled="!form.name?.trim() || !form.description?.trim()"
            @click="handleGenerateKeywords"
          >
            <el-icon><MagicStick /></el-icon>
            生成关键词
          </el-button>
        </div>
        <p class="field-hint">当前抓取不自动填充标签，可手动填写或用「生成关键词」填充。</p>
      </el-form-item>

      <!-- 表单操作 -->
      <el-form-item>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">
          {{ isEdit ? '保存' : '创建' }}
        </el-button>
        <el-button @click="handleBack">取消</el-button>
      </el-form-item>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { Download, MagicStick } from '@element-plus/icons-vue'
import { useProductsStore } from '@/stores/products'
import { scrapeApi, productApi } from '@/api'
import type { ProductCreate, ProductUpdate, ScrapeResponse } from '@/types/product'

const router = useRouter()
const route = useRoute()
const productsStore = useProductsStore()

const formRef = ref<FormInstance>()
const loading = ref(false)
const submitting = ref(false)
const scrapeUrl = ref('')
const scraping = ref(false)
/** 抓取到的当前应用版本号（如 1.2.3），保存时会写入 products.current_version */
const scrapedCurrentVersion = ref('')
const keywordsLoading = ref(false)

// Is edit mode
const isEdit = computed(() => !!route.params.id)
const productId = computed(() => route.params.id as string)

// Form data
const form = ref<ProductCreate | ProductUpdate>({
  name: '',
  type: undefined as any,
  description: '',
  target_audience: '',
  selling_points: [],
  website_url: '',
  cta_text: '',
  cta_link: '',
  wechat_appid: '',
  wechat_path: '',
  app_store_url: '',
  google_play_url: '',
  yingyongbao_url: '',
  price: '',
  pricing_model: undefined,
  category: '',
  tags: [],
  current_version: '',
})

// Computed text for selling points (one per line)
const sellingPointsText = computed({
  get: () => form.value.selling_points?.join('\n') || '',
  set: (value: string) => {
    form.value.selling_points = value.split('\n').filter(s => s.trim())
  },
})

// Computed text for tags (comma-separated)
const tagsText = computed({
  get: () => form.value.tags?.join(',') || '',
  set: (value: string) => {
    form.value.tags = value.split(',').map(s => s.trim()).filter(s => s)
  },
})

// 生成关键词：调用 Keyword_Extractor_Json_Array，校验返回为字符串数组后填入产品标签
async function handleGenerateKeywords() {
  const name = form.value.name?.trim() || ''
  const desc = form.value.description?.trim() || ''
  if (!name || !desc) {
    ElMessage.warning('请先填写产品名称和产品描述')
    return
  }
  keywordsLoading.value = true
  try {
    const res = await productApi.extractKeywords(`${name}\n\n${desc}`)
    const data = (res as any).data ?? res
    let list = data?.keywords
    if (!Array.isArray(list)) {
      ElMessage.warning('返回格式不正确，应为关键词数组')
      return
    }
    const keywords = list.map((x: unknown) => (typeof x === 'string' ? x : String(x)).trim()).filter(Boolean)
    form.value.tags = keywords
    ElMessage.success(`已填充 ${keywords.length} 个关键词`)
  } finally {
    keywordsLoading.value = false
  }
}

// Form rules
const rules: FormRules = {
  name: [{ required: true, message: '请输入产品名称', trigger: 'blur' }],
  type: [{ required: true, message: '请选择产品类型', trigger: 'change' }],
  description: [{ required: true, message: '请输入产品描述', trigger: 'blur' }],
  target_audience: [{ required: true, message: '请输入目标用户', trigger: 'blur' }],
}

// 从 App Store 抓取产品信息（创建与编辑均可，编辑时可为「重新抓取」）
const handleScrape = async () => {
  let url = scrapeUrl.value?.trim()
  if (!url && isEdit.value && form.value.app_store_url) {
    url = form.value.app_store_url.trim()
  }
  if (!url) {
    ElMessage.warning(isEdit.value ? '请输入或保存过 App Store 链接后再重新抓取' : '请输入要抓取的链接')
    return
  }
  const isAppStoreUrl = url.includes('apps.apple.com')
  const isAppStoreId = /^\d+$/.test(url)
  if (!isAppStoreUrl && !isAppStoreId) {
    ElMessage.warning('当前仅支持苹果 App Store 链接或应用 ID（纯数字）')
    return
  }
  scraping.value = true
  try {
    const res = await scrapeApi.scrapeProduct({ url })
    const data = res.data as ScrapeResponse
    if (data.name) form.value.name = data.name
    if (data.type) form.value.type = data.type as any
    if (data.description) form.value.description = data.description
    if (data.target_audience) form.value.target_audience = data.target_audience
    if (data.selling_points?.length) form.value.selling_points = data.selling_points
    if (data.website_url != null) form.value.website_url = data.website_url ?? ''
    if (data.cta_text != null) form.value.cta_text = data.cta_text ?? ''
    if (data.cta_link != null) form.value.cta_link = data.cta_link ?? ''
    if (data.app_store_url != null) form.value.app_store_url = data.app_store_url ?? ''
    if (data.price != null) form.value.price = data.price ?? ''
    if (data.pricing_model != null) form.value.pricing_model = data.pricing_model as any
    if (data.category != null) form.value.category = data.category ?? ''
    if (data.tags?.length) form.value.tags = data.tags
    scrapedCurrentVersion.value = (data.metadata?.version as string) ?? ''
    ElMessage.success('抓取成功，请核对并保存')
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '抓取失败')
  } finally {
    scraping.value = false
  }
}

// Load product for edit
const loadProduct = async () => {
  if (!isEdit.value) return

  loading.value = true
  try {
    const product = await productsStore.fetchProduct(productId.value)
    // Copy data to form
    const data = { ...product }
    form.value = {
      name: data.name,
      type: data.type,
      description: data.description,
      target_audience: data.target_audience,
      selling_points: data.selling_points,
      website_url: data.website_url,
      cta_text: data.cta_text,
      cta_link: data.cta_link,
      wechat_appid: data.wechat_appid,
      wechat_path: data.wechat_path,
      app_store_url: data.app_store_url,
      google_play_url: data.google_play_url,
      yingyongbao_url: data.yingyongbao_url,
      price: data.price,
      pricing_model: data.pricing_model,
      category: data.category,
      tags: data.tags,
    }
    if (isEdit.value) {
      (form.value as ProductUpdate).status = data.status
    }
    ;(form.value as ProductUpdate).current_version = product?.current_version ?? ''
    scrapeUrl.value = form.value.app_store_url ?? ''
  } catch (error) {
    ElMessage.error('加载产品信息失败')
    router.back()
  } finally {
    loading.value = false
  }
}

// Handle submit
const handleSubmit = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()

    submitting.value = true

    if (isEdit.value) {
      // Update（若有抓取到的版本号则写入 products.current_version；current_version 仅用于展示不提交）
      const { current_version: _, ...rest } = form.value as ProductUpdate & { current_version?: string }
      const payload: ProductUpdate = {
        ...rest,
        ...(scrapedCurrentVersion.value ? { scraped_version: scrapedCurrentVersion.value } : {}),
      }
      await productsStore.updateProduct(productId.value, payload)
      ElMessage.success('产品更新成功')
    } else {
      // Create（若有抓取到的版本号会写入 products.current_version）
      const payload: ProductCreate = {
        ...form.value as ProductCreate,
        ...(scrapedCurrentVersion.value ? { scraped_version: scrapedCurrentVersion.value } : {}),
      }
      const product = await productsStore.createProduct(payload)
      ElMessage.success('产品创建成功')
      // Navigate to detail page
      router.replace({ name: 'ProductDetail', params: { id: product.id } })
      return
    }

    router.back()
  } catch (error: any) {
    if (error !== false) { // Not a validation error
      ElMessage.error(error.message || '操作失败')
    }
  } finally {
    submitting.value = false
  }
}

// Handle back
const handleBack = () => {
  router.back()
}

onMounted(() => {
  loadProduct()
})
</script>

<style scoped>
.product-form {
  width: 100%;
}

.page-header {
  margin-bottom: 24px;
}

.form {
  background: #fff;
  padding: 24px;
  border-radius: 8px;
}

.scrape-card {
  margin-bottom: 20px;
}

.scrape-tip {
  margin: 0 0 12px;
  font-size: 13px;
  color: #606266;
}
.scrape-version-tip {
  margin: 0 0 12px;
  font-size: 13px;
  color: var(--el-color-primary);
}
.tags-field-row {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}
.tags-field-row .el-input {
  flex: 1;
}

.field-hint {
  margin: 6px 0 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.scrape-row {
  display: flex;
  gap: 12px;
  align-items: center;
}

.scrape-input {
  flex: 1;
}

.form-tip {
  margin-left: 8px;
  font-size: 12px;
  color: #909399;
}

:deep(.el-divider__text) {
  font-weight: 600;
  color: #303133;
}
</style>

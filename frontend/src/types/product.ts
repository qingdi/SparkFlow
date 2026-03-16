/**
 * Product type definitions
 */

export enum ProductType {
  MINI_PROGRAM = 'mini_program',
  APP = 'app',
  WEBSITE = 'website',
  SAAS = 'saas',
  COURSE = 'course',
  PHYSICAL = 'physical',
  SERVICE = 'service',
  OTHER = 'other',
}

export enum ProductStatus {
  ACTIVE = 'active',
  INACTIVE = 'inactive',
  ARCHIVED = 'archived',
}

export enum PricingModel {
  FREE = 'free',
  ONE_TIME = 'one_time',
  SUBSCRIPTION = 'subscription',
  FREEMIUM = 'freemium',
}

/** 单条版本历史（与后端一致） */
export interface VersionHistoryItem {
  version?: string
  date?: string
  notes?: string
}

export interface Product {
  id: string
  name: string
  type: ProductType
  description: string
  target_audience: string
  selling_points: string[]
  website_url?: string
  cta_text?: string
  cta_link?: string
  wechat_appid?: string
  wechat_path?: string
  app_store_url?: string
  google_play_url?: string
  yingyongbao_url?: string
  download_links: Record<string, string>
  price?: string
  pricing_model?: PricingModel
  category?: string
  tags: string[]
  current_version?: string
  status: ProductStatus
  is_active: boolean
  content_count: number
  publish_count: number
  created_at: string
  updated_at: string
}

export interface ProductCreate {
  name: string
  type: ProductType
  description: string
  target_audience: string
  selling_points?: string[]
  website_url?: string
  cta_text?: string
  cta_link?: string
  wechat_appid?: string
  wechat_path?: string
  app_store_url?: string
  google_play_url?: string
  yingyongbao_url?: string
  download_links?: Record<string, string>
  price?: string
  pricing_model?: PricingModel
  category?: string
  tags?: string[]
  /** 抓取到的当前应用版本号，保存时写入 products.current_version */
  scraped_version?: string
}

export interface ProductUpdate {
  name?: string
  type?: ProductType
  description?: string
  target_audience?: string
  selling_points?: string[]
  website_url?: string
  cta_text?: string
  cta_link?: string
  wechat_appid?: string
  wechat_path?: string
  app_store_url?: string
  google_play_url?: string
  yingyongbao_url?: string
  download_links?: Record<string, string>
  price?: string
  pricing_model?: PricingModel
  category?: string
  tags?: string[]
  status?: ProductStatus
  /** 抓取到的当前应用版本号，保存时写入 products.current_version */
  scraped_version?: string
  /** 仅用于编辑页展示，不提交 */
  current_version?: string
}

export interface ProductFilters {
  type?: ProductType
  status?: ProductStatus
  category?: string
  tags?: string[]
  search?: string
}

export interface PaginationParams {
  limit?: number
  offset?: number
}

export interface ProductListResponse {
  items: Product[]
  total: number
}

export interface ProductStats {
  total: number
  active: number
  by_type: Record<string, number>
}

export interface ScrapeRequest {
  url: string
}

export interface ScrapeResponse {
  name?: string
  type?: string
  description?: string
  target_audience?: string
  selling_points?: string[]
  website_url?: string
  cta_text?: string
  cta_link?: string
  app_store_url?: string
  google_play_url?: string
  price?: string
  pricing_model?: string
  category?: string
  tags?: string[]
  metadata?: Record<string, any> & { version_history?: VersionHistoryItem[] }
}

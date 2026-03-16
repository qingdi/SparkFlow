/**
 * Product API endpoints
 */

import client from './client'
import type {
  Product,
  ProductCreate,
  ProductUpdate,
  ProductFilters,
  ProductListResponse,
  PaginationParams,
} from '@/types/product'

export const productApi = {
  /**
   * Get product list with filters and pagination
   */
  list: (filters?: ProductFilters, params?: PaginationParams) =>
    client.get<ProductListResponse>('/products', { params: { ...filters, ...params } }),

  /**
   * Get product by ID
   */
  get: (id: string) =>
    client.get<Product>(`/products/${id}`),

  /**
   * Create a new product
   */
  create: (data: ProductCreate) =>
    client.post<Product>('/products', data),

  /**
   * Update a product
   */
  update: (id: string, data: ProductUpdate) =>
    client.put<Product>(`/products/${id}`, data),

  /**
   * Delete a product
   */
  delete: (id: string) =>
    client.delete(`/products/${id}`),

  /**
   * Get product statistics
   */
  getStats: () =>
    client.get<{ total_products: number; active_products: number }>('/products/stats/summary'),

  /** P0: 产品功能列表 */
  listFeatures: (productId: string) =>
    client.get<{ items: ProductFeatureItem[]; total: number }>(`/products/${productId}/features`),

  /** 产品输入规格（产品名、当前版本号、功能列表），供生成营销文案等 */
  getInputSpec: (productId: string) =>
    client.get<{ product_name: string; version_name: string; features: { name: string; description: string }[] }>(`/products/${productId}/input-spec`),

  /** 调用 Keyword_Extractor_Json_Array 提示词，根据文本生成关键词数组 */
  extractKeywords: (content: string) =>
    client.post<{ keywords: string[] }>('/products/extract-keywords', { content }),

  /** 从文案解析功能列表（Product_Feature_Extractor），返回未入库的解析结果 */
  parseFeatures: (productId: string, content: string) =>
    client.post<{ features: ParsedFeature[] }>(`/products/${productId}/features/parse`, { content }),

  /** 批量添加产品功能 */
  batchCreateFeatures: (productId: string, features: { name: string; description?: string }[]) =>
    client.post<{ items: ProductFeatureItem[]; total: number }>(`/products/${productId}/features/batch`, { features }),

  /** 更新单个功能 */
  updateFeature: (productId: string, featureId: string, data: { name?: string; description?: string; sort_order?: number }) =>
    client.put<ProductFeatureItem>(`/products/${productId}/features/${featureId}`, data),

  /** 删除单个功能 */
  deleteFeature: (productId: string, featureId: string) =>
    client.delete(`/products/${productId}/features/${featureId}`),
}

export interface ParsedFeature {
  feature_name: string
  feature_description: string
}

export interface ProductFeatureItem {
  id: string
  product_id: string
  name: string
  description?: string
  sort_order: number
  created_at: string
  updated_at: string
}

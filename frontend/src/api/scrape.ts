/**
 * Product scraping API endpoints
 * 路径前缀与后端 router prefix 一致：/scraping；当前仅支持 App Store。
 */

import client from './client'
import type { ScrapeRequest, ScrapeResponse } from '@/types/product'

export const scrapeApi = {
  /** 从 App Store 链接或应用 ID 抓取产品信息 */
  scrapeProduct: (data: ScrapeRequest) =>
    client.post<ScrapeResponse>('/scraping/product', data),

  /** 从 App Store 抓取（与 scrapeProduct 传入 App Store 链接等效） */
  scrapeAppStore: (data: ScrapeRequest) =>
    client.post<ScrapeResponse>('/scraping/app-store', data),
}

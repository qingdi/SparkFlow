/**
 * 营销案例库 API（路径前缀 /marketing-cases）
 */

import client from './client'

export interface MarketingCaseItem {
  id: string
  title: string
  content: string
  category?: string
  source?: string
  tags: string[]
  created_at: string
  updated_at: string
}

export interface MarketingCaseCreate {
  title: string
  content: string
  category?: string
  source?: string
  tags?: string[]
}

export interface MarketingCaseUpdate {
  title?: string
  content?: string
  category?: string
  source?: string
  tags?: string[]
}

export interface MarketingCaseListResponse {
  items: MarketingCaseItem[]
  total: number
}

export function listMarketingCases(params?: { category?: string; limit?: number; offset?: number }) {
  return client.get<MarketingCaseListResponse>('/marketing-cases', { params })
}

export function getMarketingCase(id: string) {
  return client.get<MarketingCaseItem>(`/marketing-cases/${id}`)
}

export function createMarketingCase(data: MarketingCaseCreate) {
  return client.post<MarketingCaseItem>('/marketing-cases', data)
}

export function updateMarketingCase(id: string, data: MarketingCaseUpdate) {
  return client.put<MarketingCaseItem>(`/marketing-cases/${id}`, data)
}

export function deleteMarketingCase(id: string) {
  return client.delete(`/marketing-cases/${id}`)
}

export function searchMarketingCases(params?: { q?: string; tags?: string[]; limit?: number }) {
  return client.get<{ items: MarketingCaseItem[] }>('/marketing-cases/search', { params: params as any })
}

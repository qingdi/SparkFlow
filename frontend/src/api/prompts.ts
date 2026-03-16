/**
 * 提示词库 API（路径前缀 /prompts）
 */

import client from './client'

export interface PromptItem {
  id: string
  name: string
  version: string
  is_latest: boolean
  content: string
  description?: string
  created_at: string
  updated_at: string
}

export interface PromptCreate {
  name: string
  content: string
  version?: string
  is_latest?: boolean
  description?: string
}

export interface PromptUpdate {
  name?: string
  version?: string
  content?: string
  is_latest?: boolean
  description?: string
}

export interface PromptListResponse {
  items: PromptItem[]
  total: number
}

export function listPrompts(params?: { limit?: number; offset?: number }) {
  return client.get<PromptListResponse>('/prompts', { params })
}

export function getPrompt(id: string) {
  return client.get<PromptItem>(`/prompts/${id}`)
}

export function getPromptByName(name: string, version?: string) {
  return client.get<PromptItem>('/prompts/by-name', { params: { name, version } })
}

export function createPrompt(data: PromptCreate) {
  return client.post<PromptItem>('/prompts', data)
}

export function updatePrompt(id: string, data: PromptUpdate) {
  return client.put<PromptItem>(`/prompts/${id}`, data)
}

export function deletePrompt(id: string) {
  return client.delete(`/prompts/${id}`)
}

/** 根据描述/文案用 AI 生成提示词，返回名称（第一行）与模板正文 */
export function aiGeneratePrompt(description: string) {
  return client.post<{ name: string; content: string }>('/prompts/ai-generate', { description })
}

/** 基于提示词模板内容，AI 生成英文名称（使用 prompt_name_generator） */
export function aiGeneratePromptName(content: string) {
  return client.post<{ name: string }>('/prompts/ai-generate-name', { content })
}

/** 基于当前提示词与用户修改描述，AI 优化并返回修改后内容 */
export function aiOptimizePrompt(content: string, description: string) {
  return client.post<{ content: string }>('/prompts/ai-optimize', { content, description })
}

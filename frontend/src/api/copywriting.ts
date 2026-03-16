/**
 * 营销文案生成 API（POST /copywriting/generate）
 */

import client from './client'

export interface GenerateCopywritingRequest {
  product_id: string
}

export interface CopywritingItem {
  title: string
  body: string
}

export interface GenerateCopywritingResponse {
  copywriting: CopywritingItem[]
}

export function generateCopywriting(data: GenerateCopywritingRequest) {
  return client.post<GenerateCopywritingResponse>('/copywriting/generate', data)
}

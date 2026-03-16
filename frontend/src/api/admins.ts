/**
 * 管理员列表 API（路径前缀与后端 /admins 一致）
 */

import client from './client'

export interface AdminItem {
  id: string
  username: string
  role: string
  created_at: string
}

export async function listAdmins(): Promise<AdminItem[]> {
  const res = await client.get<AdminItem[]>('/admins')
  return res.data ?? []
}

/**
 * 登录 API（仅登录，不支持注册）
 */

import { client } from './client'

export interface LoginRequest {
  username: string
  password: string
}

export interface LoginResponse {
  token: string
  user: { id: string; username: string; role: string }
}

/** 登录：成功时返回 { token, user }，失败抛错 */
export async function loginApi(data: LoginRequest): Promise<LoginResponse> {
  const res = await client.post<LoginResponse>('/auth/login', data)
  return res.data as LoginResponse
}

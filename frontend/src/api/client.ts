/**
 * Axios HTTP client configuration
 */

import axios from 'axios'
import type { AxiosInstance, AxiosError } from 'axios'
import { ElMessage } from 'element-plus'

const baseURL: string = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export const client: AxiosInstance = axios.create({
  baseURL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
    'Cache-Control': 'no-cache',
    'Pragma': 'no-cache',
  },
})

// Request interceptor：附带登录 token
client.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('sparkflow_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 统一 API 响应格式：成功 { code: 0, data, message }，错误 { code, data: null, message }
// 成功时把 response.data 解包为业务 data，便于业务层继续用 response.data 取数
client.interceptors.response.use(
  (response) => {
    const body = response.data as { code?: number; data?: unknown; message?: string }
    if (body && typeof body.code === 'number' && body.code === 0) {
      response.data = body.data
    }
    return response
  },
  (error: AxiosError) => {
    const status = error.response?.status
    const isLoginRequest = error.config?.url?.includes?.('/auth/login')
    if (status === 401 && !isLoginRequest) {
      localStorage.removeItem('sparkflow_token')
      localStorage.removeItem('sparkflow_user')
      window.location.hash = '#/login'
    }
    const data = error.response?.data as { code?: number; message?: string; detail?: string } | undefined
    const message = data?.message ?? data?.detail ?? (typeof data === 'string' ? data : error.message)
    ElMessage.error({ message: message || '请求失败', duration: 5000 })
    return Promise.reject(error)
  }
)

export default client

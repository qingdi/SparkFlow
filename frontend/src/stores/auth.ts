/**
 * 登录态：token、用户信息；仅登录可用，不支持注册。
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { loginApi } from '@/api/auth'

const TOKEN_KEY = 'sparkflow_token'
const USER_KEY = 'sparkflow_user'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem(TOKEN_KEY))
  let initialUser: { id: string; username: string; role: string } | null = null
  try {
    const raw = localStorage.getItem(USER_KEY)
    if (raw) initialUser = JSON.parse(raw)
  } catch {
    /* ignore */
  }
  const user = ref<{ id: string; username: string; role: string } | null>(initialUser)

  const isLoggedIn = computed(() => !!token.value)

  function setAuth(t: string, u: { id: string; username: string; role: string }) {
    token.value = t
    user.value = u
    localStorage.setItem(TOKEN_KEY, t)
    localStorage.setItem(USER_KEY, JSON.stringify(u))
  }

  function clearAuth() {
    token.value = null
    user.value = null
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  }

  async function login(username: string, password: string) {
    const res = await loginApi({ username, password })
    setAuth(res.token, res.user)
    return res
  }

  function logout() {
    clearAuth()
  }

  return { token, user, isLoggedIn, login, logout, setAuth, clearAuth }
})

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getMe, login as apiLogin, register as apiRegister } from '../api/auth'
import { useGenerationStore } from './generation'
import router from '../router'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('token') || '')
  const user = ref<Record<string, unknown> | null>(null)

  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const quotaRemaining = computed(() => {
    if (!user.value) return 0
    return (user.value.quota_daily as number) - (user.value.quota_used_today as number)
  })

  async function login(username: string, password: string) {
    const t = await apiLogin(username, password)
    token.value = t
    localStorage.setItem('token', t)
    await fetchUser()
    router.push('/')
  }

  async function register(username: string, password: string, inviteCode: string) {
    const t = await apiRegister(username, password, inviteCode)
    token.value = t
    localStorage.setItem('token', t)
    await fetchUser()
    router.push('/')
  }

  async function fetchUser() {
    try {
      user.value = await getMe()
    } catch {
      logout()
    }
  }

  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
    const gen = useGenerationStore()
    gen.reset()
    router.push('/login')
  }

  return { token, user, isLoggedIn, isAdmin, quotaRemaining, login, register, fetchUser, logout }
})

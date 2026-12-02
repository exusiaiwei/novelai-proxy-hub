import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getMe, login as apiLogin, register as apiRegister, type UserProfile } from '../api/auth'
import { useGenerationStore } from './generation'
import router from '../router'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('token') || '')
  const user = ref<UserProfile | null>(null)
  const initialized = ref(false)

  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const isVip = computed(() => Boolean(user.value?.is_vip || user.value?.role === 'admin'))

  const quotaRemaining = computed(() => {
    if (!user.value) return 0
    return Math.max(0, user.value.quota_daily - user.value.quota_used_today)
  })

  const v5DailyRemaining = computed(() => {
    if (!user.value || !isVip.value) return 0
    return Math.max(0, user.value.v5_quota_daily - user.value.v5_used_today)
  })

  const v5WeeklyRemaining = computed(() => {
    if (!user.value || !isVip.value) return 0
    if (user.value.v5_quota_weekly <= 0) return Infinity
    return Math.max(0, user.value.v5_quota_weekly - user.value.v5_used_week)
  })

  const anlasRemaining = computed(() => {
    if (!user.value) return 0
    return Math.max(0, user.value.anlas_monthly - user.value.anlas_used_month)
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
    if (!token.value) {
      initialized.value = true
      return
    }
    try {
      user.value = await getMe()
    } catch {
      logout()
    } finally {
      initialized.value = true
    }
  }

  function logout() {
    token.value = ''
    user.value = null
    initialized.value = true
    localStorage.removeItem('token')
    const gen = useGenerationStore()
    gen.reset()
    router.push('/login')
  }

  return {
    token,
    user,
    initialized,
    isLoggedIn,
    isAdmin,
    isVip,
    quotaRemaining,
    v5DailyRemaining,
    v5WeeklyRemaining,
    anlasRemaining,
    login,
    register,
    fetchUser,
    logout,
  }
})

import api from './client'

export interface UserProfile {
  id: number
  username: string
  role: 'user' | 'admin'
  is_vip: boolean
  quota_daily: number
  quota_used_today: number
  quota_reset_date: string
  v5_quota_daily: number
  v5_used_today: number
  v5_quota_weekly: number
  v5_used_week: number
  v5_reset_week: string
  anlas_monthly: number
  anlas_used_month: number
  anlas_reset_month: string
  is_active: boolean
  created_at: string
  invited_by_username?: string | null
  api_token?: string | null
}

export interface GenerationLogItem {
  id: number
  username: string
  prompt: string
  negative_prompt?: string | null
  model: string
  sampler: string
  steps: number
  scale: number
  width: number
  height: number
  seed?: number | null
  status: string
  error_message?: string | null
  cost_anlas: number
  source: 'web' | 'proxy'
  endpoint: string
  is_v5: boolean
  created_at: string
  completed_at?: string | null
}

export interface UserDashboard {
  user: UserProfile
  total_generations: number
  generations_today: number
  v5_generations_total: number
  recent_logs: GenerationLogItem[]
}

export async function login(username: string, password: string): Promise<string> {
  const { data } = await api.post('/auth/login', { username, password })
  return data.access_token as string
}

export async function register(username: string, password: string, invite_code: string): Promise<string> {
  const { data } = await api.post('/auth/register', { username, password, invite_code, agree_tos: true })
  return data.access_token as string
}

export async function getMe(): Promise<UserProfile> {
  const { data } = await api.get('/auth/me')
  return data
}

export async function getDashboard(): Promise<UserDashboard> {
  const { data } = await api.get('/auth/dashboard')
  return data
}

export async function regenerateToken(): Promise<string> {
  const { data } = await api.post('/auth/regenerate-token')
  return data.api_token as string
}

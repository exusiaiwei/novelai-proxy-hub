import api from './client'
import type { GenerationLogItem, UserProfile } from './auth'

export interface InviteCodeItem {
  id: number
  code: string
  created_by_username: string
  used_by_username?: string | null
  used_at?: string | null
  created_at: string
  grants_vip: boolean
  vip_v5_daily?: number | null
  vip_v5_weekly?: number | null
  note?: string | null
}

export interface AdminStats {
  total_users: number
  active_users: number
  vip_users: number
  generations_today: number
  v5_generations_today: number
  v5_generations_week: number
  queue_length: number
}

export interface UpstreamStatus {
  available: boolean
  tier?: string | null
  active?: boolean | null
  fixed_anlas?: number | null
  purchased_anlas?: number | null
  total_anlas?: number | null
  error?: string | null
}

export async function fetchUsers(): Promise<UserProfile[]> {
  const { data } = await api.get('/admin/users')
  return data
}

export async function updateUser(userId: number, update: Record<string, unknown>): Promise<UserProfile> {
  const { data } = await api.patch(`/admin/users/${userId}`, update)
  return data
}

export async function createInviteCodes(payload: {
  count: number
  grants_vip: boolean
  vip_v5_daily?: number | null
  vip_v5_weekly?: number | null
  note?: string | null
}): Promise<InviteCodeItem[]> {
  const { data } = await api.post('/admin/invite-codes', payload)
  return data
}

export async function deleteInviteCode(codeId: number) {
  const { data } = await api.delete(`/admin/invite-codes/${codeId}`)
  return data
}

export async function fetchInviteCodes(): Promise<InviteCodeItem[]> {
  const { data } = await api.get('/admin/invite-codes')
  return data
}

export async function fetchLogs(
  page = 1,
  size = 50,
  filters?: { username?: string; source?: string; v5_only?: boolean }
): Promise<GenerationLogItem[]> {
  const params: Record<string, unknown> = { page, size }
  if (filters?.username) params.username = filters.username
  if (filters?.source && filters.source !== 'all') params.source = filters.source
  if (filters?.v5_only) params.v5_only = true
  const { data } = await api.get('/admin/logs', { params })
  return data
}

export async function fetchStats(): Promise<AdminStats> {
  const { data } = await api.get('/admin/stats')
  return data
}

export async function fetchUpstreamStatus(refresh = false): Promise<UpstreamStatus> {
  const { data } = await api.get('/admin/upstream-status', { params: { refresh } })
  return data
}

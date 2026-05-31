import api from './client'

export async function fetchUsers() {
  const { data } = await api.get('/admin/users')
  return data
}

export async function updateUser(userId: number, update: Record<string, unknown>) {
  const { data } = await api.patch(`/admin/users/${userId}`, update)
  return data
}

export async function createInviteCodes(count: number) {
  const { data } = await api.post('/admin/invite-codes', { count })
  return data
}

export async function fetchInviteCodes() {
  const { data } = await api.get('/admin/invite-codes')
  return data
}

export async function fetchLogs(page = 1, size = 50, username?: string) {
  const params: Record<string, unknown> = { page, size }
  if (username) params.username = username
  const { data } = await api.get('/admin/logs', { params })
  return data
}

export async function fetchStats() {
  const { data } = await api.get('/admin/stats')
  return data
}

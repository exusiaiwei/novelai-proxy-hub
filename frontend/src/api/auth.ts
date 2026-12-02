import api from './client'

export async function login(username: string, password: string) {
  const { data } = await api.post('/auth/login', { username, password })
  return data.access_token as string
}

export async function register(username: string, password: string, invite_code: string) {
  const { data } = await api.post('/auth/register', { username, password, invite_code, agree_tos: true })
  return data.access_token as string
}

export async function getMe() {
  const { data } = await api.get('/auth/me')
  return data
}

export async function getDashboard() {
  const { data } = await api.get('/auth/dashboard')
  return data
}

export async function regenerateToken() {
  const { data } = await api.post('/auth/regenerate-token')
  return data.api_token as string
}

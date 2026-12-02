import axios from 'axios'
import router from '../router'

const api = axios.create({
  baseURL: '/api',
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

const PUBLIC_PATHS = ['/login', '/register', '/terms', '/privacy']

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      const current = router.currentRoute.value.path
      if (!PUBLIC_PATHS.includes(current)) {
        router.push('/login')
      }
    }
    return Promise.reject(error)
  }
)

export default api

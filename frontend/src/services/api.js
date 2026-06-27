/**
 * Axios-based API client for ReviewGuard-AI.
 * Automatically attaches Authorization header from localStorage.
 * Handles 401 responses by clearing auth state.
 */
import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000, // 60s for batch uploads
  headers: { 'Content-Type': 'application/json' },
})

// Attach JWT to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Handle 401 globally
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
    }
    return Promise.reject(err)
  }
)

// ── Auth ───────────────────────────────────────────────────────────────────────
export const authAPI = {
  register: (data) => api.post('/auth/register', data),
  login: (data) => api.post('/auth/login', data),
  me: () => api.get('/auth/me'),
}

// ── Prediction ─────────────────────────────────────────────────────────────────
export const predictAPI = {
  single: (data) => api.post('/predict', data),
  upload: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

// ── Analytics ──────────────────────────────────────────────────────────────────
export const analyticsAPI = {
  dashboard: () => api.get('/analytics/dashboard'),
  models: () => api.get('/analytics/models'),
}

// ── History ────────────────────────────────────────────────────────────────────
export const historyAPI = {
  list: (params) => api.get('/history', { params }),
  detail: (id) => api.get(`/history/${id}`),
  delete: (id) => api.delete(`/history/${id}`),
}

// ── Health ─────────────────────────────────────────────────────────────────────
export const healthAPI = {
  check: () => api.get('/health'),
}

export default api

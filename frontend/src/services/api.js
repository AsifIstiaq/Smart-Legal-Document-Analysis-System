import axios from 'axios'

const TOKEN_KEY = 'sld_token'
export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || '', timeout: 120000 })

api.interceptors.request.use((cfg) => {
  const t = tokenStore.get()
  if (t) cfg.headers.Authorization = `Bearer ${t}`
  return cfg
})

let onUnauthorized = null
export const setUnauthorizedHandler = (fn) => { onUnauthorized = fn }

api.interceptors.response.use(
  (r) => r,
  (err) => {
    const url = err.config?.url || ''
    if (err.response?.status === 401 && !url.includes('/auth/login') && !url.includes('/auth/register')) {
      tokenStore.clear()
      onUnauthorized && onUnauthorized()
    }
    return Promise.reject(err)
  },
)

export const errMsg = (e) =>
  e.response?.data?.error || (e.code === 'ERR_NETWORK' ? 'Cannot reach the server. Is the Flask backend running (see backend/.env PORT and the Vite proxy)?' : e.message || 'Something went wrong')

export const AuthAPI = {
  register: (d) => api.post('/api/auth/register', d).then((r) => r.data),
  login: (d) => api.post('/api/auth/login', d).then((r) => r.data),
  logout: () => api.post('/api/auth/logout').then((r) => r.data),
  me: () => api.get('/api/auth/me').then((r) => r.data),
  updateProfile: (d) => api.put('/api/users/profile', d).then((r) => r.data),
}
export const DocsAPI = {
  list: (params) => api.get('/api/documents', { params }).then((r) => r.data),
  get: (id) => api.get(`/api/documents/${id}`).then((r) => r.data),
  upload: (file, title, analyze, onProgress, extra = {}) => {
    const fd = new FormData()
    fd.append('file', file)
    if (title) fd.append('title', title)
    if (extra.document_category) fd.append('document_category', extra.document_category)
    if (extra.source_note) fd.append('source_note', extra.source_note)
    fd.append('analyze', analyze ? 'true' : 'false')
    return api.post('/api/documents', fd, { onUploadProgress: (e) => onProgress && e.total && onProgress(Math.round((e.loaded * 100) / e.total)) }).then((r) => r.data)
  },
  rename: (id, title) => api.put(`/api/documents/${id}`, { title }).then((r) => r.data),
  setCategory: (id, document_category) => api.put(`/api/documents/${id}`, { document_category }).then((r) => r.data),
  legal: (id) => api.get(`/api/documents/${id}/legal`).then((r) => r.data),
  remove: (id) => api.delete(`/api/documents/${id}`).then((r) => r.data),
  text: (id) => api.get(`/api/documents/${id}/text`).then((r) => r.data),
  analyze: (id, summary_length = 'medium') => api.post(`/api/documents/${id}/analyze`, { summary_length }).then((r) => r.data),
  analysis: (id) => api.get(`/api/documents/${id}/analysis`).then((r) => r.data),
  clauses: (id) => api.get(`/api/documents/${id}/clauses`).then((r) => r.data),
  summary: (id) => api.get(`/api/documents/${id}/summary`).then((r) => r.data),
  makeSummary: (id, length) => api.post(`/api/documents/${id}/summary`, { length }).then((r) => r.data),
  download: (id) => api.get(`/api/documents/${id}/file`, { responseType: 'blob' }).then((r) => r.data),
}
export const CompareAPI = {
  create: (a, b) => api.post('/api/comparisons', { document_a_id: a, document_b_id: b }).then((r) => r.data),
  list: () => api.get('/api/comparisons').then((r) => r.data),
  get: (id) => api.get(`/api/comparisons/${id}`).then((r) => r.data),
  remove: (id) => api.delete(`/api/comparisons/${id}`).then((r) => r.data),
}
export const SearchAPI = {
  run: (query, document_ids) => api.post('/api/search', { query, document_ids }).then((r) => r.data),
  history: () => api.get('/api/search/history').then((r) => r.data),
  clear: () => api.delete('/api/search/history').then((r) => r.data),
}
export const LegalAPI = {
  corpus: () => api.get('/api/legal/corpus').then((r) => r.data),
  provision: (key) => api.get(`/api/legal/provisions/${encodeURIComponent(key)}`).then((r) => r.data),
  search: (q) => api.get('/api/legal/search', { params: { q } }).then((r) => r.data),
}
export const MiscAPI = {
  taxonomy: () => api.get('/api/meta/taxonomy').then((r) => r.data),
  dashboard: () => api.get('/api/dashboard').then((r) => r.data),
  history: () => api.get('/api/analysis/history').then((r) => r.data),
  modelInfo: () => api.get('/api/ml/model-info').then((r) => r.data),
  health: () => api.get('/api/health').then((r) => r.data),
}
export default api

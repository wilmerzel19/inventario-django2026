const API_BASE = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api').replace(/\/$/, '')

const ACCESS_KEY = 'sip_access_token'
const REFRESH_KEY = 'sip_refresh_token'

export const tokenStore = {
  getAccess: () => localStorage.getItem(ACCESS_KEY) || '',
  getRefresh: () => localStorage.getItem(REFRESH_KEY) || '',
  set(access, refresh) {
    if (access) localStorage.setItem(ACCESS_KEY, access)
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh)
  },
  clear() { localStorage.removeItem(ACCESS_KEY); localStorage.removeItem(REFRESH_KEY) },
}

async function parseResponse(response) {
  if (response.status === 204) return null
  const type = response.headers.get('content-type') || ''
  if (type.includes('application/json')) return response.json()
  const text = await response.text()
  return text ? { detail: text } : null
}

async function refreshAccess() {
  const refresh = tokenStore.getRefresh()
  if (!refresh) return ''
  const response = await fetch(`${API_BASE}/auth/refresh/`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ refresh }),
  })
  if (!response.ok) { tokenStore.clear(); return '' }
  const data = await response.json()
  tokenStore.set(data.access, data.refresh || refresh)
  return data.access
}

export async function apiFetch(path, options = {}, retry = true) {
  const isForm = options.body instanceof FormData
  const headers = { ...(isForm ? {} : { 'Content-Type': 'application/json' }), ...(options.headers || {}) }
  const access = tokenStore.getAccess()
  if (access && !options.public) headers.Authorization = `Bearer ${access}`
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (response.status === 401 && retry && !options.public) {
    const next = await refreshAccess()
    if (next) return apiFetch(path, options, false)
  }
  const data = await parseResponse(response)
  if (!response.ok) {
    const detail = data?.detail || data?.message || (data && typeof data === 'object' ? Object.values(data).flat().join(' ') : '') || `Error HTTP ${response.status}`
    const err = new Error(detail)
    err.status = response.status
    err.data = data
    throw err
  }
  return data
}

export const authApi = {
  register: (payload) => apiFetch('/auth/register/', { method: 'POST', body: JSON.stringify(payload), public: true }),
  login: (payload) => apiFetch('/auth/login/', { method: 'POST', body: JSON.stringify(payload), public: true }),
  google: (credential) => apiFetch('/auth/google/', { method: 'POST', body: JSON.stringify({ credential }), public: true }),
  me: () => apiFetch('/auth/me/'),
}

export const resources = {
  list: (name) => apiFetch(`/${name}/`),
  get: (name, id) => apiFetch(`/${name}/${id}/`),
  create: (name, payload, form = false) => apiFetch(`/${name}/`, { method: 'POST', body: form ? payload : JSON.stringify(payload) }),
  update: (name, id, payload, form = false) => apiFetch(`/${name}/${id}/`, { method: 'PATCH', body: form ? payload : JSON.stringify(payload) }),
  remove: (name, id) => apiFetch(`/${name}/${id}/`, { method: 'DELETE' }),
}

export const businessApi = {
  checkout: (payload) => apiFetch('/sales/checkout/', { method: 'POST', body: JSON.stringify(payload) }),
  publicCatalog: (slug) => apiFetch(`/catalog/${encodeURIComponent(slug)}/`, { public: true }),
}

export { API_BASE }

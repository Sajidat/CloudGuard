const API = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'
export function setToken(token) { if (token) localStorage.setItem('cloudguard_token', token); else localStorage.removeItem('cloudguard_token') }
export function getToken() { return localStorage.getItem('cloudguard_token') }
export async function api(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const response = await fetch(`${API}${path}`, { ...options, headers })
  const body = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (response.status === 401) setToken(null)
    const detail = Array.isArray(body.detail) ? body.detail.map(x => x.msg || x.message || JSON.stringify(x)).join(' ; ') : (body.detail || body.message)
    throw new Error(detail || `Erreur HTTP ${response.status}`)
  }
  return body
}

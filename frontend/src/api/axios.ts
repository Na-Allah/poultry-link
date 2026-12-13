import axios from 'axios'

export function getApiBaseUrl() {
  const configured = import.meta.env.VITE_API_URL as string | undefined
  if (configured) {
    try {
      const configuredUrl = new URL(configured)
      if (configuredUrl.hostname === 'localhost' || configuredUrl.hostname === '127.0.0.1') {
        return `${configuredUrl.protocol}//${window.location.hostname}:${configuredUrl.port || '8000'}${configuredUrl.pathname.replace(/\/$/, '')}`
      }
    } catch {
      return configured
    }
  }
  return `${window.location.protocol}//${window.location.hostname}:8000/api/v1`
}

const api = axios.create({
  baseURL: getApiBaseUrl(),
})

let accessToken: string | null = null
let refreshPromise: Promise<string | null> | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
}

async function refreshAccessToken() {
  const refresh = async () => {
    for (let attempt = 0; attempt < 2; attempt += 1) {
      const currentRefresh = localStorage.getItem('poultry_link_refresh')
      if (!currentRefresh) return null

      try {
        const response = await axios.post(`${getApiBaseUrl()}/auth/refresh/`, {
          refresh: currentRefresh,
        })
        const nextAccess = response.data.access as string
        setAccessToken(nextAccess)
        if (response.data.refresh) {
          localStorage.setItem('poultry_link_refresh', response.data.refresh)
        }
        return nextAccess
      } catch {
        const latestRefresh = localStorage.getItem('poultry_link_refresh')
        if (latestRefresh && latestRefresh !== currentRefresh) continue

        localStorage.removeItem('poultry_link_refresh')
        setAccessToken(null)
        window.dispatchEvent(new Event('auth:logout'))
        return null
      }
    }

    return null
  }

  if (navigator.locks) {
    return navigator.locks.request('poultry-link-refresh-token', refresh)
  }
  return refresh()
}

api.interceptors.request.use((config) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    if (error.response?.status !== 401 || original?._retry) {
      return Promise.reject(error)
    }
    original._retry = true
    if (!localStorage.getItem('poultry_link_refresh')) return Promise.reject(error)

    if (!refreshPromise) {
      refreshPromise = refreshAccessToken().finally(() => {
        refreshPromise = null
      })
    }

    const nextAccess = await refreshPromise
    if (!nextAccess) return Promise.reject(error)
    original.headers.Authorization = `Bearer ${nextAccess}`
    return api(original)
  },
)

export default api

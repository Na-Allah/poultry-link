import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import api, { setAccessToken } from '../../api/axios'
import { fetchMe, login as loginRequest, type AuthTokens, type UserProfile } from './auth'

type AuthContextValue = {
  user: UserProfile | null
  loading: boolean
  login: (identifier: string, password: string) => Promise<void>
  logout: () => Promise<void>
  updateUser: (user: UserProfile) => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null)
  const [loading, setLoading] = useState(true)

  const logout = async () => {
    const refresh = localStorage.getItem('poultry_link_refresh')
    if (refresh) {
      try {
        await api.post('/auth/logout/', { refresh })
      } catch {
        // Local logout still succeeds if the server session has already expired.
      }
    }
    localStorage.removeItem('poultry_link_refresh')
    setAccessToken(null)
    setUser(null)
  }

  useEffect(() => {
    const handleLogout = () => logout()
    window.addEventListener('auth:logout', handleLogout)
    const restore = async () => {
      const refresh = localStorage.getItem('poultry_link_refresh')
      if (!refresh) {
        setLoading(false)
        return
      }
      try {
        const response = await fetchMe()
        setUser(response)
      } catch {
        logout()
      } finally {
        setLoading(false)
      }
    }
    void restore()
    return () => window.removeEventListener('auth:logout', handleLogout)
  }, [])

  const login = async (identifier: string, password: string) => {
    const tokens: AuthTokens = await loginRequest(identifier, password)
    localStorage.setItem('poultry_link_refresh', tokens.refresh)
    setAccessToken(tokens.access)
    setUser(await fetchMe())
  }

  const updateUser = (updatedUser: UserProfile) => setUser(updatedUser)
  const value = useMemo(
    () => ({ user, loading, login, logout, updateUser }),
    [user, loading],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}

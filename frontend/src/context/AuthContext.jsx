import { useCallback, useEffect, useState } from 'react'
import { setUnauthorizedHandler } from '../services/apiClient'
import { fetchCurrentUser, loginUser } from '../services/authService'
import { AuthContext } from './authContextValue'

const TOKEN_STORAGE_KEY = 'eventora_access_token'

/**
 * AuthProvider stores the bearer token in sessionStorage (tab-scoped persistence;
 * trade-offs documented in README/Day 4 report) and always retrieves authoritative
 * user identity & role from GET /api/auth/me rather than decoding JWT claims client-side.
 */
export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => sessionStorage.getItem(TOKEN_STORAGE_KEY))
  const [user, setUser] = useState(null)
  const [isInitializing, setIsInitializing] = useState(() =>
    Boolean(sessionStorage.getItem(TOKEN_STORAGE_KEY)),
  )
  const [sessionExpiredMessage, setSessionExpiredMessage] = useState('')

  const clearAuth = useCallback((expiredNotice = '') => {
    sessionStorage.removeItem(TOKEN_STORAGE_KEY)
    setToken(null)
    setUser(null)
    setIsInitializing(false)
    setSessionExpiredMessage(expiredNotice)
  }, [])

  useEffect(() => {
    setUnauthorizedHandler((message) => {
      clearAuth(message)
    })
    return () => setUnauthorizedHandler(null)
  }, [clearAuth])

  useEffect(() => {
    if (!token) {
      return undefined
    }

    let active = true
    fetchCurrentUser(token)
      .then((profile) => {
        if (active) {
          setUser(profile)
          setIsInitializing(false)
        }
      })
      .catch(() => {
        if (active) {
          clearAuth('Your session has expired. Please sign in again.')
        }
      })

    return () => {
      active = false
    }
  }, [token, clearAuth])

  const login = useCallback(async ({ email, password }) => {
    const tokenResp = await loginUser({ email, password })
    const accessToken = tokenResp.access_token
    const profile = await fetchCurrentUser(accessToken)
    sessionStorage.setItem(TOKEN_STORAGE_KEY, accessToken)
    setToken(accessToken)
    setUser(profile)
    setIsInitializing(false)
    setSessionExpiredMessage('')
    return profile
  }, [])

  const logout = useCallback(() => {
    clearAuth('')
  }, [clearAuth])

  const clearSessionExpired = useCallback(() => {
    setSessionExpiredMessage('')
  }, [])

  return (
    <AuthContext.Provider
      value={{
        token,
        user,
        isAuthenticated: Boolean(token && user),
        isAdmin: user?.role === 'ADMIN',
        isInitializing,
        sessionExpiredMessage,
        login,
        logout,
        clearSessionExpired,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

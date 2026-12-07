import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { AuthAPI, setUnauthorizedHandler, tokenStore } from '../services/api'

const Ctx = createContext(null)
export const useAuth = () => useContext(Ctx)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(!!tokenStore.get())

  useEffect(() => {
    setUnauthorizedHandler(() => setUser(null))
    if (!tokenStore.get()) return
    AuthAPI.me().then((d) => setUser(d.user)).catch(() => tokenStore.clear()).finally(() => setLoading(false))
  }, [])

  const login = useCallback(async (email, password) => {
    const d = await AuthAPI.login({ email, password }); tokenStore.set(d.token); setUser(d.user); return d.user
  }, [])
  const register = useCallback(async (name, email, password) => {
    const d = await AuthAPI.register({ name, email, password }); tokenStore.set(d.token); setUser(d.user); return d.user
  }, [])
  const logout = useCallback(async () => {
    try { await AuthAPI.logout() } catch { /* token may already be invalid */ }
    tokenStore.clear(); setUser(null)
  }, [])

  return <Ctx.Provider value={{ user, setUser, loading, login, register, logout }}>{children}</Ctx.Provider>
}

import { createContext, useContext, useEffect, useState } from 'react'
import { authApi, resources, tokenStore } from '../lib/api'
import { requestGoogleCredential } from '../lib/googleIdentity'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [store, setStore] = useState(null)
  const [loading, setLoading] = useState(true)

  async function bootstrap() {
    if (!tokenStore.getAccess() && !tokenStore.getRefresh()) { setLoading(false); return }
    try {
      const data = await authApi.me()
      setUser(data.user); setStore(data.store)
    } catch (error) {
      console.error('Sesión inválida:', error)
      tokenStore.clear(); setUser(null); setStore(null)
    } finally { setLoading(false) }
  }

  useEffect(() => { bootstrap() }, [])

  function acceptSession(data) {
    tokenStore.set(data.access, data.refresh)
    setUser(data.user); setStore(data.store)
    return data.user
  }

  async function login(email, password) { return acceptSession(await authApi.login({ email, password })) }
  async function register(email, password, storeName) { return acceptSession(await authApi.register({ email, password, storeName })) }
  async function loginWithGoogle() {
    const credential = await requestGoogleCredential()
    return acceptSession(await authApi.google(credential))
  }
  async function reloadStore() {
    const value = await resources.list('store')
    setStore(value)
    return value
  }
  async function logout() { tokenStore.clear(); setUser(null); setStore(null) }

  return <AuthContext.Provider value={{ user, store, setStore, reloadStore, loading, login, register, loginWithGoogle, logout }}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)

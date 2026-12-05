import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '@/services/api'
import type { AuthResponse, UserProfile } from '@/types'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem('pn_access_token'))
  const cachedUser = localStorage.getItem('pn_user_cache')
  const user = ref<UserProfile | null>(cachedUser ? (JSON.parse(cachedUser) as UserProfile) : null)
  const loading = ref(false)
  const initialized = ref(false)

  const isAuthenticated = computed(() => Boolean(token.value && user.value))
  const permissions = computed(() => new Set(user.value?.permissions || []))

  function hasPermission(perm: string): boolean {
    return permissions.value.has(perm)
  }

  function hasAnyPermission(perms: string[]): boolean {
    return perms.some((p) => permissions.value.has(p))
  }

  function setSession(data: AuthResponse) {
    token.value = data.access_token
    user.value = data.user
    localStorage.setItem('pn_access_token', data.access_token)
    localStorage.setItem('pn_user_cache', JSON.stringify(data.user))
  }

  function setUser(updated: UserProfile) {
    user.value = updated
    localStorage.setItem('pn_user_cache', JSON.stringify(updated))
  }

  async function login(email: string, password: string) {
    loading.value = true
    try {
      const { data } = await api.post<AuthResponse>('/auth/login', { email, password })
      setSession(data)
      initialized.value = true
      return data
    } finally {
      loading.value = false
    }
  }

  async function register(payload: {
    email: string
    password: string
    apellidos_nombres: string
    cedula: string
    grado?: string
    cargo?: string
    dependencia_id?: string
    crear_nueva_direccion?: boolean
    nueva_direccion_nombre?: string
    nueva_direccion_siglas?: string
    nueva_direccion_guarnicion?: string
  }) {
    loading.value = true
    try {
      const { data } = await api.post<AuthResponse>('/auth/register', payload)
      setSession(data)
      initialized.value = true
      return data
    } finally {
      loading.value = false
    }
  }

  async function fetchMe() {
    if (!token.value) {
      initialized.value = true
      return null
    }
    try {
      const { data } = await api.get<UserProfile>('/auth/me')
      setUser(data)
      initialized.value = true
      return data
    } catch {
      logout()
      initialized.value = true
      return null
    }
  }

  function logout() {
    token.value = null
    user.value = null
    localStorage.removeItem('pn_access_token')
    localStorage.removeItem('pn_user_cache')
  }

  return {
    token,
    user,
    loading,
    initialized,
    isAuthenticated,
    permissions,
    hasPermission,
    hasAnyPermission,
    setUser,
    login,
    register,
    fetchMe,
    logout,
  }
})

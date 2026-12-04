import { computed } from 'vue'
import { useAuthStore } from '@/stores/auth'

export function usePermissions() {
  const auth = useAuthStore()

  const can = (permission: string) => auth.hasPermission(permission)
  const canAny = (permissions: string[]) => auth.hasAnyPermission(permissions)
  const role = computed(() => auth.user?.role || 'consulta')
  const isAdmin = computed(() => auth.user?.role === 'super_admin')
  const isManager = computed(() =>
    ['super_admin', 'comandante', 'jefe_dependencia'].includes(auth.user?.role || ''),
  )

  return { can, canAny, role, isAdmin, isManager }
}

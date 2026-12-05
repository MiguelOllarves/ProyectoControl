import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/auth/LoginView.vue'),
      meta: { guestOnly: true, title: 'Iniciar Sesión' },
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('@/views/auth/RegisterView.vue'),
      meta: { guestOnly: true, title: 'Registro de Dirección / Usuario' },
    },
    {
      path: '/forgot-password',
      name: 'forgot-password',
      component: () => import('@/views/auth/ForgotPasswordView.vue'),
      meta: { guestOnly: true, title: 'Recuperar Contraseña' },
    },
    {
      path: '/',
      redirect: '/dashboard',
    },
    {
      path: '/dashboard',
      name: 'dashboard',
      component: () => import('@/views/DashboardView.vue'),
      meta: { requiresAuth: true, permission: 'dashboard:view', title: 'Panel de Control' },
    },
    {
      path: '/pase-lista',
      name: 'pase-lista',
      component: () => import('@/views/PaseListaView.vue'),
      meta: { requiresAuth: true, permission: 'personal:view', title: 'Pase de Lista' },
    },
    {
      path: '/gestion',
      name: 'gestion',
      component: () => import('@/views/GestionPersonalView.vue'),
      meta: { requiresAuth: true, permission: 'personal:view', title: 'Gestión de Personal' },
    },
    {
      path: '/boletas',
      name: 'boletas',
      component: () => import('@/views/BoletasView.vue'),
      meta: { requiresAuth: true, permission: 'boletas:view', title: 'Boletas de Permiso' },
    },
    {
      path: '/guardias',
      name: 'guardias',
      component: () => import('@/views/RolesGuardiaView.vue'),
      meta: { requiresAuth: true, permission: 'guardias:view', title: 'Roles de Guardia' },
    },
    {
      path: '/orden-dia',
      name: 'orden-dia',
      component: () => import('@/views/OrdenDiaView.vue'),
      meta: { requiresAuth: true, permission: 'orden_dia:view', title: 'Orden del Día' },
    },
    {
      path: '/comunicaciones',
      name: 'comunicaciones',
      component: () => import('@/views/MediaCenterView.vue'),
      meta: { requiresAuth: true, permission: 'media:view', title: 'Cumpleaños y Esquelas' },
    },
    {
      path: '/organizacion',
      name: 'organizacion',
      component: () => import('@/views/OrganizacionView.vue'),
      meta: { requiresAuth: true, permission: 'organizacion:view', title: 'Organización y Permisos' },
    },
    {
      path: '/dependencias',
      name: 'dependencias',
      component: () => import('@/views/DependenciasView.vue'),
      meta: { requiresAuth: true, permission: 'dependencias:view', title: 'Dependencias y Roles' },
    },
    {
      path: '/automatizaciones',
      name: 'automatizaciones',
      component: () => import('@/views/AutomationsView.vue'),
      meta: { requiresAuth: true, permission: 'automations:view', title: 'Automatizaciones' },
    },
    {
      path: '/actividades',
      name: 'actividades',
      component: () => import('@/views/ActivitiesView.vue'),
      meta: { requiresAuth: true, title: 'Actividades Recientes' },
    },
    {
      path: '/perfil',
      name: 'perfil',
      component: () => import('@/views/ProfileView.vue'),
      meta: { requiresAuth: true, title: 'Mi Perfil' },
    },
    {
      path: '/settings',
      name: 'settings',
      component: () => import('@/views/SettingsView.vue'),
      meta: { requiresAuth: true, title: 'Configuración y Preferencias' },
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/dashboard',
    },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()

  if (!auth.initialized && auth.token) {
    await auth.fetchMe()
  }

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  if (to.meta.guestOnly && auth.isAuthenticated) {
    return { name: 'dashboard' }
  }

  const requiredPerm = to.meta.permission as string | undefined
  if (requiredPerm && auth.isAuthenticated && !auth.hasPermission(requiredPerm)) {
    return { name: 'dashboard' }
  }

  document.title = `${(to.meta.title as string) || 'Inicio'} · ProyectoControl`
  return true
})

export default router

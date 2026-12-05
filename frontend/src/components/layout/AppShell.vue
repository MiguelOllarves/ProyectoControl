<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Activity,
  Bot,
  Building2,
  Cake,
  CalendarDays,
  ChevronDown,
  ClipboardCheck,
  FileCheck2,
  FileText,
  Landmark,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Settings,
  Shield,
  Sliders,
  Sun,
  UserCircle,
  Users,
  X,
} from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'
import { usePreferencesStore } from '@/stores/preferences'
import { usePermissions } from '@/composables/usePermissions'
import { ROLE_META } from '@/utils/rbac'
import { getInitials } from '@/utils/formatters'
import NotificationBell from './NotificationBell.vue'
import PwaInstallBanner from '@/components/common/PwaInstallBanner.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const prefsStore = usePreferencesStore()
const { can } = usePermissions()
const mobileDrawer = ref(false)
const userMenuOpen = ref(false)

const navItems = computed(() => {
  const all = [
    { label: 'Panel de Control', to: '/dashboard', icon: LayoutDashboard, show: can('dashboard:view') },
    { label: 'Pase de Lista', to: '/pase-lista', icon: ClipboardCheck, show: can('personal:view') },
    { label: 'Personal', to: '/gestion', icon: Users, show: can('personal:view') },
    { label: 'Boletas de Permiso', to: '/boletas', icon: FileText, show: can('boletas:view') },
    { label: 'Roles de Guardia', to: '/guardias', icon: CalendarDays, show: can('guardias:view') },
    { label: 'Orden del Día', to: '/orden-dia', icon: FileCheck2, show: can('orden_dia:view') },
    { label: 'Cumpleaños y Esquelas', to: '/comunicaciones', icon: Cake, show: can('media:view') },
    { label: 'Organización', to: '/organizacion', icon: Landmark, show: can('organizacion:view') },
    { label: 'Dependencias', to: '/dependencias', icon: Building2, show: can('dependencias:view') },
    { label: 'Automatización', to: '/automatizaciones', icon: Bot, show: can('automations:view') },
    { label: 'Actividades', to: '/actividades', icon: Activity, show: true },
  ]
  return all.filter((i) => i.show)
})

const mobileBottomItems = computed(() => navItems.value.slice(0, 5))

const roleBadge = computed(() => ROLE_META[auth.user?.role || 'consulta'])

function goToUserRoute(path: string, query?: Record<string, string>) {
  userMenuOpen.value = false
  router.push(query ? { path, query } : { path })
}

function handleLogout() {
  userMenuOpen.value = false
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <div class="min-h-screen flex bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100">
    <!-- Sidebar Escritorio -->
    <aside class="hidden lg:flex lg:flex-col lg:w-64 lg:fixed lg:inset-y-0 border-r border-slate-200 dark:border-slate-800/80 bg-white dark:bg-slate-900/95 z-30">
      <div class="h-16 px-5 flex items-center gap-3 border-b border-slate-200 dark:border-slate-800">
        <div class="h-9 w-9 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-700 flex items-center justify-center text-white shadow-md shadow-emerald-600/20">
          <Shield class="w-5 h-5" />
        </div>
        <div class="min-w-0">
          <p class="font-extrabold text-sm tracking-tight truncate">ProyectoControl</p>
          <p class="text-[10px] font-semibold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
            Control Operativo
          </p>
        </div>
      </div>

      <div class="px-4 py-3 border-b border-slate-200 dark:border-slate-800/80">
        <div class="rounded-xl bg-slate-50 dark:bg-slate-800/60 p-3 space-y-1">
          <p class="text-[10px] uppercase tracking-wider font-semibold text-slate-500">Dirección Activa</p>
          <p class="text-xs font-bold truncate">{{ auth.user?.direccion_nombre || auth.user?.dependencia_nombre || 'Sin asignar' }}</p>
          <p v-if="auth.user?.departamento_nombre" class="text-[10px] text-slate-500 truncate">{{ auth.user.departamento_nombre }}</p>
          <span class="inline-block text-[10px] font-semibold px-2 py-0.5 rounded-full border mt-0.5" :class="roleBadge.badgeClass">
            {{ roleBadge.label }}
          </span>
        </div>
      </div>

      <nav class="flex-1 overflow-y-auto px-3 py-3 space-y-1">
        <RouterLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all"
          :class="
            route.path === item.to
              ? 'bg-emerald-600 text-white shadow-md shadow-emerald-600/25'
              : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
          "
        >
          <component :is="item.icon" class="w-4 h-4 shrink-0" />
          <span class="truncate">{{ item.label }}</span>
        </RouterLink>
      </nav>
    </aside>

    <!-- Drawer Móvil -->
    <Teleport to="body">
      <div v-if="mobileDrawer" class="fixed inset-0 z-[100] lg:hidden flex">
        <div class="fixed inset-0 bg-slate-950/60 backdrop-blur-sm" @click="mobileDrawer = false" />
        <aside class="relative w-72 max-w-[85vw] bg-white dark:bg-slate-900 h-full flex flex-col shadow-2xl z-10">
          <div class="h-16 px-5 flex items-center justify-between border-b border-slate-200 dark:border-slate-800">
            <div class="flex items-center gap-2.5">
              <Shield class="w-6 h-6 text-emerald-500" />
              <span class="font-bold">ProyectoControl</span>
            </div>
            <button type="button" class="p-1.5 rounded-lg text-slate-400" @click="mobileDrawer = false">
              <X class="w-5 h-5" />
            </button>
          </div>
          <nav class="flex-1 overflow-y-auto p-3 space-y-1">
            <RouterLink
              v-for="item in navItems"
              :key="item.to"
              :to="item.to"
              class="flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium"
              :class="route.path === item.to ? 'bg-emerald-600 text-white' : 'text-slate-700 dark:text-slate-300'"
              @click="mobileDrawer = false"
            >
              <component :is="item.icon" class="w-4 h-4" />
              {{ item.label }}
            </RouterLink>
          </nav>
        </aside>
      </div>
    </Teleport>

    <!-- Contenedor Principal -->
    <div class="flex-1 flex flex-col min-w-0 lg:pl-64">
      <!-- Topbar -->
      <header class="sticky top-0 z-20 h-16 px-4 sm:px-6 border-b border-slate-200 dark:border-slate-800/80 bg-white/85 dark:bg-slate-900/85 backdrop-blur-md flex items-center justify-between gap-3 pt-safe">
        <div class="flex items-center gap-3 min-w-0">
          <button
            type="button"
            aria-label="Abrir menú"
            class="lg:hidden p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
            @click="mobileDrawer = true"
          >
            <Menu class="w-5 h-5" />
          </button>
          <div class="min-w-0">
            <h1 class="font-bold text-base sm:text-lg truncate">{{ route.meta.title || 'ProyectoControl' }}</h1>
            <p class="text-[11px] text-slate-500 dark:text-slate-400 hidden sm:block truncate">
              {{ auth.user?.direccion_siglas || auth.user?.dependencia_siglas || 'UNIDAD' }} · {{ roleBadge.scopeDescription }}
            </p>
          </div>
        </div>

        <div class="flex items-center gap-1.5 sm:gap-2">
          <button
            type="button"
            aria-label="Cambiar tema"
            class="p-2 rounded-xl text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
            @click="prefsStore.toggleTheme()"
          >
            <Sun v-if="prefsStore.isDark" class="w-5 h-5 text-amber-400" />
            <Moon v-else class="w-5 h-5 text-slate-700" />
          </button>

          <NotificationBell />

          <!-- Menú desplegable de Usuario -->
          <div class="relative">
            <button
              type="button"
              aria-label="Menú de usuario"
              class="flex items-center gap-2 pl-1.5 pr-2.5 py-1 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 transition"
              @click="userMenuOpen = !userMenuOpen"
            >
              <img
                v-if="auth.user?.avatar_url"
                :src="auth.user.avatar_url"
                alt="Avatar"
                class="h-8 w-8 rounded-full object-cover ring-2 ring-emerald-500/40"
              />
              <div
                v-else
                class="h-8 w-8 rounded-full bg-gradient-to-br from-emerald-500 to-cyan-600 text-white text-xs font-bold flex items-center justify-center"
              >
                {{ getInitials(auth.user?.apellidos_nombres) }}
              </div>
              <div class="hidden md:block text-left max-w-[140px]">
                <p class="text-xs font-semibold truncate">{{ auth.user?.apellidos_nombres }}</p>
                <p class="text-[10px] text-slate-500 truncate">{{ auth.user?.grado || auth.user?.role }}</p>
              </div>
              <ChevronDown class="w-4 h-4 text-slate-400 transition-transform" :class="userMenuOpen ? 'rotate-180' : ''" />
            </button>

            <div v-if="userMenuOpen" class="fixed inset-0 z-40" @click="userMenuOpen = false" />

            <div
              v-if="userMenuOpen"
              class="absolute right-0 mt-2 w-60 z-50 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-2xl overflow-hidden py-1.5"
            >
              <div class="px-4 py-2.5 border-b border-slate-100 dark:border-slate-800">
                <p class="text-xs font-bold truncate">{{ auth.user?.apellidos_nombres }}</p>
                <p class="text-[11px] text-slate-500 truncate">{{ auth.user?.email }}</p>
                <span class="inline-block mt-1 text-[10px] font-semibold px-2 py-0.5 rounded-full border" :class="roleBadge.badgeClass">
                  {{ roleBadge.label }}
                </span>
              </div>

              <div class="py-1">
                <button
                  type="button"
                  class="w-full px-4 py-2 text-left text-xs sm:text-sm font-medium flex items-center gap-2.5 text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
                  @click="goToUserRoute('/perfil')"
                >
                  <UserCircle class="w-4 h-4 text-emerald-500" />
                  Perfil
                </button>
                <button
                  type="button"
                  class="w-full px-4 py-2 text-left text-xs sm:text-sm font-medium flex items-center gap-2.5 text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
                  @click="goToUserRoute('/settings', { tab: 'ajustes' })"
                >
                  <Settings class="w-4 h-4 text-sky-500" />
                  Ajustes
                </button>
                <button
                  type="button"
                  class="w-full px-4 py-2 text-left text-xs sm:text-sm font-medium flex items-center gap-2.5 text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 transition"
                  @click="goToUserRoute('/settings', { tab: 'preferencias' })"
                >
                  <Sliders class="w-4 h-4 text-amber-500" />
                  Preferencias
                </button>
              </div>

              <div class="pt-1 border-t border-slate-100 dark:border-slate-800">
                <button
                  type="button"
                  class="w-full px-4 py-2 text-left text-xs sm:text-sm font-semibold flex items-center gap-2.5 text-rose-600 dark:text-rose-400 hover:bg-rose-500/10 transition"
                  @click="handleLogout"
                >
                  <LogOut class="w-4 h-4" />
                  Cerrar Sesión
                </button>
              </div>
            </div>
          </div>
        </div>
      </header>

      <!-- Main Viewport -->
      <main class="flex-1 p-4 sm:p-6 pb-24 lg:pb-8 max-w-[1600px] w-full mx-auto">
        <PwaInstallBanner />
        <slot />
      </main>

      <!-- Barra de Navegación Inferior Móvil (PWA) -->
      <nav class="lg:hidden fixed bottom-0 inset-x-0 z-30 border-t border-slate-200 dark:border-slate-800 bg-white/95 dark:bg-slate-900/95 backdrop-blur-md pb-safe">
        <div class="grid grid-cols-5 h-16">
          <RouterLink
            v-for="item in mobileBottomItems"
            :key="item.to"
            :to="item.to"
            class="flex flex-col items-center justify-center gap-1 text-[10px] font-semibold transition"
            :class="route.path === item.to ? 'text-emerald-600 dark:text-emerald-400' : 'text-slate-500 dark:text-slate-400'"
          >
            <component :is="item.icon" class="w-5 h-5" />
            <span class="truncate max-w-[64px]">{{ item.label }}</span>
          </RouterLink>
        </div>
      </nav>
    </div>
  </div>
</template>

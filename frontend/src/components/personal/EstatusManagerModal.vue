<script setup lang="ts">
import { reactive, ref } from 'vue'
import { Plus, Trash2, X } from 'lucide-vue-next'
import type { EstatusItem } from '@/types'
import { api, extractApiError } from '@/services/api'
import { useNotificationsStore } from '@/stores/notifications'
import { estatusSchema, extractZodErrors } from '@/utils/validators'

defineProps<{
  open: boolean
  estatusList: EstatusItem[]
}>()

const emit = defineEmits<{
  (e: 'close'): void
  (e: 'changed'): void
}>()

const notif = useNotificationsStore()
const saving = ref(false)
const errors = ref<Record<string, string>>({})

const form = reactive({
  nombre: '',
  codigo_corto: '',
  color_border: '#0ea5e9',
  color_bg: '#f0f9ff',
  color_text: '#0369a1',
  color_dot: '#0ea5e9',
  requiere_fechas: true,
})

async function addEstatus() {
  errors.value = {}
  const parsed = estatusSchema.safeParse({
    ...form,
    codigo_corto: form.codigo_corto || form.nombre.slice(0, 8).toUpperCase(),
  })
  if (!parsed.success) {
    errors.value = extractZodErrors(parsed.error)
    return
  }
  saving.value = true
  try {
    await api.post('/estatus', parsed.data)
    form.nombre = ''
    form.codigo_corto = ''
    notif.pushToast('Estatus creado correctamente', 'success')
    emit('changed')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  } finally {
    saving.value = false
  }
}

async function removeEstatus(item: EstatusItem) {
  try {
    const { data } = await api.delete(`/estatus/${item.id}`)
    notif.pushToast(data.message, 'warning')
    emit('changed')
  } catch (err) {
    notif.pushToast(extractApiError(err), 'error')
  }
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      role="dialog"
      aria-modal="true"
      class="fixed inset-0 z-[105] bg-slate-950/65 backdrop-blur-sm flex items-center justify-center p-4"
      @click.self="emit('close')"
    >
      <div class="w-full max-w-lg rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-2xl p-6 space-y-4">
        <div class="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
          <h2 class="font-bold text-lg">Catálogo Dinámico de Estatus</h2>
          <button type="button" class="text-slate-400 hover:text-slate-200" @click="emit('close')">
            <X class="w-5 h-5" />
          </button>
        </div>

        <form class="space-y-3" @submit.prevent="addEstatus">
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <input
              v-model="form.nombre"
              type="text"
              placeholder="Ej. Comisión Especial"
              class="sm:col-span-2 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm"
            />
            <input
              v-model="form.codigo_corto"
              type="text"
              placeholder="Sigla (COM)"
              class="px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-sm uppercase"
            />
          </div>
          <div class="flex items-center justify-between gap-3">
            <label class="flex items-center gap-2 text-xs">
              Color:
              <input v-model="form.color_border" type="color" class="h-7 w-10 rounded border-0 cursor-pointer" @input="form.color_dot = form.color_border" />
            </label>
            <label class="flex items-center gap-2 text-xs">
              <input v-model="form.requiere_fechas" type="checkbox" class="rounded" />
              Requiere fechas
            </label>
            <button
              type="submit"
              :disabled="saving"
              class="inline-flex items-center gap-1 px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold"
            >
              <Plus class="w-4 h-4" />
              Agregar
            </button>
          </div>
          <p v-if="errors.nombre" class="text-xs text-rose-500">{{ errors.nombre }}</p>
        </form>

        <div class="max-h-64 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800">
          <div v-for="e in estatusList" :key="e.id" class="py-2.5 flex items-center justify-between gap-2 text-sm">
            <div class="flex items-center gap-2.5">
              <span class="h-3 w-3 rounded-full" :style="{ backgroundColor: e.color_dot }" />
              <span class="font-medium">{{ e.nombre }}</span>
              <span class="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-500">{{ e.codigo_corto }}</span>
            </div>
            <span v-if="e.es_sistema || e.es_disponible" class="text-[11px] text-slate-400">Sistema</span>
            <button
              v-else
              type="button"
              title="Eliminar (reasignará personal a Disponible)"
              class="p-1.5 rounded-lg text-rose-500 hover:bg-rose-500/10"
              @click="removeEstatus(e)"
            >
              <Trash2 class="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

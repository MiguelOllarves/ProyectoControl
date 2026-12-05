import { z } from 'zod'

export const GRADOS_POR_CATEGORIA: Record<string, string[]> = {
  'Oficiales Generales': ['GD', 'GB'],
  'Oficiales Superiores': ['CNEL', 'TCNEL', 'MY'],
  'Oficiales Subalternos': ['CAP', 'PTTE', 'TTE'],
  'Tropa Profesional': ['SS', 'SP', 'SM1', 'SM2', 'SM3', 'S1', 'S2'],
}

export const CATEGORIAS = Object.keys(GRADOS_POR_CATEGORIA)

export const CATEGORIAS_NO_MILITAR = [
  'Personal Civil',
  'Empleado Administrativo',
  'Profesional Universitario',
  'Técnico / Especialista',
  'Obrero / Servicios Generales',
]

export const ALL_GRADOS = Object.values(GRADOS_POR_CATEGORIA).flat()

export const ALL_GRADOS_WITH_CIVIL = [...ALL_GRADOS, 'CIVIL']

export const TIPOS_PERMISO = [
  'ORDINARIO',
  'EXTRAORDINARIO',
  'OPERACIONAL',
  'REPOSO',
  'COMISION',
  'COMISION DE ESTUDIO',
]

export const RANK_WEIGHT: Record<string, number> = {
  ...Object.fromEntries(ALL_GRADOS.map((g, idx) => [g, idx + 1])),
  CIVIL: 90,
}

export const MESES_ES = [
  'Enero',
  'Febrero',
  'Marzo',
  'Abril',
  'Mayo',
  'Junio',
  'Julio',
  'Agosto',
  'Septiembre',
  'Octubre',
  'Noviembre',
  'Diciembre',
]

const MESES_MIL = ['ENE', 'FEB', 'MAR', 'ABR', 'MAY', 'JUN', 'JUL', 'AGO', 'SEP', 'OCT', 'NOV', 'DIC']

/** Formatea una cédula numérica con puntos de miles (ej. 14362549 -> 14.362.549) */
export function formatCedulaConPuntos(ci: string | number | null | undefined): string {
  const digits = String(ci ?? '').replace(/[^0-9]/g, '')
  if (!digits) return ''
  return digits.replace(/\B(?=(\d{3})+(?!\d))/g, '.')
}

/** Formatea una fecha/hora ISO al formato militar venezolano DDHHMMMESAA (ej. 041800DIC26) */
export function formatMilitaryDateTime(iso: string | Date | null | undefined): string {
  if (!iso) return '—'
  const dt = typeof iso === 'string' ? new Date(iso) : iso
  if (Number.isNaN(dt.getTime())) return String(iso)
  const dd = String(dt.getDate()).padStart(2, '0')
  const hh = String(dt.getHours()).padStart(2, '0')
  const mm = String(dt.getMinutes()).padStart(2, '0')
  const mes = MESES_MIL[dt.getMonth()] || 'ENE'
  const yy = String(dt.getFullYear()).slice(-2)
  return `${dd}${hh}${mm}${mes}${yy}`
}

/** Redimensiona y comprime una imagen subida por el usuario a dataURL manejable */
export function resizeImageFileToDataUrl(file: File, maxDim = 640, quality = 0.85): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onerror = () => reject(new Error('No se pudo leer el archivo'))
    reader.onload = () => {
      const img = new Image()
      img.onerror = () => reject(new Error('Imagen no válida'))
      img.onload = () => {
        const scale = Math.min(1, maxDim / Math.max(img.width, img.height))
        const w = Math.max(1, Math.round(img.width * scale))
        const h = Math.max(1, Math.round(img.height * scale))
        const canvas = document.createElement('canvas')
        canvas.width = w
        canvas.height = h
        const ctx = canvas.getContext('2d')
        if (!ctx) return reject(new Error('Canvas no disponible'))
        ctx.drawImage(img, 0, 0, w, h)
        const mime = file.type === 'image/png' ? 'image/png' : 'image/jpeg'
        resolve(canvas.toDataURL(mime, quality))
      }
      img.src = String(reader.result)
    }
    reader.readAsDataURL(file)
  })
}

export const strongPasswordSchema = z
  .string()
  .min(8, 'Mínimo 8 caracteres')
  .max(128, 'Máximo 128 caracteres')
  .regex(/[A-Z]/, 'Debe incluir al menos una letra mayúscula')
  .regex(/[a-z]/, 'Debe incluir al menos una letra minúscula')
  .regex(/[0-9]/, 'Debe incluir al menos un número')

export const loginSchema = z.object({
  email: z.string().trim().email('Ingresa un correo electrónico válido'),
  password: z.string().min(6, 'Ingresa tu contraseña (mínimo 6 caracteres)'),
})

export const registerSchema = z
  .object({
    email: z.string().trim().email('Correo electrónico inválido'),
    password: strongPasswordSchema,
    confirmPassword: z.string(),
    apellidos_nombres: z
      .string()
      .trim()
      .min(3, 'Mínimo 3 caracteres')
      .max(180, 'Máximo 180 caracteres'),
    cedula: z
      .string()
      .trim()
      .regex(/^[0-9]{5,12}$/, 'Solo dígitos numéricos (entre 5 y 12)'),
    grado: z.string().optional().or(z.literal('')),
    cargo: z.string().max(120, 'Máximo 120 caracteres').optional().or(z.literal('')),
    dependencia_id: z.string().optional().or(z.literal('')),
    crear_nueva_direccion: z.boolean().default(false),
    nueva_direccion_nombre: z.string().max(220).optional().or(z.literal('')),
    nueva_direccion_siglas: z.string().max(40).optional().or(z.literal('')),
    nueva_direccion_guarnicion: z.string().max(120).optional().or(z.literal('')),
  })
  .superRefine((data, ctx) => {
    if (data.password !== data.confirmPassword) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['confirmPassword'],
        message: 'Las contraseñas no coinciden',
      })
    }
    if (data.crear_nueva_direccion) {
      if (!data.nueva_direccion_nombre || data.nueva_direccion_nombre.trim().length < 3) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['nueva_direccion_nombre'],
          message: 'Indica el nombre oficial de la Dirección / Unidad (mínimo 3 caracteres)',
        })
      }
      if (!data.nueva_direccion_siglas || data.nueva_direccion_siglas.trim().length < 2) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['nueva_direccion_siglas'],
          message: 'Indica las siglas de la Dirección (ej. DTIC-EB, DIM)',
        })
      }
    } else if (!data.dependencia_id) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['dependencia_id'],
        message: 'Selecciona una dependencia existente o activa "Nueva Dirección"',
      })
    }
  })

export const personalSchema = z
  .object({
    cedula: z
      .string()
      .trim()
      .regex(/^[0-9]{5,12}$/, 'La cédula debe tener entre 5 y 12 dígitos'),
    apellidos_nombres: z
      .string()
      .trim()
      .min(3, 'Ingresa apellidos y nombres (mínimo 3 caracteres)')
      .max(180, 'Máximo 180 caracteres'),
    tipo_personal: z.enum(['militar', 'no_militar']).default('militar'),
    categoria: z.string().min(2, 'Selecciona una categoría'),
    grado: z.string().min(1, 'Selecciona un grado'),
    arma_servicio: z.string().max(80).nullable().optional(),
    clasificacion_civil: z.string().max(80).nullable().optional(),
    antiguedad: z
      .union([z.number().int().min(1950, 'Año mínimo 1950').max(2100, 'Año máximo 2100'), z.null()])
      .optional(),
    fecha_nacimiento: z.string().nullable().optional(),
    foto_url: z.string().nullable().optional(),
    direccion_habitacion: z.string().max(500).nullable().optional(),
    telefono: z.string().max(40).nullable().optional(),
    dependencia_id: z.string().min(1, 'Selecciona una dependencia'),
    departamento_id: z.string().nullable().optional(),
    cargo_id: z.string().nullable().optional(),
    estatus_actual: z.string().min(2, 'Selecciona un estatus').default('Disponible'),
    fecha_salida: z.string().nullable().optional(),
    fecha_llegada: z.string().nullable().optional(),
    observaciones: z.string().max(500, 'Máximo 500 caracteres').nullable().optional(),
    soporte_documental: z.string().max(500).nullable().optional(),
  })
  .superRefine((data, ctx) => {
    if (data.tipo_personal === 'militar') {
      const allowed = GRADOS_POR_CATEGORIA[data.categoria] || []
      if (!allowed.includes(data.grado)) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          path: ['grado'],
          message: `El grado ${data.grado} no pertenece a ${data.categoria}`,
        })
      }
    }
    if (data.fecha_salida && data.fecha_llegada && data.fecha_llegada < data.fecha_salida) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['fecha_llegada'],
        message: 'La fecha de llegada no puede ser anterior a la de salida',
      })
    }
  })

export const boletaSchema = z
  .object({
    personal_id: z.string().min(1, 'Selecciona un integrante del personal'),
    tipo_permiso: z.string().trim().min(2, 'Indica el tipo de permiso').max(80),
    fecha_inicio: z.string().min(10, 'Indica fecha y hora de salida'),
    fecha_fin: z.string().min(10, 'Indica fecha y hora de regreso'),
    dias_solicitados: z.number().int().min(1, 'Mínimo 1 día').max(365),
    total_dias_otorgados: z.number().int().min(1, 'Mínimo 1 día').max(365),
    direccion_permiso: z.string().trim().min(3, 'Indica dirección durante el permiso').max(500),
    telefono_contacto: z.string().trim().min(5, 'Indica teléfono de contacto').max(40),
    motivo: z.string().max(500).optional().or(z.literal('')),
    decision_grado_nombre: z.string().max(180).optional().or(z.literal('')),
    decision_cargo: z.string().max(180).optional().or(z.literal('')),
    estado: z.enum(['pendiente', 'aprobado', 'rechazado', 'anulado']).default('aprobado'),
    sincronizar_estatus: z.boolean().default(true),
  })
  .refine((d) => new Date(d.fecha_fin) >= new Date(d.fecha_inicio), {
    message: 'La fecha/hora de fin no puede ser anterior a la de inicio',
    path: ['fecha_fin'],
  })

export const dependenciaSchema = z.object({
  codigo: z
    .string()
    .trim()
    .min(2, 'Mínimo 2 caracteres')
    .max(30, 'Máximo 30 caracteres')
    .regex(/^[A-Za-z0-9-_]+$/, 'Solo letras, números y guiones'),
  nombre: z.string().trim().min(3, 'Mínimo 3 caracteres').max(160, 'Máximo 160 caracteres'),
  siglas: z.string().trim().min(2, 'Mínimo 2 caracteres').max(30, 'Máximo 30 caracteres'),
  parent_id: z.string().nullable().optional(),
  nivel: z.number().int().min(1).max(6),
  descripcion: z.string().max(500).nullable().optional(),
})

export const estatusSchema = z.object({
  nombre: z.string().trim().min(2, 'Mínimo 2 caracteres').max(80, 'Máximo 80 caracteres'),
  codigo_corto: z.string().trim().min(1, 'Requerido').max(20, 'Máximo 20 caracteres'),
  color_border: z.string().regex(/^#[0-9a-fA-F]{6}$/, 'Color hexadecimal inválido'),
  color_bg: z.string().regex(/^#[0-9a-fA-F]{6}$/, 'Color hexadecimal inválido'),
  color_text: z.string().regex(/^#[0-9a-fA-F]{6}$/, 'Color hexadecimal inválido'),
  color_dot: z.string().regex(/^#[0-9a-fA-F]{6}$/, 'Color hexadecimal inválido'),
  requiere_fechas: z.boolean(),
})

export const profileSchema = z.object({
  apellidos_nombres: z.string().trim().min(3, 'Mínimo 3 caracteres').max(180),
  cedula: z
    .string()
    .trim()
    .regex(/^[0-9]{5,12}$/, 'Cédula entre 5 y 12 dígitos')
    .optional()
    .or(z.literal('')),
  grado: z.string().optional().or(z.literal('')),
  cargo: z.string().max(120).optional().or(z.literal('')),
  telefono: z.string().max(30).optional().or(z.literal('')),
})

export const changePasswordSchema = z
  .object({
    current_password: z.string().min(6, 'Ingresa tu contraseña actual'),
    new_password: strongPasswordSchema,
    confirm_password: z.string(),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: 'Las contraseñas nuevas no coinciden',
    path: ['confirm_password'],
  })

export function extractZodErrors(error: z.ZodError): Record<string, string> {
  const map: Record<string, string> = {}
  for (const issue of error.issues) {
    const key = issue.path.join('.') || '_form'
    if (!map[key]) map[key] = issue.message
  }
  return map
}

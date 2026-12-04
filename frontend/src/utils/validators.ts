import { z } from 'zod'

export const GRADOS_POR_CATEGORIA: Record<string, string[]> = {
  'Oficiales Generales': ['GD', 'GB'],
  'Oficiales Superiores': ['CNEL', 'TCNEL', 'MY'],
  'Oficiales Subalternos': ['CAP', 'PTTE', 'TTE'],
  'Tropa Profesional': ['SS', 'SP', 'SM1', 'SM2', 'SM3', 'S1', 'S2'],
}

export const CATEGORIAS = Object.keys(GRADOS_POR_CATEGORIA)

export const ALL_GRADOS = Object.values(GRADOS_POR_CATEGORIA).flat()

export const RANK_WEIGHT: Record<string, number> = Object.fromEntries(
  ALL_GRADOS.map((g, idx) => [g, idx + 1]),
)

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
    dependencia_id: z.string().min(1, 'Selecciona una dependencia'),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: 'Las contraseñas no coinciden',
    path: ['confirmPassword'],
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
    categoria: z.enum(
      ['Oficiales Generales', 'Oficiales Superiores', 'Oficiales Subalternos', 'Tropa Profesional'],
      { errorMap: () => ({ message: 'Selecciona una categoría militar válida' }) },
    ),
    grado: z.string().min(1, 'Selecciona un grado'),
    antiguedad: z
      .union([z.number().int().min(1950, 'Año mínimo 1950').max(2100, 'Año máximo 2100'), z.null()])
      .optional(),
    dependencia_id: z.string().min(1, 'Selecciona una dependencia'),
    estatus_actual: z.string().min(2, 'Selecciona un estatus').default('Disponible'),
    fecha_salida: z.string().nullable().optional(),
    fecha_llegada: z.string().nullable().optional(),
    observaciones: z.string().max(500, 'Máximo 500 caracteres').nullable().optional(),
  })
  .superRefine((data, ctx) => {
    const allowed = GRADOS_POR_CATEGORIA[data.categoria] || []
    if (!allowed.includes(data.grado)) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['grado'],
        message: `El grado ${data.grado} no pertenece a ${data.categoria}`,
      })
    }
    if (data.fecha_salida && data.fecha_llegada && data.fecha_llegada < data.fecha_salida) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['fecha_llegada'],
        message: 'La fecha de llegada no puede ser anterior a la de salida',
      })
    }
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

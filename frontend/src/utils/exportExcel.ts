import * as XLSX from 'xlsx'
import type { PersonalRecord } from '@/types'
import { GRADOS_POR_CATEGORIA, RANK_WEIGHT } from './validators'
import { sanitizeExcelCell } from './formatters'

export interface ParsedExcelRow {
  rowNumber: number
  cedula: string
  apellidos_nombres: string
  categoria: string
  grado: string
  antiguedad: number | null
  estatus_actual: string
  valid: boolean
  errors: string[]
}

export function exportPersonalToExcel(records: PersonalRecord[], filename = 'Parte_Numerico_Personal.xlsx') {
  const sorted = [...records].sort((a, b) => {
    const rw = (RANK_WEIGHT[a.grado] || 99) - (RANK_WEIGHT[b.grado] || 99)
    if (rw !== 0) return rw
    const a1 = a.antiguedad || 9999
    const a2 = b.antiguedad || 9999
    if (a1 !== a2) return a1 - a2
    return a.apellidos_nombres.localeCompare(b.apellidos_nombres)
  })

  // Formato 100% compatible para reimportación directa
  const rows = sorted.map((p, i) => ({
    'N°': i + 1,
    Cédula: sanitizeExcelCell(p.cedula),
    'Apellidos y Nombres': sanitizeExcelCell(p.apellidos_nombres),
    Categoría: sanitizeExcelCell(p.categoria),
    Grado: sanitizeExcelCell(p.grado),
    Año: p.antiguedad ?? '',
    Dependencia: sanitizeExcelCell(p.dependencia_siglas || p.dependencia_nombre),
    Situación: sanitizeExcelCell(p.estatus_actual),
    'Fecha Salida': p.fecha_salida || '',
    'Fecha Llegada': p.fecha_llegada || '',
  }))

  const ws = XLSX.utils.json_to_sheet(rows)
  ws['!cols'] = [
    { wch: 5 },
    { wch: 14 },
    { wch: 38 },
    { wch: 24 },
    { wch: 10 },
    { wch: 8 },
    { wch: 14 },
    { wch: 22 },
    { wch: 14 },
    { wch: 14 },
  ]
  const wb = XLSX.utils.book_new()
  XLSX.utils.book_append_sheet(wb, ws, 'Parte_Numerico')
  XLSX.writeFile(wb, filename)
}

export async function parseAndValidateExcelFile(file: File): Promise<ParsedExcelRow[]> {
  const buffer = await file.arrayBuffer()
  const wb = XLSX.read(new Uint8Array(buffer), { type: 'array' })
  const sheet = wb.Sheets[wb.SheetNames[0]]
  if (!sheet) return []

  const rawRows = XLSX.utils.sheet_to_json<Record<string, unknown>>(sheet, { defval: '' })
  const normalizeKey = (k: string) =>
    k
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .trim()

  return rawRows.map((row, idx) => {
    const map: Record<string, string> = {}
    for (const [k, v] of Object.entries(row)) {
      map[normalizeKey(k)] = String(v ?? '').trim()
    }

    const cedula = (map['cedula'] || map['ci'] || map['c.i.'] || '').replace(/[^0-9]/g, '')
    const apellidos_nombres = (
      map['apellidos y nombres'] ||
      map['nombres y apellido'] ||
      map['nombres'] ||
      map['apellidos'] ||
      ''
    )
      .replace(/\s+/g, ' ')
      .toUpperCase()
    const categoriaRaw = map['categoria'] || ''
    const grado = (map['grado'] || map['gdo'] || '').toUpperCase()
    const anioRaw = map['ano'] || map['antiguedad'] || ''
    const estatus_actual = map['situacion'] || map['estatus'] || 'Disponible'

    const matchedCat =
      Object.keys(GRADOS_POR_CATEGORIA).find((c) => normalizeKey(c) === normalizeKey(categoriaRaw)) ||
      Object.entries(GRADOS_POR_CATEGORIA).find(([, grados]) => grados.includes(grado))?.[0] ||
      categoriaRaw

    const errors: string[] = []
    if (!/^[0-9]{5,12}$/.test(cedula)) errors.push('Cédula inválida (5-12 dígitos)')
    if (apellidos_nombres.length < 3) errors.push('Nombre demasiado corto')
    if (!GRADOS_POR_CATEGORIA[matchedCat]) {
      errors.push(`Categoría inválida (${categoriaRaw || 'vacía'})`)
    } else if (!GRADOS_POR_CATEGORIA[matchedCat].includes(grado)) {
      errors.push(`Grado "${grado}" no corresponde a "${matchedCat}"`)
    }

    let antiguedad: number | null = null
    if (anioRaw) {
      const parsedYear = Number(anioRaw)
      if (!Number.isInteger(parsedYear) || parsedYear < 1950 || parsedYear > 2100) {
        errors.push(`Año inválido (${anioRaw})`)
      } else {
        antiguedad = parsedYear
      }
    }

    return {
      rowNumber: idx + 2,
      cedula,
      apellidos_nombres,
      categoria: matchedCat,
      grado,
      antiguedad,
      estatus_actual,
      valid: errors.length === 0,
      errors,
    }
  })
}

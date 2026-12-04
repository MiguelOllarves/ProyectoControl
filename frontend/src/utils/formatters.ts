export function formatDate(
  isoDate: string | null | undefined,
  format: 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY' = 'DD/MM/YYYY',
): string {
  if (!isoDate) return '—'
  const clean = isoDate.slice(0, 10)
  const parts = clean.split('-')
  if (parts.length !== 3) return isoDate
  const [y, m, d] = parts
  if (format === 'YYYY-MM-DD') return `${y}-${m}-${d}`
  if (format === 'MM/DD/YYYY') return `${m}/${d}/${y}`
  return `${d}/${m}/${y}`
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const dt = new Date(iso)
  if (Number.isNaN(dt.getTime())) return iso
  return dt.toLocaleString('es-VE', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function formatRelativeTime(iso: string): string {
  const diffSec = Math.floor((Date.now() - new Date(iso).getTime()) / 1000)
  if (diffSec < 60) return 'Hace un momento'
  const mins = Math.floor(diffSec / 60)
  if (mins < 60) return `Hace ${mins} min`
  const hrs = Math.floor(mins / 60)
  if (hrs < 24) return `Hace ${hrs} h`
  const days = Math.floor(hrs / 24)
  return `Hace ${days} d`
}

export function getInitials(name: string | null | undefined): string {
  if (!name) return 'US'
  const words = name.trim().split(/\s+/).filter(Boolean)
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase()
  return `${words[0][0]}${words[1][0]}`.toUpperCase()
}

export function sanitizeExcelCell(value: unknown): string {
  const str = String(value ?? '')
  // Mitiga CSV/Excel Formula Injection
  if (/^[=+\-@]/.test(str)) return `'${str}`
  return str
}

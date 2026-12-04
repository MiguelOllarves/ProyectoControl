import type { DashboardAnalytics, PersonalRecord } from '@/types'
import { RANK_WEIGHT } from './validators'

function escapeHtml(str: unknown): string {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function printHtmlInHiddenIframe(html: string) {
  const iframe = document.createElement('iframe')
  iframe.style.position = 'fixed'
  iframe.style.right = '0'
  iframe.style.bottom = '0'
  iframe.style.width = '0'
  iframe.style.height = '0'
  iframe.style.border = '0'
  document.body.appendChild(iframe)

  const doc = iframe.contentDocument || iframe.contentWindow?.document
  if (!doc) return
  doc.open()
  doc.write(html)
  doc.close()

  const triggerPrint = () => {
    iframe.contentWindow?.focus()
    iframe.contentWindow?.print()
    setTimeout(() => {
      if (iframe.parentNode) document.body.removeChild(iframe)
    }, 3000)
  }

  setTimeout(triggerPrint, 250)
}

export function printDashboardPDF(analytics: DashboardAnalytics, unitName = 'SISTEMA DE PARTE NUMÉRICO') {
  const cats = ['Oficiales Generales', 'Oficiales Superiores', 'Oficiales Subalternos', 'Tropa Profesional']
  const dateLabel = new Date().toLocaleDateString('es-VE', {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  })

  const statusTables = Object.entries(analytics.personal_por_estatus)
    .filter(([, people]) => people.length > 0)
    .map(([status, people]) => {
      const rows = people
        .map(
          (p, i) => `
          <tr>
            <td class="c">${i + 1}</td>
            <td class="c">${escapeHtml(p.grado)}</td>
            <td>${escapeHtml(p.apellidos_nombres)}</td>
            <td class="c">${escapeHtml(p.cedula)}</td>
          </tr>`,
        )
        .join('')
      return `
        <div class="box">
          <table>
            <thead>
              <tr><th colspan="4" class="title">${escapeHtml(status)} <span style="float:right">${people.length}</span></th></tr>
              <tr><th style="width:20px">N°</th><th style="width:40px">GDO</th><th>APELLIDOS Y NOMBRES</th><th style="width:65px">C.I.</th></tr>
            </thead>
            <tbody>${rows}</tbody>
          </table>
        </div>`
    })
    .join('')

  const totals = cats.map((c) => analytics.resumen_categorias[c]?.Personal || 0)
  const disps = cats.map((c) => analytics.resumen_categorias[c]?.Disponible || 0)
  const faltas = cats.map((c) => analytics.resumen_categorias[c]?.Falta || 0)

  const html = `<!doctype html><html><head><meta charset="utf-8"><style>
    @page { size: letter portrait; margin: 8mm; }
    body { font-family: Arial, sans-serif; color: #0f172a; font-size: 9px; margin: 0; }
    h1 { text-align: center; font-size: 13px; margin: 0 0 4px; text-transform: uppercase; }
    p.sub { text-align: center; font-size: 9px; margin: 0 0 10px; color: #475569; text-transform: uppercase; }
    .grid { column-count: 2; column-gap: 10px; }
    .box { break-inside: avoid; margin-bottom: 8px; }
    table { width: 100%; border-collapse: collapse; margin-bottom: 6px; }
    th, td { border: 1px solid #334155; padding: 2px 4px; }
    th { background: #e2e8f0; font-weight: bold; }
    th.title { background: #0f172a; color: #fff; text-align: left; }
    .c { text-align: center; }
  </style></head><body>
    <h1>${escapeHtml(unitName)} — PARTE NUMÉRICO DIARIO</h1>
    <p class="sub">${escapeHtml(dateLabel)} · Disponibilidad: ${analytics.kpis.tasa_disponibilidad}%</p>
    <table>
      <thead><tr><th>SITUACIÓN</th><th>OFIC/GRAL</th><th>OFIC/SUP</th><th>OFIC/SUB</th><th>TT/PP</th><th>TOTAL</th></tr></thead>
      <tbody>
        <tr><td><strong>PERSONAL</strong></td>${totals.map((v) => `<td class="c">${v}</td>`).join('')}<td class="c"><strong>${analytics.kpis.total_efectivos}</strong></td></tr>
        <tr><td><strong>DISPONIBLE</strong></td>${disps.map((v) => `<td class="c">${v}</td>`).join('')}<td class="c"><strong>${analytics.kpis.disponibles}</strong></td></tr>
        <tr><td><strong>FALTA</strong></td>${faltas.map((v) => `<td class="c">${v}</td>`).join('')}<td class="c"><strong>${analytics.kpis.faltas}</strong></td></tr>
      </tbody>
    </table>
    <div class="grid">${statusTables}</div>
  </body></html>`

  printHtmlInHiddenIframe(html)
}

export function printPersonalListPDF(records: PersonalRecord[], title = 'LISTA GENERAL DE PERSONAL') {
  const sorted = [...records].sort((a, b) => {
    const rw = (RANK_WEIGHT[a.grado] || 99) - (RANK_WEIGHT[b.grado] || 99)
    if (rw !== 0) return rw
    return (a.antiguedad || 9999) - (b.antiguedad || 9999) || a.apellidos_nombres.localeCompare(b.apellidos_nombres)
  })

  const rows = sorted
    .map(
      (p, i) => `
      <tr>
        <td class="c">${i + 1}</td>
        <td class="c">${escapeHtml(p.grado)}</td>
        <td>${escapeHtml(p.apellidos_nombres)}</td>
        <td class="c">${escapeHtml(p.cedula)}</td>
        <td class="c">${escapeHtml(p.dependencia_siglas)}</td>
        <td class="c">${p.antiguedad ?? '—'}</td>
        <td class="c">${escapeHtml(p.estatus_actual)}</td>
      </tr>`,
    )
    .join('')

  const html = `<!doctype html><html><head><meta charset="utf-8"><style>
    @page { size: letter portrait; margin: 10mm; }
    body { font-family: Arial, sans-serif; color: #0f172a; font-size: 9.5px; }
    h1 { text-align: center; font-size: 13px; margin-bottom: 8px; }
    table { width: 100%; border-collapse: collapse; }
    th, td { border: 1px solid #334155; padding: 3px 5px; }
    th { background: #e2e8f0; }
    .c { text-align: center; }
  </style></head><body>
    <h1>${escapeHtml(title)} (${new Date().toLocaleDateString('es-VE')})</h1>
    <table>
      <thead><tr><th>N°</th><th>GRADO</th><th>APELLIDOS Y NOMBRES</th><th>CÉDULA</th><th>DEP</th><th>AÑO</th><th>SITUACIÓN</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
  </body></html>`

  printHtmlInHiddenIframe(html)
}

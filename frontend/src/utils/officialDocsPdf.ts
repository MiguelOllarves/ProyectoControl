import type { BoletaPermiso, Direccion, OrdenDia, RolGuardiaResponse } from '@/types'
import { formatCedulaConPuntos, formatMilitaryDateTime, MESES_ES } from './validators'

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

  setTimeout(() => {
    iframe.contentWindow?.focus()
    iframe.contentWindow?.print()
    setTimeout(() => {
      if (iframe.parentNode) document.body.removeChild(iframe)
    }, 3500)
  }, 300)
}

function formatLongSpanishDate(isoDate: string): string {
  const parts = isoDate.split('-').map(Number)
  if (parts.length !== 3 || parts.some(Number.isNaN)) return isoDate
  const [y, m, d] = parts
  const mes = MESES_ES[(m || 1) - 1] || ''
  return `${String(d).padStart(2, '0')} de ${mes} de ${y}`
}

// ---------------------------------------------------------------------------
// MÓDULO B: BOLETA DE PERMISO (2 BOLETAS MEDIA CARTA POR HOJA CARTA VERTICAL)
// ---------------------------------------------------------------------------
export function printBoletaPermisoPDF(boleta: BoletaPermiso, direccion?: Direccion | null) {
  const l1 = direccion?.membrete_linea1 || 'REPÚBLICA BOLIVARIANA DE VENEZUELA'
  const l2 = direccion?.membrete_linea2 || 'MINISTERIO DEL PODER POPULAR PARA LA DEFENSA'
  const l3 = direccion?.membrete_linea3 || 'EJÉRCITO BOLIVARIANO'
  const l4 = direccion?.membrete_linea4 || direccion?.nombre?.toUpperCase() || 'DIRECCIÓN DE TECNOLOGÍA DE LA INFORMACIÓN Y LAS COMUNICACIONES'

  const ciFormatted = formatCedulaConPuntos(boleta.personal_cedula)
  const desdeMil = formatMilitaryDateTime(boleta.fecha_inicio)
  const hastaMil = formatMilitaryDateTime(boleta.fecha_fin)
  const diasSol = String(boleta.dias_solicitados).padStart(2, '0')
  const diasTot = String(boleta.total_dias_otorgados).padStart(2, '0')

  const cadenaRows =
    boleta.cadena_mando && boleta.cadena_mando.length > 0
      ? boleta.cadena_mando
      : [
          {
            grado: direccion?.jefe_personal_grado || '',
            nombres_apellidos: direccion?.jefe_personal_nombre || '',
            cargo: direccion?.jefe_personal_cargo || 'Jefe de Departamento / GT',
            opinion: '' as const,
          },
          {
            grado: direccion?.subdirector_grado || '',
            nombres_apellidos: direccion?.subdirector_nombre || '',
            cargo: direccion?.subdirector_cargo || `Subdirector de ${direccion?.siglas || 'la Dirección'}`,
            opinion: '' as const,
          },
        ]

  const decisionNombre =
    boleta.decision_grado_nombre ||
    [direccion?.director_grado, direccion?.director_nombre].filter(Boolean).join(' ') ||
    '___________________________________'
  const decisionCargo =
    boleta.decision_cargo ||
    direccion?.director_cargo ||
    `Director de ${direccion?.nombre || 'la Dirección'}`

  const renderSingleBoleta = (copyLabel: string) => {
    const chainHtml = cadenaRows
      .map((row) => {
        const opF = row.opinion === 'F' ? '<strong>(X)</strong> F &nbsp; ( ) D' : row.opinion === 'D' ? '( ) F &nbsp; <strong>(X)</strong> D' : '( ) F &nbsp;&nbsp; ( ) D'
        return `
          <tr>
            <td class="c bold" style="width:11%">${escapeHtml(row.grado)}</td>
            <td style="width:30%">${escapeHtml(row.nombres_apellidos)}</td>
            <td style="width:27%">${escapeHtml(row.cargo)}</td>
            <td class="c" style="width:14%; white-space:nowrap">${opF}</td>
            <td style="width:18%; height:24px"></td>
          </tr>`
      })
      .join('')

    return `
      <section class="boleta">
        <div class="header">
          <div class="membrete">
            <div>${escapeHtml(l1)}</div>
            <div>${escapeHtml(l2)}</div>
            <div>${escapeHtml(l3)}</div>
            <div class="dir-line">${escapeHtml(l4)}</div>
          </div>
          <div class="title-block">
            <div class="boleta-title">Boleta de permiso</div>
            <div class="corr">N° ${String(boleta.correlativo).padStart(4, '0')} · ${escapeHtml(copyLabel)}</div>
          </div>
        </div>

        <table class="data-table">
          <tr>
            <td style="width:14%"><span class="lbl">Grado:</span><div class="val bold c">${escapeHtml(boleta.personal_grado)}</div></td>
            <td style="width:58%"><span class="lbl">Nombres y Apellidos:</span><div class="val bold">${escapeHtml(boleta.personal_nombre)}</div></td>
            <td style="width:28%"><span class="lbl">C.I.V.-</span><div class="val bold c">${escapeHtml(ciFormatted)}</div></td>
          </tr>
          <tr>
            <td colspan="1" style="width:36%"><span class="lbl">Tipo de Permiso:</span><div class="val bold">${escapeHtml(boleta.tipo_permiso)}</div></td>
            <td style="width:32%"><span class="lbl">desde:</span><div class="val bold c mono-serif">${escapeHtml(desdeMil)}</div></td>
            <td style="width:32%"><span class="lbl">hasta:</span><div class="val bold c mono-serif">${escapeHtml(hastaMil)}</div></td>
          </tr>
          <tr>
            <td colspan="3"><span class="lbl">Dirección:</span><div class="val">${escapeHtml(boleta.direccion_permiso)}</div></td>
          </tr>
          <tr>
            <td><span class="lbl">Teléfono:</span><div class="val bold">${escapeHtml(boleta.telefono_contacto)}</div></td>
            <td><span class="lbl">N° días:</span><div class="val bold c">${escapeHtml(diasSol)}</div></td>
            <td><span class="lbl">Total días otorgados:</span><div class="val bold c">${escapeHtml(diasTot)}</div></td>
          </tr>
        </table>

        <table class="chain-table">
          <thead>
            <tr>
              <th>Grado</th>
              <th>Nombres y Apellidos</th>
              <th>Cargo</th>
              <th>Opinión</th>
              <th>Firma</th>
            </tr>
          </thead>
          <tbody>
            ${chainHtml}
            <tr class="decision-row">
              <td colspan="3" class="decision-left">
                <div class="dec-title">DECISIÓN:</div>
                <div><strong>Grado, Nombres y Apellidos:</strong> ${escapeHtml(decisionNombre)}</div>
                <div><strong>Cargo:</strong> ${escapeHtml(decisionCargo)}</div>
              </td>
              <td colspan="2" class="decision-right">
                <div class="sig-line"></div>
                <div class="c bold" style="font-size:9px">Firma y Sello</div>
              </td>
            </tr>
          </tbody>
        </table>
      </section>`
  }

  const html = `<!doctype html>
  <html><head><meta charset="utf-8"><title>Boleta de Permiso #${boleta.correlativo}</title><style>
    @page { size: letter portrait; margin: 7mm 10mm; }
    * { box-sizing: border-box; }
    body {
      font-family: "Times New Roman", "Liberation Serif", Georgia, serif;
      color: #000;
      margin: 0;
      padding: 0;
      font-size: 10.5px;
      line-height: 1.25;
    }
    .sheet { display: flex; flex-direction: column; justify-content: space-between; min-height: 263mm; }
    .boleta { border: 1.5px solid #000; padding: 8px 10px; height: 125mm; display: flex; flex-direction: column; justify-content: space-between; }
    .cut-line {
      border-top: 1px dashed #444;
      text-align: center;
      font-size: 8.5px;
      color: #444;
      margin: 4mm 0;
      position: relative;
      height: 0;
    }
    .cut-line span { background: #fff; padding: 0 8px; position: relative; top: -6px; letter-spacing: 1px; }
    .header { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; border-bottom: 1.2px solid #000; padding-bottom: 5px; margin-bottom: 6px; }
    .membrete { font-size: 8.5px; font-weight: bold; line-height: 1.28; text-transform: uppercase; max-width: 68%; }
    .membrete .dir-line { font-size: 8.5px; }
    .title-block { text-align: right; }
    .boleta-title { font-size: 16px; font-weight: bold; font-style: italic; letter-spacing: 0.2px; }
    .corr { font-size: 8.5px; color: #333; margin-top: 2px; }
    table { width: 100%; border-collapse: collapse; }
    .data-table td { border: 1px solid #000; padding: 3px 6px; vertical-align: top; }
    .lbl { font-size: 8.5px; color: #222; display: block; font-style: italic; }
    .val { font-size: 10.5px; margin-top: 1px; min-height: 13px; }
    .bold { font-weight: bold; }
    .c { text-align: center; }
    .mono-serif { letter-spacing: 0.6px; }
    .chain-table { margin-top: 6px; }
    .chain-table th, .chain-table td { border: 1px solid #000; padding: 3px 5px; font-size: 9.5px; }
    .chain-table th { background: #efefef; text-align: center; font-weight: bold; text-transform: uppercase; font-size: 8.5px; }
    .decision-left { vertical-align: top; padding: 5px 6px !important; line-height: 1.4; }
    .dec-title { font-size: 8.5px; font-weight: bold; text-transform: uppercase; margin-bottom: 2px; }
    .decision-right { vertical-align: bottom; padding: 6px 10px !important; }
    .sig-line { border-top: 1px solid #000; margin-top: 24px; margin-bottom: 2px; }
  </style></head><body>
    <div class="sheet">
      ${renderSingleBoleta('ORIGINAL')}
      <div class="cut-line"><span>✂ CORTE AQUÍ ✂</span></div>
      ${renderSingleBoleta('DUPLICADO / ARCHIVO')}
    </div>
  </body></html>`

  printHtmlInHiddenIframe(html)
}

// ---------------------------------------------------------------------------
// MÓDULO C: ROL DE SERVICIO MENSUAL (GUARDIA) — CARTA HORIZONTAL OFICIAL
// ---------------------------------------------------------------------------
export function printRolGuardiaPDF(
  rolData: RolGuardiaResponse,
  direccion?: Direccion | null,
  onlyAssigned = false,
) {
  const { rol, dias_meta, filas } = rolData
  const mesNombre = MESES_ES[(rol.mes || 1) - 1] || ''
  const dirNombre = direccion?.nombre || 'Dirección'
  const l1 = direccion?.membrete_linea1 || 'REPÚBLICA BOLIVARIANA DE VENEZUELA'
  const l2 = direccion?.membrete_linea2 || 'MINISTERIO DEL PODER POPULAR PARA LA DEFENSA'
  const l3 = direccion?.membrete_linea3 || 'EJÉRCITO BOLIVARIANO'
  const l4 = direccion?.membrete_linea4 || dirNombre.toUpperCase()

  const rowsToPrint = onlyAssigned ? filas.filter((f) => f.total > 0) : filas
  const finalRows = rowsToPrint.length ? rowsToPrint : filas

  const dayHeadersNum = dias_meta
    .map((d) => `<th class="day-col ${d.es_fin_semana ? 'wknd' : ''}">${String(d.dia).padStart(2, '0')}</th>`)
    .join('')
  const dayHeadersLetter = dias_meta
    .map((d) => `<th class="day-col ${d.es_fin_semana ? 'wknd' : ''}">${escapeHtml(d.letra)}</th>`)
    .join('')

  const bodyRows = finalRows
    .map((f, idx) => {
      const assignedSet = new Set(f.dias)
      const cells = dias_meta
        .map((d) => {
          const marked = assignedSet.has(d.dia)
          return `<td class="c day-cell ${d.es_fin_semana ? 'wknd' : ''} ${marked ? 'marked' : ''}">${marked ? 'X' : ''}</td>`
        })
        .join('')
      return `
        <tr>
          <td class="c">${String(idx + 1).padStart(2, '0')}</td>
          <td class="c bold">${escapeHtml(f.grado)}</td>
          <td class="name-col">${escapeHtml(f.apellidos_nombres)}</td>
          ${cells}
          <td class="c bold">${f.ds}</td>
          <td class="c bold">${f.fs}</td>
        </tr>`
    })
    .join('')

  const subtitle =
    rol.titulo_personalizado ||
    `${rol.puesto_nombre} de la ${dirNombre} correspondiente al mes de ${mesNombre} ${rol.anio}`

  const consignasHtml = (rol.consignas || '')
    .split('\n')
    .filter((l) => l.trim().length > 0)
    .map((l) => `<p>${escapeHtml(l)}</p>`)
    .join('')

  const html = `<!doctype html>
  <html><head><meta charset="utf-8"><title>Rol de Servicio - ${escapeHtml(rol.puesto_nombre)}</title><style>
    @page { size: letter landscape; margin: 8mm 8mm; }
    * { box-sizing: border-box; }
    body { font-family: Arial, Helvetica, sans-serif; color: #000; font-size: 8.5px; margin: 0; }
    .inst-head { text-align: center; font-weight: bold; font-size: 8.5px; line-height: 1.25; text-transform: uppercase; margin-bottom: 5px; }
    .subtitle { text-align: center; font-weight: bold; font-size: 10.5px; text-transform: uppercase; margin: 4px 0 8px; text-decoration: underline; }
    table { width: 100%; border-collapse: collapse; }
    th, td { border: 1px solid #000; padding: 2px 2px; }
    th { background: #e8ecef; font-weight: bold; text-align: center; font-size: 7.5px; }
    .day-col { width: 17px; padding: 1px 0; font-size: 7.5px; }
    .day-cell { font-size: 9px; font-weight: bold; }
    .wknd { background: #e2e8f0; }
    .marked { background: #dcfce7; color: #064e3b; }
    .name-col { white-space: nowrap; padding: 2px 5px; font-size: 8px; max-width: 175px; overflow: hidden; text-overflow: ellipsis; }
    .c { text-align: center; }
    .bold { font-weight: bold; }
    .consignas { margin-top: 8px; border: 1px solid #000; padding: 5px 8px; font-size: 8px; line-height: 1.3; }
    .consignas h4 { margin: 0 0 3px; font-size: 8.5px; text-transform: uppercase; text-decoration: underline; }
    .consignas p { margin: 2px 0; }
    .sigs { display: flex; justify-content: space-between; gap: 16px; margin-top: 22px; text-align: center; font-size: 8.5px; }
    .sig-box { flex: 1; }
    .sig-lbl { font-weight: bold; margin-bottom: 24px; text-transform: uppercase; font-size: 8px; }
    .sig-line { border-top: 1px solid #000; padding-top: 3px; font-weight: bold; }
    .sig-cargo { font-size: 8px; margin-top: 1px; }
  </style></head><body>
    <div class="inst-head">
      <div>${escapeHtml(l1)}</div>
      <div>${escapeHtml(l2)}</div>
      <div>${escapeHtml(l3)}</div>
      <div>ESTADO MAYOR GENERAL</div>
      <div>${escapeHtml(l4)}</div>
    </div>
    <div class="subtitle">${escapeHtml(subtitle)}</div>

    <table>
      <thead>
        <tr>
          <th rowspan="3" style="width:22px">N°</th>
          <th rowspan="3" style="width:42px">GRADO</th>
          <th rowspan="3" style="min-width:155px">NOMBRES Y APELLIDOS</th>
          <th colspan="${dias_meta.length}">DÍA</th>
          <th colspan="2">SERVICIO</th>
        </tr>
        <tr>
          ${dayHeadersNum}
          <th rowspan="2" style="width:24px">DS</th>
          <th rowspan="2" style="width:24px">FS</th>
        </tr>
        <tr>
          ${dayHeadersLetter}
        </tr>
      </thead>
      <tbody>
        ${bodyRows}
      </tbody>
    </table>

    ${
      consignasHtml
        ? `<div class="consignas"><h4>Consignas e Instrucciones del Servicio</h4>${consignasHtml}</div>`
        : ''
    }

    <div class="sigs">
      <div class="sig-box">
        <div class="sig-lbl">Elaborado por:</div>
        <div class="sig-line">${escapeHtml(rol.elaborado_por || '___________________________')}</div>
        <div class="sig-cargo">${escapeHtml(rol.elaborado_cargo || 'Jefe del GT de Personal')}</div>
      </div>
      <div class="sig-box">
        <div class="sig-lbl">Revisado por:</div>
        <div class="sig-line">${escapeHtml(rol.revisado_por || '___________________________')}</div>
        <div class="sig-cargo">${escapeHtml(rol.revisado_cargo || `Sub-director de la ${dirNombre}`)}</div>
      </div>
      <div class="sig-box">
        <div class="sig-lbl">Vo.Bo:</div>
        <div class="sig-line">${escapeHtml(rol.vobo_por || '___________________________')}</div>
        <div class="sig-cargo">${escapeHtml(rol.vobo_cargo || `Director de la ${dirNombre}`)}</div>
      </div>
    </div>
  </body></html>`

  printHtmlInHiddenIframe(html)
}

// ---------------------------------------------------------------------------
// MÓDULO D: ORDEN DEL DÍA — FORMATO FORMAL MILITAR
// ---------------------------------------------------------------------------
export function printOrdenDiaPDF(orden: OrdenDia, direccion?: Direccion | null) {
  const l1 = direccion?.membrete_linea1 || 'REPÚBLICA BOLIVARIANA DE VENEZUELA'
  const l2 = direccion?.membrete_linea2 || 'MINISTERIO DEL PODER POPULAR PARA LA DEFENSA'
  const l3 = direccion?.membrete_linea3 || 'EJÉRCITO BOLIVARIANO'
  const l4 = direccion?.membrete_linea4 || direccion?.nombre?.toUpperCase() || 'DIRECCIÓN'

  const fechaTexto = formatLongSpanishDate(orden.fecha)
  const fechaDiurnoTexto = formatLongSpanishDate(orden.fecha_diurno)

  const diurnoRows =
    orden.servicio_diurno.length > 0
      ? orden.servicio_diurno
          .map(
            (s) => `
            <tr>
              <td style="width:36%" class="bold">${escapeHtml(s.servicio)}</td>
              <td style="width:14%" class="c bold">${escapeHtml(s.grado)}</td>
              <td style="width:50%">${escapeHtml(s.nombre_apellidos)}</td>
            </tr>`,
          )
          .join('')
      : `<tr><td colspan="3" class="c italic">Sin asignaciones registradas en los roles de servicio diurno para el ${escapeHtml(fechaDiurnoTexto)}.</td></tr>`

  const nocturnoBlocks =
    orden.servicio_nocturno.length > 0
      ? orden.servicio_nocturno
          .map((grp) => {
            const rows = grp.items
              .map(
                (it) => `
                <tr>
                  <td style="width:36%" class="bold">${escapeHtml(it.servicio)}</td>
                  <td style="width:14%" class="c bold">${escapeHtml(it.grado)}</td>
                  <td style="width:50%">${escapeHtml(it.nombre_apellidos)}</td>
                </tr>`,
              )
              .join('')
            return `
              <div class="sub-area-title">${escapeHtml(grp.area)}</div>
              <table class="svc-table">
                <thead><tr><th>Turno / Ronda</th><th>Grado</th><th>Nombres y Apellidos</th></tr></thead>
                <tbody>${rows}</tbody>
              </table>`
          })
          .join('')
      : `<p class="italic">Sin asignaciones nocturnas registradas para la fecha.</p>`

  const directorNombre =
    [direccion?.director_grado, direccion?.director_nombre].filter(Boolean).join(' ') || '___________________________'
  const directorCargo = direccion?.director_cargo || `Director de ${direccion?.nombre || 'la Dirección'}`

  const html = `<!doctype html>
  <html><head><meta charset="utf-8"><title>Orden del Día N° ${orden.correlativo}</title><style>
    @page { size: letter portrait; margin: 13mm 15mm; }
    * { box-sizing: border-box; }
    body { font-family: "Times New Roman", "Liberation Serif", Georgia, serif; color: #000; font-size: 11px; line-height: 1.38; margin: 0; }
    .inst-head { text-align: center; font-weight: bold; font-size: 10px; line-height: 1.28; text-transform: uppercase; margin-bottom: 10px; }
    .meta-right { text-align: right; margin-bottom: 12px; }
    .orden-num { font-size: 13px; font-weight: bold; text-decoration: underline; margin-top: 2px; }
    .sec-title { font-weight: bold; font-size: 11.5px; text-transform: uppercase; margin: 12px 0 6px; border-bottom: 1px solid #000; padding-bottom: 2px; }
    .quote-box { margin: 6px 12px 10px; text-align: justify; }
    .quote-author { text-align: right; font-style: italic; font-weight: bold; margin-top: 3px; }
    .legal-box { margin: 6px 0 10px; text-align: justify; }
    .legal-title { font-weight: bold; text-transform: uppercase; margin-bottom: 2px; }
    .svc-table { width: 100%; border-collapse: collapse; margin-bottom: 8px; }
    .svc-table th, .svc-table td { border: 1px solid #000; padding: 4px 6px; font-size: 10.5px; }
    .svc-table th { background: #e8ecef; text-transform: uppercase; font-size: 9.5px; text-align: center; }
    .sub-area-title { font-weight: bold; margin: 8px 0 3px; font-size: 10.5px; text-transform: uppercase; }
    .c { text-align: center; }
    .bold { font-weight: bold; }
    .italic { font-style: italic; }
    .obs { margin-top: 10px; border: 1px solid #000; padding: 6px 8px; font-size: 10px; }
    .sig-footer { margin-top: 28px; text-align: center; page-break-inside: avoid; }
    .sig-line { width: 260px; margin: 0 auto 3px; border-top: 1px solid #000; padding-top: 4px; font-weight: bold; }
    .page-foot { margin-top: 16px; border-top: 1px solid #888; padding-top: 4px; font-size: 9px; display: flex; justify-content: space-between; color: #333; }
  </style></head><body>
    <div class="inst-head">
      <div>${escapeHtml(l1)}</div>
      <div>${escapeHtml(l2)}</div>
      <div>${escapeHtml(l3)}</div>
      <div>ESTADO MAYOR GENERAL</div>
      <div>${escapeHtml(l4)}</div>
    </div>

    <div class="meta-right">
      <div>${escapeHtml(orden.guarnicion)}, ${escapeHtml(fechaTexto)}</div>
      <div class="orden-num">Orden del día N° ${String(orden.correlativo).padStart(3, '0')}</div>
    </div>

    <div class="sec-title">A. Transcripciones</div>
    ${
      orden.pensamiento_texto
        ? `<div class="quote-box">
             <div><strong>Pensamiento del Libertador:</strong></div>
             <div class="italic">“${escapeHtml(orden.pensamiento_texto)}”</div>
             <div class="quote-author">${escapeHtml(orden.pensamiento_autor || 'Simón Bolívar')}</div>
           </div>`
        : ''
    }
    ${
      orden.marco_legal_texto
        ? `<div class="legal-box">
             <div class="legal-title">${escapeHtml(orden.marco_legal_titulo || 'Marco Legal FANB')} ${orden.marco_legal_referencia ? `— ${escapeHtml(orden.marco_legal_referencia)}` : ''}</div>
             <div>${escapeHtml(orden.marco_legal_texto)}</div>
           </div>`
        : ''
    }

    <div class="sec-title">B. Servicio Diurno (Para el ${escapeHtml(fechaDiurnoTexto)})</div>
    <table class="svc-table">
      <thead><tr><th>Servicio</th><th>Grado</th><th>Nombres y Apellidos</th></tr></thead>
      <tbody>${diurnoRows}</tbody>
    </table>

    <div class="sec-title">C. Servicio Nocturno (${escapeHtml(fechaTexto)})</div>
    ${nocturnoBlocks}

    ${orden.observaciones ? `<div class="obs"><strong>Observaciones y Disposiciones:</strong><br/>${escapeHtml(orden.observaciones)}</div>` : ''}

    <div class="sig-footer">
      <div style="font-style:italic; margin-bottom:28px;">Cúmplase;</div>
      <div class="sig-line">${escapeHtml(directorNombre)}</div>
      <div>${escapeHtml(directorCargo)}</div>
    </div>

    <div class="page-foot">
      <span>${escapeHtml(direccion?.siglas || 'UNIDAD')} · Orden del Día N° ${String(orden.correlativo).padStart(3, '0')}</span>
      <span>1 de 1</span>
    </div>
  </body></html>`

  printHtmlInHiddenIframe(html)
}

// ---------------------------------------------------------------------------
// MÓDULO E: ESQUELA DE FALLECIMIENTO (IMPRESIÓN / PDF SOLEMNE)
// ---------------------------------------------------------------------------
export function printEsquelaPDF(
  esquela: {
    titulo: string
    nombreFallecido: string
    subtitulo: string
    dedicatoria: string
    lugarVelorio?: string
    fechaSepelio?: string
  },
  direccion?: Direccion | null,
) {
  const l1 = direccion?.membrete_linea1 || 'REPÚBLICA BOLIVARIANA DE VENEZUELA'
  const l2 = direccion?.membrete_linea2 || 'MINISTERIO DEL PODER POPULAR PARA LA DEFENSA'
  const l3 = direccion?.membrete_linea3 || 'EJÉRCITO BOLIVARIANO'
  const l4 = direccion?.membrete_linea4 || direccion?.nombre?.toUpperCase() || 'DIRECCIÓN'
  const dirFirma = [direccion?.director_grado, direccion?.director_nombre].filter(Boolean).join(' ')
  const dirCargo = direccion?.director_cargo || `Director de la ${direccion?.nombre || 'Dirección'}`

  const html = `<!doctype html>
  <html><head><meta charset="utf-8"><title>Acuerdo de Duelo</title><style>
    @page { size: letter portrait; margin: 14mm; }
    * { box-sizing: border-box; }
    body { font-family: "Times New Roman", "Liberation Serif", Georgia, serif; color: #111; margin: 0; }
    .outer { border: 4px solid #111; padding: 6px; min-height: 248mm; display: flex; }
    .inner { border: 1.5px solid #444; flex: 1; padding: 24px 30px; display: flex; flex-direction: column; justify-content: space-between; text-align: center; }
    .ribbon { font-size: 40px; line-height: 1; margin-bottom: 4px; }
    .membrete { font-size: 10.5px; font-weight: bold; letter-spacing: 0.6px; line-height: 1.35; text-transform: uppercase; color: #222; }
    .badge { margin: 16px auto 6px; display: inline-block; border-top: 1.5px solid #111; border-bottom: 1.5px solid #111; padding: 6px 24px; font-size: 18px; font-weight: bold; letter-spacing: 3px; text-transform: uppercase; }
    .name { font-size: 24px; font-weight: bold; margin: 14px 0 4px; text-transform: uppercase; }
    .qepd { font-size: 14px; font-style: italic; letter-spacing: 2px; color: #333; margin-bottom: 14px; }
    .body-text { font-size: 14px; line-height: 1.75; text-align: justify; max-width: 92%; margin: 12px auto; }
    .details { margin: 16px auto; border: 1px solid #333; background: #f8f9fa; padding: 12px 18px; max-width: 85%; font-size: 12px; text-align: left; }
    .details div { margin: 4px 0; }
    .paz { font-size: 16px; font-style: italic; font-weight: bold; letter-spacing: 1px; margin: 16px 0 22px; }
    .sig { font-size: 12px; line-height: 1.45; }
    .sig .bold { font-weight: bold; font-size: 13px; text-transform: uppercase; }
  </style></head><body>
    <div class="outer"><div class="inner">
      <div>
        <div class="ribbon">✞</div>
        <div class="membrete">
          <div>${escapeHtml(l1)}</div>
          <div>${escapeHtml(l2)}</div>
          <div>${escapeHtml(l3)}</div>
          <div>${escapeHtml(l4)}</div>
        </div>
        <div class="badge">${escapeHtml(esquela.titulo || 'ACUERDO DE DUELO')}</div>
      </div>

      <div>
        ${esquela.subtitulo ? `<div style="font-size:13px; color:#444; margin-bottom:6px;">${escapeHtml(esquela.subtitulo)}</div>` : ''}
        <div class="name">${escapeHtml(esquela.nombreFallecido)}</div>
        <div class="qepd">( Q. E. P. D. )</div>
        <div class="body-text">${escapeHtml(esquela.dedicatoria)}</div>
        ${
          esquela.lugarVelorio || esquela.fechaSepelio
            ? `<div class="details">
                 ${esquela.lugarVelorio ? `<div><strong>Acto Velatorio:</strong> ${escapeHtml(esquela.lugarVelorio)}</div>` : ''}
                 ${esquela.fechaSepelio ? `<div><strong>Sepelio / Cremación:</strong> ${escapeHtml(esquela.fechaSepelio)}</div>` : ''}
               </div>`
            : ''
        }
      </div>

      <div>
        <div class="paz">Paz a su Alma</div>
        <div class="sig">
          ${dirFirma ? `<div class="bold">${escapeHtml(dirFirma)}</div>` : ''}
          <div>${escapeHtml(dirCargo)}</div>
          <div style="margin-top:4px; font-style:italic;">y todo el Personal Militar y No Militar de la ${escapeHtml(direccion?.siglas || 'Unidad')}</div>
        </div>
      </div>
    </div></div>
  </body></html>`

  printHtmlInHiddenIframe(html)
}

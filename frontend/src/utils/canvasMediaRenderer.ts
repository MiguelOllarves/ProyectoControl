import type { Direccion } from '@/types'

export interface BirthdayPosterInput {
  grado: string
  apellidos_nombres: string
  tipo_personal?: string
  foto_url?: string | null
  intro_text?: string
  mensaje: string
  fecha_label?: string
}

export interface ObituaryPosterInput {
  titulo: string
  nombre_fallecido: string
  subtitulo?: string
  dedicatoria: string
  lugar_velorio?: string
  fecha_sepelio?: string
  guarnicion_fecha?: string
}

function loadImage(src: string): Promise<HTMLImageElement | null> {
  return new Promise((resolve) => {
    if (!src) return resolve(null)
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => resolve(img)
    img.onerror = () => resolve(null)
    img.src = src
  })
}

function wrapTextLines(ctx: CanvasRenderingContext2D, text: string, maxWidth: number): string[] {
  const paragraphs = text.split('\n')
  const lines: string[] = []
  for (const para of paragraphs) {
    const words = para.trim().split(/\s+/).filter(Boolean)
    if (!words.length) {
      lines.push('')
      continue
    }
    let line = words[0]
    for (let i = 1; i < words.length; i++) {
      const test = `${line} ${words[i]}`
      if (ctx.measureText(test).width <= maxWidth) {
        line = test
      } else {
        lines.push(line)
        line = words[i]
      }
    }
    lines.push(line)
  }
  return lines
}

function drawFivePointStar(ctx: CanvasRenderingContext2D, cx: number, cy: number, outerR: number, innerR: number) {
  ctx.beginPath()
  for (let i = 0; i < 10; i++) {
    const r = i % 2 === 0 ? outerR : innerR
    const angle = (Math.PI / 5) * i - Math.PI / 2
    const x = cx + Math.cos(angle) * r
    const y = cy + Math.sin(angle) * r
    if (i === 0) ctx.moveTo(x, y)
    else ctx.lineTo(x, y)
  }
  ctx.closePath()
}

/** Dibuja el Sol de Venezuela (16 rayos alternados rectos/ondulados + disco central) */
function drawSolDeVenezuela(ctx: CanvasRenderingContext2D, cx: number, cy: number, radius: number, goldLight = '#ffe382', goldDark = '#b8860b') {
  ctx.save()
  const rays = 16
  const grad = ctx.createRadialGradient(cx, cy, radius * 0.1, cx, cy, radius)
  grad.addColorStop(0, goldLight)
  grad.addColorStop(0.55, '#e5b83b')
  grad.addColorStop(1, goldDark)
  ctx.fillStyle = grad
  ctx.strokeStyle = '#6b4c00'
  ctx.lineWidth = 1.4

  for (let i = 0; i < rays; i++) {
    const a = (i * Math.PI * 2) / rays
    const len = i % 2 === 0 ? radius : radius * 0.78
    ctx.beginPath()
    ctx.moveTo(cx + Math.cos(a - 0.12) * radius * 0.36, cy + Math.sin(a - 0.12) * radius * 0.36)
    ctx.lineTo(cx + Math.cos(a) * len, cy + Math.sin(a) * len)
    ctx.lineTo(cx + Math.cos(a + 0.12) * radius * 0.36, cy + Math.sin(a + 0.12) * radius * 0.36)
    ctx.closePath()
    ctx.fill()
    ctx.stroke()
  }

  // Disco central
  ctx.beginPath()
  ctx.arc(cx, cy, radius * 0.38, 0, Math.PI * 2)
  ctx.fill()
  ctx.stroke()

  ctx.beginPath()
  ctx.arc(cx, cy, radius * 0.24, 0, Math.PI * 2)
  ctx.strokeStyle = 'rgba(255,248,210,0.7)'
  ctx.lineWidth = 1.5
  ctx.stroke()
  ctx.restore()
}

/** Dibuja las caponas / jinetas vectoriales de rango militar del Ejército Bolivariano */
function drawMilitaryRankInsignia(ctx: CanvasRenderingContext2D, grado: string, cx: number, cy: number) {
  const g = (grado || 'CIVIL').toUpperCase().trim()
  ctx.save()

  // Base de capona / presilla verde oliva con borde dorado
  const drawEpauletBase = (w: number, h: number) => {
    const x = cx - w / 2
    const y = cy - h / 2
    const grad = ctx.createLinearGradient(x, y, x, y + h)
    grad.addColorStop(0, '#143620')
    grad.addColorStop(0.5, '#1d4d2f')
    grad.addColorStop(1, '#0e2817')

    ctx.shadowColor = 'rgba(0,0,0,0.45)'
    ctx.shadowBlur = 14
    ctx.shadowOffsetY = 5

    ctx.beginPath()
    ctx.roundRect(x, y, w, h, 14)
    ctx.fillStyle = grad
    ctx.fill()
    ctx.shadowColor = 'transparent'

    ctx.lineWidth = 5
    ctx.strokeStyle = '#e5be4c'
    ctx.stroke()

    ctx.lineWidth = 1.5
    ctx.strokeStyle = '#6f5106'
    ctx.beginPath()
    ctx.roundRect(x + 7, y + 7, w - 14, h - 14, 9)
    ctx.stroke()
  }

  // Oficiales Generales (Soles dorados)
  if (g === 'GD' || g === 'GB') {
    const count = g === 'GD' ? 2 : 1
    drawEpauletBase(250, 96)
    const spacing = 86
    const startX = cx - ((count - 1) * spacing) / 2
    for (let i = 0; i < count; i++) {
      drawSolDeVenezuela(ctx, startX + i * spacing, cy, 32)
    }
    ctx.restore()
    return
  }

  // Oficiales Superiores (Estrellas doradas + rama de laurel inferior)
  if (g === 'CNEL' || g === 'TCNEL' || g === 'MY') {
    const count = g === 'CNEL' ? 3 : g === 'TCNEL' ? 2 : 1
    drawEpauletBase(260, 96)
    const spacing = 74
    const startX = cx - ((count - 1) * spacing) / 2
    for (let i = 0; i < count; i++) {
      const sx = startX + i * spacing
      drawFivePointStar(ctx, sx, cy, 24, 10)
      const sg = ctx.createLinearGradient(sx, cy - 24, sx, cy + 24)
      sg.addColorStop(0, '#fff2b2')
      sg.addColorStop(0.5, '#e5b83b')
      sg.addColorStop(1, '#9c7108')
      ctx.fillStyle = sg
      ctx.fill()
      ctx.lineWidth = 1.8
      ctx.strokeStyle = '#5c4100'
      ctx.stroke()
    }
    ctx.restore()
    return
  }

  // Oficiales Subalternos (Estrellas plateadas brillantes)
  if (g === 'CAP' || g === 'PTTE' || g === 'TTE') {
    const count = g === 'CAP' ? 3 : g === 'PTTE' ? 2 : 1
    drawEpauletBase(250, 92)
    const spacing = 72
    const startX = cx - ((count - 1) * spacing) / 2
    for (let i = 0; i < count; i++) {
      const sx = startX + i * spacing
      drawFivePointStar(ctx, sx, cy, 22, 9.5)
      const sg = ctx.createLinearGradient(sx, cy - 22, sx, cy + 22)
      sg.addColorStop(0, '#ffffff')
      sg.addColorStop(0.5, '#d1d5db')
      sg.addColorStop(1, '#6b7280')
      ctx.fillStyle = sg
      ctx.fill()
      ctx.lineWidth = 1.6
      ctx.strokeStyle = '#334155'
      ctx.stroke()
    }
    ctx.restore()
    return
  }

  // Tropa Profesional (Jinetas doradas / galones y arcos)
  const tpConfig: Record<string, { chevrons: number; arcs: number }> = {
    SS: { chevrons: 3, arcs: 3 },
    SP: { chevrons: 3, arcs: 2 },
    SM1: { chevrons: 3, arcs: 1 },
    SM2: { chevrons: 3, arcs: 0 },
    SM3: { chevrons: 2, arcs: 1 },
    S1: { chevrons: 2, arcs: 0 },
    S2: { chevrons: 1, arcs: 0 },
  }
  if (tpConfig[g]) {
    const { chevrons, arcs } = tpConfig[g]
    drawEpauletBase(150, 126)
    ctx.strokeStyle = '#f2cc59'
    ctx.lineWidth = 8
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'

    const baseTop = cy - 34
    for (let i = 0; i < chevrons; i++) {
      const y = baseTop + i * 16
      ctx.beginPath()
      ctx.moveTo(cx - 46, y + 20)
      ctx.lineTo(cx, y)
      ctx.lineTo(cx + 46, y + 20)
      ctx.stroke()
    }
    for (let j = 0; j < arcs; j++) {
      const y = cy + 16 + j * 14
      ctx.beginPath()
      ctx.arc(cx, y - 26, 48, 0.22 * Math.PI, 0.78 * Math.PI)
      ctx.stroke()
    }
    ctx.restore()
    return
  }

  // Personal Civil / No Militar: Escudo institucional dorado con estrella
  drawEpauletBase(180, 92)
  drawSolDeVenezuela(ctx, cx, cy, 28, '#fff0b3', '#b8860b')
  ctx.restore()
}

// ---------------------------------------------------------------------------
// 1. AFICHE DE CUMPLEAÑOS HD (1080 × 1350 PNG — FORMATO INSTITUCIONAL WHATSAPP)
// ---------------------------------------------------------------------------
export async function renderBirthdayPosterCanvas(
  canvas: HTMLCanvasElement,
  data: BirthdayPosterInput,
  direccion?: Direccion | null,
) {
  const W = 1080
  const H = 1350
  canvas.width = W
  canvas.height = H
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  // 1. Fondo verde militar oscuro con gradiente radial y textura sutil
  const bg = ctx.createLinearGradient(0, 0, W, H)
  bg.addColorStop(0, '#092214')
  bg.addColorStop(0.45, '#133d26')
  bg.addColorStop(1, '#071b10')
  ctx.fillStyle = bg
  ctx.fillRect(0, 0, W, H)

  // Textura sutil geométrica diagonal
  ctx.save()
  ctx.strokeStyle = 'rgba(212, 175, 55, 0.04)'
  ctx.lineWidth = 2
  for (let i = -H; i < W + H; i += 36) {
    ctx.beginPath()
    ctx.moveTo(i, 0)
    ctx.lineTo(i + H, H)
    ctx.stroke()
  }
  ctx.restore()

  // 2. Marca de agua institucional lado derecho (escudo subido o estrella/sol)
  const escudoImg = direccion?.escudo_url ? await loadImage(direccion.escudo_url) : direccion?.logo_url ? await loadImage(direccion.logo_url) : null
  ctx.save()
  ctx.globalAlpha = 0.08
  if (escudoImg) {
    const wmSize = 540
    ctx.drawImage(escudoImg, W - wmSize + 90, H * 0.27, wmSize, wmSize)
  } else {
    drawSolDeVenezuela(ctx, W - 150, H * 0.52, 270)
  }
  ctx.restore()

  // 3. Ondas curvas doradas y verdes superiores e inferiores
  const goldWave = ctx.createLinearGradient(0, 0, W, 0)
  goldWave.addColorStop(0, '#b5871b')
  goldWave.addColorStop(0.5, '#f6db7d')
  goldWave.addColorStop(1, '#9f7312')

  // Onda superior dorada
  ctx.save()
  ctx.beginPath()
  ctx.moveTo(0, 0)
  ctx.lineTo(W, 0)
  ctx.lineTo(W, 130)
  ctx.bezierCurveTo(W * 0.72, 200, W * 0.34, 48, 0, 155)
  ctx.closePath()
  ctx.fillStyle = goldWave
  ctx.fill()

  // Onda superior verde oscura sobrepuesta
  ctx.beginPath()
  ctx.moveTo(0, 0)
  ctx.lineTo(W, 0)
  ctx.lineTo(W, 108)
  ctx.bezierCurveTo(W * 0.7, 175, W * 0.35, 25, 0, 130)
  ctx.closePath()
  ctx.fillStyle = '#0e301d'
  ctx.fill()
  ctx.restore()

  // Onda inferior dorada + verde
  ctx.save()
  ctx.beginPath()
  ctx.moveTo(0, H)
  ctx.lineTo(W, H)
  ctx.lineTo(W, H - 150)
  ctx.bezierCurveTo(W * 0.68, H - 55, W * 0.28, H - 210, 0, H - 115)
  ctx.closePath()
  ctx.fillStyle = goldWave
  ctx.fill()

  ctx.beginPath()
  ctx.moveTo(0, H)
  ctx.lineTo(W, H)
  ctx.lineTo(W, H - 122)
  ctx.bezierCurveTo(W * 0.68, H - 30, W * 0.3, H - 180, 0, H - 88)
  ctx.closePath()
  ctx.fillStyle = '#0c2a19'
  ctx.fill()
  ctx.restore()

  // Logo institucional pequeño arriba a la izquierda si existe
  if (escudoImg) {
    ctx.save()
    ctx.beginPath()
    ctx.arc(92, 74, 44, 0, Math.PI * 2)
    ctx.closePath()
    ctx.clip()
    ctx.drawImage(escudoImg, 48, 30, 88, 88)
    ctx.restore()
  }

  // Membrete corto superior
  ctx.save()
  ctx.fillStyle = '#f1d98c'
  ctx.font = 'bold 20px "Segoe UI", Arial, sans-serif'
  ctx.textAlign = 'center'
  const dirTitle = (direccion?.nombre || 'DIRECCIÓN DE TECNOLOGÍA DE LA INFORMACIÓN Y LAS COMUNICACIONES').toUpperCase()
  const titleLines = wrapTextLines(ctx, `EJÉRCITO BOLIVARIANO · ${dirTitle}`, 820)
  titleLines.slice(0, 2).forEach((ln, idx) => {
    ctx.fillText(ln, W / 2, 54 + idx * 26)
  })
  ctx.restore()

  // 4. Título cursivo blanco "¡Felicitaciones!"
  ctx.save()
  ctx.textAlign = 'center'
  ctx.shadowColor = 'rgba(0, 0, 0, 0.55)'
  ctx.shadowBlur = 16
  ctx.shadowOffsetY = 6
  ctx.fillStyle = '#ffffff'
  ctx.font = 'italic bold 106px "Brush Script MT", "Segoe Script", Georgia, serif'
  ctx.fillText('¡Felicitaciones!', W / 2, 278)
  ctx.restore()

  // 5. Frase introductoria centrada
  const intro =
    data.intro_text ||
    `La ${direccion?.nombre || 'Dirección'} se complace en felicitar en el día de su cumpleaños a:`
  ctx.save()
  ctx.textAlign = 'center'
  ctx.fillStyle = '#e6f4ea'
  ctx.font = '500 28px Georgia, "Times New Roman", serif'
  const introLines = wrapTextLines(ctx, intro, 880)
  introLines.slice(0, 2).forEach((ln, idx) => {
    ctx.fillText(ln, W / 2, 342 + idx * 36)
  })
  ctx.restore()

  // 6. BLOQUE CENTRAL DOS COLUMNAS (Izq: Óvalo sobre Tricolor | Der: Insignias + Cinta Dorada)
  const heroCenterY = 610
  const ovalCx = 310
  const ovalCy = heroCenterY
  const ovalRx = 168
  const ovalRy = 212

  // 6a. Bandera tricolor diagonal venezolana detrás del óvalo
  ctx.save()
  ctx.translate(ovalCx, ovalCy)
  ctx.rotate(-0.32)
  const stripeW = 540
  const stripeH = 74
  // Amarillo
  ctx.fillStyle = '#FCD116'
  ctx.fillRect(-stripeW / 2, -stripeH * 1.5, stripeW, stripeH)
  // Azul + 8 estrellas blancas en arco
  ctx.fillStyle = '#003893'
  ctx.fillRect(-stripeW / 2, -stripeH * 0.5, stripeW, stripeH)
  ctx.fillStyle = '#ffffff'
  for (let s = 0; s < 8; s++) {
    const a = Math.PI + 0.35 + (s * (Math.PI - 0.7)) / 7
    const sx = Math.cos(a) * 195
    const sy = Math.sin(a) * 42 + 24
    drawFivePointStar(ctx, sx, sy, 8, 3.5)
    ctx.fill()
  }
  // Rojo
  ctx.fillStyle = '#CF142B'
  ctx.fillRect(-stripeW / 2, stripeH * 0.5, stripeW, stripeH)
  ctx.restore()

  // 6b. Foto en óvalo vertical con borde dorado grueso
  const portrait = data.foto_url ? await loadImage(data.foto_url) : null
  ctx.save()
  ctx.shadowColor = 'rgba(0,0,0,0.6)'
  ctx.shadowBlur = 24
  ctx.shadowOffsetY = 10
  ctx.beginPath()
  ctx.ellipse(ovalCx, ovalCy, ovalRx + 12, ovalRy + 12, 0, 0, Math.PI * 2)
  const borderGrad = ctx.createLinearGradient(ovalCx - ovalRx, ovalCy - ovalRy, ovalCx + ovalRx, ovalCy + ovalRy)
  borderGrad.addColorStop(0, '#fff2b2')
  borderGrad.addColorStop(0.5, '#d4a428')
  borderGrad.addColorStop(1, '#8c6306')
  ctx.fillStyle = borderGrad
  ctx.fill()
  ctx.restore()

  // Clip interior del óvalo
  ctx.save()
  ctx.beginPath()
  ctx.ellipse(ovalCx, ovalCy, ovalRx, ovalRy, 0, 0, Math.PI * 2)
  ctx.closePath()
  ctx.clip()

  if (portrait) {
    // Object-fit: cover centrado
    const boxW = ovalRx * 2
    const boxH = ovalRy * 2
    const scale = Math.max(boxW / portrait.width, boxH / portrait.height)
    const drawW = portrait.width * scale
    const drawH = portrait.height * scale
    ctx.drawImage(portrait, ovalCx - drawW / 2, ovalCy - drawH / 2, drawW, drawH)
  } else {
    const phGrad = ctx.createLinearGradient(ovalCx, ovalCy - ovalRy, ovalCx, ovalCy + ovalRy)
    phGrad.addColorStop(0, '#1e4d33')
    phGrad.addColorStop(1, '#0d2618')
    ctx.fillStyle = phGrad
    ctx.fillRect(ovalCx - ovalRx, ovalCy - ovalRy, ovalRx * 2, ovalRy * 2)
    // Monograma elegante
    const initials = data.apellidos_nombres
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((w) => w[0])
      .join('')
      .toUpperCase()
    ctx.fillStyle = '#f3d273'
    ctx.font = 'bold 110px Georgia, serif'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillText(initials || 'EB', ovalCx, ovalCy)
  }
  ctx.restore()

  // Filete interior fino del óvalo
  ctx.save()
  ctx.beginPath()
  ctx.ellipse(ovalCx, ovalCy, ovalRx, ovalRy, 0, 0, Math.PI * 2)
  ctx.lineWidth = 3
  ctx.strokeStyle = '#3b2900'
  ctx.stroke()
  ctx.restore()

  // 6c. Columna derecha: Insignias de grado + Cinta dorada con nombre en mayúsculas
  const rightCx = 765
  drawMilitaryRankInsignia(ctx, data.grado, rightCx, heroCenterY - 82)

  // Cinta / Banner dorado horizontal con borde oscuro
  const bannerW = 470
  const bannerH = 112
  const bx = rightCx - bannerW / 2
  const by = heroCenterY + 12

  ctx.save()
  ctx.shadowColor = 'rgba(0,0,0,0.5)'
  ctx.shadowBlur = 16
  ctx.shadowOffsetY = 6

  // Pliegues laterales de la cinta
  ctx.fillStyle = '#8b640a'
  ctx.beginPath()
  ctx.moveTo(bx - 22, by + 16)
  ctx.lineTo(bx + 12, by + 16)
  ctx.lineTo(bx + 12, by + bannerH + 10)
  ctx.lineTo(bx - 22, by + bannerH + 10)
  ctx.lineTo(bx - 6, by + bannerH / 2 + 13)
  ctx.closePath()
  ctx.fill()

  ctx.beginPath()
  ctx.moveTo(bx + bannerW + 22, by + 16)
  ctx.lineTo(bx + bannerW - 12, by + 16)
  ctx.lineTo(bx + bannerW - 12, by + bannerH + 10)
  ctx.lineTo(bx + bannerW + 22, by + bannerH + 10)
  ctx.lineTo(bx + bannerW + 6, by + bannerH / 2 + 13)
  ctx.closePath()
  ctx.fill()

  // Cuerpo principal de la cinta dorada
  const ribGrad = ctx.createLinearGradient(bx, by, bx, by + bannerH)
  ribGrad.addColorStop(0, '#fff0ad')
  ribGrad.addColorStop(0.48, '#e3b53b')
  ribGrad.addColorStop(1, '#a97b0c')

  ctx.beginPath()
  ctx.roundRect(bx, by, bannerW, bannerH, 10)
  ctx.fillStyle = ribGrad
  ctx.fill()
  ctx.shadowColor = 'transparent'
  ctx.lineWidth = 4
  ctx.strokeStyle = '#1b1400'
  ctx.stroke()

  ctx.lineWidth = 1.5
  ctx.strokeStyle = 'rgba(255,255,255,0.6)'
  ctx.beginPath()
  ctx.roundRect(bx + 5, by + 5, bannerW - 10, bannerH - 10, 6)
  ctx.stroke()

  // Nombre completo en mayúsculas centrado en la cinta
  const fullDisplay =
    data.tipo_personal === 'no_militar' || data.grado.toUpperCase() === 'CIVIL'
      ? data.apellidos_nombres.toUpperCase()
      : `${data.grado.toUpperCase()} ${data.apellidos_nombres.toUpperCase()}`

  ctx.fillStyle = '#111810'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  let fontSize = 29
  ctx.font = `900 ${fontSize}px "Segoe UI", Arial, sans-serif`
  let nameLines = wrapTextLines(ctx, fullDisplay, bannerW - 34)
  while (nameLines.length > 2 && fontSize > 20) {
    fontSize -= 2
    ctx.font = `900 ${fontSize}px "Segoe UI", Arial, sans-serif`
    nameLines = wrapTextLines(ctx, fullDisplay, bannerW - 34)
  }
  const lh = fontSize + 6
  const startNy = by + bannerH / 2 - ((nameLines.length - 1) * lh) / 2
  nameLines.slice(0, 3).forEach((ln, i) => {
    ctx.fillText(ln, rightCx, startNy + i * lh)
  })
  ctx.restore()

  // Fecha de cumpleaños debajo de la cinta (si aplica)
  if (data.fecha_label) {
    ctx.save()
    ctx.fillStyle = '#f3d273'
    ctx.font = 'bold 22px "Segoe UI", Arial, sans-serif'
    ctx.textAlign = 'center'
    ctx.fillText(data.fecha_label.toUpperCase(), rightCx, by + bannerH + 40)
    ctx.restore()
  }

  // 7. Mensaje central de felicitación
  ctx.save()
  ctx.textAlign = 'center'
  ctx.fillStyle = '#ffffff'
  ctx.font = '500 30px Georgia, "Times New Roman", serif'
  const msgLines = wrapTextLines(ctx, data.mensaje, 890)
  const msgStartY = 895
  msgLines.slice(0, 5).forEach((ln, idx) => {
    ctx.fillText(ln, W / 2, msgStartY + idx * 42)
  })
  ctx.restore()

  // 8. Bloque inferior: Sol de Venezuela + Nombre y Cargo del Director
  drawSolDeVenezuela(ctx, W / 2, 1138, 38)

  const dirFull = [direccion?.director_grado, direccion?.director_nombre].filter(Boolean).join(' ').toUpperCase() || 'DIRECTOR DE LA UNIDAD'
  const dirCargo = (direccion?.director_cargo || `DIRECTOR DE LA ${direccion?.nombre || 'DIRECCIÓN'}`).toUpperCase()

  ctx.save()
  ctx.textAlign = 'center'
  ctx.fillStyle = '#ffe285'
  ctx.font = '900 26px "Segoe UI", Arial, sans-serif'
  ctx.fillText(dirFull, W / 2, 1218)

  ctx.fillStyle = '#e5e7eb'
  ctx.font = '600 19px "Segoe UI", Arial, sans-serif'
  const cargoLines = wrapTextLines(ctx, dirCargo, 840)
  cargoLines.slice(0, 2).forEach((ln, i) => {
    ctx.fillText(ln, W / 2, 1250 + i * 24)
  })
  ctx.restore()
}

// ---------------------------------------------------------------------------
// 2. ESQUELA DE FALLECIMIENTO / ACUERDO DE DUELO HD (1080 × 1350 PNG)
// ---------------------------------------------------------------------------
export async function renderObituaryCanvas(
  canvas: HTMLCanvasElement,
  data: ObituaryPosterInput,
  direccion?: Direccion | null,
) {
  const W = 1080
  const H = 1350
  canvas.width = W
  canvas.height = H
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  // Fondo negro/grafito sobrio
  const bg = ctx.createRadialGradient(W / 2, H * 0.35, 60, W / 2, H / 2, H * 0.8)
  bg.addColorStop(0, '#1f2329')
  bg.addColorStop(0.55, '#111418')
  bg.addColorStop(1, '#050608')
  ctx.fillStyle = bg
  ctx.fillRect(0, 0, W, H)

  // Doble marco solemne plateado/dorado tenue
  ctx.strokeStyle = '#c9b37e'
  ctx.lineWidth = 4
  ctx.strokeRect(42, 42, W - 84, H - 84)
  ctx.strokeStyle = 'rgba(203, 213, 225, 0.35)'
  ctx.lineWidth = 1.5
  ctx.strokeRect(56, 56, W - 112, H - 112)

  // Lazo de luto negro (esquina superior izquierda)
  ctx.save()
  ctx.translate(132, 146)
  ctx.lineWidth = 22
  ctx.lineCap = 'round'
  ctx.strokeStyle = '#000000'
  ctx.shadowColor = 'rgba(255,255,255,0.22)'
  ctx.shadowBlur = 10
  ctx.beginPath()
  ctx.moveTo(-26, 66)
  ctx.bezierCurveTo(-52, -45, 52, -45, 26, 66)
  ctx.stroke()
  ctx.strokeStyle = '#2d3138'
  ctx.lineWidth = 4
  ctx.stroke()
  ctx.restore()

  // Escudo institucional o cruz sobria centrada arriba
  const escudoImg = direccion?.escudo_url ? await loadImage(direccion.escudo_url) : direccion?.logo_url ? await loadImage(direccion.logo_url) : null
  if (escudoImg) {
    ctx.save()
    ctx.globalAlpha = 0.85
    ctx.drawImage(escudoImg, W / 2 - 52, 84, 104, 104)
    ctx.restore()
  } else {
    // Cruz minimalista dorada
    ctx.save()
    ctx.fillStyle = '#c9b37e'
    ctx.fillRect(W / 2 - 5, 92, 10, 82)
    ctx.fillRect(W / 2 - 28, 114, 56, 10)
    ctx.restore()
  }

  // Membrete institucional
  ctx.save()
  ctx.textAlign = 'center'
  ctx.fillStyle = '#cbd5e1'
  ctx.font = '600 18px Georgia, "Times New Roman", serif'
  const linesHead = [
    direccion?.membrete_linea1 || 'REPÚBLICA BOLIVARIANA DE VENEZUELA',
    direccion?.membrete_linea2 || 'MINISTERIO DEL PODER POPULAR PARA LA DEFENSA',
    direccion?.membrete_linea3 || 'EJÉRCITO BOLIVARIANO',
    direccion?.membrete_linea4 || (direccion?.nombre || 'DIRECCIÓN').toUpperCase(),
  ]
  linesHead.forEach((l, i) => ctx.fillText(l, W / 2, 224 + i * 26))
  ctx.restore()

  // Título Acuerdo de Duelo con filetes
  ctx.save()
  ctx.strokeStyle = '#c9b37e'
  ctx.lineWidth = 2
  ctx.beginPath()
  ctx.moveTo(260, 355)
  ctx.lineTo(W - 260, 355)
  ctx.moveTo(260, 422)
  ctx.lineTo(W - 260, 422)
  ctx.stroke()

  ctx.textAlign = 'center'
  ctx.fillStyle = '#f8fafc'
  ctx.font = 'bold 38px Georgia, "Times New Roman", serif'
  ctx.fillText((data.titulo || 'ACUERDO DE DUELO').toUpperCase(), W / 2, 402)
  ctx.restore()

  // Subtítulo + Nombre del fallecido
  let cursorY = 485
  ctx.save()
  ctx.textAlign = 'center'
  if (data.subtitulo) {
    ctx.fillStyle = '#94a3b8'
    ctx.font = 'italic 25px Georgia, serif'
    ctx.fillText(data.subtitulo, W / 2, cursorY)
    cursorY += 56
  }

  ctx.fillStyle = '#e5cf94'
  ctx.font = 'bold 42px Georgia, "Times New Roman", serif'
  const decLines = wrapTextLines(ctx, data.nombre_fallecido.toUpperCase(), 860)
  decLines.slice(0, 2).forEach((ln) => {
    ctx.fillText(ln, W / 2, cursorY)
    cursorY += 52
  })

  ctx.fillStyle = '#cbd5e1'
  ctx.font = 'italic 26px Georgia, serif'
  ctx.fillText('( Q. E. P. D. )', W / 2, cursorY + 4)
  cursorY += 68

  // Dedicatoria solemne
  ctx.fillStyle = '#f1f5f9'
  ctx.font = '400 28px Georgia, "Times New Roman", serif'
  const bodyLines = wrapTextLines(ctx, data.dedicatoria, 840)
  bodyLines.slice(0, 8).forEach((ln) => {
    ctx.fillText(ln, W / 2, cursorY)
    cursorY += 42
  })
  ctx.restore()

  // Panel de Velorio / Sepelio (si existe)
  if (data.lugar_velorio || data.fecha_sepelio) {
    const boxY = Math.max(cursorY + 20, 960)
    ctx.save()
    ctx.fillStyle = 'rgba(255,255,255,0.05)'
    ctx.strokeStyle = 'rgba(201,179,126,0.45)'
    ctx.lineWidth = 1.5
    ctx.beginPath()
    ctx.roundRect(140, boxY, W - 280, 118, 12)
    ctx.fill()
    ctx.stroke()

    ctx.textAlign = 'center'
    ctx.fillStyle = '#e2e8f0'
    ctx.font = '600 22px "Segoe UI", Arial, sans-serif'
    let infoY = boxY + 44
    if (data.lugar_velorio) {
      ctx.fillText(`Velatorio: ${data.lugar_velorio}`, W / 2, infoY)
      infoY += 38
    }
    if (data.fecha_sepelio) {
      ctx.fillText(`Sepelio: ${data.fecha_sepelio}`, W / 2, infoY)
    }
    ctx.restore()
  }

  // Cierre y Firma Institucional
  ctx.save()
  ctx.textAlign = 'center'
  ctx.fillStyle = '#e5cf94'
  ctx.font = 'italic bold 32px Georgia, serif'
  ctx.fillText('Paz a su Alma', W / 2, 1148)

  const dirFirma = [direccion?.director_grado, direccion?.director_nombre].filter(Boolean).join(' ').toUpperCase()
  const dirCargo = (direccion?.director_cargo || `DIRECTOR DE LA ${direccion?.nombre || 'DIRECCIÓN'}`).toUpperCase()

  ctx.fillStyle = '#f8fafc'
  ctx.font = 'bold 22px "Segoe UI", Arial, sans-serif'
  if (dirFirma) ctx.fillText(dirFirma, W / 2, 1200)

  ctx.fillStyle = '#94a3b8'
  ctx.font = '500 18px "Segoe UI", Arial, sans-serif'
  ctx.fillText(`${dirCargo} Y PERSONAL DE LA ${direccion?.siglas || 'UNIDAD'}`, W / 2, 1232)

  if (data.guarnicion_fecha) {
    ctx.fillStyle = '#64748b'
    ctx.font = 'italic 17px Georgia, serif'
    ctx.fillText(data.guarnicion_fecha, W / 2, 1266)
  }
  ctx.restore()
}

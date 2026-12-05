from __future__ import annotations

import math
from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import mean, median, pstdev, pvariance
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ALL_GRADOS, CATEGORIAS_ORDEN, RANK_WEIGHT
from app.models.entities import Dependencia, EstatusCatalogo, ParteDiario, Personal


def _percentile(sorted_vals: list[float], pct: float) -> float | None:
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return round(float(sorted_vals[0]), 2)
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return round(float(sorted_vals[int(k)]), 2)
    d0 = sorted_vals[f] * (c - k)
    d1 = sorted_vals[c] * (k - f)
    return round(float(d0 + d1), 2)


def _linear_slope(values: list[float]) -> float:
    n = len(values)
    if n < 2:
        return 0.0
    x_mean = (n - 1) / 2.0
    y_mean = sum(values) / n
    num = sum((i - x_mean) * (y - y_mean) for i, y in enumerate(values))
    den = sum((i - x_mean) ** 2 for i in range(n))
    return round(num / den, 4) if den else 0.0


def _shannon_entropy(counts: list[int]) -> float:
    total = sum(counts)
    if total <= 0:
        return 0.0
    ent = 0.0
    for c in counts:
        if c > 0:
            p = c / total
            ent -= p * math.log2(p)
    return round(ent, 4)


def _herfindahl_index(counts: list[int]) -> float:
    total = sum(counts)
    if total <= 0:
        return 0.0
    return round(sum(((c / total) * 100) ** 2 for c in counts if c > 0), 2)


async def build_dashboard_analytics(
    db: AsyncSession,
    *,
    accessible_dep_ids: list[str],
    dependencia_id: str | None = None,
    categoria_filter: str | None = None,
    estatus_filter: str | None = None,
    days_history: int = 14,
) -> dict[str, Any]:
    target_dep_ids = [dependencia_id] if (dependencia_id and dependencia_id in accessible_dep_ids) else accessible_dep_ids

    if not target_dep_ids:
        return _empty_analytics()

    stmt = select(Personal).where(Personal.activo.is_(True), Personal.dependencia_id.in_(target_dep_ids))
    if categoria_filter:
        stmt = stmt.where(Personal.categoria == categoria_filter)
    if estatus_filter:
        stmt = stmt.where(Personal.estatus_actual == estatus_filter)

    people = list((await db.execute(stmt)).scalars().all())
    estatus_rows = list(
        (await db.execute(select(EstatusCatalogo).where(EstatusCatalogo.activo.is_(True)).order_by(EstatusCatalogo.orden, EstatusCatalogo.id)))
        .scalars()
        .all()
    )
    dep_rows = list(
        (await db.execute(select(Dependencia).where(Dependencia.id.in_(target_dep_ids)).order_by(Dependencia.nivel, Dependencia.nombre)))
        .scalars()
        .all()
    )
    dep_map = {d.id: d for d in dep_rows}

    today = date.today()
    soon_limit = today + timedelta(days=2)

    available_statuses = {e.nombre for e in estatus_rows if e.es_disponible} | {"Disponible", "Presente / Activo"}

    total = len(people)
    disponibles = sum(1 for p in people if p.estatus_actual in available_statuses)
    faltas = total - disponibles
    tasa_disp = round((disponibles / total) * 100, 2) if total else 0.0
    tasa_aus = round((faltas / total) * 100, 2) if total else 0.0

    # Resumen clásico por categoría (Parte Numérico)
    resumen_categorias: dict[str, dict[str, Any]] = {
        cat: {"Personal": 0, "Disponible": 0, "Falta": 0, "DetalleFaltas": {}}
        for cat in CATEGORIAS_ORDEN
    }

    estatus_names = [e.nombre for e in estatus_rows]
    for p in people:
        if p.estatus_actual not in estatus_names:
            estatus_names.append(p.estatus_actual)

    grouped_by_status: dict[str, list[dict[str, Any]]] = defaultdict(list)
    overdue_alerts: list[dict[str, Any]] = []
    upcoming_alerts: list[dict[str, Any]] = []
    permit_durations: list[int] = []
    antiguedades: list[int] = []

    for p in sorted(people, key=lambda x: (RANK_WEIGHT.get(x.grado, 99), x.antiguedad or 9999, x.orden, x.apellidos_nombres)):
        cat_bucket = resumen_categorias.setdefault(
            p.categoria, {"Personal": 0, "Disponible": 0, "Falta": 0, "DetalleFaltas": {}}
        )
        cat_bucket["Personal"] += 1
        if p.estatus_actual in available_statuses:
            cat_bucket["Disponible"] += 1
        else:
            cat_bucket["Falta"] += 1
            cat_bucket["DetalleFaltas"][p.estatus_actual] = cat_bucket["DetalleFaltas"].get(p.estatus_actual, 0) + 1

        if p.antiguedad is not None:
            antiguedades.append(int(p.antiguedad))

        if p.estatus_actual not in available_statuses and p.fecha_salida and p.fecha_llegada:
            diff_days = (p.fecha_llegada - p.fecha_salida).days
            if diff_days >= 0:
                permit_durations.append(diff_days)

        dep_info = dep_map.get(p.dependencia_id)
        item = {
            "id": p.id,
            "cedula": p.cedula,
            "apellidos_nombres": p.apellidos_nombres,
            "grado": p.grado,
            "categoria": p.categoria,
            "antiguedad": p.antiguedad,
            "dependencia_id": p.dependencia_id,
            "dependencia_siglas": dep_info.siglas if dep_info else "",
            "estatus_actual": p.estatus_actual,
            "fecha_salida": p.fecha_salida.isoformat() if p.fecha_salida else None,
            "fecha_llegada": p.fecha_llegada.isoformat() if p.fecha_llegada else None,
        }
        grouped_by_status[p.estatus_actual].append(item)

        if p.estatus_actual not in available_statuses and p.fecha_llegada:
            days_left = (p.fecha_llegada - today).days
            if days_left < 0:
                overdue_alerts.append({**item, "dias_vencido": abs(days_left)})
            elif p.fecha_llegada <= soon_limit:
                upcoming_alerts.append({**item, "dias_restantes": days_left})

    # --- Estadísticas de Antigüedad (Mínimo -> Avanzado) ---
    sorted_ant = sorted(antiguedades)
    ant_counts = Counter(sorted_ant)
    ant_mode = ant_counts.most_common(1)[0][0] if ant_counts else None
    ant_stats = {
        "count": len(sorted_ant),
        "min": min(sorted_ant) if sorted_ant else None,
        "max": max(sorted_ant) if sorted_ant else None,
        "rango": (max(sorted_ant) - min(sorted_ant)) if sorted_ant else None,
        "media": round(mean(sorted_ant), 2) if sorted_ant else None,
        "mediana": round(float(median(sorted_ant)), 2) if sorted_ant else None,
        "moda": ant_mode,
        "desviacion_std": round(pstdev(sorted_ant), 2) if len(sorted_ant) > 1 else 0.0,
        "varianza": round(pvariance(sorted_ant), 2) if len(sorted_ant) > 1 else 0.0,
        "percentiles": {
            "p10": _percentile([float(v) for v in sorted_ant], 10),
            "p25": _percentile([float(v) for v in sorted_ant], 25),
            "p50": _percentile([float(v) for v in sorted_ant], 50),
            "p75": _percentile([float(v) for v in sorted_ant], 75),
            "p90": _percentile([float(v) for v in sorted_ant], 90),
        },
    }

    # --- Estadísticas de Ausentismo y Concentración ---
    status_counter = Counter(p.estatus_actual for p in people)
    faltas_counter = {k: v for k, v in status_counter.items() if k not in available_statuses}
    hhi_faltas = _herfindahl_index(list(faltas_counter.values()))
    shannon_estatus = _shannon_entropy(list(status_counter.values()))

    # --- Estadísticas por Dependencia + Detección de Anomalías (Z-Score) ---
    dep_stats: list[dict[str, Any]] = []
    for dep in dep_rows:
        dep_people = [p for p in people if p.dependencia_id == dep.id]
        dep_total = len(dep_people)
        dep_disp = sum(1 for p in dep_people if p.estatus_actual in available_statuses)
        dep_faltas = dep_total - dep_disp
        pct = round((dep_disp / dep_total) * 100, 2) if dep_total else 0.0
        dep_stats.append(
            {
                "id": dep.id,
                "codigo": dep.codigo,
                "nombre": dep.nombre,
                "siglas": dep.siglas,
                "total": dep_total,
                "disponibles": dep_disp,
                "faltas": dep_faltas,
                "disponibilidad_pct": pct,
                "z_score": 0.0,
                "anomalia": False,
            }
        )

    active_dep_pcts = [d["disponibilidad_pct"] for d in dep_stats if d["total"] > 0]
    if len(active_dep_pcts) >= 2:
        mu = mean(active_dep_pcts)
        sigma = pstdev(active_dep_pcts)
        for d in dep_stats:
            if d["total"] > 0 and sigma > 0:
                z = round((d["disponibilidad_pct"] - mu) / sigma, 2)
                d["z_score"] = z
                d["anomalia"] = z <= -1.25

    # --- Matriz 3D #1: Categoría × Estatus × Cantidad (para ECharts-GL Bar3D) ---
    matrix_3d_data: list[list[int]] = []
    matrix_max = 1
    for c_idx, cat in enumerate(CATEGORIAS_ORDEN):
        for s_idx, st in enumerate(estatus_names):
            cnt = sum(1 for p in people if p.categoria == cat and p.estatus_actual == st)
            matrix_3d_data.append([c_idx, s_idx, cnt])
            if cnt > matrix_max:
                matrix_max = cnt

    # --- Matriz 3D #2: Grado × Cohorte de Antigüedad × Total / Disponibles (ECharts-GL) ---
    active_grados = [g for g in ALL_GRADOS if any(p.grado == g for p in people)] or ALL_GRADOS[:6]
    cohortes = ["<=1999", "2000-2004", "2005-2009", "2010-2014", "2015-2019", "2020+", "Sin año"]

    def _cohorte_idx(year: int | None) -> int:
        if year is None:
            return 6
        if year <= 1999:
            return 0
        if year <= 2004:
            return 1
        if year <= 2009:
            return 2
        if year <= 2014:
            return 3
        if year <= 2019:
            return 4
        return 5

    seniority_3d_data: list[list[int]] = []
    sen_max = 1
    for g_idx, g in enumerate(active_grados):
        for coh_idx in range(len(cohortes)):
            matched = [p for p in people if p.grado == g and _cohorte_idx(p.antiguedad) == coh_idx]
            cnt = len(matched)
            disp_cnt = sum(1 for p in matched if p.estatus_actual == "Disponible")
            if cnt > 0:
                seniority_3d_data.append([g_idx, coh_idx, cnt, disp_cnt])
                if cnt > sen_max:
                    sen_max = cnt

    # --- Matriz 3D #3: Dependencia × Categoría × Efectivos ---
    dep_labels = [d.siglas for d in dep_rows]
    dep_3d_data: list[list[Any]] = []
    dep_3d_max = 1
    for d_idx, dep in enumerate(dep_rows):
        for c_idx, cat in enumerate(CATEGORIAS_ORDEN):
            matched = [p for p in people if p.dependencia_id == dep.id and p.categoria == cat]
            cnt = len(matched)
            disp_cnt = sum(1 for p in matched if p.estatus_actual == "Disponible")
            pct = round((disp_cnt / cnt) * 100, 1) if cnt else 0.0
            dep_3d_data.append([d_idx, c_idx, cnt, pct])
            if cnt > dep_3d_max:
                dep_3d_max = cnt

    # --- Tendencia histórica (Partes Diarios) ---
    since_date = today - timedelta(days=days_history)
    hist_rows = list(
        (
            await db.execute(
                select(ParteDiario)
                .where(ParteDiario.fecha >= since_date, ParteDiario.dependencia_id.in_(target_dep_ids))
                .order_by(ParteDiario.fecha)
            )
        )
        .scalars()
        .all()
    )

    daily_agg: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "disponibles": 0, "faltas": 0})
    for h in hist_rows:
        key = h.fecha.isoformat()
        daily_agg[key]["total"] += h.total_efectivos
        daily_agg[key]["disponibles"] += h.disponibles
        daily_agg[key]["faltas"] += h.faltas

    # Siempre incluir el punto en vivo de hoy para que la tendencia sea exacta
    today_key = today.isoformat()
    daily_agg[today_key] = {"total": total, "disponibles": disponibles, "faltas": faltas}

    history_series: list[dict[str, Any]] = []
    pct_series: list[float] = []
    for dt_key in sorted(daily_agg.keys()):
        vals = daily_agg[dt_key]
        pct = round((vals["disponibles"] / vals["total"]) * 100, 2) if vals["total"] else 0.0
        pct_series.append(pct)
        history_series.append(
            {
                "fecha": dt_key,
                "total": vals["total"],
                "disponibles": vals["disponibles"],
                "faltas": vals["faltas"],
                "disponibilidad_pct": pct,
            }
        )

    slope = _linear_slope(pct_series)
    forecast_next = round(max(0.0, min(100.0, (pct_series[-1] if pct_series else tasa_disp) + slope)), 2)

    return {
        "generated_at": date.today().isoformat(),
        "kpis": {
            "total_efectivos": total,
            "disponibles": disponibles,
            "faltas": faltas,
            "tasa_disponibilidad": tasa_disp,
            "tasa_ausentismo": tasa_aus,
            "permisos_vencidos": len(overdue_alerts),
            "proximos_vencer_48h": len(upcoming_alerts),
            "dependencias_activas": len(dep_rows),
        },
        "resumen_categorias": resumen_categorias,
        "distribucion_grados": [
            {
                "grado": g,
                "total": sum(1 for p in people if p.grado == g),
                "disponibles": sum(1 for p in people if p.grado == g and p.estatus_actual == "Disponible"),
                "faltas": sum(1 for p in people if p.grado == g and p.estatus_actual != "Disponible"),
            }
            for g in active_grados
        ],
        "distribucion_estatus": [
            {
                "estatus": st,
                "cantidad": status_counter.get(st, 0),
                "porcentaje": round((status_counter.get(st, 0) / total) * 100, 2) if total else 0.0,
            }
            for st in estatus_names
        ],
        "estadisticas_avanzadas": {
            "antiguedad": ant_stats,
            "duracion_permisos_dias": {
                "muestras": len(permit_durations),
                "promedio": round(mean(permit_durations), 2) if permit_durations else 0.0,
                "mediana": round(float(median(permit_durations)), 2) if permit_durations else 0.0,
                "min": min(permit_durations) if permit_durations else 0,
                "max": max(permit_durations) if permit_durations else 0,
            },
            "indice_concentracion_faltas_hhi": hhi_faltas,
            "entropia_shannon_estatus": shannon_estatus,
            "tendencia_pendiente_diaria": slope,
            "disponibilidad_std_historica": round(pstdev(pct_series), 2) if len(pct_series) > 1 else 0.0,
            "pronostico_disponibilidad_siguiente": forecast_next,
            "anomalias_dependencias": [d for d in dep_stats if d["anomalia"]],
        },
        "dependencias_resumen": dep_stats,
        "charts_3d": {
            "matrix_categoria_estatus": {
                "categorias": CATEGORIAS_ORDEN,
                "estatus": estatus_names,
                "data": matrix_3d_data,
                "max_value": matrix_max,
            },
            "seniority_grado_cohorte": {
                "grados": active_grados,
                "cohortes": cohortes,
                "data": seniority_3d_data,
                "max_value": sen_max,
            },
            "dependencia_categoria": {
                "dependencias": dep_labels,
                "categorias": CATEGORIAS_ORDEN,
                "data": dep_3d_data,
                "max_value": dep_3d_max,
            },
        },
        "historico": history_series,
        "alertas": {
            "vencidos": overdue_alerts,
            "proximos_vencer": upcoming_alerts,
        },
        "personal_por_estatus": dict(grouped_by_status),
    }


def _empty_analytics() -> dict[str, Any]:
    return {
        "generated_at": date.today().isoformat(),
        "kpis": {
            "total_efectivos": 0,
            "disponibles": 0,
            "faltas": 0,
            "tasa_disponibilidad": 0.0,
            "tasa_ausentismo": 0.0,
            "permisos_vencidos": 0,
            "proximos_vencer_48h": 0,
            "dependencias_activas": 0,
        },
        "resumen_categorias": {
            cat: {"Personal": 0, "Disponible": 0, "Falta": 0, "DetalleFaltas": {}} for cat in CATEGORIAS_ORDEN
        },
        "distribucion_grados": [],
        "distribucion_estatus": [],
        "estadisticas_avanzadas": {
            "antiguedad": {"count": 0, "min": None, "max": None, "rango": None, "media": None, "mediana": None, "moda": None, "desviacion_std": 0.0, "varianza": 0.0, "percentiles": {}},
            "duracion_permisos_dias": {"muestras": 0, "promedio": 0.0, "mediana": 0.0, "min": 0, "max": 0},
            "indice_concentracion_faltas_hhi": 0.0,
            "entropia_shannon_estatus": 0.0,
            "tendencia_pendiente_diaria": 0.0,
            "disponibilidad_std_historica": 0.0,
            "pronostico_disponibilidad_siguiente": 0.0,
            "anomalias_dependencias": [],
        },
        "dependencias_resumen": [],
        "charts_3d": {
            "matrix_categoria_estatus": {"categorias": CATEGORIAS_ORDEN, "estatus": [], "data": [], "max_value": 1},
            "seniority_grado_cohorte": {"grados": [], "cohortes": [], "data": [], "max_value": 1},
            "dependencia_categoria": {"dependencias": [], "categorias": CATEGORIAS_ORDEN, "data": [], "max_value": 1},
        },
        "historico": [],
        "alertas": {"vencidos": [], "proximos_vencer": []},
        "personal_por_estatus": {},
    }

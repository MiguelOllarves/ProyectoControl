"""
Script ETL: Migra y limpia los registros desde legacy/parte_numerico/datos.db
hacia Supabase PostgreSQL (o la base de datos configurada en DATABASE_URL).

Uso:
    python scripts/migrate_sqlite_to_supabase.py --dry-run
    python scripts/migrate_sqlite_to_supabase.py --target-url postgresql://... --dependencia CMD-GRAL
"""

from __future__ import annotations

import argparse
import importlib
import os
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

VALID_GRADOS = {
    "Oficiales Generales": {"GD", "GB"},
    "Oficiales Superiores": {"CNEL", "TCNEL", "MY"},
    "Oficiales Subalternos": {"CAP", "PTTE", "TTE"},
    "Tropa Profesional": {"SS", "SP", "SM1", "SM2", "SM3", "S1", "S2"},
}

ESTATUS_ALIAS = {
    "DISPONIBLE": "Disponible",
    "P.D.S.C.": "P.D.S.C.",
    "F.T.C.": "F.T.C.",
    "REPOSO": "Reposo",
    "PERMISO": "Permiso",
    "PERMISO EXTRAORDINARIO": "Permiso Extraordinario",
    "PERMISO OPERACIONAL": "Permiso Operacional",
    "COMISION": "Comisión",
    "COMISIÓN": "Comisión",
    "A/O": "A/O",
    "SERVICIO": "Servicio",
    "AYUDANTIA": "Ayudantía",
    "AYUDANTÍA": "Ayudantía",
}


def strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def normalize_person_name(name: str) -> str:
    clean = strip_accents(re.sub(r"\s+", " ", name.strip()).upper())
    return " ".join(sorted(w for w in clean.split(" ") if w))


def clean_record(row: dict) -> tuple[dict | None, list[str]]:
    errors: list[str] = []
    cedula = re.sub(r"[^0-9]", "", str(row.get("cedula") or "").strip())
    if not (5 <= len(cedula) <= 12):
        errors.append(f"Cédula inválida: {row.get('cedula')!r}")

    nombre = re.sub(r"\s+", " ", str(row.get("apellidos_nombres") or "").strip()).upper()
    if len(nombre) < 3:
        errors.append(f"Nombre demasiado corto: {nombre!r}")

    categoria = str(row.get("categoria") or "").strip()
    grado = str(row.get("grado") or "").strip().upper()
    if categoria not in VALID_GRADOS:
        errors.append(f"Categoría inválida: {categoria!r}")
    elif grado not in VALID_GRADOS[categoria]:
        errors.append(f"Grado {grado!r} no corresponde a {categoria!r}")

    raw_estatus = str(row.get("estatus_actual") or "Disponible").strip()
    estatus = ESTATUS_ALIAS.get(raw_estatus.upper(), raw_estatus)

    antiguedad = row.get("antiguedad")
    if antiguedad in (None, "", 0, "0"):
        antiguedad = None
    else:
        try:
            antiguedad = int(antiguedad)
            if not (1950 <= antiguedad <= 2100):
                errors.append(f"Antigüedad fuera de rango: {antiguedad}")
        except ValueError:
            errors.append(f"Antigüedad no numérica: {antiguedad!r}")

    fecha_salida = row.get("fecha_salida") or None
    fecha_llegada = row.get("fecha_llegada") or None
    if estatus == "Disponible":
        fecha_salida = None
        fecha_llegada = None
    elif fecha_salida and fecha_llegada and fecha_llegada < fecha_salida:
        errors.append(f"fecha_llegada ({fecha_llegada}) < fecha_salida ({fecha_salida})")

    if errors:
        return None, errors

    return {
        "cedula": cedula,
        "apellidos_nombres": nombre,
        "nombre_normalizado": normalize_person_name(nombre),
        "grado": grado,
        "categoria": categoria,
        "antiguedad": antiguedad,
        "estatus_actual": estatus,
        "fecha_salida": fecha_salida,
        "fecha_llegada": fecha_llegada,
        "orden": int(row.get("orden") or 0),
    }, []


def find_default_sqlite() -> Path:
    root = Path(__file__).resolve().parent.parent
    candidates = [
        root / "legacy" / "parte_numerico" / "datos.db",
        root / "parte_numerico" / "datos.db",
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError("No se encontró datos.db en legacy/parte_numerico ni en parte_numerico.")


def read_sqlite_records(sqlite_path: Path) -> list[dict]:
    conn = sqlite3.connect(f"file:{sqlite_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows = [dict(r) for r in conn.execute("SELECT * FROM personal ORDER BY id").fetchall()]
    finally:
        conn.close()
    return rows


def migrate_to_postgres(
    records: list[dict],
    target_url: str,
    dependencia_codigo: str,
    distribute_subdeps: bool = False,
) -> tuple[int, int]:
    try:
        psycopg = importlib.import_module("psycopg")
    except ImportError as exc:
        raise RuntimeError(
            "Instala psycopg para migrar a PostgreSQL/Supabase: pip install psycopg[binary]"
        ) from exc

    inserted = 0
    updated = 0
    with psycopg.connect(target_url) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM public.dependencias WHERE codigo = %s", (dependencia_codigo,))
            dep_row = cur.fetchone()
            if not dep_row:
                raise RuntimeError(f"Dependencia {dependencia_codigo!r} no existe. Ejecuta supabase/seed.sql primero.")
            dep_id = dep_row[0]

            target_dep_ids = [dep_id]
            if distribute_subdeps:
                cur.execute(
                    "SELECT id FROM public.dependencias WHERE parent_id = %s AND activa = TRUE ORDER BY codigo",
                    (dep_id,),
                )
                sub_rows = [r[0] for r in cur.fetchall()]
                if sub_rows:
                    target_dep_ids = sub_rows

            cur.execute("SELECT id, nombre FROM public.estatus_catalogo")
            estatus_map = {nombre.upper(): eid for eid, nombre in cur.fetchall()}

            for idx, rec in enumerate(records):
                assigned_dep_id = target_dep_ids[idx % len(target_dep_ids)]
                est_key = rec["estatus_actual"].upper()
                if est_key not in estatus_map:
                    cur.execute(
                        """
                        INSERT INTO public.estatus_catalogo (nombre, codigo_corto, es_disponible)
                        VALUES (%s, %s, FALSE)
                        RETURNING id
                        """,
                        (rec["estatus_actual"], rec["estatus_actual"][:12].upper()),
                    )
                    estatus_map[est_key] = cur.fetchone()[0]

                estatus_id = estatus_map[est_key]
                cur.execute(
                    """
                    INSERT INTO public.personal (
                        cedula, apellidos_nombres, nombre_normalizado, grado, categoria,
                        antiguedad, dependencia_id, estatus_id, estatus_actual,
                        fecha_salida, fecha_llegada, orden
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (cedula) DO UPDATE SET
                        apellidos_nombres = EXCLUDED.apellidos_nombres,
                        nombre_normalizado = EXCLUDED.nombre_normalizado,
                        grado = EXCLUDED.grado,
                        categoria = EXCLUDED.categoria,
                        antiguedad = EXCLUDED.antiguedad,
                        estatus_id = EXCLUDED.estatus_id,
                        estatus_actual = EXCLUDED.estatus_actual,
                        fecha_salida = EXCLUDED.fecha_salida,
                        fecha_llegada = EXCLUDED.fecha_llegada,
                        orden = EXCLUDED.orden
                    RETURNING (xmax = 0) AS is_insert
                    """,
                    (
                        rec["cedula"],
                        rec["apellidos_nombres"],
                        rec["nombre_normalizado"],
                        rec["grado"],
                        rec["categoria"],
                        rec["antiguedad"],
                        assigned_dep_id,
                        estatus_id,
                        rec["estatus_actual"],
                        rec["fecha_salida"],
                        rec["fecha_llegada"],
                        rec["orden"],
                    ),
                )
                if cur.fetchone()[0]:
                    inserted += 1
                else:
                    updated += 1
        conn.commit()
    return inserted, updated


def main() -> int:
    parser = argparse.ArgumentParser(description="ETL SQLite legacy -> Supabase PostgreSQL")
    parser.add_argument("--sqlite-path", type=Path, default=None, help="Ruta a datos.db")
    parser.add_argument("--target-url", default=os.getenv("DATABASE_URL", ""), help="PostgreSQL connection string")
    parser.add_argument("--dependencia", default="CMD-GRAL", help="Código de dependencia destino")
    parser.add_argument("--distribute-subdeps", action="store_true", help="Distribuye registros entre sub-dependencias hijas")
    parser.add_argument("--dry-run", action="store_true", help="Solo valida y muestra estadísticas sin escribir")
    args = parser.parse_args()

    sqlite_path = args.sqlite_path or find_default_sqlite()
    raw_rows = read_sqlite_records(sqlite_path)
    cleaned: list[dict] = []
    invalid: list[tuple[int, list[str]]] = []
    trimmed_names = 0
    normalized_statuses = 0

    for idx, row in enumerate(raw_rows, start=1):
        rec, errs = clean_record(row)
        if errs:
            invalid.append((idx, errs))
            continue
        assert rec is not None
        if str(row.get("apellidos_nombres") or "") != rec["apellidos_nombres"]:
            trimmed_names += 1
        if str(row.get("estatus_actual") or "") != rec["estatus_actual"]:
            normalized_statuses += 1
        cleaned.append(rec)

    print(f"Fuente SQLite      : {sqlite_path}")
    print(f"Registros leídos   : {len(raw_rows)}")
    print(f"Válidos limpios    : {len(cleaned)}")
    print(f"Inválidos omitidos : {len(invalid)}")
    print(f"Nombres saneados   : {trimmed_names}")
    print(f"Estatus unificados : {normalized_statuses}")

    if invalid:
        for idx, errs in invalid[:10]:
            print(f"  [Fila {idx}] {'; '.join(errs)}")

    if args.dry_run:
        print("Modo --dry-run finalizado sin escribir en destino.")
        return 0

    if not args.target_url:
        print("ERROR: Define --target-url o la variable DATABASE_URL (PostgreSQL Supabase).", file=sys.stderr)
        return 1

    pg_url = args.target_url.replace("postgresql+asyncpg://", "postgresql://")
    inserted, updated = migrate_to_postgres(cleaned, pg_url, args.dependencia, args.distribute_subdeps)
    print(f"Migración completada -> Insertados: {inserted}, Actualizados: {updated}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

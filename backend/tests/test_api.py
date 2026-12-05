from __future__ import annotations

import os
from datetime import date, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine

os.environ["APP_ENV"] = "test"
os.environ["ENABLE_SCHEDULER"] = "false"
os.environ["AUTH_PROVIDER"] = "local"
os.environ["AUTO_SEED_DEMO_DATA"] = "true"

from app.core.database import get_session_factory, init_db_schema, reset_engine_for_tests
from app.main import create_app
from app.services.bootstrap_service import bootstrap_initial_data


@pytest.fixture()
async def client(tmp_path):
    db_file = tmp_path / "test_parte.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    reset_engine_for_tests(engine)
    await init_db_schema()
    async with get_session_factory()() as db:
        await bootstrap_initial_data(db)

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    await engine.dispose()


async def _login(client: AsyncClient, email: str, password: str) -> dict:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


async def test_health_and_auth_register_and_validations(client: AsyncClient):
    h = await client.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    # Registro con contraseña débil debe fallar por validación estricta (422)
    bad_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "nuevo@partenumerico.mil.ve",
            "password": "weak",
            "apellidos_nombres": "PEREZ JUAN",
            "cedula": "123",
        },
    )
    assert bad_reg.status_code == 422

    # Registro válido nace con rol 'consulta'
    ok_reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "nuevo@partenumerico.mil.ve",
            "password": "Password123!",
            "apellidos_nombres": "perez garcia juan",
            "cedula": "25123456",
            "grado": "TTE",
        },
    )
    assert ok_reg.status_code == 201, ok_reg.text
    data = ok_reg.json()
    assert data["user"]["role"] == "consulta"
    assert data["user"]["apellidos_nombres"] == "PEREZ GARCIA JUAN"


async def test_rbac_by_dependency_isolation(client: AsyncClient):
    admin = await _login(client, "admin@partenumerico.mil.ve", "Admin1234!")
    jefe = await _login(client, "ayudantia@partenumerico.mil.ve", "Jefe1234!")
    operador = await _login(client, "operador@partenumerico.mil.ve", "Operador123!")
    consulta = await _login(client, "consulta@partenumerico.mil.ve", "Consulta123!")

    h_admin = {"Authorization": f"Bearer {admin['access_token']}"}
    h_jefe = {"Authorization": f"Bearer {jefe['access_token']}"}
    h_op = {"Authorization": f"Bearer {operador['access_token']}"}
    h_cons = {"Authorization": f"Bearer {consulta['access_token']}"}

    # Admin ve todas las dependencias; jefe solo la suya (AYUD-GRAL)
    deps_admin = (await client.get("/api/v1/dependencias", headers=h_admin)).json()
    deps_jefe = (await client.get("/api/v1/dependencias", headers=h_jefe)).json()
    assert len(deps_admin) >= 5
    assert len(deps_jefe) == 1
    assert deps_jefe[0]["codigo"] == "AYUD-GRAL"

    # Consulta NO puede crear personal (403)
    dep_ops = next(d for d in deps_admin if d["codigo"] == "DIR-OPS")
    denied_create = await client.post(
        "/api/v1/personal",
        headers=h_cons,
        json={
            "cedula": "29999888",
            "apellidos_nombres": "TEST CONSULTA",
            "categoria": "Oficiales Subalternos",
            "grado": "CAP",
            "antiguedad": 2018,
        },
    )
    assert denied_create.status_code == 403

    # Jefe de AYUD-GRAL NO puede registrar personal en DIR-OPS (403)
    cross_dep = await client.post(
        "/api/v1/personal",
        headers=h_jefe,
        json={
            "cedula": "29999887",
            "apellidos_nombres": "TEST CRUZADO",
            "categoria": "Oficiales Subalternos",
            "grado": "CAP",
            "antiguedad": 2018,
            "dependencia_id": dep_ops["id"],
        },
    )
    assert cross_dep.status_code == 403

    # Validación cruzada categoría <-> grado (422)
    bad_grade = await client.post(
        "/api/v1/personal",
        headers=h_jefe,
        json={
            "cedula": "29999886",
            "apellidos_nombres": "GRADO INVALIDO",
            "categoria": "Tropa Profesional",
            "grado": "CNEL",
            "antiguedad": 2015,
        },
    )
    assert bad_grade.status_code == 422

    # Creación válida en su propia dependencia
    created = await client.post(
        "/api/v1/personal",
        headers=h_jefe,
        json={
            "cedula": "29999885",
            "apellidos_nombres": "RIVAS MENDOZA CARLOS",
            "categoria": "Oficiales Subalternos",
            "grado": "CAP",
            "antiguedad": 2016,
            "estatus_actual": "Reposo",
            "fecha_salida": date.today().isoformat(),
            "fecha_llegada": (date.today() + timedelta(days=5)).isoformat(),
        },
    )
    assert created.status_code == 201, created.text
    person_id = created.json()["id"]

    # Detección de nombre duplicado invertido sin acentos (409)
    dup_inv = await client.post(
        "/api/v1/personal",
        headers=h_jefe,
        json={
            "cedula": "29999884",
            "apellidos_nombres": "Cárlos Mendoza Rivas",
            "categoria": "Oficiales Subalternos",
            "grado": "CAP",
            "antiguedad": 2016,
        },
    )
    assert dup_inv.status_code == 409

    # Operador de DIR-OPS NO puede modificar un efectivo de AYUD-GRAL (403)
    op_cross = await client.put(
        f"/api/v1/personal/{person_id}",
        headers=h_op,
        json={"estatus_actual": "Disponible"},
    )
    assert op_cross.status_code == 403


async def test_analytics_3d_automations_push_profile_and_preferences(client: AsyncClient):
    admin = await _login(client, "admin@partenumerico.mil.ve", "Admin1234!")
    headers = {"Authorization": f"Bearer {admin['access_token']}"}

    # Dashboard 3D + estadísticas avanzadas
    dash = await client.get("/api/v1/dashboard/analytics", headers=headers)
    assert dash.status_code == 200, dash.text
    body = dash.json()
    assert "kpis" in body
    assert "estadisticas_avanzadas" in body
    assert "charts_3d" in body
    assert "matrix_categoria_estatus" in body["charts_3d"]
    assert "seniority_grado_cohorte" in body["charts_3d"]

    # Automatizaciones: listar y ejecutar snapshot manualmente
    rules = (await client.get("/api/v1/automations/rules", headers=headers)).json()
    assert len(rules) >= 6
    run_resp = await client.post(f"/api/v1/automations/rules/{rules[0]['id']}/run", headers=headers)
    assert run_resp.status_code == 200, run_resp.text
    assert run_resp.json()["estado"] in ("success", "warning")

    # Push: suscripción + notificación de prueba
    sub_resp = await client.post(
        "/api/v1/notifications/push/subscribe",
        headers=headers,
        json={
            "endpoint": "https://fcm.googleapis.com/fcm/send/demo-token-123456",
            "keys": {"p256dh": "BEl62iUYgUivxIkv69yViEuiBIa-Ib9-SkvMeAtA3LFg", "auth": "tBHItJI5svbpez7KI4CCXg"},
            "device_label": "Chrome Test",
        },
    )
    assert sub_resp.status_code == 201
    test_push = await client.post("/api/v1/notifications/push/test", headers=headers)
    assert test_push.status_code == 200

    # Actividades recientes y configuración
    acts = await client.get("/api/v1/activities", headers=headers)
    assert acts.status_code == 200
    assert len(acts.json()) >= 1

    # Perfil y Preferencias
    prof = await client.put("/api/v1/profile", headers=headers, json={"cargo": "Director de Sistemas"})
    assert prof.status_code == 200
    assert prof.json()["cargo"] == "Director de Sistemas"

    pref = await client.put(
        "/api/v1/settings/preferences",
        headers=headers,
        json={"tema": "light", "dashboard_3d_activo": True, "actividades_por_pagina": 50},
    )
    assert pref.status_code == 200
    assert pref.json()["tema"] == "light"
    assert pref.json()["actividades_por_pagina"] == 50


async def test_v1_multitenant_isolation_and_operational_modules(client: AsyncClient):
    # 1. Crear una nueva Dirección completamente aislada (Multi-Tenant Real)
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin.inteligencia@ejercito.mil.ve",
            "password": "Password123!",
            "apellidos_nombres": "GOMEZ RAMIREZ PEDRO",
            "cedula": "14111222",
            "grado": "CNEL",
            "cargo": "Director de Inteligencia",
            "crear_nueva_direccion": True,
            "nueva_direccion_nombre": "Dirección de Inteligencia Militar",
            "nueva_direccion_siglas": "DIM-EB",
            "nueva_direccion_guarnicion": "Fuerte Tiuna",
        },
    )
    assert reg.status_code == 201, reg.text
    t2 = reg.json()
    assert t2["user"]["role"] == "super_admin"
    assert t2["user"]["direccion_siglas"] == "DIM-EB"
    h2 = {"Authorization": f"Bearer {t2['access_token']}"}

    # Entorno nuevo debe iniciar completamente vacío (sin ver los 96 efectivos de DTIC)
    p2 = (await client.get("/api/v1/personal/paginated", headers=h2)).json()
    assert p2["total"] == 0
    assert len((await client.get("/api/v1/organizacion/departamentos", headers=h2)).json()["items"]) == 0
    assert len((await client.get("/api/v1/boletas", headers=h2)).json()["items"]) == 0
    dash2 = (await client.get("/api/v1/dashboard/analytics", headers=h2)).json()
    assert dash2["kpis"]["total_efectivos"] == 0

    # 2. Configurar Dirección, Departamento y Cargo (Niveles 1, 2, 3)
    dir_upd = await client.put(
        "/api/v1/organizacion/direccion",
        headers=h2,
        json={
            "director_grado": "CNEL",
            "director_nombre": "GOMEZ RAMIREZ PEDRO",
            "director_cargo": "Director de Inteligencia Militar",
            "subdirector_grado": "TCNEL",
            "subdirector_nombre": "SANCHEZ LUIS",
            "jefe_personal_grado": "MY",
            "jefe_personal_nombre": "TORRES ANA",
        },
    )
    assert dir_upd.status_code == 200, dir_upd.text

    depto_res = await client.post(
        "/api/v1/organizacion/departamentos",
        headers=h2,
        json={
            "codigo": "GT-PERS",
            "nombre": "Grupo de Trabajo de Personal",
            "siglas": "GTP",
            "jefe_grado": "MY",
            "jefe_nombre": "TORRES ANA",
        },
    )
    assert depto_res.status_code == 201, depto_res.text
    depto_id = depto_res.json()["id"]

    cargo_res = await client.post(
        "/api/v1/organizacion/cargos",
        headers=h2,
        json={
            "departamento_id": depto_id,
            "nombre": "Analista de Personal",
            "es_jefatura": False,
            "nivel_mando": 3,
            "aplica_a": "ambos",
        },
    )
    assert cargo_res.status_code == 201, cargo_res.text
    cargo_id = cargo_res.json()["id"]

    # 3. Registrar Personal Militar y No Militar con datos completos (nacimiento, foto, dirección, teléfono)
    today = date.today()
    mil_res = await client.post(
        "/api/v1/personal",
        headers=h2,
        json={
            "cedula": "19555444",
            "apellidos_nombres": "SILVA CASTRO MIGUEL",
            "tipo_personal": "militar",
            "categoria": "Oficiales Subalternos",
            "grado": "CAP",
            "arma_servicio": "Comunicaciones",
            "antiguedad": 2017,
            "fecha_nacimiento": date(1992, today.month, today.day).isoformat(),
            "direccion_habitacion": "Fuerte Tiuna, Edif. A, Apto 4B",
            "telefono": "0414-5551234",
            "departamento_id": depto_id,
            "cargo_id": cargo_id,
        },
    )
    assert mil_res.status_code == 201, mil_res.text
    mil_id = mil_res.json()["id"]

    civ_res = await client.post(
        "/api/v1/personal",
        headers=h2,
        json={
            "cedula": "20666777",
            "apellidos_nombres": "MARQUEZ LOPEZ ELENA",
            "tipo_personal": "no_militar",
            "categoria": "Personal Civil",
            "grado": "CIVIL",
            "clasificacion_civil": "Profesional Universitario",
            "fecha_nacimiento": "1990-05-15",
            "direccion_habitacion": "Caracas, El Valle",
            "telefono": "0424-9990000",
            "departamento_id": depto_id,
            "cargo_id": cargo_id,
        },
    )
    assert civ_res.status_code == 201, civ_res.text
    civ_id = civ_res.json()["id"]

    # Paginación y filtro por tipo_personal
    pag_civ = (await client.get("/api/v1/personal/paginated?tipo_personal=no_militar&page=1&page_size=10", headers=h2)).json()
    assert pag_civ["total"] == 1
    assert pag_civ["items"][0]["tipo_personal"] == "no_militar"

    # 4. Módulo B: Emitir Boleta de Permiso (del 10 al 12 del mes actual) y validar cadena de mando
    boleta_start = date(today.year, today.month, 10)
    boleta_end = date(today.year, today.month, 12)
    bol_res = await client.post(
        "/api/v1/boletas",
        headers=h2,
        json={
            "personal_id": mil_id,
            "tipo_permiso": "EXTRAORDINARIO",
            "fecha_inicio": f"{boleta_start.isoformat()}T18:00:00",
            "fecha_fin": f"{boleta_end.isoformat()}T18:00:00",
            "dias_solicitados": 3,
            "direccion_permiso": "Fuerte Tiuna, Edif. A",
            "telefono_contacto": "0414-5551234",
            "estado": "aprobado",
            "sincronizar_estatus": True,
        },
    )
    assert bol_res.status_code == 201, bol_res.text
    bol = bol_res.json()
    assert bol["correlativo"] == 1
    assert len(bol["cadena_mando"]) >= 2

    # 5. Módulo C: Puestos de Servicio (Diurno + Nocturno), Conflicto de Guardia (409) y Auto-rotación
    p_diurno = (
        await client.post(
            "/api/v1/guardias/puestos",
            headers=h2,
            json={"nombre": "Oficial de Día", "tipo_turno": "diurno", "area_agrupacion": "Servicio Diurno", "consignas": "Relevo 09:00 Hrs"},
        )
    ).json()
    p_noct = (
        await client.post(
            "/api/v1/guardias/puestos",
            headers=h2,
            json={"nombre": "Ronda Servidores", "tipo_turno": "nocturno", "area_agrupacion": "Área de Servidores", "sub_turno": "1er. Turno ronda"},
        )
    ).json()

    rol_d = (
        await client.post(
            "/api/v1/guardias/roles",
            headers=h2,
            json={"puesto_id": p_diurno["id"], "mes": today.month, "anio": today.year, "estado": "activo"},
        )
    ).json()
    rol_n = (
        await client.post(
            "/api/v1/guardias/roles",
            headers=h2,
            json={"puesto_id": p_noct["id"], "mes": today.month, "anio": today.year, "estado": "activo"},
        )
    ).json()

    # Intentar asignar guardia al militar el día 11 (cubierto por boleta 10..12) debe dar 409 Conflict!
    conflict_try = await client.post(
        f"/api/v1/guardias/roles/{rol_d['id']}/toggle",
        headers=h2,
        json={"personal_id": mil_id, "dia": 11},
    )
    assert conflict_try.status_code == 409

    # Asignar día 15 diurno y día 14 nocturno
    ok_d = await client.post(f"/api/v1/guardias/roles/{rol_d['id']}/toggle", headers=h2, json={"personal_id": mil_id, "dia": 15})
    assert ok_d.status_code == 200 and ok_d.json()["assigned"] is True
    ok_n = await client.post(f"/api/v1/guardias/roles/{rol_n['id']}/toggle", headers=h2, json={"personal_id": civ_id, "dia": 14})
    assert ok_n.status_code == 200 and ok_n.json()["assigned"] is True

    # 6. Módulo D: Transcripciones + Generación automática de Orden del Día (para el día 14 -> diurno día 15, nocturno día 14)
    await client.post(
        "/api/v1/ordenes-dia/transcripciones",
        headers=h2,
        json={"tipo": "pensamiento_libertador", "titulo": "Moral y Luces", "contenido": "Moral y luces son nuestras primeras necesidades.", "autor": "Simón Bolívar"},
    )
    orden_res = await client.post(
        "/api/v1/ordenes-dia/generar",
        headers=h2,
        json={"fecha": date(today.year, today.month, 14).isoformat()},
    )
    assert orden_res.status_code == 201, orden_res.text
    orden = orden_res.json()
    assert len(orden["servicio_diurno"]) == 1
    assert orden["servicio_diurno"][0]["servicio"] == "Oficial de Día"
    assert len(orden["servicio_nocturno"]) == 1
    assert orden["servicio_nocturno"][0]["area"] == "Área de Servidores"

    # 7. Módulo E: Cumpleaños de hoy + Generación de texto IA (fallback institucional)
    bday = (await client.get("/api/v1/media/cumpleanos?rango=hoy", headers=h2)).json()
    assert bday["total"] == 1
    assert bday["items"][0]["id"] == mil_id

    ia_res = await client.post(
        "/api/v1/media/generar-texto-ia",
        headers=h2,
        json={"tipo": "cumpleanos", "personal_id": mil_id},
    )
    assert ia_res.status_code == 200
    assert len(ia_res.json()["texto"]) > 20

    # 8. Confirmar aislamiento: Admin de DTIC NO ve la boleta ni personal de DIM-EB
    dtic = await _login(client, "admin@partenumerico.mil.ve", "Admin1234!")
    h1 = {"Authorization": f"Bearer {dtic['access_token']}"}
    dtic_boletas = (await client.get("/api/v1/boletas", headers=h1)).json()
    assert dtic_boletas["total"] == 0

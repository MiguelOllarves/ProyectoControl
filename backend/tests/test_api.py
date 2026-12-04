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

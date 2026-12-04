from __future__ import annotations

CATEGORIAS_ORDEN = [
    "Oficiales Generales",
    "Oficiales Superiores",
    "Oficiales Subalternos",
    "Tropa Profesional",
]

GRADOS_POR_CATEGORIA: dict[str, list[str]] = {
    "Oficiales Generales": ["GD", "GB"],
    "Oficiales Superiores": ["CNEL", "TCNEL", "MY"],
    "Oficiales Subalternos": ["CAP", "PTTE", "TTE"],
    "Tropa Profesional": ["SS", "SP", "SM1", "SM2", "SM3", "S1", "S2"],
}

RANK_WEIGHT: dict[str, int] = {
    "GD": 1,
    "GB": 2,
    "CNEL": 3,
    "TCNEL": 4,
    "MY": 5,
    "CAP": 6,
    "PTTE": 7,
    "TTE": 8,
    "SS": 9,
    "SP": 10,
    "SM1": 11,
    "SM2": 12,
    "SM3": 13,
    "S1": 14,
    "S2": 15,
}

ALL_GRADOS: list[str] = list(RANK_WEIGHT.keys())

ROLES = ("super_admin", "comandante", "jefe_dependencia", "operador", "consulta")

ROLE_LABELS: dict[str, str] = {
    "super_admin": "Administrador General",
    "comandante": "Comandante de Unidad",
    "jefe_dependencia": "Jefe de Dependencia",
    "operador": "Operador de Pase de Lista",
    "consulta": "Consulta / Auditoría",
}

# Matriz explícita de permisos por rol (RBAC)
ROLE_PERMISSIONS: dict[str, set[str]] = {
    "super_admin": {
        "dashboard:view",
        "dashboard:all_dependencies",
        "personal:view",
        "personal:create",
        "personal:update",
        "personal:delete",
        "personal:bulk_import",
        "pase_lista:update",
        "estatus:manage",
        "dependencias:view",
        "dependencias:manage",
        "users:view",
        "users:manage",
        "activities:view",
        "activities:configure",
        "automations:view",
        "automations:manage",
        "automations:run",
        "settings:system_manage",
        "notifications:broadcast",
    },
    "comandante": {
        "dashboard:view",
        "dashboard:sub_dependencies",
        "personal:view",
        "personal:create",
        "personal:update",
        "personal:delete",
        "personal:bulk_import",
        "pase_lista:update",
        "estatus:manage",
        "dependencias:view",
        "users:view",
        "activities:view",
        "automations:view",
        "automations:manage",
        "automations:run",
        "notifications:broadcast",
    },
    "jefe_dependencia": {
        "dashboard:view",
        "personal:view",
        "personal:create",
        "personal:update",
        "personal:delete",
        "personal:bulk_import",
        "pase_lista:update",
        "estatus:manage",
        "dependencias:view",
        "users:view",
        "activities:view",
        "automations:view",
        "automations:run",
    },
    "operador": {
        "dashboard:view",
        "personal:view",
        "pase_lista:update",
        "dependencias:view",
        "activities:view_own",
    },
    "consulta": {
        "dashboard:view",
        "personal:view",
        "dependencias:view",
        "activities:view_own",
    },
}

DEFAULT_WIDGETS_VISIBLES = {
    "kpis": True,
    "chart3d_matrix": True,
    "chart3d_seniority": True,
    "chart_trends": True,
    "advanced_stats": True,
    "alerts": True,
    "recent_activity": True,
    "status_cards": True,
}

DEFAULT_PUSH_EVENTOS = {
    "permisos_vencidos": True,
    "proximos_vencer": True,
    "baja_disponibilidad": True,
    "cambios_estatus": False,
    "parte_diario": True,
    "seguridad": True,
}

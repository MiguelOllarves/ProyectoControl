-- ============================================================================
-- 0001_core_schema.sql
-- Esquema relacional principal para Sistema de Parte Numérico en Supabase
-- Compatible con PostgreSQL 15+, PostgREST y Supabase Auth
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "unaccent";

-- ----------------------------------------------------------------------------
-- 1. DEPENDENCIAS (Estructura organizacional jerárquica)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.dependencias (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    codigo VARCHAR(30) NOT NULL UNIQUE,
    nombre VARCHAR(160) NOT NULL,
    siglas VARCHAR(30) NOT NULL,
    parent_id UUID REFERENCES public.dependencias(id) ON DELETE SET NULL,
    nivel SMALLINT NOT NULL DEFAULT 1 CHECK (nivel BETWEEN 1 AND 6),
    descripcion TEXT,
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_dependencias_codigo_len CHECK (char_length(trim(codigo)) >= 2),
    CONSTRAINT chk_dependencias_nombre_len CHECK (char_length(trim(nombre)) >= 3)
);

CREATE INDEX IF NOT EXISTS idx_dependencias_parent ON public.dependencias(parent_id);

-- ----------------------------------------------------------------------------
-- 2. CATÁLOGO DE ESTATUS
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.estatus_catalogo (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL UNIQUE,
    codigo_corto VARCHAR(30) NOT NULL,
    color_bg VARCHAR(30) NOT NULL DEFAULT '#f1f5f9',
    color_border VARCHAR(30) NOT NULL DEFAULT '#475569',
    color_text VARCHAR(30) NOT NULL DEFAULT '#334155',
    color_dot VARCHAR(30) NOT NULL DEFAULT '#64748b',
    es_disponible BOOLEAN NOT NULL DEFAULT FALSE,
    requiere_fechas BOOLEAN NOT NULL DEFAULT TRUE,
    es_sistema BOOLEAN NOT NULL DEFAULT FALSE,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    orden SMALLINT NOT NULL DEFAULT 100,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_estatus_nombre_nonempty CHECK (char_length(trim(nombre)) >= 2)
);

-- ----------------------------------------------------------------------------
-- 3. PERFILES DE USUARIO Y ROLES POR DEPENDENCIA (vinculado a Supabase Auth)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(), -- Coincide con auth.users(id) en Supabase Auth
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash TEXT, -- Opcional: usado cuando AUTH_PROVIDER=local
    cedula VARCHAR(15) UNIQUE,
    apellidos_nombres VARCHAR(180) NOT NULL,
    grado VARCHAR(15),
    cargo VARCHAR(120),
    telefono VARCHAR(30),
    avatar_url TEXT,
    role VARCHAR(30) NOT NULL DEFAULT 'consulta' CHECK (
        role IN ('super_admin', 'comandante', 'jefe_dependencia', 'operador', 'consulta')
    ),
    dependencia_id UUID REFERENCES public.dependencias(id) ON DELETE RESTRICT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    ultimo_acceso TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_profile_cedula_digits CHECK (cedula IS NULL OR cedula ~ '^[0-9]{5,12}$')
);

CREATE INDEX IF NOT EXISTS idx_profiles_dependencia ON public.profiles(dependencia_id);
CREATE INDEX IF NOT EXISTS idx_profiles_role ON public.profiles(role);

-- ----------------------------------------------------------------------------
-- 4. PERSONAL MILITAR
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.personal (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cedula VARCHAR(15) NOT NULL UNIQUE,
    apellidos_nombres VARCHAR(180) NOT NULL,
    nombre_normalizado VARCHAR(200) NOT NULL,
    grado VARCHAR(15) NOT NULL,
    categoria VARCHAR(40) NOT NULL,
    antiguedad SMALLINT CHECK (antiguedad IS NULL OR antiguedad BETWEEN 1950 AND 2100),
    dependencia_id UUID NOT NULL REFERENCES public.dependencias(id) ON DELETE RESTRICT,
    estatus_id INTEGER NOT NULL REFERENCES public.estatus_catalogo(id) ON DELETE RESTRICT,
    estatus_actual VARCHAR(80) NOT NULL DEFAULT 'Disponible',
    fecha_salida DATE,
    fecha_llegada DATE,
    observaciones TEXT,
    orden INTEGER NOT NULL DEFAULT 0,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    updated_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_personal_cedula_digits CHECK (cedula ~ '^[0-9]{5,12}$'),
    CONSTRAINT chk_personal_nombre_len CHECK (char_length(trim(apellidos_nombres)) >= 3),
    CONSTRAINT chk_personal_fechas_orden CHECK (
        fecha_salida IS NULL OR fecha_llegada IS NULL OR fecha_llegada >= fecha_salida
    ),
    CONSTRAINT chk_personal_categoria_grado CHECK (
        (categoria = 'Oficiales Generales'   AND grado IN ('GD', 'GB')) OR
        (categoria = 'Oficiales Superiores'  AND grado IN ('CNEL', 'TCNEL', 'MY')) OR
        (categoria = 'Oficiales Subalternos' AND grado IN ('CAP', 'PTTE', 'TTE')) OR
        (categoria = 'Tropa Profesional'     AND grado IN ('SS', 'SP', 'SM1', 'SM2', 'SM3', 'S1', 'S2'))
    )
);

CREATE INDEX IF NOT EXISTS idx_personal_dependencia ON public.personal(dependencia_id);
CREATE INDEX IF NOT EXISTS idx_personal_estatus ON public.personal(estatus_id);
CREATE INDEX IF NOT EXISTS idx_personal_categoria_grado ON public.personal(categoria, grado);
CREATE INDEX IF NOT EXISTS idx_personal_nombre_norm ON public.personal(nombre_normalizado);
CREATE INDEX IF NOT EXISTS idx_personal_fecha_llegada ON public.personal(fecha_llegada) WHERE fecha_llegada IS NOT NULL;

-- ----------------------------------------------------------------------------
-- 5. HISTÓRICO DE PARTES DIARIOS (Snapshots automatizados o manuales)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.partes_diarios (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fecha DATE NOT NULL,
    dependencia_id UUID REFERENCES public.dependencias(id) ON DELETE CASCADE,
    total_efectivos INTEGER NOT NULL DEFAULT 0 CHECK (total_efectivos >= 0),
    disponibles INTEGER NOT NULL DEFAULT 0 CHECK (disponibles >= 0),
    faltas INTEGER NOT NULL DEFAULT 0 CHECK (faltas >= 0),
    porcentaje_disponibilidad NUMERIC(5,2) NOT NULL DEFAULT 0,
    resumen_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    generado_por VARCHAR(120) NOT NULL DEFAULT 'sistema',
    automatizado BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_parte_fecha_dependencia UNIQUE (fecha, dependencia_id)
);

CREATE TABLE IF NOT EXISTS public.partes_diarios_detalle (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    parte_id UUID NOT NULL REFERENCES public.partes_diarios(id) ON DELETE CASCADE,
    personal_id UUID REFERENCES public.personal(id) ON DELETE SET NULL,
    cedula VARCHAR(15) NOT NULL,
    apellidos_nombres VARCHAR(180) NOT NULL,
    grado VARCHAR(15) NOT NULL,
    categoria VARCHAR(40) NOT NULL,
    estatus_actual VARCHAR(80) NOT NULL,
    fecha_salida DATE,
    fecha_llegada DATE
);

CREATE INDEX IF NOT EXISTS idx_partes_diarios_fecha ON public.partes_diarios(fecha DESC);
CREATE INDEX IF NOT EXISTS idx_partes_detalle_parte ON public.partes_diarios_detalle(parte_id);

-- ----------------------------------------------------------------------------
-- 6. ACTIVIDADES RECIENTES Y AUDITORÍA CONFIGURABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_id UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    actor_nombre VARCHAR(180) NOT NULL DEFAULT 'Sistema',
    actor_role VARCHAR(30) NOT NULL DEFAULT 'sistema',
    dependencia_id UUID REFERENCES public.dependencias(id) ON DELETE SET NULL,
    modulo VARCHAR(50) NOT NULL,
    accion VARCHAR(50) NOT NULL,
    entidad VARCHAR(60) NOT NULL,
    entidad_id VARCHAR(80),
    descripcion TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    ip_address VARCHAR(64),
    severidad VARCHAR(16) NOT NULL DEFAULT 'info' CHECK (severidad IN ('info', 'warning', 'critical')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_created ON public.audit_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_dependencia ON public.audit_logs(dependencia_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_modulo ON public.audit_logs(modulo, accion);

-- ----------------------------------------------------------------------------
-- 7. NOTIFICACIONES IN-APP Y SUSCRIPCIONES WEB PUSH (VAPID)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES public.profiles(id) ON DELETE CASCADE,
    dependencia_id UUID REFERENCES public.dependencias(id) ON DELETE CASCADE,
    titulo VARCHAR(160) NOT NULL,
    mensaje TEXT NOT NULL,
    tipo VARCHAR(20) NOT NULL DEFAULT 'info' CHECK (tipo IN ('info', 'success', 'warning', 'danger')),
    categoria VARCHAR(40) NOT NULL DEFAULT 'general',
    leida BOOLEAN NOT NULL DEFAULT FALSE,
    url_accion VARCHAR(255),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_notifications_user_unread ON public.notifications(user_id, leida, created_at DESC);

CREATE TABLE IF NOT EXISTS public.push_subscriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES public.profiles(id) ON DELETE CASCADE,
    endpoint TEXT NOT NULL UNIQUE,
    p256dh TEXT NOT NULL,
    auth TEXT NOT NULL,
    user_agent TEXT,
    device_label VARCHAR(120),
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_used_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_push_subs_user ON public.push_subscriptions(user_id) WHERE activa = TRUE;

-- ----------------------------------------------------------------------------
-- 8. MOTOR DE AUTOMATIZACIÓN
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.automation_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    codigo VARCHAR(60) NOT NULL UNIQUE,
    nombre VARCHAR(140) NOT NULL,
    descripcion TEXT,
    tipo VARCHAR(40) NOT NULL CHECK (
        tipo IN ('daily_snapshot', 'overdue_alerts', 'upcoming_expiry', 'auto_return', 'low_availability', 'audit_cleanup')
    ),
    cron_expression VARCHAR(60) NOT NULL DEFAULT '0 7 * * *',
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    dependencia_id UUID REFERENCES public.dependencias(id) ON DELETE CASCADE,
    config JSONB NOT NULL DEFAULT '{}'::jsonb,
    ultima_ejecucion TIMESTAMPTZ,
    ultimo_estado VARCHAR(20),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.automation_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rule_id UUID NOT NULL REFERENCES public.automation_rules(id) ON DELETE CASCADE,
    estado VARCHAR(20) NOT NULL CHECK (estado IN ('success', 'warning', 'error')),
    resumen TEXT NOT NULL,
    registros_afectados INTEGER NOT NULL DEFAULT 0,
    detalle JSONB NOT NULL DEFAULT '{}'::jsonb,
    iniciado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finalizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_automation_runs_rule ON public.automation_runs(rule_id, iniciado_en DESC);

-- ----------------------------------------------------------------------------
-- 9. PREFERENCIAS DE USUARIO Y CONFIGURACIÓN DEL SISTEMA
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.user_preferences (
    user_id UUID PRIMARY KEY REFERENCES public.profiles(id) ON DELETE CASCADE,
    tema VARCHAR(16) NOT NULL DEFAULT 'system' CHECK (tema IN ('light', 'dark', 'system')),
    idioma VARCHAR(10) NOT NULL DEFAULT 'es-VE',
    formato_fecha VARCHAR(20) NOT NULL DEFAULT 'DD/MM/YYYY',
    densidad_tabla VARCHAR(16) NOT NULL DEFAULT 'comfortable' CHECK (densidad_tabla IN ('compact', 'comfortable', 'spacious')),
    dashboard_3d_activo BOOLEAN NOT NULL DEFAULT TRUE,
    widgets_visibles JSONB NOT NULL DEFAULT '{
        "kpis": true,
        "chart3d_matrix": true,
        "chart3d_seniority": true,
        "chart_trends": true,
        "advanced_stats": true,
        "alerts": true,
        "recent_activity": true,
        "status_cards": true
    }'::jsonb,
    push_habilitado BOOLEAN NOT NULL DEFAULT FALSE,
    push_eventos JSONB NOT NULL DEFAULT '{
        "permisos_vencidos": true,
        "proximos_vencer": true,
        "baja_disponibilidad": true,
        "cambios_estatus": false,
        "parte_diario": true,
        "seguridad": true
    }'::jsonb,
    sonido_alertas BOOLEAN NOT NULL DEFAULT TRUE,
    actividades_por_pagina SMALLINT NOT NULL DEFAULT 25 CHECK (actividades_por_pagina BETWEEN 10 AND 100),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.system_settings (
    clave VARCHAR(80) PRIMARY KEY,
    valor JSONB NOT NULL,
    descripcion TEXT,
    categoria VARCHAR(40) NOT NULL DEFAULT 'general',
    updated_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

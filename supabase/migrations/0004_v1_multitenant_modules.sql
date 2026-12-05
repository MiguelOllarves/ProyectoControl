-- ============================================================================
-- 0004_v1_multitenant_modules.sql
-- Escalamiento ProyectoControl v1.0.0:
--   - Multi-tenant estricto por direccion_id (Nivel 1)
--   - Departamentos / Grupos de Trabajo (Nivel 2) y Cargos (Nivel 3)
--   - Personal Militar y No Militar (foto, nacimiento, dirección, teléfono, cargo)
--   - Boletas de Permiso (formato institucional media carta duplicada)
--   - Puestos de Servicio y Roles de Guardia Mensual (validación de cruces, DS/FS)
--   - Transcripciones y Orden del Día (autogenerada desde Roles de Guardia)
--   - Plantillas Media (Afiches de Cumpleaños y Esquelas con Gemini IA)
--   - Políticas RLS estrictas por direccion_id
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. NIVEL 1: DIRECCIONES / UNIDADES SUPERIORES (TENANT ROOT)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.direcciones (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    codigo VARCHAR(40) NOT NULL UNIQUE,
    nombre VARCHAR(220) NOT NULL,
    siglas VARCHAR(40) NOT NULL,
    membrete_linea1 VARCHAR(180) NOT NULL DEFAULT 'REPÚBLICA BOLIVARIANA DE VENEZUELA',
    membrete_linea2 VARCHAR(180) NOT NULL DEFAULT 'MINISTERIO DEL PODER POPULAR PARA LA DEFENSA',
    membrete_linea3 VARCHAR(180) NOT NULL DEFAULT 'EJÉRCITO BOLIVARIANO',
    membrete_linea4 VARCHAR(180) NOT NULL DEFAULT 'ESTADO MAYOR GENERAL',
    guarnicion VARCHAR(120) NOT NULL DEFAULT 'Fuerte Tiuna, Caracas',
    director_grado VARCHAR(30) DEFAULT 'GD',
    director_nombre VARCHAR(180) DEFAULT '',
    director_cargo VARCHAR(180) DEFAULT 'Director',
    subdirector_grado VARCHAR(30) DEFAULT 'GB',
    subdirector_nombre VARCHAR(180) DEFAULT '',
    subdirector_cargo VARCHAR(180) DEFAULT 'Subdirector',
    jefe_personal_grado VARCHAR(30) DEFAULT 'CNEL',
    jefe_personal_nombre VARCHAR(180) DEFAULT '',
    jefe_personal_cargo VARCHAR(180) DEFAULT 'Jefe del GT de Personal',
    logo_url TEXT,
    escudo_url TEXT,
    gemini_api_key TEXT,
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Sembrar Dirección modelo (DTIC) para vincular registros heredados sin perder datos
INSERT INTO public.direcciones (
    codigo, nombre, siglas, guarnicion,
    director_grado, director_nombre, director_cargo,
    subdirector_grado, subdirector_nombre, subdirector_cargo,
    jefe_personal_grado, jefe_personal_nombre, jefe_personal_cargo
)
VALUES (
    'DTIC-EB',
    'Dirección de Tecnología de la Información y las Comunicaciones',
    'DTIC',
    'Fuerte Tiuna, Caracas',
    'GB', 'DIRECTOR DE LA DTIC', 'Director de la Dirección de Tecnología de la Información y las Comunicaciones',
    'CNEL', 'SUBDIRECTOR DE LA DTIC', 'Sub-director de la DTIC',
    'TCNEL', 'JEFE DEL GT DE PERSONAL', 'Jefe del GT de Personal'
)
ON CONFLICT (codigo) DO NOTHING;

-- ----------------------------------------------------------------------------
-- 2. NIVEL 2: DEPARTAMENTOS / ÁREAS / GRUPOS DE TRABAJO
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.departamentos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    direccion_id UUID NOT NULL REFERENCES public.direcciones(id) ON DELETE CASCADE,
    codigo VARCHAR(40) NOT NULL,
    nombre VARCHAR(180) NOT NULL,
    siglas VARCHAR(40) NOT NULL,
    descripcion TEXT,
    jefe_grado VARCHAR(30),
    jefe_nombre VARCHAR(180),
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_departamentos_dir_codigo UNIQUE (direccion_id, codigo)
);

CREATE INDEX IF NOT EXISTS idx_departamentos_direccion ON public.departamentos(direccion_id);

-- ----------------------------------------------------------------------------
-- 3. NIVEL 3: CARGOS DINÁMICOS POR DEPARTAMENTO
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.cargos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    direccion_id UUID NOT NULL REFERENCES public.direcciones(id) ON DELETE CASCADE,
    departamento_id UUID NOT NULL REFERENCES public.departamentos(id) ON DELETE CASCADE,
    nombre VARCHAR(160) NOT NULL,
    codigo VARCHAR(40),
    es_jefatura BOOLEAN NOT NULL DEFAULT FALSE,
    nivel_mando SMALLINT NOT NULL DEFAULT 3 CHECK (nivel_mando BETWEEN 1 AND 10),
    aplica_a VARCHAR(20) NOT NULL DEFAULT 'ambos' CHECK (aplica_a IN ('militar', 'no_militar', 'ambos')),
    descripcion TEXT,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_cargos_depto_nombre UNIQUE (departamento_id, nombre)
);

CREATE INDEX IF NOT EXISTS idx_cargos_direccion ON public.cargos(direccion_id);
CREATE INDEX IF NOT EXISTS idx_cargos_depto ON public.cargos(departamento_id);

-- ----------------------------------------------------------------------------
-- 4. ENRIQUECIMIENTO DE TABLAS EXISTENTES PARA MULTI-TENANCY Y PERSONAL CIVIL
-- ----------------------------------------------------------------------------
ALTER TABLE public.dependencias ADD COLUMN IF NOT EXISTS direccion_id UUID REFERENCES public.direcciones(id) ON DELETE CASCADE;
ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS direccion_id UUID REFERENCES public.direcciones(id) ON DELETE CASCADE;
ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS departamento_id UUID REFERENCES public.departamentos(id) ON DELETE SET NULL;
ALTER TABLE public.profiles ADD COLUMN IF NOT EXISTS custom_permissions JSONB NOT NULL DEFAULT '[]'::jsonb;

-- Actualizar personal: multi-tenant + militar/no militar + ficha completa
ALTER TABLE public.personal ADD COLUMN IF NOT EXISTS direccion_id UUID REFERENCES public.direcciones(id) ON DELETE CASCADE;
ALTER TABLE public.personal ADD COLUMN IF NOT EXISTS departamento_id UUID REFERENCES public.departamentos(id) ON DELETE SET NULL;
ALTER TABLE public.personal ADD COLUMN IF NOT EXISTS cargo_id UUID REFERENCES public.cargos(id) ON DELETE SET NULL;
ALTER TABLE public.personal ADD COLUMN IF NOT EXISTS tipo_personal VARCHAR(20) NOT NULL DEFAULT 'militar';
ALTER TABLE public.personal ADD COLUMN IF NOT EXISTS arma_servicio VARCHAR(80);
ALTER TABLE public.personal ADD COLUMN IF NOT EXISTS clasificacion_civil VARCHAR(80);
ALTER TABLE public.personal ADD COLUMN IF NOT EXISTS fecha_nacimiento DATE;
ALTER TABLE public.personal ADD COLUMN IF NOT EXISTS foto_url TEXT;
ALTER TABLE public.personal ADD COLUMN IF NOT EXISTS direccion_habitacion TEXT;
ALTER TABLE public.personal ADD COLUMN IF NOT EXISTS telefono VARCHAR(40);
ALTER TABLE public.personal ADD COLUMN IF NOT EXISTS soporte_documental TEXT;

-- Relajar constraint antiguo de categoria/grado para permitir Personal No Militar / Civil
ALTER TABLE public.personal DROP CONSTRAINT IF EXISTS chk_personal_categoria_grado;
ALTER TABLE public.personal ADD CONSTRAINT chk_personal_tipo_valido CHECK (tipo_personal IN ('militar', 'no_militar'));
ALTER TABLE public.personal ADD CONSTRAINT chk_personal_categoria_grado CHECK (
    tipo_personal = 'no_militar'
    OR (categoria = 'Oficiales Generales'   AND grado IN ('GD', 'GB'))
    OR (categoria = 'Oficiales Superiores'  AND grado IN ('CNEL', 'TCNEL', 'MY'))
    OR (categoria = 'Oficiales Subalternos' AND grado IN ('CAP', 'PTTE', 'TTE'))
    OR (categoria = 'Tropa Profesional'     AND grado IN ('SS', 'SP', 'SM1', 'SM2', 'SM3', 'S1', 'S2'))
);

-- También añadir direccion_id a tablas de auditoría, partes y automatizaciones
ALTER TABLE public.audit_logs ADD COLUMN IF NOT EXISTS direccion_id UUID REFERENCES public.direcciones(id) ON DELETE CASCADE;
ALTER TABLE public.partes_diarios ADD COLUMN IF NOT EXISTS direccion_id UUID REFERENCES public.direcciones(id) ON DELETE CASCADE;
ALTER TABLE public.notifications ADD COLUMN IF NOT EXISTS direccion_id UUID REFERENCES public.direcciones(id) ON DELETE CASCADE;
ALTER TABLE public.automation_rules ADD COLUMN IF NOT EXISTS direccion_id UUID REFERENCES public.direcciones(id) ON DELETE CASCADE;

-- Vincular datos heredados a la Dirección DTIC-EB
UPDATE public.dependencias SET direccion_id = (SELECT id FROM public.direcciones WHERE codigo = 'DTIC-EB') WHERE direccion_id IS NULL;
UPDATE public.profiles SET direccion_id = (SELECT id FROM public.direcciones WHERE codigo = 'DTIC-EB') WHERE direccion_id IS NULL;
UPDATE public.personal SET direccion_id = (SELECT id FROM public.direcciones WHERE codigo = 'DTIC-EB') WHERE direccion_id IS NULL;
UPDATE public.audit_logs SET direccion_id = (SELECT id FROM public.direcciones WHERE codigo = 'DTIC-EB') WHERE direccion_id IS NULL;
UPDATE public.partes_diarios SET direccion_id = (SELECT id FROM public.direcciones WHERE codigo = 'DTIC-EB') WHERE direccion_id IS NULL;
UPDATE public.notifications SET direccion_id = (SELECT id FROM public.direcciones WHERE codigo = 'DTIC-EB') WHERE direccion_id IS NULL;

CREATE INDEX IF NOT EXISTS idx_personal_direccion ON public.personal(direccion_id);
CREATE INDEX IF NOT EXISTS idx_personal_tipo ON public.personal(tipo_personal);
CREATE INDEX IF NOT EXISTS idx_personal_departamento ON public.personal(departamento_id);
CREATE INDEX IF NOT EXISTS idx_personal_nacimiento ON public.personal(fecha_nacimiento) WHERE fecha_nacimiento IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_profiles_direccion ON public.profiles(direccion_id);

-- Ampliar catálogo de estatus con los nuevos estados operativos solicitados
INSERT INTO public.estatus_catalogo
    (nombre, codigo_corto, color_bg, color_border, color_text, color_dot, es_disponible, requiere_fechas, es_sistema, orden)
VALUES
    ('Presente / Activo',       'PRES',  '#ecfdf5', '#10b981', '#065f46', '#10b981', TRUE,  FALSE, FALSE, 12),
    ('Permiso Ordinario',       'P-ORD', '#fdf4ff', '#a855f7', '#6b21a8', '#a855f7', FALSE, TRUE,  FALSE, 13),
    ('Comisión de Estudio',     'C-EST', '#eff6ff', '#0284c7', '#075985', '#0ea5e9', FALSE, TRUE,  FALSE, 14),
    ('Comisión Operacional',    'C-OPS', '#fef3c7', '#d97706', '#92400e', '#f59e0b', FALSE, TRUE,  FALSE, 15),
    ('Curso de Perfeccionamiento','C-PER','#f0f9ff', '#0369a1', '#0c4a6e', '#0284c7', FALSE, TRUE,  FALSE, 16),
    ('Curso de Especialización','C-ESP', '#eef2ff', '#4f46e5', '#3730a3', '#6366f1', FALSE, TRUE,  FALSE, 17)
ON CONFLICT (nombre) DO NOTHING;

-- ----------------------------------------------------------------------------
-- 5. MÓDULO B: BOLETAS DE PERMISO
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.permisos_boletas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    direccion_id UUID NOT NULL REFERENCES public.direcciones(id) ON DELETE CASCADE,
    personal_id UUID NOT NULL REFERENCES public.personal(id) ON DELETE CASCADE,
    correlativo INTEGER NOT NULL DEFAULT 1,
    tipo_permiso VARCHAR(80) NOT NULL,
    fecha_inicio TIMESTAMPTZ NOT NULL,
    fecha_fin TIMESTAMPTZ NOT NULL,
    dias_solicitados INTEGER NOT NULL CHECK (dias_solicitados >= 1 AND dias_solicitados <= 365),
    total_dias_otorgados INTEGER NOT NULL CHECK (total_dias_otorgados >= 1 AND total_dias_otorgados <= 365),
    direccion_permiso TEXT NOT NULL,
    telefono_contacto VARCHAR(40) NOT NULL,
    motivo TEXT,
    soporte_url TEXT,
    cadena_mando JSONB NOT NULL DEFAULT '[]'::jsonb,
    decision_grado_nombre VARCHAR(180),
    decision_cargo VARCHAR(180),
    estado VARCHAR(20) NOT NULL DEFAULT 'aprobado' CHECK (estado IN ('pendiente', 'aprobado', 'rechazado', 'anulado')),
    sincronizar_estatus BOOLEAN NOT NULL DEFAULT TRUE,
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_boleta_fechas CHECK (fecha_fin >= fecha_inicio)
);

CREATE INDEX IF NOT EXISTS idx_boletas_direccion ON public.permisos_boletas(direccion_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_boletas_personal ON public.permisos_boletas(personal_id, fecha_inicio, fecha_fin);

-- ----------------------------------------------------------------------------
-- 6. MÓDULO C: PUESTOS DE SERVICIO Y ROLES DE GUARDIA MENSUAL
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.puestos_servicio (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    direccion_id UUID NOT NULL REFERENCES public.direcciones(id) ON DELETE CASCADE,
    nombre VARCHAR(160) NOT NULL,
    tipo_turno VARCHAR(20) NOT NULL DEFAULT 'diurno' CHECK (tipo_turno IN ('diurno', 'nocturno')),
    area_agrupacion VARCHAR(160) NOT NULL DEFAULT 'Servicio General',
    sub_turno VARCHAR(100),
    consignas TEXT,
    orden SMALLINT NOT NULL DEFAULT 10,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_puestos_dir_nombre_sub UNIQUE (direccion_id, nombre, area_agrupacion)
);

CREATE INDEX IF NOT EXISTS idx_puestos_direccion ON public.puestos_servicio(direccion_id, tipo_turno, orden);

CREATE TABLE IF NOT EXISTS public.roles_guardia (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    direccion_id UUID NOT NULL REFERENCES public.direcciones(id) ON DELETE CASCADE,
    puesto_id UUID NOT NULL REFERENCES public.puestos_servicio(id) ON DELETE CASCADE,
    mes SMALLINT NOT NULL CHECK (mes BETWEEN 1 AND 12),
    anio SMALLINT NOT NULL CHECK (anio BETWEEN 2020 AND 2100),
    titulo_personalizado VARCHAR(240),
    consignas TEXT,
    elaborado_por VARCHAR(180),
    elaborado_cargo VARCHAR(160),
    revisado_por VARCHAR(180),
    revisado_cargo VARCHAR(160),
    vobo_por VARCHAR(180),
    vobo_cargo VARCHAR(160),
    estado VARCHAR(20) NOT NULL DEFAULT 'activo' CHECK (estado IN ('borrador', 'activo', 'cerrado')),
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_roles_guardia_mes UNIQUE (direccion_id, puesto_id, mes, anio)
);

CREATE TABLE IF NOT EXISTS public.roles_guardia_asignaciones (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rol_id UUID NOT NULL REFERENCES public.roles_guardia(id) ON DELETE CASCADE,
    personal_id UUID NOT NULL REFERENCES public.personal(id) ON DELETE CASCADE,
    dia SMALLINT NOT NULL CHECK (dia BETWEEN 1 AND 31),
    turno_label VARCHAR(80),
    observacion TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_guardia_rol_persona_dia UNIQUE (rol_id, personal_id, dia)
);

CREATE INDEX IF NOT EXISTS idx_guardia_asig_rol ON public.roles_guardia_asignaciones(rol_id, dia);
CREATE INDEX IF NOT EXISTS idx_guardia_asig_personal ON public.roles_guardia_asignaciones(personal_id);

-- ----------------------------------------------------------------------------
-- 7. MÓDULO D: TRANSCRIPCIONES Y ORDEN DEL DÍA
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.transcripciones_orden (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    direccion_id UUID NOT NULL REFERENCES public.direcciones(id) ON DELETE CASCADE,
    tipo VARCHAR(30) NOT NULL CHECK (tipo IN ('pensamiento_libertador', 'marco_legal')),
    titulo VARCHAR(200) NOT NULL,
    referencia VARCHAR(200),
    contenido TEXT NOT NULL,
    autor VARCHAR(120) DEFAULT 'Simón Bolívar',
    activa BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_transcripciones_dir ON public.transcripciones_orden(direccion_id, tipo);

CREATE TABLE IF NOT EXISTS public.ordenes_dia (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    direccion_id UUID NOT NULL REFERENCES public.direcciones(id) ON DELETE CASCADE,
    correlativo INTEGER NOT NULL,
    fecha DATE NOT NULL,
    guarnicion VARCHAR(120) NOT NULL DEFAULT 'Fuerte Tiuna',
    pensamiento_id UUID REFERENCES public.transcripciones_orden(id) ON DELETE SET NULL,
    marco_legal_id UUID REFERENCES public.transcripciones_orden(id) ON DELETE SET NULL,
    pensamiento_texto TEXT,
    pensamiento_autor VARCHAR(120) DEFAULT 'Simón Bolívar',
    marco_legal_titulo VARCHAR(200),
    marco_legal_referencia VARCHAR(200),
    marco_legal_texto TEXT,
    servicio_diurno JSONB NOT NULL DEFAULT '[]'::jsonb,
    servicio_nocturno JSONB NOT NULL DEFAULT '[]'::jsonb,
    observaciones TEXT,
    estado VARCHAR(20) NOT NULL DEFAULT 'emitida' CHECK (estado IN ('borrador', 'emitida', 'archivada')),
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_orden_dia_dir_fecha UNIQUE (direccion_id, fecha)
);

CREATE INDEX IF NOT EXISTS idx_ordenes_dia_dir_fecha ON public.ordenes_dia(direccion_id, fecha DESC);

-- ----------------------------------------------------------------------------
-- 8. MÓDULO E: AFICHES DE CUMPLEAÑOS Y ESQUELAS DE FALLECIMIENTO
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.plantillas_media (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    direccion_id UUID NOT NULL REFERENCES public.direcciones(id) ON DELETE CASCADE,
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('cumpleanos', 'esquela')),
    personal_id UUID REFERENCES public.personal(id) ON DELETE SET NULL,
    titulo VARCHAR(200) NOT NULL,
    dedicatoria TEXT NOT NULL,
    datos_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    imagen_url TEXT,
    generado_con_ia BOOLEAN NOT NULL DEFAULT FALSE,
    created_by UUID REFERENCES public.profiles(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_plantillas_media_dir ON public.plantillas_media(direccion_id, tipo, created_at DESC);

-- ----------------------------------------------------------------------------
-- 9. DATOS INICIALES PARA LA DIRECCIÓN DTIC-EB (Departamentos, Cargos, Puestos, Citas)
-- ----------------------------------------------------------------------------
DO $$
DECLARE
    v_dir UUID;
    v_dep_ayud UUID;
    v_dep_admin UUID;
    v_dep_infra UUID;
    v_dep_adiest UUID;
    v_dep_ing UUID;
    v_dep_cgc UUID;
    v_dep_pers UUID;
BEGIN
    SELECT id INTO v_dir FROM public.direcciones WHERE codigo = 'DTIC-EB' LIMIT 1;
    IF v_dir IS NULL THEN
        RETURN;
    END IF;

    INSERT INTO public.departamentos (direccion_id, codigo, nombre, siglas, descripcion)
    VALUES
        (v_dir, 'GT-PERS', 'Grupo de Trabajo de Personal', 'GT-PERS', 'Control integral de personal militar y no militar, boletas y guardias'),
        (v_dir, 'AYUD', 'Ayudantía', 'AYUD', 'Coordinación administrativa y correspondencia de Dirección'),
        (v_dir, 'ADMIN', 'Administración y Logística', 'ADMIN', 'Gestión administrativa, suministros y logística'),
        (v_dir, 'INFRA', 'Infraestructura y Servidores', 'INFRA', 'Centro de datos, redes, servidores y telecomunicaciones'),
        (v_dir, 'ADIEST', 'Adiestramiento', 'ADIEST', 'Capacitación técnica y cursos de perfeccionamiento'),
        (v_dir, 'ING-DES', 'Ingeniería y Desarrollo', 'ING-DES', 'Desarrollo de sistemas, software y plataformas web'),
        (v_dir, 'CGC-TIC', 'Cuartel General / Comunicaciones', 'CGC-TIC', 'Operaciones, seguridad física, central telefónica y rondas')
    ON CONFLICT (direccion_id, codigo) DO NOTHING;

    SELECT id INTO v_dep_pers FROM public.departamentos WHERE direccion_id = v_dir AND codigo = 'GT-PERS';
    SELECT id INTO v_dep_ayud FROM public.departamentos WHERE direccion_id = v_dir AND codigo = 'AYUD';
    SELECT id INTO v_dep_admin FROM public.departamentos WHERE direccion_id = v_dir AND codigo = 'ADMIN';
    SELECT id INTO v_dep_infra FROM public.departamentos WHERE direccion_id = v_dir AND codigo = 'INFRA';
    SELECT id INTO v_dep_adiest FROM public.departamentos WHERE direccion_id = v_dir AND codigo = 'ADIEST';
    SELECT id INTO v_dep_ing FROM public.departamentos WHERE direccion_id = v_dir AND codigo = 'ING-DES';
    SELECT id INTO v_dep_cgc FROM public.departamentos WHERE direccion_id = v_dir AND codigo = 'CGC-TIC';

    INSERT INTO public.cargos (direccion_id, departamento_id, nombre, codigo, es_jefatura, nivel_mando, aplica_a)
    VALUES
        (v_dir, v_dep_ayud, 'Director', 'DIR', TRUE, 1, 'militar'),
        (v_dir, v_dep_ayud, 'Subdirector', 'SUBDIR', TRUE, 2, 'militar'),
        (v_dir, v_dep_ayud, 'Ayudante', 'AYUD', FALSE, 4, 'ambos'),
        (v_dir, v_dep_pers, 'Jefe del GT de Personal', 'J-PERS', TRUE, 3, 'militar'),
        (v_dir, v_dep_pers, 'Jefe de Lista', 'J-LISTA', FALSE, 4, 'ambos'),
        (v_dir, v_dep_admin, 'Jefe de Administración', 'J-ADMIN', TRUE, 3, 'ambos'),
        (v_dir, v_dep_infra, 'Jefe de Servidores', 'J-SERV', TRUE, 3, 'ambos'),
        (v_dir, v_dep_infra, 'Jefe de Seguridad Informática', 'J-SEG', TRUE, 3, 'ambos'),
        (v_dir, v_dep_ing, 'Jefe de Ingeniería y Desarrollo', 'J-ING', TRUE, 3, 'ambos'),
        (v_dir, v_dep_ing, 'Webmaster', 'WEB', FALSE, 5, 'ambos'),
        (v_dir, v_dep_adiest, 'Jefe de Adiestramiento', 'J-AD', TRUE, 3, 'ambos'),
        (v_dir, v_dep_cgc, 'Jefe de Operaciones TIC', 'J-OPS', TRUE, 3, 'militar')
    ON CONFLICT (departamento_id, nombre) DO NOTHING;

    -- Puestos de servicio iniciales (Diurnos y Nocturnos)
    INSERT INTO public.puestos_servicio (direccion_id, nombre, tipo_turno, area_agrupacion, sub_turno, consignas, orden)
    VALUES
        (v_dir, 'Oficial de Día', 'diurno', 'Servicio Diurno General', NULL,
         E'1.- El relevo de guardia se efectuará a las 09:00 Hrs. en el patio de honor.\n2.- Pasar revista de las instalaciones, personal de guardia y novedad de novedades cada 02 horas.\n3.- Verificar el estricto cumplimiento del Plan de Defensa Inmediata y control de armamento/chaleco antibalas.\n4.- Informar de inmediato cualquier novedad relevante al Subdirector y Director de la Dirección.', 1),
        (v_dir, 'Operador de Guardia', 'diurno', 'Servicio Diurno General', NULL,
         E'1.- Mantener monitoreo continuo de los sistemas y enlaces de comunicación.\n2.- Registrar todas las novedades en el libro de guardia digital y físico.', 2),
        (v_dir, 'Supervisor Área de Servidores', 'diurno', 'Servicio Diurno General', NULL,
         E'1.- Supervisar temperatura, respaldo eléctrico UPS y disponibilidad de servidores críticos.\n2.- Reportar cualquier incidente eléctrico o de red de manera inmediata.', 3),
        (v_dir, 'Operador Apoyo al Usuario', 'diurno', 'Servicio Diurno General', NULL,
         E'1.- Atender solicitudes técnicas prioritarias durante el servicio diurno.', 4),
        (v_dir, 'Supervisor Central Telefónica', 'diurno', 'Servicio Diurno General', NULL,
         E'1.- Garantizar la operatividad de la central telefónica y atención protocolar de llamadas oficiales.', 5),
        (v_dir, '1er. Turno ronda', 'nocturno', 'Servicio nocturno del CGC TIC', '1er. Turno ronda (20:00 - 00:00)',
         E'1.- Efectuar rondas perimetrales y verificación de puertas cerradas cada 45 minutos.', 10),
        (v_dir, '2do. Turno ronda', 'nocturno', 'Servicio nocturno del CGC TIC', '2do. Turno ronda (00:00 - 04:00)',
         E'1.- Mantener enlace permanente con Oficial de Día y Puerta Principal.', 11),
        (v_dir, '3er. Turno ronda', 'nocturno', 'Servicio nocturno del CGC TIC', '3er. Turno ronda (04:00 - 08:00)',
         E'1.- Entregar las instalaciones sin novedad a las 08:00 Hrs.', 12),
        (v_dir, 'Jefe de Puerta Principal', 'nocturno', 'Puerta Principal', 'Aux. 1er. Turno ronda',
         E'1.- Control estricto de acceso vehicular y peatonal en horario nocturno.', 13),
        (v_dir, 'Guardia Logística', 'nocturno', 'Grupo de Trabajo de Logística', '1er. Turno ronda',
         E'1.- Custodia de parques, almacenes y vehículos asignados.', 14),
        (v_dir, 'Operador Central Nocturno', 'nocturno', 'Central Telefónica', 'Turno Nocturno',
         E'1.- Recepción y registro de llamadas y radiogramas nocturnos.', 15)
    ON CONFLICT (direccion_id, nombre, area_agrupacion) DO NOTHING;

    -- Banco inicial de Transcripciones (Pensamiento del Libertador + Ley Constitucional FANB)
    IF NOT EXISTS (SELECT 1 FROM public.transcripciones_orden WHERE direccion_id = v_dir) THEN
        INSERT INTO public.transcripciones_orden (direccion_id, tipo, titulo, referencia, contenido, autor)
        VALUES
            (v_dir, 'pensamiento_libertador', 'Moral y Luces', 'Discurso de Angostura, 15 de febrero de 1819',
             'Moral y luces son los polos de una República; moral y luces son nuestras primeras necesidades.', 'Simón Bolívar'),
            (v_dir, 'pensamiento_libertador', 'Disciplina y Constancia', 'Carta de Jamaica / Proclama al Ejército',
             'La disciplina es el alma de un ejército; hace grandes a los pequeños efectivos, procura el éxito a los débiles y estima a todos.', 'Simón Bolívar'),
            (v_dir, 'pensamiento_libertador', 'El Honor Militar', 'Proclama al Ejército Libertador',
             'El soldado feliz no adquiere ningún derecho para mandar a su patria. No es el árbitro de las leyes ni del gobierno; es el defensor de su libertad.', 'Simón Bolívar'),
            (v_dir, 'marco_legal', 'Ley Constitucional de la Fuerza Armada Nacional Bolivariana',
             'Título I — Disposiciones Fundamentales, Capítulo I, Artículo 4',
             'Son funciones de la Fuerza Armada Nacional Bolivariana: asegurar la soberanía plena y jurisdicción de la República en los espacios continentales, áreas marinas y submarinas, insulares, lacustres, fluviales, áreas marinas interiores históricas y vitales, las comprendidas dentro de las líneas de base recta que ha adoptado o adopte la República; el suelo y subsuelo de éstos; el espacio aéreo continental, insular y marítimo; y los recursos que en ellos se encuentran.',
             'LCFANB'),
            (v_dir, 'marco_legal', 'Ley Constitucional de la Fuerza Armada Nacional Bolivariana',
             'Título II — De la Organización, Capítulo I, Artículo 14 (Disciplina y Subordinación)',
             'La disciplina, la obediencia y la subordinación son pilares fundamentales de la Fuerza Armada Nacional Bolivariana, de estricto cumplimiento para todo el personal militar en el ejercicio de sus funciones y servicios asignados.',
             'LCFANB');
    END IF;
END $$;

-- ----------------------------------------------------------------------------
-- 10. POLÍTICAS RLS MULTI-TENANT ESTRICTAS POR direccion_id
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.current_user_direccion()
RETURNS UUID
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT direccion_id FROM public.profiles WHERE id = auth.uid() AND activo = TRUE;
$$;

ALTER TABLE public.direcciones ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.departamentos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.cargos ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.permisos_boletas ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.puestos_servicio ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.roles_guardia ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.roles_guardia_asignaciones ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.transcripciones_orden ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ordenes_dia ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.plantillas_media ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "direcciones_tenant_select" ON public.direcciones;
CREATE POLICY "direcciones_tenant_select" ON public.direcciones
    FOR SELECT TO authenticated
    USING (id = public.current_user_direccion());

DROP POLICY IF EXISTS "direcciones_tenant_update" ON public.direcciones;
CREATE POLICY "direcciones_tenant_update" ON public.direcciones
    FOR UPDATE TO authenticated
    USING (id = public.current_user_direccion() AND public.current_user_role() IN ('super_admin', 'comandante'))
    WITH CHECK (id = public.current_user_direccion());

DROP POLICY IF EXISTS "departamentos_tenant_all" ON public.departamentos;
CREATE POLICY "departamentos_tenant_all" ON public.departamentos
    FOR ALL TO authenticated
    USING (direccion_id = public.current_user_direccion())
    WITH CHECK (direccion_id = public.current_user_direccion());

DROP POLICY IF EXISTS "cargos_tenant_all" ON public.cargos;
CREATE POLICY "cargos_tenant_all" ON public.cargos
    FOR ALL TO authenticated
    USING (direccion_id = public.current_user_direccion())
    WITH CHECK (direccion_id = public.current_user_direccion());

DROP POLICY IF EXISTS "boletas_tenant_all" ON public.permisos_boletas;
CREATE POLICY "boletas_tenant_all" ON public.permisos_boletas
    FOR ALL TO authenticated
    USING (direccion_id = public.current_user_direccion())
    WITH CHECK (direccion_id = public.current_user_direccion());

DROP POLICY IF EXISTS "puestos_tenant_all" ON public.puestos_servicio;
CREATE POLICY "puestos_tenant_all" ON public.puestos_servicio
    FOR ALL TO authenticated
    USING (direccion_id = public.current_user_direccion())
    WITH CHECK (direccion_id = public.current_user_direccion());

DROP POLICY IF EXISTS "roles_guardia_tenant_all" ON public.roles_guardia;
CREATE POLICY "roles_guardia_tenant_all" ON public.roles_guardia
    FOR ALL TO authenticated
    USING (direccion_id = public.current_user_direccion())
    WITH CHECK (direccion_id = public.current_user_direccion());

DROP POLICY IF EXISTS "roles_guardia_asig_tenant_all" ON public.roles_guardia_asignaciones;
CREATE POLICY "roles_guardia_asig_tenant_all" ON public.roles_guardia_asignaciones
    FOR ALL TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.roles_guardia rg
            WHERE rg.id = roles_guardia_asignaciones.rol_id
              AND rg.direccion_id = public.current_user_direccion()
        )
    )
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.roles_guardia rg
            WHERE rg.id = roles_guardia_asignaciones.rol_id
              AND rg.direccion_id = public.current_user_direccion()
        )
    );

DROP POLICY IF EXISTS "transcripciones_tenant_all" ON public.transcripciones_orden;
CREATE POLICY "transcripciones_tenant_all" ON public.transcripciones_orden
    FOR ALL TO authenticated
    USING (direccion_id = public.current_user_direccion())
    WITH CHECK (direccion_id = public.current_user_direccion());

DROP POLICY IF EXISTS "ordenes_dia_tenant_all" ON public.ordenes_dia;
CREATE POLICY "ordenes_dia_tenant_all" ON public.ordenes_dia
    FOR ALL TO authenticated
    USING (direccion_id = public.current_user_direccion())
    WITH CHECK (direccion_id = public.current_user_direccion());

DROP POLICY IF EXISTS "plantillas_media_tenant_all" ON public.plantillas_media;
CREATE POLICY "plantillas_media_tenant_all" ON public.plantillas_media
    FOR ALL TO authenticated
    USING (direccion_id = public.current_user_direccion())
    WITH CHECK (direccion_id = public.current_user_direccion());

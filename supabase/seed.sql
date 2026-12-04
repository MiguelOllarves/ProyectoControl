-- ============================================================================
-- seed.sql — Datos iniciales de dependencias, estatus, automatizaciones y ajustes
-- ============================================================================

INSERT INTO public.dependencias (codigo, nombre, siglas, nivel, descripcion)
VALUES
    ('CMD-GRAL', 'Comando General', 'CMD-GRAL', 1, 'Dependencia superior principal'),
    ('AYUD-GRAL', 'Ayudantía General y Personal', 'AYUD', 2, 'Gestión administrativa de personal y parte numérico'),
    ('DIR-OPS', 'Dirección de Operaciones', 'OPS', 2, 'Operaciones y servicios diarios'),
    ('DIR-LOG', 'Dirección de Logística', 'LOG', 2, 'Soporte logístico y mantenimiento'),
    ('DIR-INT', 'Dirección de Inteligencia', 'INT', 2, 'Análisis e inteligencia operacional')
ON CONFLICT (codigo) DO NOTHING;

UPDATE public.dependencias
SET parent_id = (SELECT id FROM public.dependencias WHERE codigo = 'CMD-GRAL')
WHERE codigo IN ('AYUD-GRAL', 'DIR-OPS', 'DIR-LOG', 'DIR-INT') AND parent_id IS NULL;

INSERT INTO public.estatus_catalogo
    (nombre, codigo_corto, color_bg, color_border, color_text, color_dot, es_disponible, requiere_fechas, es_sistema, orden)
VALUES
    ('Disponible',             'DISP', '#ecfdf5', '#059669', '#065f46', '#10b981', TRUE,  FALSE, TRUE,  1),
    ('P.D.S.C.',               'PDSC', '#fffbeb', '#d97706', '#92400e', '#f59e0b', FALSE, TRUE,  FALSE, 2),
    ('F.T.C.',                 'FTC',  '#eff6ff', '#2563eb', '#1e40af', '#3b82f6', FALSE, TRUE,  FALSE, 3),
    ('Reposo',                 'REP',  '#fef2f2', '#dc2626', '#991b1b', '#ef4444', FALSE, TRUE,  FALSE, 4),
    ('Permiso',                'PERM', '#fdf4ff', '#c026d3', '#86198f', '#d946ef', FALSE, TRUE,  FALSE, 5),
    ('Permiso Extraordinario', 'PE',   '#fae8ff', '#a21caf', '#701a75', '#d946ef', FALSE, TRUE,  FALSE, 6),
    ('Permiso Operacional',    'PO',   '#f5f3ff', '#7c3aed', '#5b21b6', '#8b5cf6', FALSE, TRUE,  FALSE, 7),
    ('Comisión',               'COM',  '#faf5ff', '#9333ea', '#6b21a8', '#a855f7', FALSE, TRUE,  FALSE, 8),
    ('A/O',                    'A/O',  '#f0fdfa', '#0d9488', '#115e59', '#14b8a6', FALSE, FALSE, FALSE, 9),
    ('Servicio',               'SERV', '#f8fafc', '#475569', '#334155', '#64748b', FALSE, FALSE, FALSE, 10),
    ('Ayudantía',              'AYUD', '#ecfeff', '#0891b2', '#155e75', '#06b6d4', FALSE, FALSE, FALSE, 11)
ON CONFLICT (nombre) DO NOTHING;

INSERT INTO public.automation_rules (codigo, nombre, descripcion, tipo, cron_expression, activa, config)
VALUES
    (
        'DAILY_SNAPSHOT_AM',
        'Cierre Automático Parte Numérico (Matutino)',
        'Congela el snapshot estadístico diario del parte numérico por dependencia.',
        'daily_snapshot',
        '0 7 * * *',
        TRUE,
        '{"notificar_comandantes": true}'::jsonb
    ),
    (
        'OVERDUE_PERMITS_CHECK',
        'Detección de Permisos y Reposos Vencidos',
        'Identifica personal cuya fecha de llegada ya venció y envía alerta Push e in-app.',
        'overdue_alerts',
        '0 8,14 * * *',
        TRUE,
        '{"severidad": "critical", "enviar_push": true}'::jsonb
    ),
    (
        'UPCOMING_EXPIRY_24H',
        'Recordatorio Preventivo de Reincorporación (24h)',
        'Notifica con 24 horas de anticipación el retorno previsto del personal de falta.',
        'upcoming_expiry',
        '0 18 * * *',
        TRUE,
        '{"horas_anticipacion": 24, "enviar_push": true}'::jsonb
    ),
    (
        'LOW_AVAILABILITY_WATCH',
        'Vigilancia de Operatividad Mínima',
        'Dispara alerta automática si la disponibilidad de una dependencia baja del umbral configurado.',
        'low_availability',
        '30 7,13,19 * * *',
        TRUE,
        '{"umbral_porcentaje": 70, "enviar_push": true}'::jsonb
    ),
    (
        'AUTO_RETURN_EXPIRED',
        'Auto-reincorporación de Permisos Cumplidos',
        'Opcional: cambia automáticamente a Disponible al personal vencido con más de N días de gracia.',
        'auto_return',
        '0 6 * * *',
        FALSE,
        '{"dias_gracia": 1, "requiere_aprobacion": true}'::jsonb
    ),
    (
        'AUDIT_LOG_RETENTION',
        'Depuración Programada de Bitácora',
        'Mantiene el tamaño óptimo de actividades recientes según la política de retención.',
        'audit_cleanup',
        '0 3 * * 0',
        TRUE,
        '{"dias_retencion": 180}'::jsonb
    )
ON CONFLICT (codigo) DO NOTHING;

INSERT INTO public.system_settings (clave, valor, descripcion, categoria)
VALUES
    ('institucion', '{"nombre": "Sistema de Parte Numérico", "unidad": "Comando General", "zona_horaria": "America/Caracas"}'::jsonb, 'Datos institucionales para reportes y encabezados', 'general'),
    ('umbrales_operatividad', '{"critico": 65, "advertencia": 80, "optimo": 90}'::jsonb, 'Umbrales porcentuales de disponibilidad operativa', 'estadisticas'),
    ('auditoria_config', '{"habilitada": true, "dias_retencion": 180, "eventos_activos": ["login", "personal_crud", "pase_lista", "bulk_import", "estatus_crud", "dependencia_crud", "automation_run", "settings_update"]}'::jsonb, 'Configuración de registro de actividades recientes', 'auditoria'),
    ('push_config', '{"habilitado_global": true, "reintentos": 2}'::jsonb, 'Parámetros globales de notificaciones Web Push', 'notificaciones')
ON CONFLICT (clave) DO NOTHING;

-- ============================================================================
-- 0002_rls_policies.sql
-- Políticas Row Level Security (RLS) por rol y dependencia en Supabase
-- Garantiza quién puede ver y modificar qué a nivel de motor PostgreSQL
-- ============================================================================

-- Funciones auxiliares de contexto de seguridad (usadas por políticas RLS)
CREATE OR REPLACE FUNCTION public.current_user_role()
RETURNS TEXT
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT role FROM public.profiles WHERE id = auth.uid() AND activo = TRUE;
$$;

CREATE OR REPLACE FUNCTION public.current_user_dependencia()
RETURNS UUID
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT dependencia_id FROM public.profiles WHERE id = auth.uid() AND activo = TRUE;
$$;

-- Devuelve la dependencia del usuario y todas sus sub-dependencias (árbol recursivo)
CREATE OR REPLACE FUNCTION public.accessible_dependencias()
RETURNS SETOF UUID
LANGUAGE SQL
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    WITH RECURSIVE tree AS (
        SELECT d.id
        FROM public.dependencias d
        WHERE (
            public.current_user_role() = 'super_admin'
            OR d.id = public.current_user_dependencia()
        )
        UNION ALL
        SELECT child.id
        FROM public.dependencias child
        INNER JOIN tree t ON child.parent_id = t.id
        WHERE public.current_user_role() IN ('super_admin', 'comandante')
    )
    SELECT DISTINCT id FROM tree;
$$;

-- Activar RLS en todas las tablas operativas
ALTER TABLE public.dependencias ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.estatus_catalogo ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.personal ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.partes_diarios ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.partes_diarios_detalle ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.push_subscriptions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.automation_rules ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.automation_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.system_settings ENABLE ROW LEVEL SECURITY;

-- ----------------------------------------------------------------------------
-- DEPENDENCIAS
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "dependencias_select_scope" ON public.dependencias;
CREATE POLICY "dependencias_select_scope" ON public.dependencias
    FOR SELECT TO authenticated
    USING (
        public.current_user_role() = 'super_admin'
        OR id IN (SELECT public.accessible_dependencias())
    );

DROP POLICY IF EXISTS "dependencias_write_admin" ON public.dependencias;
CREATE POLICY "dependencias_write_admin" ON public.dependencias
    FOR ALL TO authenticated
    USING (public.current_user_role() = 'super_admin')
    WITH CHECK (public.current_user_role() = 'super_admin');

-- ----------------------------------------------------------------------------
-- ESTATUS CATÁLOGO
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "estatus_select_authenticated" ON public.estatus_catalogo;
CREATE POLICY "estatus_select_authenticated" ON public.estatus_catalogo
    FOR SELECT TO authenticated
    USING (TRUE);

DROP POLICY IF EXISTS "estatus_write_managers" ON public.estatus_catalogo;
CREATE POLICY "estatus_write_managers" ON public.estatus_catalogo
    FOR ALL TO authenticated
    USING (public.current_user_role() IN ('super_admin', 'comandante', 'jefe_dependencia'))
    WITH CHECK (public.current_user_role() IN ('super_admin', 'comandante', 'jefe_dependencia'));

-- ----------------------------------------------------------------------------
-- PROFILES
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "profiles_select_self_or_scope" ON public.profiles;
CREATE POLICY "profiles_select_self_or_scope" ON public.profiles
    FOR SELECT TO authenticated
    USING (
        id = auth.uid()
        OR public.current_user_role() = 'super_admin'
        OR (
            public.current_user_role() IN ('comandante', 'jefe_dependencia')
            AND dependencia_id IN (SELECT public.accessible_dependencias())
        )
    );

DROP POLICY IF EXISTS "profiles_update_self_or_admin" ON public.profiles;
CREATE POLICY "profiles_update_self_or_admin" ON public.profiles
    FOR UPDATE TO authenticated
    USING (id = auth.uid() OR public.current_user_role() = 'super_admin')
    WITH CHECK (id = auth.uid() OR public.current_user_role() = 'super_admin');

-- ----------------------------------------------------------------------------
-- PERSONAL (Alcance estricto por dependencia y rol)
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "personal_select_by_dependency" ON public.personal;
CREATE POLICY "personal_select_by_dependency" ON public.personal
    FOR SELECT TO authenticated
    USING (dependencia_id IN (SELECT public.accessible_dependencias()));

DROP POLICY IF EXISTS "personal_insert_by_role" ON public.personal;
CREATE POLICY "personal_insert_by_role" ON public.personal
    FOR INSERT TO authenticated
    WITH CHECK (
        public.current_user_role() IN ('super_admin', 'comandante', 'jefe_dependencia')
        AND dependencia_id IN (SELECT public.accessible_dependencias())
    );

DROP POLICY IF EXISTS "personal_update_by_role" ON public.personal;
CREATE POLICY "personal_update_by_role" ON public.personal
    FOR UPDATE TO authenticated
    USING (
        public.current_user_role() IN ('super_admin', 'comandante', 'jefe_dependencia', 'operador')
        AND dependencia_id IN (SELECT public.accessible_dependencias())
    )
    WITH CHECK (
        public.current_user_role() IN ('super_admin', 'comandante', 'jefe_dependencia', 'operador')
        AND dependencia_id IN (SELECT public.accessible_dependencias())
    );

DROP POLICY IF EXISTS "personal_delete_by_role" ON public.personal;
CREATE POLICY "personal_delete_by_role" ON public.personal
    FOR DELETE TO authenticated
    USING (
        public.current_user_role() IN ('super_admin', 'comandante', 'jefe_dependencia')
        AND dependencia_id IN (SELECT public.accessible_dependencias())
    );

-- ----------------------------------------------------------------------------
-- PARTES DIARIOS Y DETALLE
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "partes_select_scope" ON public.partes_diarios;
CREATE POLICY "partes_select_scope" ON public.partes_diarios
    FOR SELECT TO authenticated
    USING (
        public.current_user_role() = 'super_admin'
        OR dependencia_id IN (SELECT public.accessible_dependencias())
    );

DROP POLICY IF EXISTS "partes_detalle_select_scope" ON public.partes_diarios_detalle;
CREATE POLICY "partes_detalle_select_scope" ON public.partes_diarios_detalle
    FOR SELECT TO authenticated
    USING (
        EXISTS (
            SELECT 1 FROM public.partes_diarios pd
            WHERE pd.id = partes_diarios_detalle.parte_id
              AND (
                  public.current_user_role() = 'super_admin'
                  OR pd.dependencia_id IN (SELECT public.accessible_dependencias())
              )
        )
    );

-- ----------------------------------------------------------------------------
-- AUDIT LOGS (Actividades recientes)
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "audit_select_scope" ON public.audit_logs;
CREATE POLICY "audit_select_scope" ON public.audit_logs
    FOR SELECT TO authenticated
    USING (
        public.current_user_role() = 'super_admin'
        OR actor_id = auth.uid()
        OR (
            public.current_user_role() IN ('comandante', 'jefe_dependencia')
            AND dependencia_id IN (SELECT public.accessible_dependencias())
        )
    );

-- ----------------------------------------------------------------------------
-- NOTIFICATIONS & PUSH SUBSCRIPTIONS
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "notifications_self_scope" ON public.notifications;
CREATE POLICY "notifications_self_scope" ON public.notifications
    FOR ALL TO authenticated
    USING (
        user_id = auth.uid()
        OR (user_id IS NULL AND dependencia_id IN (SELECT public.accessible_dependencias()))
    )
    WITH CHECK (user_id = auth.uid());

DROP POLICY IF EXISTS "push_subs_self_only" ON public.push_subscriptions;
CREATE POLICY "push_subs_self_only" ON public.push_subscriptions
    FOR ALL TO authenticated
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

-- ----------------------------------------------------------------------------
-- AUTOMATION RULES & RUNS
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "automation_rules_select_scope" ON public.automation_rules;
CREATE POLICY "automation_rules_select_scope" ON public.automation_rules
    FOR SELECT TO authenticated
    USING (
        public.current_user_role() IN ('super_admin', 'comandante', 'jefe_dependencia')
        AND (dependencia_id IS NULL OR dependencia_id IN (SELECT public.accessible_dependencias()))
    );

DROP POLICY IF EXISTS "automation_rules_write_admin" ON public.automation_rules;
CREATE POLICY "automation_rules_write_admin" ON public.automation_rules
    FOR ALL TO authenticated
    USING (public.current_user_role() IN ('super_admin', 'comandante'))
    WITH CHECK (public.current_user_role() IN ('super_admin', 'comandante'));

DROP POLICY IF EXISTS "automation_runs_select_scope" ON public.automation_runs;
CREATE POLICY "automation_runs_select_scope" ON public.automation_runs
    FOR SELECT TO authenticated
    USING (public.current_user_role() IN ('super_admin', 'comandante', 'jefe_dependencia'));

-- ----------------------------------------------------------------------------
-- USER PREFERENCES & SYSTEM SETTINGS
-- ----------------------------------------------------------------------------
DROP POLICY IF EXISTS "preferences_self_only" ON public.user_preferences;
CREATE POLICY "preferences_self_only" ON public.user_preferences
    FOR ALL TO authenticated
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

DROP POLICY IF EXISTS "system_settings_read_all" ON public.system_settings;
CREATE POLICY "system_settings_read_all" ON public.system_settings
    FOR SELECT TO authenticated
    USING (TRUE);

DROP POLICY IF EXISTS "system_settings_write_admin" ON public.system_settings;
CREATE POLICY "system_settings_write_admin" ON public.system_settings
    FOR ALL TO authenticated
    USING (public.current_user_role() = 'super_admin')
    WITH CHECK (public.current_user_role() = 'super_admin');

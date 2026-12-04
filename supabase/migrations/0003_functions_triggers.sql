-- ============================================================================
-- 0003_functions_triggers.sql
-- Normalización automática, integridad, creación de perfil en Supabase Auth
-- ============================================================================

-- 1. Función para normalizar nombres (sin tildes, mayúsculas, palabras ordenadas)
CREATE OR REPLACE FUNCTION public.normalize_person_name(input_name TEXT)
RETURNS TEXT
LANGUAGE SQL
IMMUTABLE
AS $$
    SELECT COALESCE(
        (
            SELECT string_agg(word, ' ' ORDER BY word)
            FROM unnest(regexp_split_to_array(upper(unaccent(trim(COALESCE(input_name, '')))), '\s+')) AS word
            WHERE word <> ''
        ),
        ''
    );
$$;

-- 2. Trigger de timestamp updated_at
CREATE OR REPLACE FUNCTION public.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_dependencias_updated_at ON public.dependencias;
CREATE TRIGGER trg_dependencias_updated_at
    BEFORE UPDATE ON public.dependencias
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_profiles_updated_at ON public.profiles;
CREATE TRIGGER trg_profiles_updated_at
    BEFORE UPDATE ON public.profiles
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

DROP TRIGGER IF EXISTS trg_automation_rules_updated_at ON public.automation_rules;
CREATE TRIGGER trg_automation_rules_updated_at
    BEFORE UPDATE ON public.automation_rules
    FOR EACH ROW EXECUTE FUNCTION public.set_updated_at();

-- 3. Trigger de limpieza y coherencia en personal
CREATE OR REPLACE FUNCTION public.trg_personal_sanitize()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_estatus RECORD;
BEGIN
    NEW.cedula := regexp_replace(trim(NEW.cedula), '[^0-9]', '', 'g');
    NEW.apellidos_nombres := upper(regexp_replace(trim(NEW.apellidos_nombres), '\s+', ' ', 'g'));
    NEW.nombre_normalizado := public.normalize_person_name(NEW.apellidos_nombres);
    NEW.grado := upper(trim(NEW.grado));
    NEW.updated_at := NOW();

    -- Sincronizar estatus_actual desde estatus_catalogo
    SELECT id, nombre, es_disponible INTO v_estatus
    FROM public.estatus_catalogo
    WHERE id = NEW.estatus_id;

    IF FOUND THEN
        NEW.estatus_actual := v_estatus.nombre;
        IF v_estatus.es_disponible THEN
            NEW.fecha_salida := NULL;
            NEW.fecha_llegada := NULL;
        END IF;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_personal_before_write ON public.personal;
CREATE TRIGGER trg_personal_before_write
    BEFORE INSERT OR UPDATE ON public.personal
    FOR EACH ROW EXECUTE FUNCTION public.trg_personal_sanitize();

-- 4. Auto-creación de perfil y preferencias cuando se registra un usuario en Supabase Auth
CREATE OR REPLACE FUNCTION public.handle_new_auth_user()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_default_dep UUID;
BEGIN
    SELECT id INTO v_default_dep FROM public.dependencias WHERE codigo = 'CMD-GRAL' LIMIT 1;

    INSERT INTO public.profiles (id, email, apellidos_nombres, cedula, grado, cargo, role, dependencia_id)
    VALUES (
        NEW.id,
        NEW.email,
        COALESCE(NEW.raw_user_meta_data->>'apellidos_nombres', split_part(NEW.email, '@', 1)),
        NULLIF(NEW.raw_user_meta_data->>'cedula', ''),
        NULLIF(NEW.raw_user_meta_data->>'grado', ''),
        NULLIF(NEW.raw_user_meta_data->>'cargo', ''),
        COALESCE(NEW.raw_user_meta_data->>'role', 'consulta'),
        COALESCE((NEW.raw_user_meta_data->>'dependencia_id')::UUID, v_default_dep)
    )
    ON CONFLICT (id) DO NOTHING;

    INSERT INTO public.user_preferences (user_id)
    VALUES (NEW.id)
    ON CONFLICT (user_id) DO NOTHING;

    RETURN NEW;
END;
$$;

-- Nota: En Supabase, descomenta la siguiente línea al ejecutar en el SQL Editor del proyecto:
-- DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
-- CREATE TRIGGER on_auth_user_created
--     AFTER INSERT ON auth.users
--     FOR EACH ROW EXECUTE FUNCTION public.handle_new_auth_user();

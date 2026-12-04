# Sistema de Parte Numérico v2.0 — Plataforma PWA Escalable 3D

Aplicación web progresiva (**PWA**) de gestión de estado de fuerza, pase de lista diario, control jerárquico por dependencias (**RBAC + RLS**), analítica estadística **3D**, notificaciones **Web Push** y motor de **automatizaciones**.

## Arquitectura de Carpetas

```text
ProyectoControl/
├── backend/              # API REST en Python (FastAPI + Pydantic v2 + SQLAlchemy Async + APScheduler)
├── frontend/             # SPA + PWA en Vue 3 + TypeScript + Pinia + Tailwind + ECharts-GL (lista para Vercel)
├── supabase/             # Migraciones SQL PostgreSQL, políticas RLS por dependencia, triggers y seed
├── scripts/              # Script ETL para migrar y limpiar los datos desde SQLite legacy a Supabase
└── legacy/               # Respaldo intacto de la versión v1 (Flask + SQLite)
```

## Funcionalidades Principales (10 Pilares)

1. **Esqueletos de carga (`SkeletonLoader.vue`):** Shimmer adaptable en KPIs, gráficos 3D, tablas, tarjetas, feed de actividades y perfil.
2. **Notificaciones Push (`sw.ts` + `push_service.py`):** Service Worker con eventos `push`/`notificationclick`, soporte VAPID (`pywebpush`), centro de notificaciones in-app y prueba instantánea.
3. **Autenticación y Registro:** Inicio de sesión, registro con validación de contraseña segura y cédula, recuperación de contraseña y soporte dual (**Supabase Auth** / JWT local de desarrollo).
4. **Roles por Dependencia (RBAC + PostgreSQL RLS):**
   - `super_admin`: acceso total a todas las dependencias, roles, automatizaciones y ajustes del sistema.
   - `comandante`: acceso a su dependencia y todas las sub-dependencias subordinadas.
   - `jefe_dependencia`: gestión completa de personal, estatus y reportes de su dependencia.
   - `operador`: actualización de estatus y fechas en Pase de Lista de su dependencia.
   - `consulta`: solo lectura de indicadores y nómina de su dependencia.
5. **Motor de Automatizaciones (`APScheduler`):** Cierre diario automático del parte numérico, detección de permisos vencidos, recordatorios de reincorporación 24h, vigilancia de operatividad mínima, auto-reincorporación opcional y depuración de bitácora.
6. **Validaciones en 3 Capas:** Frontend (**Zod** en tiempo real e importación Excel fila por fila), Backend (**Pydantic v2** + reglas de negocio) y Base de Datos (**PostgreSQL `CHECK` constraints + triggers**).
7. **PWA Multiplataforma:** Instalable en Android, iOS, Windows, macOS y Linux con manifiesto, íconos maskable/Apple Touch, navegación inferior móvil, barra lateral escritorio y modo offline Workbox.
8. **Panel de Control Dinámico 3D + Estadísticas Completas:** Gráficos interactivos **ECharts-GL 3D** (Matriz Categoría × Estatus, Dependencia × Categoría, Dispersión Grado × Antigüedad) + métricas básicas, intermedias y avanzadas (media, mediana, moda, σ, varianza, percentiles P10–P90, índice HHI, entropía de Shannon, pendiente lineal, pronóstico +24h y detección de anomalías Z-Score).
9. **Actividades Recientes Configurables + Perfil Completo:** Bitácora filtrable por módulo/severidad con configuración de eventos y retención; perfil con avatar, grado, cargo, cambio de contraseña, dispositivos Push y matriz visual de permisos.
10. **Configuraciones y Preferencias:** Tema claro/oscuro/sistema, densidad de tablas, formato de fecha, activar/desactivar widgets y 3D, eventos Push por categoría y configuración institucional del sistema.

---

## Cómo Ejecutar en Desarrollo Local (Inmediato)

### 1. Backend (FastAPI — Puerto `8000`)

```powershell
cd D:\Proyectos\ProyectoControl\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Documentación interactiva Swagger: http://127.0.0.1:8000/docs
- En el primer arranque local, el backend migra automáticamente los 96 registros saneados desde `legacy/parte_numerico/datos.db` y crea usuarios de demostración para probar cada rol (botones rápidos en la pantalla de Login).

### 2. Frontend PWA (Vue 3 + Vite — Puerto `5173`)

En una segunda terminal:

```powershell
cd D:\Proyectos\ProyectoControl\frontend
npm run dev
```

Abre http://localhost:5173

---

## Conectar con Supabase (PostgreSQL + Auth + RLS)

1. Crea un proyecto en Supabase y ejecuta en el **SQL Editor** en este orden:
   1. `supabase/migrations/0001_core_schema.sql`
   2. `supabase/migrations/0002_rls_policies.sql`
   3. `supabase/migrations/0003_functions_triggers.sql` (descomenta el trigger `on_auth_user_created`)
   4. `supabase/seed.sql`
2. Copia `backend/.env.example` a `backend/.env` y configura:
   - `AUTH_PROVIDER=supabase`
   - `DATABASE_URL=postgresql+asyncpg://postgres:<PASSWORD>@db.<PROJECT_REF>.supabase.co:5432/postgres`
   - `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`
3. Instala drivers de PostgreSQL/Push en `backend/.venv`:
   ```powershell
   pip install asyncpg "psycopg[binary]" pywebpush
   ```
4. Migra los 96 registros históricos a Supabase con el script ETL:
   ```powershell
   python scripts/migrate_sqlite_to_supabase.py --dry-run
   python scripts/migrate_sqlite_to_supabase.py --target-url "postgresql://postgres:<PASSWORD>@db.<PROJECT_REF>.supabase.co:5432/postgres" --dependencia CMD-GRAL
   ```

## Despliegue Completo en Vercel + Supabase (Todo en 1 Proyecto)

El repositorio incluye [vercel.json](vercel.json), [api/index.py](api/index.py) y [requirements.txt](requirements.txt) en la raíz para desplegar **Frontend Vue 3 PWA + Backend FastAPI + Vercel Cron** en un solo proyecto de Vercel conectado a Supabase:

1. Entra a https://vercel.com/new e importa `MiguelOllarves/ProyectoControl`.
2. Deja **Root Directory** en la raíz (`./`) — Vercel leerá `vercel.json` automáticamente.
3. Configura las **Environment Variables** en Vercel:
   - `APP_ENV` = `production`
   - `AUTH_PROVIDER` = `local` (o `supabase` si agregas tus API keys de Supabase Auth)
   - `DATABASE_URL` = `postgresql+asyncpg://postgres.<PROJECT_REF>:<PASSWORD>@aws-1-us-east-2.pooler.supabase.com:6543/postgres`
   - `JWT_SECRET_KEY` = *(clave secreta de 32+ caracteres)*
   - `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY` = *(tus llaves Web Push)*
   - `VITE_VAPID_PUBLIC_KEY` = *(la misma llave pública VAPID)*
   - `CRON_SECRET` = *(opcional, para proteger el Cron diario `/api/v1/automations/cron`)*
4. Pulsa **Deploy**. El frontend y la API quedarán en el mismo dominio (`https://tu-app.vercel.app` y `https://tu-app.vercel.app/api/v1`).

## Pruebas Automatizadas

```powershell
cd D:\Proyectos\ProyectoControl\backend
.\.venv\Scripts\pytest.exe -v
```

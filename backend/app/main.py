from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import get_session_factory, init_db_schema
from app.services.automation_service import run_scheduled_check_all
from app.services.bootstrap_service import bootstrap_initial_data

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    if not (settings.is_postgres and settings.APP_ENV == "production"):
        await init_db_schema()
        session_factory = get_session_factory()
        async with session_factory() as db:
            await bootstrap_initial_data(db)

    scheduler: AsyncIOScheduler | None = None
    if settings.ENABLE_SCHEDULER and settings.APP_ENV != "test" and not settings.is_vercel:
        scheduler = AsyncIOScheduler(timezone=settings.TIMEZONE)
        # Verificación automática periódica cada 30 minutos
        scheduler.add_job(run_scheduled_check_all, "interval", minutes=30, id="automation_heartbeat", replace_existing=True)
        scheduler.start()
        logger.info("APScheduler iniciado (%s)", settings.TIMEZONE)

    yield

    if scheduler:
        scheduler.shutdown(wait=False)
        logger.info("APScheduler detenido")


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_origin_regex=settings.CORS_ORIGIN_REGEX or None,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(_: Request, exc: RequestValidationError):
        formatted = []
        for err in exc.errors():
            field = ".".join(str(loc) for loc in err.get("loc", []) if loc != "body")
            formatted.append({"field": field or "body", "message": err.get("msg", "Valor inválido")})
        return JSONResponse(
            status_code=422,
            content={
                "detail": {
                    "code": "VALIDATION_ERROR",
                    "message": formatted[0]["message"] if formatted else "Error de validación de datos",
                    "errors": formatted,
                }
            },
        )

    @application.get("/health", tags=["Sistema"])
    async def health_check():
        return {
            "status": "ok",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "auth_provider": settings.AUTH_PROVIDER,
            "database_driver": "postgresql" if settings.is_postgres else "sqlite-dev",
        }

    application.include_router(api_router, prefix=settings.API_V1_PREFIX)
    return application


app = create_app()

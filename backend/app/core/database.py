from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        settings = get_settings()
        connect_args: dict = {}
        engine_kwargs: dict = {"echo": settings.DEBUG, "pool_pre_ping": True}
        if settings.DATABASE_URL.startswith("sqlite"):
            connect_args = {"check_same_thread": False}
        elif settings.is_postgres:
            # Requerido para Supabase Transaction Pooler (PgBouncer puerto 6543)
            connect_args = {"statement_cache_size": 0, "prepared_statement_cache_size": 0}
            if settings.is_vercel:
                # En Vercel Serverless delegamos el pool a Supabase PgBouncer
                engine_kwargs["poolclass"] = NullPool
                engine_kwargs.pop("pool_pre_ping", None)
            else:
                engine_kwargs["pool_size"] = 5
                engine_kwargs["max_overflow"] = 10
        _engine = create_async_engine(
            settings.DATABASE_URL,
            connect_args=connect_args,
            **engine_kwargs,
        )
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            bind=get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
    return _session_factory


def reset_engine_for_tests(new_engine: AsyncEngine) -> None:
    global _engine, _session_factory
    _engine = new_engine
    _session_factory = async_sessionmaker(
        bind=new_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    session_factory = get_session_factory()
    async with session_factory() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


async def init_db_schema() -> None:
    # Importar modelos antes de crear tablas en entorno local/test
    from app.models import entities  # noqa: F401

    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

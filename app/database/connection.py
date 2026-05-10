"""
DL x HUB - Async PostgreSQL Connection Pool
============================================
SQLAlchemy async engine with proper connection pooling and lifecycle management.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import logging
from typing import Optional
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.pool import AsyncAdaptedQueuePool
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings

logger = logging.getLogger(__name__)

DATABASE_DRIVER = "postgresql+asyncpg"

_ENGINE = None
_ENGINE_SYNC = None
_async_session_maker = None


def get_async_database_url(url: str = None) -> str:
    db_url = url or settings.DATABASE_URL
    if "postgresql://" in db_url:
        return db_url.replace("postgresql://", f"{DATABASE_DRIVER}://")
    if "postgres://" in db_url:
        return db_url.replace("postgres://", f"{DATABASE_DRIVER}://")
    return db_url


def create_async_engine_config():
    return {
        "echo": settings.DEBUG,
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
        "pool_timeout": settings.DB_POOL_TIMEOUT,
        "pool_recycle": 3600,
        "pool_pre_ping": True,
        "poolclass": AsyncAdaptedQueuePool,
        "future": True,
    }


def get_engine():
    global _ENGINE
    if _ENGINE is None:
        database_url = get_async_database_url()
        logger.info(f"Creating async engine for: {database_url.split('@')[1] if '@' in database_url else 'configured'}")
        _ENGINE = create_async_engine(
            database_url,
            **create_async_engine_config()
        )
        logger.info("Async database engine created")
    return _ENGINE


def get_async_session_maker():
    global _async_session_maker
    if _async_session_maker is None:
        engine = get_engine()
        _async_session_maker = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
    return _async_session_maker


class Base:
    metadata = None


def init_metadata():
    from app.models import Job, File
    from app.database.base import Base as DBBase
    Base.metadata = DBBase.metadata


async def init_db():
    logger.info("Initializing database...")
    try:
        engine = get_engine()
        from app.database.base import Base
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created/verified")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        raise


async def close_db():
    logger.info("Closing database connections...")
    global _ENGINE, _ENGINE_SYNC, _async_session_maker
    
    if _ENGINE:
        await _ENGINE.dispose()
        _ENGINE = None
        logger.info("Async engine disposed")
    
    if _ENGINE_SYNC:
        _ENGINE_SYNC.dispose()
        _ENGINE_SYNC = None
        logger.info("Sync engine disposed")
    
    _async_session_maker = None


async def get_db():
    session_maker = get_async_session_maker()
    async with session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_context():
    session_maker = get_async_session_maker()
    session = session_maker()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


def health_check() -> bool:
    import asyncio
    try:
        engine = get_engine()
        async with engine.connect() as conn:
            return True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return False
"""
DL x HUB - Sync PostgreSQL Connection
=====================================
Synchronous database connection for worker processes.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import logging
from contextlib import contextmanager
from typing import Generator, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool

from app.config import settings

logger = logging.getLogger(__name__)

_ENGINE = None
_SessionFactory = None


def get_sync_engine():
    global _ENGINE
    if _ENGINE is None:
        logger.info(f"Creating sync database engine")
        _ENGINE = create_engine(
            settings.DATABASE_URL,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_timeout=settings.DB_POOL_TIMEOUT,
            pool_recycle=3600,
            pool_pre_ping=True,
            poolclass=QueuePool,
            future=True,
        )
        logger.info("Sync database engine created with connection pooling")
    return _ENGINE


def get_sync_session_factory():
    global _SessionFactory
    if _SessionFactory is None:
        engine = get_sync_engine()
        _SessionFactory = sessionmaker(
            bind=engine,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )
    return _SessionFactory


@contextmanager
def get_db_sync() -> Generator[Session, None, None]:
    session_factory = get_sync_session_factory()
    session = session_factory()
    
    try:
        yield session
        session.commit()
        logger.debug("Sync database session committed")
    except Exception as e:
        session.rollback()
        logger.error(f"Sync database session error: {e}")
        raise
    finally:
        session.close()
        logger.debug("Sync database session closed")


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    return get_db_sync()


class DatabaseSession:
    def __init__(self):
        self._session: Optional[Session] = None
        self._factory = None
    
    def __enter__(self):
        self._factory = get_sync_session_factory()
        self._session = self._factory()
        return self._session
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._session:
            if exc_type:
                self._session.rollback()
            else:
                self._session.commit()
            self._session.close()


def dispose_engine():
    global _ENGINE, _SessionFactory
    if _ENGINE:
        _ENGINE.dispose()
        _ENGINE = None
        logger.info("Sync database engine disposed")
    _SessionFactory = None


def health_check() -> bool:
    try:
        engine = get_sync_engine()
        with engine.connect() as conn:
            return True
    except Exception as e:
        logger.error(f"Sync database health check failed: {e}")
        return False


def test_connection() -> dict:
    import time
    start = time.time()
    try:
        engine = get_sync_engine()
        with engine.connect() as conn:
            duration = time.time() - start
            return {
                "status": "connected",
                "duration_ms": round(duration * 1000, 2),
                "pool_size": settings.DB_POOL_SIZE,
                "max_overflow": settings.DB_MAX_OVERFLOW,
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "duration_ms": round((time.time() - start) * 1000, 2),
        }
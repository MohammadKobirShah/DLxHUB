"""
DL x HUB - Database Package
===========================
Database connection and session management.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

from app.database.connection import (
    get_engine,
    get_async_session_maker,
    get_db,
    get_db_context,
    init_db,
    close_db,
    health_check as health_check_async,
)
from app.database.base import Base
from app.database.sync_connection import (
    get_sync_engine,
    get_db_sync,
    get_db_session,
    dispose_engine,
    health_check as health_check_sync,
    test_connection,
    DatabaseSession,
)

__all__ = [
    "get_engine",
    "get_async_session_maker",
    "get_db",
    "get_db_context",
    "init_db",
    "close_db",
    "health_check_async",
    "get_sync_engine",
    "get_db_sync",
    "get_db_session",
    "dispose_engine",
    "health_check_sync",
    "test_connection",
    "DatabaseSession",
    "Base",
]
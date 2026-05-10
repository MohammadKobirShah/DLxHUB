"""
DL x HUB - Main FastAPI Application
==================================
Production-grade media downloading API service.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db, close_db
from app.redis.pool import init_redis_pool, close_redis_pool
from app.utils.logger import setup_logging
from app.routers import (
    download_router, queue_router, media_router,
    youtube_router, admin_router, websocket_router,
    files_router, system_router
)

setup_logging(level=settings.LOG_LEVEL, debug=settings.DEBUG)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} v{settings.VERSION}")
    
    try:
        await init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Database init failed: {e}")
    
    try:
        await init_redis_pool()
        logger.info("Redis initialized")
    except Exception as e:
        logger.error(f"Redis init failed: {e}")
    
    logger.info(f"Download directory: {settings.DOWNLOAD_DIR}")
    logger.info(f"Max concurrent downloads: {settings.MAX_CONCURRENT_DOWNLOADS}")
    
    yield
    
    logger.info(f"Shutting down {settings.APP_NAME}...")
    
    try:
        await close_redis_pool()
        logger.info("Redis connections closed")
    except Exception as e:
        logger.error(f"Redis shutdown error: {e}")
    
    try:
        await close_db()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Database shutdown error: {e}")


app = FastAPI(
    title=settings.APP_NAME,
    description=settings.DESCRIPTION,
    version=settings.VERSION,
    docs_url="/api/v1/docs",
    redoc_url="/api/v1/redoc",
    openapi_url="/api/v1/openapi.json",
    lifespan=lifespan,
    contact={"name": "Md Kobir Shah", "url": "https://github.com/MohammadKobirShah"},
    license_info={"name": "MIT", "url": "https://opensource.org/licenses/MIT"},
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS.split(",") if settings.CORS_ALLOW_METHODS else ["*"],
    allow_headers=settings.CORS_ALLOW_HEADERS.split(",") if settings.CORS_ALLOW_HEADERS != "*" else ["*"],
)


app.include_router(download_router, prefix="/api/v1", tags=["Download"])
app.include_router(queue_router, prefix="/api/v1", tags=["Queue"])
app.include_router(media_router, prefix="/api/v1", tags=["Media"])
app.include_router(youtube_router, prefix="/api/v1", tags=["YouTube"])
app.include_router(admin_router, prefix="/api/v1", tags=["Admin"])
app.include_router(websocket_router, tags=["WebSocket"])
app.include_router(files_router, prefix="/api/v1", tags=["Files"])
app.include_router(system_router, prefix="/api/v1", tags=["System"])


@app.get("/", tags=["Root"])
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.VERSION,
        "description": settings.DESCRIPTION,
        "docs": "/api/v1/docs",
        "developer": "Md Kobir Shah",
        "github": "@MohammadKobirShah"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy", "service": settings.APP_NAME, "version": settings.VERSION}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.API_HOST, port=settings.API_PORT, reload=settings.DEBUG, log_level=settings.LOG_LEVEL.lower())
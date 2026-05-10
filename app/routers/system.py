"""
DL x HUB - System Router
========================
Health, version, stats, and system endpoints.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import logging
import subprocess
import platform
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.database import get_async_session_maker, get_engine
from app.redis.pool import redis_manager
from app.schemas.response import HealthResponse, VersionResponse, SystemStatsResponse, StorageResponse
from app.services.ytdl import ytdlp_service
from app.services.ffmpeg import ffmpeg_service

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/system/health", response_model=HealthResponse)
async def health_check():
    health = HealthResponse(status="healthy", service=settings.APP_NAME, version=settings.VERSION, timestamp=datetime.utcnow().isoformat())
    
    try:
        engine = get_engine()
        async with engine.connect() as conn:
            await conn.execute(subprocess.run(["echo", "1"], capture_output=True).__repr__)
        health.database = "connected"
    except Exception as e:
        health.database = f"error: {str(e)}"
        health.status = "degraded"
    
    try:
        if not redis_manager._initialized:
            await redis_manager.initialize()
        pong = await redis_manager.ping()
        health.redis = "connected" if pong else "disconnected"
    except Exception as e:
        health.redis = f"error: {str(e)}"
    
    download_path = Path(settings.DOWNLOAD_DIR)
    health.storage = "available" if download_path.exists() else "not_found"
    
    return health


@router.get("/system/version", response_model=VersionResponse)
async def version_info():
    yt_version = "unknown"
    ff_version = "unknown"
    
    try:
        yt_version = ytdlp_service.get_version()
    except Exception:
        pass
    
    try:
        result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            ff_version = result.stdout.split("\n")[0].replace("ffmpeg version ", "")
    except Exception:
        pass
    
    return VersionResponse(
        app_name=settings.APP_NAME,
        version=settings.VERSION,
        api_version="v1",
        yt_dlp_version=yt_version,
        ffmpeg_version=ff_version,
        python_version=platform.python_version(),
    )


@router.get("/system/stats", response_model=SystemStatsResponse)
async def system_stats():
    from app.models import Job, DownloadStatus
    from sqlalchemy import select, func
    
    session_maker = get_async_session_maker()
    async with session_maker() as session:
        total_result = await session.execute(select(func.count(Job.id)))
        total_jobs = total_result.scalar()
        
        pending_result = await session.execute(select(func.count(Job.id)).where(Job.status == DownloadStatus.PENDING))
        pending_jobs = pending_result.scalar()
        
        processing_result = await session.execute(select(func.count(Job.id)).where(Job.status == DownloadStatus.PROCESSING))
        processing_jobs = processing_result.scalar()
        
        completed_result = await session.execute(select(func.count(Job.id)).where(Job.status == DownloadStatus.COMPLETED))
        completed_jobs = completed_result.scalar()
        
        failed_result = await session.execute(select(func.count(Job.id)).where(Job.status == DownloadStatus.FAILED))
        failed_jobs = failed_result.scalar()
        
        cancelled_result = await session.execute(select(func.count(Job.id)).where(Job.status == DownloadStatus.CANCELLED))
        cancelled_jobs = cancelled_result.scalar()
        
        size_result = await session.execute(select(func.sum(Job.file_size)).where(Job.status == DownloadStatus.COMPLETED))
        total_size = size_result.scalar() or 0
    
    return SystemStatsResponse(
        total_jobs=total_jobs, pending_jobs=pending_jobs, processing_jobs=processing_jobs,
        completed_jobs=completed_jobs, failed_jobs=failed_jobs, cancelled_jobs=cancelled_jobs,
        total_downloads=completed_jobs, total_size=total_size, active_workers=settings.WORKER_COUNT,
        queue_size=pending_jobs, uptime="running"
    )


@router.get("/system/storage", response_model=StorageResponse)
async def storage_info():
    download_path = Path(settings.DOWNLOAD_DIR)
    
    if not download_path.exists():
        raise HTTPException(status_code=404, detail="Download directory not found")
    
    total_space = 0
    used_space = 0
    
    try:
        import shutil
        usage = shutil.disk_usage(str(download_path))
        total_space = usage.total
        used_space = usage.used
    except Exception:
        pass
    
    free_space = total_space - used_space
    usage_percent = (used_space / total_space * 100) if total_space > 0 else 0
    
    files = list(download_path.glob("*"))
    file_count = len([f for f in files if f.is_file()])
    
    largest_file = None
    if files:
        try:
            largest = max([f for f in files if f.is_file()], key=lambda x: x.stat().st_size)
            largest_file = {"name": largest.name, "size": largest.stat().st_size}
        except Exception:
            pass
    
    return StorageResponse(
        total_space=total_space, used_space=used_space, free_space=free_space,
        usage_percent=round(usage_percent, 2), download_count=file_count, largest_file=largest_file
    )


@router.get("/system/yt-dlp-version")
async def yt_dlp_version():
    try:
        version = ytdlp_service.get_version()
        return {"version": version, "status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/system/ffmpeg-version")
async def ffmpeg_version():
    try:
        result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            return {"version": result.stdout.split("\n")[0], "status": "ok"}
        raise HTTPException(status_code=500, detail="FFmpeg not available")
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="FFmpeg not installed")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/system/config")
async def get_config():
    return {
        "app_name": settings.APP_NAME,
        "version": settings.VERSION,
        "download_dir": settings.DOWNLOAD_DIR,
        "max_concurrent_downloads": settings.MAX_CONCURRENT_DOWNLOADS,
        "worker_count": settings.WORKER_COUNT,
        "yt_dlp_embed_thumbnail": settings.YTDLP_EMBED_THUMBNAIL,
        "yt_dlp_add_metadata": settings.YTDLP_ADD_METADATA,
        "enable_rate_limit": settings.ENABLE_RATE_LIMIT,
        "enable_ssrf_protection": settings.ENABLE_SSRF_PROTECTION,
    }


@router.post("/system/update-yt-dlp")
async def update_yt_dlp():
    try:
        result = ytdlp_service.update()
        if result.get("success"):
            return {"success": True, "message": "yt-dlp updated successfully", "output": result.get("output")}
        raise HTTPException(status_code=500, detail=result.get("error", "Update failed"))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/system/metrics")
async def get_metrics():
    from app.services.metrics import metrics
    return {"metrics": metrics.get_metrics()}
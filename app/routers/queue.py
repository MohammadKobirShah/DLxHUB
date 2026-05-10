"""
DL x HUB - Queue Router
=======================
Queue management endpoints.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.redis.client import queue_client
from app.redis.pool import redis_manager
from app.schemas.request import QueueAddRequest
from app.schemas.response import QueueStatusResponse, QueueJobListResponse

logger = logging.getLogger(__name__)
router = APIRouter()


class JobPriority:
    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


@router.post("/queue/add")
async def add_to_queue(request: QueueAddRequest):
    try:
        await redis_manager.initialize()
        
        import uuid
        job_id = str(uuid.uuid4())
        
        job_data = {
            "job_id": job_id,
            "url": str(request.url),
            "type": request.job_type,
            "quality": request.quality,
            "format": request.format,
            "priority": request.priority or JobPriority.NORMAL,
            "metadata": request.metadata or {},
        }
        
        await queue_client.add_job(job_id, job_data, request.priority or JobPriority.NORMAL)
        
        return {"success": True, "job_id": job_id, "message": "Job added to queue"}
    except Exception as e:
        logger.error(f"Failed to add job to queue: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/queue/status/{job_id}")
async def get_queue_job_status(job_id: str):
    job = await queue_client.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    return job


@router.get("/queue/status", response_model=QueueStatusResponse)
async def get_queue_status():
    queue_sizes = await queue_client.get_queue_size()
    is_paused = await redis_manager.client.exists("dlxhub:queue:paused")
    
    return QueueStatusResponse(
        paused=bool(is_paused),
        queue_sizes=queue_sizes,
        stats=await queue_client.get_stats()
    )


@router.get("/queue/pending", response_model=QueueJobListResponse)
async def get_pending_jobs(limit: int = Query(100, ge=1, le=500)):
    jobs = await queue_client.get_pending_jobs(limit)
    return {"jobs": jobs, "total": len(jobs)}


@router.get("/queue/processing", response_model=QueueJobListResponse)
async def get_processing_jobs(limit: int = Query(100, ge=1, le=500)):
    jobs = await queue_client.get_processing_jobs(limit)
    return {"jobs": jobs, "total": len(jobs)}


@router.post("/queue/pause")
async def pause_queue():
    try:
        await redis_manager.client.set("dlxhub:queue:paused", "1")
        return {"success": True, "message": "Queue paused"}
    except Exception as e:
        logger.error(f"Failed to pause queue: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/queue/resume")
async def resume_queue():
    try:
        await redis_manager.client.delete("dlxhub:queue:paused")
        return {"success": True, "message": "Queue resumed"}
    except Exception as e:
        logger.error(f"Failed to resume queue: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/queue/{job_id}")
async def cancel_queue_job(job_id: str):
    success = await queue_client.delete_job(job_id)
    if success:
        return {"success": True, "message": f"Job {job_id} cancelled"}
    raise HTTPException(status_code=404, detail=f"Job {job_id} not found")


@router.post("/queue/{job_id}/retry")
async def retry_queue_job(job_id: str):
    job = await queue_client.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    if job.get("status") != "failed":
        raise HTTPException(status_code=400, detail="Job is not in failed state")
    
    job["status"] = "pending"
    job["retries"] = job.get("retries", 0) + 1
    await queue_client.update_job(job_id, job)
    
    return {"success": True, "message": f"Job {job_id} requeued"}


@router.post("/queue/clear")
async def clear_completed_jobs(days: int = Query(7, ge=1)):
    import time
    cutoff = time.time() - (days * 86400)
    count = await queue_client.clear_completed(cutoff)
    return {"success": True, "cleared_count": count}
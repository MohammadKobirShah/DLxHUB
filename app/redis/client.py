"""
DL x HUB - Redis Queue Client
=============================
High-level queue operations using Redis.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import json
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime

from app.redis.pool import redis_manager

logger = logging.getLogger(__name__)


class QueueClient:
    def __init__(self):
        self.prefix = "dlxhub:queue"
        self.jobs_key = f"{self.prefix}:jobs"
        self.pending_key = f"{self.prefix}:pending"
        self.processing_key = f"{self.prefix}:processing"
        self.completed_key = f"{self.prefix}:completed"
        self.failed_key = f"{self.prefix}:failed"
        self.progress_prefix = f"{self.prefix}:progress"
        self.results_prefix = f"{self.prefix}:results"
        self.stats_key = f"{self.prefix}:stats"
    
    async def initialize(self) -> None:
        await redis_manager.initialize()
        logger.info("Queue client initialized")
    
    async def close(self) -> None:
        await redis_manager.close()
        logger.info("Queue client closed")
    
    async def add_job(self, job_id: str, job_data: Dict[str, Any], priority: int = 1) -> bool:
        try:
            job_data["added_at"] = datetime.utcnow().isoformat()
            job_data["priority"] = priority
            
            await redis_manager.hset(self.jobs_key, job_id, json.dumps(job_data))
            
            score = priority * 1000000 - int(datetime.utcnow().timestamp())
            await redis_manager.zadd(self.pending_key, {job_id: score})
            
            await redis_manager.hincrby(self.stats_key, "jobs_added", 1)
            logger.info(f"Job {job_id} added to queue with priority {priority}")
            return True
        except Exception as e:
            logger.error(f"Failed to add job {job_id}: {e}")
            return False
    
    async def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        try:
            data = await redis_manager.hget(self.jobs_key, job_id)
            return json.loads(data) if data else None
        except Exception as e:
            logger.error(f"Failed to get job {job_id}: {e}")
            return None
    
    async def update_job(self, job_id: str, job_data: Dict[str, Any]) -> bool:
        try:
            await redis_manager.hset(self.jobs_key, job_id, json.dumps(job_data))
            return True
        except Exception as e:
            logger.error(f"Failed to update job {job_id}: {e}")
            return False
    
    async def delete_job(self, job_id: str) -> bool:
        try:
            await redis_manager.hdel(self.jobs_key, job_id)
            await redis_manager.zrem(self.pending_key, job_id)
            await redis_manager.zrem(self.processing_key, job_id)
            await redis_manager.zrem(self.completed_key, job_id)
            await redis_manager.zrem(self.failed_key, job_id)
            return True
        except Exception as e:
            logger.error(f"Failed to delete job {job_id}: {e}")
            return False
    
    async def get_next_job(self) -> Optional[str]:
        try:
            result = await redis_manager.zpopmin(self.pending_key, count=1)
            if result:
                job_id = result[0][0] if isinstance(result[0], tuple) else result[0]
                if isinstance(job_id, bytes):
                    job_id = job_id.decode()
                await redis_manager.zadd(self.processing_key, {job_id: datetime.utcnow().timestamp()})
                return job_id
            return None
        except Exception as e:
            logger.error(f"Failed to get next job: {e}")
            return None
    
    async def complete_job(self, job_id: str) -> bool:
        try:
            await redis_manager.zrem(self.processing_key, job_id)
            await redis_manager.zadd(self.completed_key, {job_id: datetime.utcnow().timestamp()})
            await redis_manager.hincrby(self.stats_key, "jobs_completed", 1)
            logger.info(f"Job {job_id} completed")
            return True
        except Exception as e:
            logger.error(f"Failed to complete job {job_id}: {e}")
            return False
    
    async def fail_job(self, job_id: str, error: str) -> bool:
        try:
            await redis_manager.zrem(self.processing_key, job_id)
            await redis_manager.zadd(self.failed_key, {job_id: datetime.utcnow().timestamp()})
            
            job_data = await self.get_job(job_id)
            if job_data:
                job_data["error"] = error
                job_data["failed_at"] = datetime.utcnow().isoformat()
                await self.update_job(job_id, job_data)
            
            await redis_manager.hincrby(self.stats_key, "jobs_failed", 1)
            logger.error(f"Job {job_id} failed: {error}")
            return True
        except Exception as e:
            logger.error(f"Failed to mark job {job_id} as failed: {e}")
            return False
    
    async def get_queue_size(self) -> Dict[str, int]:
        try:
            return {
                "pending": await redis_manager.zcard(self.pending_key),
                "processing": await redis_manager.zcard(self.processing_key),
                "completed": await redis_manager.zcard(self.completed_key),
                "failed": await redis_manager.zcard(self.failed_key),
                "total": await redis_manager.hlen(self.jobs_key),
            }
        except Exception as e:
            logger.error(f"Failed to get queue size: {e}")
            return {"pending": 0, "processing": 0, "completed": 0, "failed": 0, "total": 0}
    
    async def get_pending_jobs(self, limit: int = 100) -> List[str]:
        try:
            results = await redis_manager.zrange(self.pending_key, 0, limit - 1)
            return [r.decode() if isinstance(r, bytes) else r for r in results]
        except Exception as e:
            logger.error(f"Failed to get pending jobs: {e}")
            return []
    
    async def get_processing_jobs(self, limit: int = 100) -> List[str]:
        try:
            results = await redis_manager.zrange(self.processing_key, 0, limit - 1)
            return [r.decode() if isinstance(r, bytes) else r for r in results]
        except Exception as e:
            logger.error(f"Failed to get processing jobs: {e}")
            return []
    
    async def set_progress(self, job_id: str, progress: Dict[str, Any]) -> bool:
        try:
            key = f"{self.progress_prefix}:{job_id}"
            for k, v in progress.items():
                await redis_manager.hset(key, k, str(v))
            await redis_manager.expire(key, 3600)
            return True
        except Exception as e:
            logger.error(f"Failed to set progress for {job_id}: {e}")
            return False
    
    async def get_progress(self, job_id: str) -> Optional[Dict[str, Any]]:
        try:
            key = f"{self.progress_prefix}:{job_id}"
            data = await redis_manager.hgetall(key)
            return data if data else None
        except Exception as e:
            logger.error(f"Failed to get progress for {job_id}: {e}")
            return None
    
    async def set_result(self, job_id: str, result: Dict[str, Any]) -> bool:
        try:
            key = f"{self.results_prefix}:{job_id}"
            for k, v in result.items():
                await redis_manager.hset(key, k, str(v))
            await redis_manager.expire(key, 86400)
            return True
        except Exception as e:
            logger.error(f"Failed to set result for {job_id}: {e}")
            return False
    
    async def get_result(self, job_id: str) -> Optional[Dict[str, Any]]:
        try:
            key = f"{self.results_prefix}:{job_id}"
            data = await redis_manager.hgetall(key)
            return data if data else None
        except Exception as e:
            logger.error(f"Failed to get result for {job_id}: {e}")
            return None
    
    async def get_stats(self) -> Dict[str, Any]:
        try:
            stats = await redis_manager.hgetall(self.stats_key) if hasattr(redis_manager, 'client') else {}
            queue_sizes = await self.get_queue_size()
            return {"stats": stats, "queues": queue_sizes}
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            return {}
    
    async def clear_completed(self, before_timestamp: float = None) -> int:
        try:
            if before_timestamp is None:
                before_timestamp = datetime.utcnow().timestamp() - 86400
            
            key = self.completed_key
            count = 0
            while True:
                results = await redis_manager.client.zrangebyscore(key, "-inf", before_timestamp, start=0, num=1)
                if not results:
                    break
                job_id = results[0] if isinstance(results[0], str) else results[0].decode()
                await redis_manager.zrem(key, job_id)
                count += 1
                if count > 10000:
                    break
            
            logger.info(f"Cleared {count} completed jobs")
            return count
        except Exception as e:
            logger.error(f"Failed to clear completed jobs: {e}")
            return 0


queue_client = QueueClient()
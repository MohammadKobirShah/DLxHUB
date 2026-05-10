"""
DL x HUB - Download Worker
==========================
Async worker for processing download jobs.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import asyncio
import logging
from datetime import datetime

from app.config import settings
from app.redis.client import queue_client
from app.redis.pool import redis_manager
from app.services.ytdl import ytdlp_service

logger = logging.getLogger(__name__)


class DownloadWorker:
    def __init__(self, worker_id: str = None):
        self.worker_id = worker_id or f"worker-{asyncio.get_running_loop().time():.0f}"
        self.running = False
        self.current_job = None
    
    async def start(self):
        logger.info(f"Starting download worker: {self.worker_id}")
        await redis_manager.initialize()
        self.running = True
        await self._process_loop()
    
    async def stop(self):
        logger.info(f"Stopping download worker: {self.worker_id}")
        self.running = False
    
    async def _process_loop(self):
        while self.running:
            try:
                if await redis_manager.client.exists("dlxhub:queue:paused"):
                    await asyncio.sleep(5)
                    continue
                
                job_id = await queue_client.get_next_job()
                if not job_id:
                    await asyncio.sleep(2)
                    continue
                
                logger.info(f"Worker {self.worker_id} processing job: {job_id}")
                await self._process_job(job_id)
                
            except asyncio.CancelledError:
                logger.info(f"Worker {self.worker_id} cancelled")
                break
            except Exception as e:
                logger.error(f"Worker {self.worker_id} error: {e}")
                await asyncio.sleep(5)
    
    async def _process_job(self, job_id: str):
        logger.info(f"Worker {self.worker_id} processing job: {job_id}")
        self.current_job = job_id
        
        job_data = await queue_client.get_job(job_id)
        if not job_data:
            logger.error(f"Job {job_id} not found")
            return
        
        try:
            await queue_client.set_progress(job_id, {
                "status": "processing",
                "worker": self.worker_id,
                "started_at": datetime.utcnow().isoformat(),
            })
            
            result = await ytdlp_service.download(
                url=job_data["url"],
                download_type=job_data.get("type", "video"),
                quality=job_data.get("quality"),
                output_format=job_data.get("format"),
                thumbnail=True,
                metadata=True,
            )
            
            await queue_client.complete_job(job_id)
            await queue_client.set_result(job_id, {
                "status": "completed",
                "file_path": result.get("file_path"),
                "file_name": result.get("file_name"),
                "file_size": result.get("file_size"),
            })
            
            logger.info(f"Job {job_id} completed successfully")
            
        except Exception as e:
            logger.error(f"Job {job_id} failed: {str(e)}")
            await queue_client.fail_job(job_id, str(e))
        
        finally:
            self.current_job = None
    
    def get_status(self) -> dict:
        return {"worker_id": self.worker_id, "running": self.running, "current_job": self.current_job}


async def run_worker():
    worker = DownloadWorker()
    await worker.start()


if __name__ == "__main__":
    asyncio.run(run_worker())
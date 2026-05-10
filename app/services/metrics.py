"""
DL x HUB - Metrics Service
==========================
Prometheus-style metrics collection.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import time
import logging
from typing import Dict, Optional
from collections import defaultdict

from app.config import settings

logger = logging.getLogger(__name__)


class Metrics:
    def __init__(self):
        self.counters: Dict[str, int] = defaultdict(int)
        self.gauges: Dict[str, float] = {}
        self.histograms: Dict[str, list] = defaultdict(list)
        self.start_time = time.time()
    
    def increment(self, name: str, value: int = 1, labels: Optional[Dict[str, str]] = None):
        key = self._make_key(name, labels)
        self.counters[key] += value
    
    def gauge(self, name: str, value: float, labels: Optional[Dict[str, str]] = None):
        key = self._make_key(name, labels)
        self.gauges[key] = value
    
    def histogram(self, name: str, value: float, labels: Optional[Dict[str, str]] = None):
        key = self._make_key(name, labels)
        self.histograms[key].append(value)
    
    def _make_key(self, name: str, labels: Optional[Dict[str, str]] = None) -> str:
        if not labels:
            return name
        label_str = ",".join(f'{k}="{v}"' for k, v in sorted(labels.items()))
        return f"{name}{{{label_str}}}"
    
    def get_metrics(self) -> str:
        lines = []
        
        lines.append('# HELP dlxhub_build_info DL x HUB build information')
        lines.append('# TYPE dlxhub_build_info gauge')
        lines.append(f'dlxhub_build_info{{version="{settings.VERSION}"}} 1')
        
        uptime = time.time() - self.start_time
        lines.append('# HELP dlxhub_uptime_seconds DL x HUB uptime in seconds')
        lines.append('# TYPE dlxhub_uptime_seconds gauge')
        lines.append(f'dlxhub_uptime_seconds {uptime}')
        
        lines.append('# HELP dlxhub_downloads_total Total downloads')
        lines.append('# TYPE dlxhub_downloads_total counter')
        lines.append(f'dlxhub_downloads_total {self.counters.get("downloads_total", 0)}')
        
        lines.append('# HELP dlxhub_downloads_active Active downloads')
        lines.append('# TYPE dlxhub_downloads_active gauge')
        lines.append(f'dlxhub_downloads_active {self.gauges.get("downloads_active", 0)}')
        
        lines.append('# HELP dlxhub_downloads_failed Total failed downloads')
        lines.append('# TYPE dlxhub_downloads_failed counter')
        lines.append(f'dlxhub_downloads_failed {self.counters.get("downloads_failed", 0)}')
        
        lines.append('# HELP dlxhub_queue_size Current queue size')
        lines.append('# TYPE dlxhub_queue_size gauge')
        lines.append(f'dlxhub_queue_size {self.gauges.get("queue_size", 0)}')
        
        lines.append('# HELP dlxhub_processing_time_seconds Download processing time')
        lines.append('# TYPE dlxhub_processing_time_seconds histogram')
        
        lines.append('# HELP dlxhub_storage_used_bytes Storage used in bytes')
        lines.append('# TYPE dlxhub_storage_used_bytes gauge')
        lines.append(f'dlxhub_storage_used_bytes {self.gauges.get("storage_used_bytes", 0)}')
        
        lines.append('# HELP dlxhub_bandwidth_bytes_total Total bandwidth used')
        lines.append('# TYPE dlxhub_bandwidth_bytes_total counter')
        lines.append(f'dlxhub_bandwidth_bytes_total {self.counters.get("bandwidth_bytes_total", 0)}')
        
        lines.append('# HELP dlxhub_requests_total Total API requests')
        lines.append('# TYPE dlxhub_requests_total counter')
        lines.append(f'dlxhub_requests_total {self.counters.get("requests_total", 0)}')
        
        lines.append('# HELP dlxhub_request_duration_seconds API request duration')
        lines.append('# TYPE dlxhub_request_duration_seconds histogram')
        
        return "\n".join(lines)
    
    def reset(self):
        self.counters.clear()
        self.gauges.clear()
        self.histograms.clear()


metrics = Metrics()


async def track_download_start():
    metrics.increment("downloads_total")
    metrics.gauge("downloads_active", metrics.gauges.get("downloads_active", 0) + 1)


async def track_download_complete(duration: float, size: int):
    active = metrics.gauges.get("downloads_active", 1)
    metrics.gauge("downloads_active", max(0, active - 1))
    metrics.histogram("processing_time", duration)
    metrics.increment("bandwidth_bytes_total", size)


async def track_download_failed():
    metrics.increment("downloads_failed")


async def update_queue_size(size: int):
    metrics.gauge("queue_size", size)


async def update_storage_used(bytes_used: int):
    metrics.gauge("storage_used_bytes", bytes_used)


async def track_request(path: str, duration: float):
    metrics.increment("requests_total")
    metrics.histogram("request_duration", duration, {"path": path})
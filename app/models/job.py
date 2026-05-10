"""
DL x HUB - Job Model
====================
SQLAlchemy model for download jobs.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

from datetime import datetime
from typing import Optional
from enum import Enum

from sqlalchemy import (
    Column, String, Integer, BigInteger, DateTime, Text,
    Boolean, Float, JSON, Enum as SQLEnum, Index
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID

from app.database.base import Base


class DownloadStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DownloadType(str, Enum):
    VIDEO = "video"
    AUDIO = "audio"
    PLAYLIST = "playlist"
    CUSTOM = "custom"


class Job(Base):
    __tablename__ = "jobs"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True)
    url = Column(Text, nullable=False, index=True)
    job_type = Column(SQLEnum(DownloadType, name="download_type_enum"), nullable=False, default=DownloadType.VIDEO)
    status = Column(SQLEnum(DownloadStatus, name="download_status_enum"), nullable=False, default=DownloadStatus.PENDING, index=True)
    
    title = Column(String(500), nullable=True)
    description = Column(Text, nullable=True)
    thumbnail_url = Column(Text, nullable=True)
    uploader = Column(String(500), nullable=True)
    uploader_url = Column(Text, nullable=True)
    duration = Column(Integer, nullable=True)
    view_count = Column(BigInteger, nullable=True)
    like_count = Column(BigInteger, nullable=True)
    
    video_format = Column(String(50), nullable=True)
    quality = Column(String(50), nullable=True)
    output_format = Column(String(20), nullable=True, default="mp4")
    
    file_path = Column(Text, nullable=True)
    file_size = Column(BigInteger, nullable=True)
    file_name = Column(String(500), nullable=True)
    mime_type = Column(String(100), nullable=True)
    
    extractor = Column(String(100), nullable=True)
    extractor_version = Column(String(50), nullable=True)
    
    progress = Column(Float, nullable=True, default=0.0)
    speed = Column(String(50), nullable=True)
    eta = Column(Integer, nullable=True)
    
    error_message = Column(Text, nullable=True)
    error_details = Column(JSON, nullable=True)
    
    retries = Column(Integer, nullable=True, default=0)
    max_retries = Column(Integer, nullable=True, default=3)
    
    priority = Column(Integer, nullable=True, default=1)
    
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    extra_data = Column(JSON, nullable=True)
    
    __table_args__ = (
        Index('idx_jobs_status_created', 'status', 'created_at'),
        Index('idx_jobs_url_status', 'url', 'status'),
        Index('idx_jobs_job_type_status', 'job_type', 'status'),
    )
    
    def __repr__(self):
        return f"<Job {self.id} - {self.status.value}: {self.url[:50]}>"
    
    @property
    def is_active(self) -> bool:
        return self.status in [DownloadStatus.PENDING, DownloadStatus.PROCESSING]
    
    @property
    def is_completed(self) -> bool:
        return self.status == DownloadStatus.COMPLETED
    
    @property
    def is_failed(self) -> bool:
        return self.status == DownloadStatus.FAILED
    
    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "url": self.url,
            "job_type": self.job_type.value if self.job_type else None,
            "status": self.status.value if self.status else None,
            "title": self.title,
            "description": self.description,
            "thumbnail_url": self.thumbnail_url,
            "uploader": self.uploader,
            "uploader_url": self.uploader_url,
            "duration": self.duration,
            "view_count": self.view_count,
            "like_count": self.like_count,
            "format": self.video_format,
            "quality": self.quality,
            "output_format": self.output_format,
            "file_path": self.file_path,
            "file_size": self.file_size,
            "file_name": self.file_name,
            "mime_type": self.mime_type,
            "extractor": self.extractor,
            "progress": self.progress,
            "speed": self.speed,
            "eta": self.eta,
            "error_message": self.error_message,
            "retries": self.retries,
            "priority": self.priority,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "metadata": self.extra_data,
        }
    
    def update_progress(self, progress: float, speed: str = None, eta: int = None) -> None:
        self.progress = min(progress, 100.0)
        if speed:
            self.speed = speed
        if eta is not None:
            self.eta = eta
    
    def mark_started(self) -> None:
        self.status = DownloadStatus.PROCESSING
        self.started_at = datetime.utcnow()
    
    def mark_completed(self, file_path: str = None, file_size: int = None, file_name: str = None) -> None:
        self.status = DownloadStatus.COMPLETED
        self.completed_at = datetime.utcnow()
        self.progress = 100.0
        if file_path:
            self.file_path = file_path
        if file_size:
            self.file_size = file_size
        if file_name:
            self.file_name = file_name
    
    def mark_failed(self, error_message: str, error_details: dict = None) -> None:
        self.status = DownloadStatus.FAILED
        self.completed_at = datetime.utcnow()
        self.error_message = error_message
        if error_details:
            self.error_details = error_details
    
    def mark_cancelled(self) -> None:
        self.status = DownloadStatus.CANCELLED
        self.completed_at = datetime.utcnow()
    
    def can_retry(self) -> bool:
        return self.status == DownloadStatus.FAILED and self.retries < self.max_retries
    
    def increment_retry(self) -> None:
        self.retries += 1
        self.status = DownloadStatus.PENDING
        self.error_message = None
        self.error_details = None
"""
DL x HUB - File Model
=====================
SQLAlchemy model for downloaded files.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column, String, Integer, BigInteger, DateTime, Text,
    Boolean, JSON, Index
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID

from app.database.base import Base


class File(Base):
    __tablename__ = "files"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True)
    job_id = Column(PGUUID(as_uuid=True), nullable=True, index=True)
    
    file_name = Column(String(500), nullable=False, index=True)
    file_path = Column(Text, nullable=False)
    
    file_size = Column(BigInteger, nullable=True)
    mime_type = Column(String(100), nullable=True)
    extension = Column(String(20), nullable=True)
    
    is_video = Column(Boolean, nullable=True, default=False)
    is_audio = Column(Boolean, nullable=True, default=False)
    is_image = Column(Boolean, nullable=True, default=False)
    is_subtitle = Column(Boolean, nullable=True, default=False)
    
    thumbnail_path = Column(Text, nullable=True)
    info_json_path = Column(Text, nullable=True)
    subtitle_paths = Column(JSON, nullable=True)
    
    title = Column(String(500), nullable=True)
    description = Column(Text, nullable=True)
    uploader = Column(String(500), nullable=True)
    upload_date = Column(DateTime, nullable=True)
    
    duration = Column(BigInteger, nullable=True)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    fps = Column(Integer, nullable=True)
    bitrate = Column(Integer, nullable=True)
    
    codec = Column(String(50), nullable=True)
    audio_codec = Column(String(50), nullable=True)
    
    extra_data = Column(JSON, nullable=True)
    tags = Column(JSON, nullable=True)
    
    downloads = Column(BigInteger, nullable=True, default=0)
    last_downloaded_at = Column(DateTime, nullable=True)
    
    is_deleted = Column(Boolean, nullable=True, default=False)
    deleted_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_files_job_id', 'job_id'),
        Index('idx_files_file_name', 'file_name'),
        Index('idx_files_extension', 'extension'),
        Index('idx_files_created_at', 'created_at'),
    )
    
    def __repr__(self):
        return f"<File {self.file_name}>"
    
    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "job_id": str(self.job_id) if self.job_id else None,
            "file_name": self.file_name,
            "file_path": self.file_path,
            "file_size": self.file_size,
            "mime_type": self.mime_type,
            "extension": self.extension,
            "is_video": self.is_video,
            "is_audio": self.is_audio,
            "title": self.title,
            "uploader": self.uploader,
            "duration": self.duration,
            "width": self.width,
            "height": self.height,
            "downloads": self.downloads,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
    
    def increment_downloads(self) -> None:
        self.downloads = (self.downloads or 0) + 1
        self.last_downloaded_at = datetime.utcnow()
    
    def soft_delete(self) -> None:
        self.is_deleted = True
        self.deleted_at = datetime.utcnow()
    
    def get_file_type(self) -> str:
        if self.is_video:
            return "video"
        elif self.is_audio:
            return "audio"
        elif self.is_image:
            return "image"
        elif self.is_subtitle:
            return "subtitle"
        return "unknown"
    
    @staticmethod
    def detect_file_type(extension: str) -> dict:
        video_exts = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".flv", ".wmv"}
        audio_exts = {".mp3", ".m4a", ".flac", ".wav", ".aac", ".ogg", ".opus"}
        image_exts = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
        subtitle_exts = {".srt", ".vtt", ".ttml", ".ass", ".ssa"}
        
        ext = extension.lower() if extension.startswith(".") else f".{extension.lower()}"
        
        return {
            "is_video": ext in video_exts,
            "is_audio": ext in audio_exts,
            "is_image": ext in image_exts,
            "is_subtitle": ext in subtitle_exts,
        }
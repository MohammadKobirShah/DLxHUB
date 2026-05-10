"""
DL x HUB - Configuration Management
===================================
Environment-based configuration with validation and type safety.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field, validator


class Settings(BaseSettings):
    APP_NAME: str = "DL x HUB"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "High-performance media downloading platform"
    DEBUG: bool = Field(False, description="Enable debug mode")
    LOG_LEVEL: str = Field("INFO", description="Logging level")
    
    API_HOST: str = Field("0.0.0.0", description="API host")
    API_PORT: int = Field(8000, ge=1, le=65535, description="API port")
    
    DATABASE_URL: str = Field(
        "postgresql://dlhub:dlhub123@postgres:5432/dlhub",
        description="PostgreSQL connection URL"
    )
    DB_POOL_SIZE: int = Field(10, ge=1, le=100, description="DB connection pool size")
    DB_MAX_OVERFLOW: int = Field(20, ge=0, le=100, description="DB max overflow")
    DB_POOL_TIMEOUT: int = Field(30, ge=5, description="DB pool timeout (seconds)")
    
    REDIS_URL: str = Field("redis://redis:6379/0", description="Redis connection URL")
    REDIS_MAX_CONNECTIONS: int = Field(50, ge=1, description="Max Redis connections")
    REDIS_POOL_SIZE: int = Field(20, ge=1, description="Redis pool size")
    
    DOWNLOAD_DIR: str = Field("/downloads", description="Download directory")
    TEMP_DIR: str = Field("/tmp/dlhub", description="Temporary directory")
    MAX_DOWNLOAD_SIZE: str = Field("5GB", description="Max download size")
    MAX_DURATION: int = Field(7200, ge=60, description="Max duration (seconds)")
    MAX_CONCURRENT_DOWNLOADS: int = Field(10, ge=1, le=50, description="Max concurrent downloads")
    
    YTDLP_FORMAT: str = Field(
        "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        description="Default yt-dlp format"
    )
    YTDLP_AUDIO_FORMAT: str = Field("bestaudio/best", description="Audio format")
    YTDLP_EMBED_THUMBNAIL: bool = Field(True, description="Embed thumbnail")
    YTDLP_ADD_METADATA: bool = Field(True, description="Add metadata")
    YTDLP_EMBED_CHAPTERS: bool = Field(True, description="Embed chapters")
    YTDLP_WRITE_SUBTITLES: bool = Field(True, description="Write subtitles")
    YTDLP_SUBTITLE_LANGS: str = Field("en,.*", description="Subtitle languages")
    YTDLP_EXTRACTOR_RETRIES: int = Field(3, ge=0, description="Extractor retries")
    YTDLP_FRAGMENT_RETRIES: int = Field(5, ge=0, description="Fragment retries")
    YTDLP_RETRIES: int = Field(5, ge=0, description="Total retries")
    
    FFMPEG_THREADS: int = Field(4, ge=1, description="FFmpeg threads")
    FFMPEG_TIMEOUT: int = Field(3600, ge=60, description="FFmpeg timeout (seconds)")
    
    ENABLE_RATE_LIMIT: bool = Field(False, description="Enable rate limiting")
    RATE_LIMIT_PER_MINUTE: int = Field(30, ge=1, description="Rate limit per minute")
    ENABLE_SSRF_PROTECTION: bool = Field(True, description="Enable SSRF protection")
    
    STORAGE_BACKEND: str = Field("local", description="Storage backend")
    STORAGE_PATH: str = Field("/downloads", description="Storage path")
    
    COOKIES_FILE: str = Field("/cookies.txt", description="Cookies file path")
    
    WORKER_COUNT: int = Field(4, ge=1, le=20, description="Number of workers")
    WORKER_TIMEOUT: int = Field(3600, ge=60, description="Worker timeout (seconds)")
    WORKER_SHUTDOWN_TIMEOUT: int = Field(30, ge=5, description="Worker shutdown timeout")
    
    CORS_ALLOWED_ORIGINS: str = Field("", description="Comma-separated allowed origins")
    CORS_ALLOW_CREDENTIALS: bool = Field(True, description="Allow CORS credentials")
    CORS_ALLOW_METHODS: str = Field("GET,POST,PUT,DELETE,OPTIONS", description="Allowed methods")
    CORS_ALLOW_HEADERS: str = Field("*", description="Allowed headers")
    
    METRICS_ENABLED: bool = Field(True, description="Enable Prometheus metrics")
    HEALTH_CHECK_INTERVAL: int = Field(60, ge=10, description="Health check interval (seconds)")
    
    JOB_CLEANUP_DAYS: int = Field(7, ge=1, description="Days to keep completed jobs")
    FILE_CLEANUP_DAYS: int = Field(30, ge=1, description="Days to keep downloaded files")
    
    @validator("LOG_LEVEL")
    def validate_log_level(cls, v: str) -> str:
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v_upper = v.upper()
        if v_upper not in valid_levels:
            raise ValueError(f"LOG_LEVEL must be one of: {valid_levels}")
        return v_upper
    
    @validator("DOWNLOAD_DIR", "TEMP_DIR", "STORAGE_PATH")
    def validate_directories(cls, v: str) -> str:
        if v and not os.path.exists(v):
            try:
                os.makedirs(v, exist_ok=True)
            except OSError:
                pass
        return v
    
    @property
    def cors_origins(self) -> List[str]:
        if not self.CORS_ALLOWED_ORIGINS:
            return ["*"]
        return [origin.strip() for origin in self.CORS_ALLOWED_ORIGINS.split(",") if origin.strip()]
    
    @property
    def is_production(self) -> bool:
        return not self.DEBUG
    
    @property
    def is_development(self) -> bool:
        return self.DEBUG
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"


class DatabaseSettings:
    POOL_SIZE = 10
    MAX_OVERFLOW = 20
    POOL_TIMEOUT = 30
    POOL_RECYCLE = 3600
    POOL_PRE_PING = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
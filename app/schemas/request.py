"""
DL x HUB - Request Schemas
===========================
Pydantic models for API request validation.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, HttpUrl, validator
from enum import Enum


class QualityEnum(str, Enum):
    BEST = "best"
    QUALITY_2160P = "2160p"
    QUALITY_1440P = "1440p"
    QUALITY_1080P = "1080p"
    QUALITY_720P = "720p"
    QUALITY_480P = "480p"
    QUALITY_360P = "360p"
    QUALITY_240P = "240p"
    QUALITY_144P = "144p"


class VideoFormatEnum(str, Enum):
    MP4 = "mp4"
    MKV = "mkv"
    WEBM = "webm"


class AudioFormatEnum(str, Enum):
    MP3 = "mp3"
    M4A = "m4a"
    FLAC = "flac"
    WAV = "wav"
    AAC = "aac"
    OGG = "ogg"


class DownloadTypeEnum(str, Enum):
    VIDEO = "video"
    AUDIO = "audio"
    PLAYLIST = "playlist"
    CUSTOM = "custom"


class JobPriorityEnum(int, Enum):
    LOW = 0
    NORMAL = 1
    HIGH = 2
    CRITICAL = 3


class BaseDownloadRequest(BaseModel):
    url: HttpUrl = Field(..., description="URL to download")
    quality: Optional[str] = Field("best", description="Video quality preset")
    format: Optional[str] = Field(None, description="Output format")
    filename: Optional[str] = Field(None, description="Custom filename template")
    subtitles: Optional[bool] = Field(True, description="Download subtitles")
    thumbnail: Optional[bool] = Field(True, description="Embed thumbnail")
    metadata: Optional[bool] = Field(True, description="Add metadata")
    chapters: Optional[bool] = Field(True, description="Embed chapters")
    
    @validator("quality")
    def validate_quality(cls, v):
        valid_qualities = ["best", "2160p", "1440p", "1080p", "720p", "480p", "360p", "240p", "144p"]
        if v and v not in valid_qualities:
            raise ValueError(f"Quality must be one of: {', '.join(valid_qualities)}")
        return v


class VideoDownloadRequest(BaseDownloadRequest):
    quality: Optional[str] = Field("best", description="Video quality preset")
    format: Optional[str] = Field("mp4", description="Output format")
    
    class Config:
        schema_extra = {
            "example": {
                "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "quality": "1080p",
                "format": "mp4",
                "subtitles": True,
                "thumbnail": True,
                "metadata": True
            }
        }


class AudioDownloadRequest(BaseModel):
    url: HttpUrl = Field(..., description="URL to download")
    format: Optional[str] = Field("mp3", description="Audio format")
    bitrate: Optional[str] = Field("192k", description="Audio bitrate")
    quality: Optional[str] = Field("best", description="Quality (for metadata)")
    thumbnail: Optional[bool] = Field(True, description="Embed thumbnail")
    metadata: Optional[bool] = Field(True, description="Add metadata")
    filename: Optional[str] = Field(None, description="Custom filename")
    
    @validator("format")
    def validate_format(cls, v):
        valid_formats = ["mp3", "m4a", "flac", "wav", "aac", "ogg"]
        if v and v not in valid_formats:
            raise ValueError(f"Format must be one of: {', '.join(valid_formats)}")
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "format": "mp3",
                "bitrate": "320k"
            }
        }


class PlaylistDownloadRequest(BaseModel):
    url: HttpUrl = Field(..., description="Playlist URL")
    quality: Optional[str] = Field("best", description="Video quality")
    format: Optional[str] = Field("mp4", description="Output format")
    start_index: Optional[int] = Field(1, ge=1, description="Start index")
    end_index: Optional[int] = Field(None, ge=1, description="End index")
    max_items: Optional[int] = Field(100, ge=1, le=500, description="Max items")
    subtitles: Optional[bool] = Field(True, description="Download subtitles")
    thumbnail: Optional[bool] = Field(True, description="Embed thumbnail")
    metadata: Optional[bool] = Field(True, description="Add metadata")
    chapters: Optional[bool] = Field(True, description="Embed chapters")
    filename: Optional[str] = Field(None, description="Custom filename")
    
    class Config:
        schema_extra = {
            "example": {
                "url": "https://www.youtube.com/playlist?list=PL123456789",
                "quality": "720p",
                "max_items": 50
            }
        }


class CustomDownloadRequest(BaseModel):
    url: HttpUrl = Field(..., description="URL to download")
    format_string: Optional[str] = Field(None, description="Custom yt-dlp format string")
    output_format: Optional[str] = Field("mp4", description="Merge output format")
    quality: Optional[str] = Field("best", description="Quality preset")
    subtitles: Optional[bool] = Field(True, description="Download subtitles")
    thumbnail: Optional[bool] = Field(True, description="Embed thumbnail")
    metadata: Optional[bool] = Field(True, description="Add metadata")
    chapters: Optional[bool] = Field(True, description="Embed chapters")
    filename: Optional[str] = Field(None, description="Custom filename")
    
    class Config:
        schema_extra = {
            "example": {
                "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                "format_string": "bestvideo[height<=720]+bestaudio",
                "output_format": "mkv"
            }
        }


class RetryJobRequest(BaseModel):
    max_retries: Optional[int] = Field(3, ge=1, le=10, description="Max retry attempts")
    
    class Config:
        schema_extra = {"example": {"max_retries": 5}}


class QueueAddRequest(BaseModel):
    url: HttpUrl = Field(..., description="URL to queue")
    job_type: str = Field("video", description="Type of job")
    priority: Optional[int] = Field(1, ge=0, le=10, description="Job priority")
    schedule_time: Optional[str] = Field(None, description="Schedule time (ISO)")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    quality: Optional[str] = Field(None, description="Quality preset")
    format: Optional[str] = Field(None, description="Output format")


class MediaTranscodeRequest(BaseModel):
    file_path: str = Field(..., description="Path to media file")
    output_format: str = Field(..., description="Target format")
    video_codec: Optional[str] = Field(None, description="Video codec")
    audio_codec: Optional[str] = Field(None, description="Audio codec")
    video_bitrate: Optional[str] = Field(None, description="Video bitrate")
    audio_bitrate: Optional[str] = Field("192k", description="Audio bitrate")
    resolution: Optional[str] = Field(None, description="Target resolution")
    crf: Optional[int] = Field(23, ge=0, le=51, description="CRF value")
    speed_preset: Optional[str] = Field("medium", description="Encoding speed")
    
    class Config:
        schema_extra = {
            "example": {
                "file_path": "/downloads/video.mp4",
                "output_format": "mp4",
                "resolution": "1920x1080",
                "crf": 23
            }
        }


class MediaExtractAudioRequest(BaseModel):
    file_path: str = Field(..., description="Path to video file")
    output_format: str = Field("mp3", description="Audio output format")
    audio_bitrate: Optional[str] = Field("192k", description="Audio bitrate")
    
    @validator("output_format")
    def validate_format(cls, v):
        valid = ["mp3", "m4a", "flac", "wav", "aac", "ogg"]
        if v not in valid:
            raise ValueError(f"Format must be one of: {', '.join(valid)}")
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "file_path": "/downloads/video.mp4",
                "output_format": "mp3",
                "audio_bitrate": "320k"
            }
        }


class MediaMergeRequest(BaseModel):
    input_files: List[str] = Field(..., min_items=2, description="Input files")
    output_filename: str = Field(..., description="Output filename")
    output_format: Optional[str] = Field("mp4", description="Output format")


class MediaTrimRequest(BaseModel):
    file_path: str = Field(..., description="Path to media file")
    start_time: str = Field(..., description="Start time (seconds or HH:MM:SS)")
    end_time: str = Field(..., description="End time")
    output_filename: Optional[str] = Field(None, description="Output filename")


class MediaNormalizeRequest(BaseModel):
    file_path: str = Field(..., description="Path to audio/video file")
    target_loudness: Optional[str] = Field("-16", description="Target loudness LUFS")
    target_peak: Optional[str] = Field("-1.5", description="Target peak dB")
    loudness_range: Optional[str] = Field("11", description="Loudness range LU")


class WebhookConfigRequest(BaseModel):
    url: HttpUrl = Field(..., description="Webhook URL")
    events: List[str] = Field(..., description="Events to trigger")
    secret: Optional[str] = Field(None, description="Webhook secret")
    enabled: bool = Field(True, description="Enable/disable")


class CookieUploadRequest(BaseModel):
    cookies_file: str = Field(..., description="Path to cookies file")
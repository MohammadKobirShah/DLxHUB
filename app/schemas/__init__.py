"""
DL x HUB - Schemas Package
==========================
Pydantic request and response models.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

from app.schemas.request import (
    VideoDownloadRequest,
    AudioDownloadRequest,
    PlaylistDownloadRequest,
    CustomDownloadRequest,
    RetryJobRequest,
    QueueAddRequest,
    MediaTranscodeRequest,
    MediaExtractAudioRequest,
    MediaMergeRequest,
    MediaTrimRequest,
    MediaNormalizeRequest,
    WebhookConfigRequest,
    CookieUploadRequest,
)
from app.schemas.response import (
    JobResponse,
    JobStatusResponse,
    JobListResponse,
    FileResponse,
    FileListResponse,
    SystemStatsResponse,
    HealthResponse,
    VersionResponse,
    StorageResponse,
    FormatListResponse,
    DownloadProgressResponse,
    QueueStatusResponse,
    YouTubeVideoInfoResponse,
    YouTubePlaylistInfoResponse,
    YouTubeChannelInfoResponse,
    ErrorResponse,
    SuccessResponse,
    QueueJobListResponse,
    AdminOverviewResponse,
    JobAnalyticsResponse,
)

__all__ = [
    "VideoDownloadRequest",
    "AudioDownloadRequest",
    "PlaylistDownloadRequest",
    "CustomDownloadRequest",
    "RetryJobRequest",
    "QueueAddRequest",
    "MediaTranscodeRequest",
    "MediaExtractAudioRequest",
    "MediaMergeRequest",
    "MediaTrimRequest",
    "MediaNormalizeRequest",
    "WebhookConfigRequest",
    "CookieUploadRequest",
    "JobResponse",
    "JobStatusResponse",
    "JobListResponse",
    "FileResponse",
    "FileListResponse",
    "SystemStatsResponse",
    "HealthResponse",
    "VersionResponse",
    "StorageResponse",
    "FormatListResponse",
    "DownloadProgressResponse",
    "QueueStatusResponse",
    "YouTubeVideoInfoResponse",
    "YouTubePlaylistInfoResponse",
    "YouTubeChannelInfoResponse",
    "ErrorResponse",
    "SuccessResponse",
    "QueueJobListResponse",
    "AdminOverviewResponse",
    "JobAnalyticsResponse",
]
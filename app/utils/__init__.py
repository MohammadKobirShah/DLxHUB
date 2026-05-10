"""
DL x HUB - Utilities Package
============================
Utility functions and helpers.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

from app.utils.logger import setup_logging, get_logger, LoggerMixin, LogContext
from app.utils.sanitizer import (
    sanitize_filename,
    sanitize_path,
    sanitize_and_validate_path,
    get_safe_filename,
    ensure_unique_filepath,
    safe_join,
    validate_extension,
    is_video_file,
    is_audio_file,
    is_image_file,
    ALLOWED_VIDEO_EXTENSIONS,
    ALLOWED_AUDIO_EXTENSIONS,
    ALLOWED_IMAGE_EXTENSIONS,
)
from app.utils.exceptions import (
    DLxHUBException,
    DownloadError,
    JobNotFoundError,
    ValidationError,
    create_http_exception,
    not_found_error,
    bad_request_error,
    server_error,
)

__all__ = [
    "setup_logging",
    "get_logger",
    "LoggerMixin",
    "LogContext",
    "sanitize_filename",
    "sanitize_path",
    "sanitize_and_validate_path",
    "get_safe_filename",
    "ensure_unique_filepath",
    "safe_join",
    "validate_extension",
    "is_video_file",
    "is_audio_file",
    "is_image_file",
    "ALLOWED_VIDEO_EXTENSIONS",
    "ALLOWED_AUDIO_EXTENSIONS",
    "ALLOWED_IMAGE_EXTENSIONS",
    "DLxHUBException",
    "DownloadError",
    "JobNotFoundError",
    "ValidationError",
    "create_http_exception",
    "not_found_error",
    "bad_request_error",
    "server_error",
]
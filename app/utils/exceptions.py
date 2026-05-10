"""
DL x HUB - Custom Exceptions
============================
Application-specific exceptions with proper hierarchy.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

from typing import Any, Dict, Optional


class DLxHUBException(Exception):
    base_message: str = "DL x HUB Error"
    
    def __init__(self, message: str = None, details: Optional[Dict[str, Any]] = None):
        self.message = message or self.base_message
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "error": self.__class__.__name__,
            "message": self.message,
            "details": self.details
        }


class ConfigurationError(DLxHUBException):
    base_message = "Configuration error"


class DatabaseError(DLxHUBException):
    base_message = "Database error"


class ConnectionPoolError(DatabaseError):
    base_message = "Connection pool error"


class QueryError(DatabaseError):
    base_message = "Database query error"


class RedisError(DLxHUBException):
    base_message = "Redis error"


class RedisConnectionError(RedisError):
    base_message = "Redis connection error"


class RedisPoolError(RedisError):
    base_message = "Redis connection pool error"


class DownloadError(DLxHUBException):
    base_message = "Download error"


class InvalidURLError(DownloadError):
    base_message = "Invalid or unsupported URL"


class URLBlockedError(DownloadError):
    base_message = "URL blocked by SSRF protection"


class UnsupportedExtractorError(DownloadError):
    base_message = "Extractor not supported"


class DownloadTimeoutError(DownloadError):
    base_message = "Download operation timed out"


class FileTooLargeError(DownloadError):
    base_message = "File exceeds maximum size limit"


class DurationTooLongError(DownloadError):
    base_message = "Video duration exceeds maximum limit"


class DownloadFailedError(DownloadError):
    base_message = "Download operation failed"


class JobNotFoundError(DLxHUBException):
    base_message = "Job not found"


class JobCancelledError(DLxHUBException):
    base_message = "Job was cancelled"


class JobInProgressError(DLxHUBException):
    base_message = "Job is already in progress"


class InvalidFormatError(DLxHUBException):
    base_message = "Invalid output format specified"


class FileNotFoundError(DLxHUBException):
    base_message = "File not found"


class PathTraversalError(DLxHUBException):
    base_message = "Path traversal detected"


class StorageError(DLxHUBException):
    base_message = "Storage operation failed"


class QueueError(DLxHUBException):
    base_message = "Queue operation failed"


class QueueEmptyError(QueueError):
    base_message = "Queue is empty"


class WorkerError(DLxHUBException):
    base_message = "Worker process error"


class WorkerTimeoutError(WorkerError):
    base_message = "Worker process timed out"


class MediaProcessingError(DLxHUBException):
    base_message = "Media processing operation failed"


class FFmpegError(MediaProcessingError):
    base_message = "FFmpeg operation failed"


class YTDLPExtractionError(DownloadError):
    base_message = "yt-dlp extraction failed"


class YTDLPDownloadError(DownloadError):
    base_message = "yt-dlp download failed"


class ValidationError(DLxHUBException):
    base_message = "Validation error"


class AuthenticationError(DLxHUBException):
    base_message = "Authentication error"


class PermissionError(DLxHUBException):
    base_message = "Permission denied"


def create_http_exception(status_code: int, message: str, details: Optional[Dict[str, Any]] = None):
    from fastapi import HTTPException
    return HTTPException(
        status_code=status_code,
        detail={"message": message, "details": details or {}}
    )


def not_found_error(resource: str, identifier: Optional[str] = None) -> Exception:
    msg = f"{resource} not found"
    if identifier:
        msg += f": {identifier}"
    return create_http_exception(404, msg)


def bad_request_error(message: str, details: Optional[Dict[str, Any]] = None) -> Exception:
    return create_http_exception(400, message, details)


def server_error(message: str, details: Optional[Dict[str, Any]] = None) -> Exception:
    return create_http_exception(500, message, details)


def service_unavailable_error(message: str) -> Exception:
    return create_http_exception(503, message)
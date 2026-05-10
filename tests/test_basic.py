"""
DL x HUB - Unit Tests
====================
Basic unit tests for DL x HUB.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import pytest
from app.utils.sanitizer import sanitize_filename, sanitize_path, validate_extension


def test_sanitize_filename():
    assert sanitize_filename("test video.mp4") == "test_video.mp4"
    assert sanitize_filename("test:video?.mp4") == "test_video_.mp4"
    assert sanitize_filename("") == "unnamed"
    assert sanitize_filename("a" * 300) == "a" * 200


def test_sanitize_path():
    assert sanitize_path("path/to/file") == "path/to/file"
    assert sanitize_path("path//to////file") == "path/to/file"


def test_validate_extension():
    video_exts = {".mp4", ".mkv", ".webm"}
    assert validate_extension("video.mp4", video_exts) == True
    assert validate_extension("video.avi", video_exts) == False
    assert validate_extension("video.MP4", video_exts) == True


def test_config_loading():
    from app.config import settings
    assert settings.APP_NAME == "DL x HUB"
    assert settings.VERSION == "1.0.0"


def test_download_status():
    from app.models import DownloadStatus
    assert DownloadStatus.PENDING.value == "pending"
    assert DownloadStatus.COMPLETED.value == "completed"


def test_download_type():
    from app.models import DownloadType
    assert DownloadType.VIDEO.value == "video"
    assert DownloadType.AUDIO.value == "audio"


@pytest.mark.asyncio
async def test_ytdlp_service_init():
    from app.services.ytdl import YTDLPService
    service = YTDLPService()
    assert service.download_dir is not None
    assert service.temp_dir is not None


@pytest.mark.asyncio
async def test_ffmpeg_service_init():
    from app.services.ffmpeg import FFmpegService
    service = FFmpegService()
    assert service.timeout > 0
    assert service.threads > 0


def test_metrics_init():
    from app.services.metrics import Metrics
    metrics = Metrics()
    assert metrics.counters is not None
    assert metrics.gauges is not None


def test_queue_client_init():
    from app.redis.client import QueueClient
    client = QueueClient()
    assert client.prefix == "dlxhub:queue"


def test_job_model():
    from app.models import Job, DownloadStatus, DownloadType
    import uuid
    job = Job(
        id=uuid.uuid4(),
        url="https://example.com/video",
        job_type=DownloadType.VIDEO,
        status=DownloadStatus.PENDING
    )
    assert job.is_active == True
    assert job.is_completed == False


def test_file_model():
    from app.models import File
    import uuid
    file = File(
        id=uuid.uuid4(),
        file_name="video.mp4",
        file_path="/downloads/video.mp4"
    )
    assert file.file_name == "video.mp4"


def test_exceptions():
    from app.utils.exceptions import DownloadError, JobNotFoundError
    error = DownloadError("Test error")
    assert error.message == "Test error"
    assert error.base_message == "Download error"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
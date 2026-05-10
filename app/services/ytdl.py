"""
DL x HUB - yt-dlp Service
==========================
Async yt-dlp wrapper with proper non-blocking operations.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import asyncio
import json
import logging
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any, List, Callable, Tuple

from app.config import settings
from app.utils.sanitizer import sanitize_filename, get_safe_filename, ensure_unique_filepath
from app.utils.exceptions import (
    DownloadError, InvalidURLError, DownloadTimeoutError,
    DownloadFailedError, YTDLPExtractionError, FileTooLargeError
)

logger = logging.getLogger(__name__)

VIDEO_QUALITY_PRESETS = {
    "best": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
    "2160p": "bestvideo[height<=2160][ext=mp4]+bestaudio[ext=m4a]/best[height<=2160][ext=mp4]/best",
    "1440p": "bestvideo[height<=1440][ext=mp4]+bestaudio[ext=m4a]/best[height<=1440][ext=mp4]/best",
    "1080p": "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best",
    "720p": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best",
    "480p": "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480][ext=mp4]/best",
    "360p": "bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[height<=360][ext=mp4]/best",
    "240p": "bestvideo[height<=240][ext=mp4]+bestaudio[ext=m4a]/best[height<=240][ext=mp4]/best",
    "144p": "bestvideo[height<=144][ext=mp4]+bestaudio[ext=m4a]/best[height<=144][ext=mp4]/best",
}

AUDIO_FORMAT_PRESETS = {
    "mp3": "bestaudio[ext=m4a]/bestaudio",
    "m4a": "bestaudio",
    "flac": "bestaudio[ext=flac]/bestaudio",
    "wav": "bestaudio",
    "aac": "bestaudio[ext=m4a]/bestaudio",
    "ogg": "bestaudio[ext=ogg]/bestaudio",
}

YTDLP_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

_cached_ytdlp_path: Optional[str] = None


def find_ytdlp_path() -> str:
    global _cached_ytdlp_path
    if _cached_ytdlp_path:
        return _cached_ytdlp_path
    
    possible_paths = [
        "/usr/local/bin/yt-dlp",
        "/usr/bin/yt-dlp",
        "/opt/yt-dlp/yt-dlp",
        shutil.which("yt-dlp"),
    ]
    
    for path in possible_paths:
        if path and os.path.exists(path):
            _cached_ytdlp_path = path
            logger.info(f"Found yt-dlp at: {path}")
            return path
    
    raise RuntimeError("yt-dlp not found in system")


def validate_url(url: str) -> bool:
    if not url:
        return False
    if settings.ENABLE_SSRF_PROTECTION:
        blocked_patterns = [
            "localhost", "127.", "0.", "10.", "172.16.", "172.31.",
            "192.168.", "metadata.google.", "169.254.",
        ]
        url_lower = url.lower()
        for pattern in blocked_patterns:
            if pattern in url_lower:
                return False
    return True


class YTDLPService:
    def __init__(self):
        self.download_dir = settings.DOWNLOAD_DIR
        self.temp_dir = settings.TEMP_DIR
        self.cookies_file = None
        self._ytdlp_path = None
        
        try:
            if os.path.exists(settings.COOKIES_FILE):
                self.cookies_file = settings.COOKIES_FILE
        except Exception:
            pass
        
        try:
            os.makedirs(self.download_dir, exist_ok=True)
        except Exception:
            pass
        
        try:
            os.makedirs(self.temp_dir, exist_ok=True)
        except Exception:
            pass
    
    @property
    def ytdlp_path(self) -> str:
        if self._ytdlp_path is None:
            self._ytdlp_path = find_ytdlp_path()
        return self._ytdlp_path
    
    def _build_base_options(self) -> List[str]:
        opts = [
            "--no-warnings",
            "--no-check-certificate",
            "--no-color",
            f"--user-agent={YTDLP_USER_AGENT}",
        ]
        if self.cookies_file:
            opts.append(f"--cookies={self.cookies_file}")
        return opts
    
    def _get_format_string(self, download_type: str, quality: Optional[str] = None,
                          custom_format: Optional[str] = None) -> str:
        if custom_format:
            return custom_format
        if download_type == "audio":
            return AUDIO_FORMAT_PRESETS.get(settings.YTDLP_AUDIO_FORMAT, "bestaudio")
        if quality and quality in VIDEO_QUALITY_PRESETS:
            return VIDEO_QUALITY_PRESETS[quality]
        return settings.YTDLP_FORMAT
    
    def _get_output_template(self, filename: Optional[str] = None) -> str:
        if filename:
            sanitized = sanitize_filename(filename)
            return os.path.join(self.download_dir, f"{sanitized}.%(ext)s")
        return os.path.join(self.download_dir, "%(title)s-%(id)s.%(ext)s")
    
    def _get_embed_options(self, request_params: Dict[str, Any]) -> List[str]:
        opts = []
        if request_params.get("thumbnail", True):
            opts.append("--embed-thumbnail")
        if request_params.get("metadata", True):
            opts.extend(["--add-metadata", "--metadata-from-title=%(title)s"])
        if request_params.get("chapters", True):
            opts.append("--embed-chapters")
        if request_params.get("subtitles", True):
            opts.extend([
                "--write-subs", "--write-auto-subs",
                "--sub-lang", settings.YTDLP_SUBTITLE_LANGS,
                "--embed-subs",
            ])
        return opts
    
    async def _run_ytdlp_async(self, cmd: List[str], timeout: int = 3600) -> Tuple[int, str, str]:
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self.download_dir,
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )
                return process.returncode, stdout.decode('utf-8', errors='replace'), stderr.decode('utf-8', errors='replace')
            except asyncio.TimeoutError:
                logger.warning(f"yt-dlp process timed out after {timeout}s, killing...")
                try:
                    process.kill()
                    await asyncio.wait_for(process.wait(), timeout=10)
                except asyncio.TimeoutError:
                    logger.error("yt-dlp process did not terminate gracefully")
                raise DownloadTimeoutError(f"Download timed out after {timeout}s")
        except Exception as e:
            logger.error(f"yt-dlp subprocess error: {e}")
            raise
    
    async def get_video_info(self, url: str) -> Dict[str, Any]:
        if not validate_url(url):
            raise InvalidURLError(f"Invalid or blocked URL: {url}")
        
        cmd = [
            self.ytdlp_path,
            "--dump-json",
            "--no-download",
            "--no-playlist",
            *self._build_base_options(),
            url
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ytdlp_async(cmd, timeout=60)
            
            if returncode != 0:
                raise YTDLPExtractionError(f"Failed to extract info: {stderr[:500]}")
            
            return json.loads(stdout)
        except json.JSONDecodeError:
            raise YTDLPExtractionError("Invalid video info response")
        except asyncio.TimeoutError:
            raise DownloadTimeoutError("Video info extraction timed out")
    
    async def get_formats(self, url: str) -> List[Dict[str, Any]]:
        cmd = [
            self.ytdlp_path,
            "--list-formats",
            "--no-download",
            "--no-playlist",
            *self._build_base_options(),
            url
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ytdlp_async(cmd, timeout=60)
            
            if returncode != 0:
                raise YTDLPExtractionError(f"Failed to list formats: {stderr[:500]}")
            
            formats = []
            for line in stdout.split("\n"):
                if re.match(r"^\d+", line):
                    parts = line.split()
                    if len(parts) >= 4:
                        formats.append({
                            "format_id": parts[0],
                            "ext": parts[1],
                            "resolution": parts[2] if len(parts) > 2 else "unknown",
                            "note": " ".join(parts[3:]) if len(parts) > 3 else ""
                        })
            return formats
        except asyncio.TimeoutError:
            raise DownloadTimeoutError("Format listing timed out")
    
    async def get_playlist_info(self, url: str) -> Dict[str, Any]:
        cmd = [
            self.ytdlp_path,
            "--dump-json",
            "--flat-playlist",
            *self._build_base_options(),
            url
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ytdlp_async(cmd, timeout=120)
            
            if returncode != 0:
                raise YTDLPExtractionError(f"Failed to get playlist info: {stderr[:500]}")
            
            videos = []
            for line in stdout.strip().split("\n"):
                if line.strip():
                    try:
                        videos.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
            
            return {"video_count": len(videos), "videos": videos}
        except asyncio.TimeoutError:
            raise DownloadTimeoutError("Playlist info extraction timed out")
    
    async def download(
        self,
        url: str,
        download_type: str = "video",
        quality: Optional[str] = None,
        output_format: Optional[str] = None,
        filename: Optional[str] = None,
        progress_callback: Optional[Callable] = None,
        **kwargs
    ) -> Dict[str, Any]:
        if not validate_url(url):
            raise InvalidURLError(f"Invalid or blocked URL: {url}")
        
        logger.info(f"Starting download: {url} (type: {download_type})")
        
        output_template = self._get_output_template(filename)
        
        cmd = [
            self.ytdlp_path,
            "--output", output_template,
            "--format", self._get_format_string(download_type, quality, kwargs.get("format_string")),
            "--merge-output-format", output_format or ("mp4" if download_type == "video" else "m4a"),
        ]
        
        cmd.extend(self._build_base_options())
        cmd.extend(self._get_embed_options(kwargs))
        
        cmd.extend([
            "--retries", str(settings.YTDLP_RETRIES),
            "--fragment-retries", str(settings.YTDLP_FRAGMENT_RETRIES),
            "--no-abort-on-error",
            "--continue-on-error",
        ])
        
        if download_type == "playlist":
            max_items = kwargs.get("max_items", 100)
            cmd.extend(["--playlist-start", "1", "--playlist-end", str(max_items)])
        
        cmd.append(url)
        
        try:
            returncode, stdout, stderr = await self._run_ytdlp_async(cmd, timeout=settings.WORKER_TIMEOUT)
            
            if returncode != 0:
                error_output = stderr or stdout
                if "HTTP Error 403" in error_output:
                    raise DownloadFailedError("Access forbidden - may require cookies")
                elif "HTTP Error 429" in error_output:
                    raise DownloadFailedError("Rate limited - try again later")
                elif "Video unavailable" in error_output:
                    raise DownloadFailedError("Video is unavailable")
                else:
                    raise DownloadFailedError(f"Download failed: {error_output[:500]}")
            
            output_files = list(Path(self.download_dir).glob("*"))
            output_files = [f for f in output_files if f.is_file() and f.stat().st_size > 0]
            
            if not output_files:
                raise DownloadFailedError("No output file generated")
            
            latest_file = max(output_files, key=lambda x: x.stat().st_mtime)
            
            return {
                "file_path": str(latest_file),
                "file_name": latest_file.name,
                "file_size": latest_file.stat().st_size,
                "extension": latest_file.suffix[1:] if latest_file.suffix else None,
            }
            
        except asyncio.TimeoutError:
            raise DownloadTimeoutError(f"Download timed out after {settings.WORKER_TIMEOUT}s")
        except DownloadError:
            raise
        except Exception as e:
            logger.error(f"Download error: {e}")
            raise DownloadFailedError(f"Download failed: {str(e)}")
    
    async def download_subtitles(self, url: str, languages: Optional[List[str]] = None) -> Dict[str, Any]:
        languages = languages or ["en"]
        
        output_template = os.path.join(self.download_dir, "%(title)s-%(id)s.%(ext)s")
        
        cmd = [
            self.ytdlp_path,
            "--output", output_template,
            "--write-subs", "--write-auto-subs",
            "--sub-lang", ",".join(languages),
            "--skip-download", "--no-playlist",
            *self._build_base_options(),
            url
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ytdlp_async(cmd, timeout=300)
            
            if returncode != 0:
                raise DownloadFailedError(f"Subtitle download failed: {stderr}")
            
            return {"status": "completed", "message": "Subtitles downloaded"}
        except asyncio.TimeoutError:
            raise DownloadTimeoutError("Subtitle download timed out")
    
    def get_version(self) -> str:
        try:
            result = subprocess.run(
                [self.ytdlp_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.stdout.strip()
        except Exception as e:
            logger.error(f"Failed to get yt-dlp version: {e}")
            return "unknown"
    
    def update(self) -> Dict[str, str]:
        logger.info("Updating yt-dlp...")
        try:
            result = subprocess.run(
                [self.ytdlp_path, "-U"],
                capture_output=True,
                text=True,
                timeout=300
            )
            return {
                "success": result.returncode == 0,
                "output": result.stdout + result.stderr
            }
        except Exception as e:
            logger.error(f"Failed to update yt-dlp: {e}")
            return {"success": False, "error": str(e)}


ytdlp_service = YTDLPService()
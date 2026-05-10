"""
DL x HUB - FFmpeg Service
==========================
Media processing with FFmpeg using async operations.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import asyncio
import json
import logging
import shutil
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple

from app.config import settings
from app.utils.sanitizer import sanitize_and_validate_path, is_video_file, is_audio_file
from app.utils.exceptions import FFmpegError, MediaProcessingError, FileNotFoundError

logger = logging.getLogger(__name__)


class FFmpegService:
    def __init__(self):
        self.timeout = settings.FFMPEG_TIMEOUT
        self.threads = settings.FFMPEG_THREADS
        self._ffmpeg_path: Optional[str] = None
        self._ffprobe_path: Optional[str] = None
    
    def _find_binary(self, name: str) -> str:
        path = shutil.which(name)
        if path:
            return path
        
        possible_paths = [
            f"/usr/bin/{name}",
            f"/usr/local/bin/{name}",
            f"/opt/homebrew/bin/{name}",
        ]
        for p in possible_paths:
            if Path(p).exists():
                return p
        
        raise RuntimeError(f"{name} not found in system")
    
    @property
    def ffmpeg_path(self) -> str:
        if self._ffmpeg_path is None:
            self._ffmpeg_path = self._find_binary("ffmpeg")
        return self._ffmpeg_path
    
    @property
    def ffprobe_path(self) -> str:
        if self._ffprobe_path is None:
            self._ffprobe_path = self._find_binary("ffprobe")
        return self._ffprobe_path
    
    async def _run_ffmpeg_async(self, args: List[str], timeout: int = None) -> Tuple[int, str, str]:
        timeout = timeout or self.timeout
        
        try:
            process = await asyncio.create_subprocess_exec(
                *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )
                return process.returncode, stdout.decode('utf-8', errors='replace'), stderr.decode('utf-8', errors='replace')
            except asyncio.TimeoutError:
                logger.warning(f"FFmpeg process timed out after {timeout}s, killing...")
                try:
                    process.kill()
                    await asyncio.wait_for(process.wait(), timeout=10)
                except asyncio.TimeoutError:
                    logger.error("FFmpeg process did not terminate gracefully")
                raise MediaProcessingError(f"FFmpeg operation timed out after {timeout}s")
        except Exception as e:
            logger.error(f"FFmpeg subprocess error: {e}")
            raise FFmpegError(f"FFmpeg subprocess failed: {e}")
    
    async def get_media_info(self, file_path: str) -> Optional[Dict[str, Any]]:
        safe_path = sanitize_and_validate_path(file_path, base_dir=settings.DOWNLOAD_DIR)
        
        if not Path(safe_path).exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        args = [
            self.ffprobe_path,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            safe_path
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ffmpeg_async(args, timeout=60)
            
            if returncode == 0:
                return json.loads(stdout)
            return None
        except Exception as e:
            logger.error(f"Failed to get media info: {e}")
            return None
    
    async def transcode(
        self,
        input_path: str,
        output_path: str,
        video_codec: str = "libx264",
        audio_codec: str = "aac",
        video_bitrate: Optional[str] = None,
        audio_bitrate: str = "192k",
        resolution: Optional[str] = None,
        crf: int = 23,
        preset: str = "medium"
    ) -> Dict[str, Any]:
        safe_input = sanitize_and_validate_path(input_path, base_dir=settings.DOWNLOAD_DIR)
        
        if not Path(safe_input).exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        args = [
            self.ffmpeg_path,
            "-i", safe_input,
            "-c:v", video_codec,
            "-preset", preset,
            "-crf", str(crf),
            "-c:a", audio_codec,
            "-b:a", audio_bitrate,
            "-threads", str(self.threads),
        ]
        
        if video_bitrate:
            args.extend(["-b:v", video_bitrate])
        
        if resolution:
            resolution = resolution.replace("x", ":")
            args.extend(["-vf", f"scale={resolution}"])
        
        args.extend([
            "-movflags", "+faststart",
            "-y",
            output_path
        ])
        
        try:
            returncode, stdout, stderr = await self._run_ffmpeg_async(args)
            
            if returncode == 0:
                return {
                    "success": True,
                    "output_path": output_path,
                    "message": "Transcoding completed"
                }
            return {"success": False, "error": stderr[:500]}
        except asyncio.TimeoutError:
            return {"success": False, "error": "Transcoding timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def extract_audio(
        self,
        input_path: str,
        output_path: str,
        format: str = "mp3",
        bitrate: str = "192k"
    ) -> Dict[str, Any]:
        safe_input = sanitize_and_validate_path(input_path, base_dir=settings.DOWNLOAD_DIR)
        
        if not Path(safe_input).exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        codec_map = {
            "mp3": "libmp3lame",
            "aac": "aac",
            "flac": "flac",
            "wav": "pcm_s16le",
            "ogg": "libvorbis",
        }
        codec = codec_map.get(format, "libmp3lame")
        
        args = [
            self.ffmpeg_path,
            "-i", safe_input,
            "-vn",
            "-c:a", codec,
            "-b:a", bitrate,
            "-threads", str(self.threads),
            "-y",
            output_path
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ffmpeg_async(args)
            
            if returncode == 0:
                return {
                    "success": True,
                    "output_path": output_path,
                    "message": "Audio extraction completed"
                }
            return {"success": False, "error": stderr[:500]}
        except asyncio.TimeoutError:
            return {"success": False, "error": "Audio extraction timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def merge_videos(
        self,
        input_files: List[str],
        output_path: str,
        method: str = "concat"
    ) -> Dict[str, Any]:
        safe_inputs = []
        for f in input_files:
            safe_path = sanitize_and_validate_path(f, base_dir=settings.DOWNLOAD_DIR)
            if not Path(safe_path).exists():
                raise FileNotFoundError(f"Input file not found: {f}")
            safe_inputs.append(safe_path)
        
        if method == "concat":
            temp_list = Path(output_path).parent / "concat_list.txt"
            with open(temp_list, "w") as fl:
                for file in safe_inputs:
                    fl.write(f"file '{file}'\n")
            
            args = [
                self.ffmpeg_path,
                "-f", "concat",
                "-safe", "0",
                "-i", str(temp_list),
                "-c", "copy",
                "-threads", str(self.threads),
                "-y",
                output_path
            ]
            
            try:
                returncode, stdout, stderr = await self._run_ffmpeg_async(args)
                
                temp_list.unlink(missing_ok=True)
                
                if returncode == 0:
                    return {"success": True, "output_path": output_path}
                return {"success": False, "error": stderr[:500]}
            except Exception as e:
                temp_list.unlink(missing_ok=True)
                return {"success": False, "error": str(e)}
        
        return {"success": False, "error": "Unsupported merge method"}
    
    async def trim_media(
        self,
        input_path: str,
        output_path: str,
        start_time: str,
        end_time: str
    ) -> Dict[str, Any]:
        safe_input = sanitize_and_validate_path(input_path, base_dir=settings.DOWNLOAD_DIR)
        
        if not Path(safe_input).exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        args = [
            self.ffmpeg_path,
            "-i", safe_input,
            "-ss", start_time,
            "-to", end_time,
            "-c", "copy",
            "-threads", str(self.threads),
            "-y",
            output_path
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ffmpeg_async(args)
            
            if returncode == 0:
                return {"success": True, "output_path": output_path}
            return {"success": False, "error": stderr[:500]}
        except asyncio.TimeoutError:
            return {"success": False, "error": "Trim operation timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def normalize_audio(
        self,
        input_path: str,
        output_path: str,
        target_loudness: str = "-16",
        target_peak: str = "-1.5",
        loudness_range: str = "11"
    ) -> Dict[str, Any]:
        safe_input = sanitize_and_validate_path(input_path, base_dir=settings.DOWNLOAD_DIR)
        
        if not Path(safe_input).exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        args = [
            self.ffmpeg_path,
            "-i", safe_input,
            "-af", f"loudnorm=I={target_loudness}:TP={target_peak}:LRA={loudness_range}",
            "-c:a", "aac",
            "-b:a", "192k",
            "-threads", str(self.threads),
            "-y",
            output_path
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ffmpeg_async(args)
            
            if returncode == 0:
                return {"success": True, "output_path": output_path}
            return {"success": False, "error": stderr[:500]}
        except asyncio.TimeoutError:
            return {"success": False, "error": "Normalization timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def generate_waveform(
        self,
        input_path: str,
        output_path: str,
        width: int = 800,
        height: int = 200,
        color: str = "blue"
    ) -> Dict[str, Any]:
        safe_input = sanitize_and_validate_path(input_path, base_dir=settings.DOWNLOAD_DIR)
        
        if not Path(safe_input).exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        args = [
            self.ffmpeg_path,
            "-i", safe_input,
            "-filter_complex",
            f"aformat=channel_layouts=mono,showwavespic=s={width}x{height}:colors={color}",
            "-frames:v", "1",
            "-y",
            output_path
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ffmpeg_async(args, timeout=60)
            
            if returncode == 0:
                return {"success": True, "output_path": output_path}
            return {"success": False, "error": stderr[:500]}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def generate_preview(
        self,
        input_path: str,
        output_path: str,
        duration: int = 10,
        width: int = 480,
        start_time: str = "0"
    ) -> Dict[str, Any]:
        safe_input = sanitize_and_validate_path(input_path, base_dir=settings.DOWNLOAD_DIR)
        
        if not Path(safe_input).exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        args = [
            self.ffmpeg_path,
            "-i", safe_input,
            "-ss", start_time,
            "-t", str(duration),
            "-vf", f"scale={width}:-1",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "28",
            "-c:a", "aac",
            "-b:a", "128k",
            "-threads", str(self.threads),
            "-y",
            output_path
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ffmpeg_async(args)
            
            if returncode == 0:
                return {"success": True, "output_path": output_path}
            return {"success": False, "error": stderr[:500]}
        except asyncio.TimeoutError:
            return {"success": False, "error": "Preview generation timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def create_gif(
        self,
        input_path: str,
        output_path: str,
        start_time: str = "0",
        duration: int = 5,
        width: int = 320
    ) -> Dict[str, Any]:
        safe_input = sanitize_and_validate_path(input_path, base_dir=settings.DOWNLOAD_DIR)
        
        if not Path(safe_input).exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        args = [
            self.ffmpeg_path,
            "-i", safe_input,
            "-ss", start_time,
            "-t", str(duration),
            "-vf", f"fps=15,scale={width}:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse",
            "-loop", "0",
            "-y",
            output_path
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ffmpeg_async(args, timeout=120)
            
            if returncode == 0:
                return {"success": True, "output_path": output_path}
            return {"success": False, "error": stderr[:500]}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def take_screenshot(
        self,
        input_path: str,
        output_path: str,
        timestamp: str = "00:00:01"
    ) -> Dict[str, Any]:
        safe_input = sanitize_and_validate_path(input_path, base_dir=settings.DOWNLOAD_DIR)
        
        if not Path(safe_input).exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        args = [
            self.ffmpeg_path,
            "-i", safe_input,
            "-ss", timestamp,
            "-vframes", "1",
            "-y",
            output_path
        ]
        
        try:
            returncode, stdout, stderr = await self._run_ffmpeg_async(args, timeout=30)
            
            if returncode == 0:
                return {"success": True, "output_path": output_path}
            return {"success": False, "error": stderr[:500]}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_version(self) -> str:
        try:
            result = subprocess.run(
                [self.ffmpeg_path, "-version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.stdout.split("\n")[0]
        except Exception:
            return "unknown"


ffmpeg_service = FFmpegService()
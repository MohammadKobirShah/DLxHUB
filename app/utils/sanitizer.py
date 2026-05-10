"""
DL x HUB - Path Sanitizer
==========================
Secure path handling and filename sanitization.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

import os
import re
from pathlib import Path
from typing import Optional, Union


WINDOWS_INVALID_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
CONTROL_CHARS_PATTERN = re.compile(r'[\x00-\x1f\x7f]')
PATH_TRAVERSAL_PATTERN = re.compile(r'(?:^|/)(?:\.{2})+(?:/|$)')


def sanitize_filename(
    filename: str,
    max_length: int = 200,
    replacement: str = "_"
) -> str:
    if not filename:
        return "unnamed"
    
    sanitized = WINDOWS_INVALID_CHARS.sub(replacement, filename)
    sanitized = CONTROL_CHARS_PATTERN.sub(replacement, sanitized)
    sanitized = sanitized.strip(". ")
    sanitized = re.sub(r'\s+', replacement, sanitized)
    sanitized = re.sub(rf'{replacement}+', replacement, sanitized)
    sanitized = sanitized[:max_length]
    
    if not sanitized or sanitized in (".", ".."):
        sanitized = "file"
    
    return sanitized


def sanitize_path(path: str) -> str:
    if not path:
        raise ValueError("Path cannot be empty")
    
    normalized = os.path.normpath(path)
    normalized = re.sub(r'[/\\]+', os.sep, normalized)
    normalized = WINDOWS_INVALID_CHARS.sub("_", normalized)
    normalized = CONTROL_CHARS_PATTERN.sub("_", normalized)
    
    return normalized


def sanitize_and_validate_path(
    path: str,
    base_dir: Optional[str] = None,
    allow_absolute: bool = False
) -> str:
    if not path:
        raise ValueError("Path cannot be empty")
    
    if PATH_TRAVERSAL_PATTERN.search(path):
        raise ValueError("Path traversal detected")
    
    path = sanitize_path(path)
    
    if base_dir:
        base_dir = os.path.abspath(os.path.normpath(base_dir))
        
        if allow_absolute:
            resolved_path = os.path.abspath(path)
        else:
            resolved_path = os.path.abspath(os.path.join(base_dir, path))
        
        if not resolved_path.startswith(base_dir + os.sep) and resolved_path != base_dir:
            raise ValueError(f"Path must be within base directory: {base_dir}")
        
        return resolved_path
    
    return os.path.abspath(path) if allow_absolute else os.path.abspath(os.path.normpath(path))


def get_safe_filename(
    url: str,
    title: Optional[str] = None,
    ext: str = "mp4"
) -> str:
    if title:
        base = sanitize_filename(title)
    else:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        path = parsed.path or parsed.netloc
        base = sanitize_filename(Path(path).stem)
    
    if not base:
        base = "download"
    
    ext = ext.lstrip(".")
    return f"{base}.{ext}"


def validate_extension(filename: str, allowed_extensions: set) -> bool:
    ext = Path(filename).suffix.lower()
    return ext in {f.lower() if f.startswith(".") else f".{f.lower()}" for f in allowed_extensions}


def ensure_unique_filepath(filepath: str, max_attempts: int = 1000) -> str:
    if not os.path.exists(filepath):
        return filepath
    
    path = Path(filepath)
    stem = path.stem
    ext = path.suffix
    directory = path.parent
    
    counter = 1
    while counter <= max_attempts:
        new_path = directory / f"{stem}_{counter}{ext}"
        if not new_path.exists():
            return str(new_path)
        counter += 1
    
    import uuid
    unique_path = directory / f"{stem}_{uuid.uuid4().hex[:8]}{ext}"
    return str(unique_path)


def safe_join(*paths: str, base_dir: Optional[str] = None) -> str:
    joined = os.path.normpath(os.path.join(*paths))
    
    if base_dir:
        base_dir = os.path.abspath(os.path.normpath(base_dir))
        full_path = os.path.abspath(os.path.join(base_dir, joined))
        
        if not full_path.startswith(base_dir + os.sep) and full_path != base_dir:
            raise ValueError("Path traversal detected")
        
        return full_path
    
    return joined


def normalize_path(path: str) -> str:
    return os.path.normpath(path).replace("\\", "/")


def get_relative_path(path: str, base_dir: str) -> str:
    path = os.path.abspath(path)
    base_dir = os.path.abspath(base_dir)
    
    try:
        return os.path.relpath(path, base_dir)
    except ValueError:
        return path


ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mkv", ".webm", ".avi", ".mov", ".flv", ".wmv"}
ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".m4a", ".flac", ".wav", ".aac", ".ogg", ".opus"}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
ALLOWED_SUBTITLE_EXTENSIONS = {".srt", ".vtt", ".ttml", ".ass", ".ssa"}


def is_video_file(filepath: str) -> bool:
    return validate_extension(filepath, ALLOWED_VIDEO_EXTENSIONS)


def is_audio_file(filepath: str) -> bool:
    return validate_extension(filepath, ALLOWED_AUDIO_EXTENSIONS)


def is_image_file(filepath: str) -> bool:
    return validate_extension(filepath, ALLOWED_IMAGE_EXTENSIONS)


def is_subtitle_file(filepath: str) -> bool:
    return validate_extension(filepath, ALLOWED_SUBTITLE_EXTENSIONS)


def get_file_type(filepath: str) -> str:
    if is_video_file(filepath):
        return "video"
    elif is_audio_file(filepath):
        return "audio"
    elif is_image_file(filepath):
        return "image"
    elif is_subtitle_file(filepath):
        return "subtitle"
    return "unknown"
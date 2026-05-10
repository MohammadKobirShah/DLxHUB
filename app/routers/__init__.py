"""
DL x HUB - Routers Package
=========================
API route handlers.

Developer: Md Kobir Shah
GitHub: @MohammadKobirShah
"""

from app.routers.download import router as download_router
from app.routers.queue import router as queue_router
from app.routers.media import router as media_router
from app.routers.youtube import router as youtube_router
from app.routers.admin import router as admin_router
from app.routers.websocket import router as websocket_router
from app.routers.files import router as files_router
from app.routers.system import router as system_router

__all__ = [
    "download_router",
    "queue_router",
    "media_router",
    "youtube_router",
    "admin_router",
    "websocket_router",
    "files_router",
    "system_router",
]
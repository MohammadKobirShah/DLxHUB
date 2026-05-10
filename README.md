# DL x HUB

**High-performance open media downloading platform**

## Features

- **Video Download**: YouTube, Vimeo, and 1000+ sites
- **Audio Extraction**: MP3, M4A, FLAC, WAV, and more
- **Playlist Support**: Download entire playlists automatically
- **Media Processing**: Transcode, trim, merge with FFmpeg
- **Real-time Progress**: WebSocket updates for downloads
- **Queue System**: Redis-backed job queue with priority
- **REST API**: FastAPI with full OpenAPI documentation
- **PostgreSQL**: Persistent job and file storage

## Quick Start

### Docker

```bash
docker-compose up -d
```

### Local Development

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## API Endpoints

### Download
- `POST /api/v1/download/video` - Download video
- `POST /api/v1/download/audio` - Download audio
- `POST /api/v1/download/playlist` - Download playlist
- `GET /api/v1/download/{job_id}` - Get job status

### Queue
- `POST /api/v1/queue/add` - Add to queue
- `GET /api/v1/queue/status` - Queue status
- `POST /api/v1/queue/pause` - Pause queue

### Media
- `POST /api/v1/media/transcode` - Transcode video
- `POST /api/v1/media/extract-audio` - Extract audio
- `POST /api/v1/media/trim` - Trim video

### System
- `GET /api/v1/system/health` - Health check
- `GET /api/v1/system/stats` - System stats

## Configuration

Copy `.env.example` to `.env` and configure:

```env
DATABASE_URL=postgresql://user:pass@host:5432/db
REDIS_URL=redis://host:6379/0
DOWNLOAD_DIR=/downloads
```

## Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run tests
pytest

# Lint
ruff check app/
```

## License

MIT - Md Kobir Shah
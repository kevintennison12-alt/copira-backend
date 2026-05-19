from fastapi import FastAPI, Depends, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import text
import os

from .database import get_db, init_db
from .schemas import HealthResponse
from .predictor import CopyGuardPredictor
from .routers import auth, predict
from .recommender import get_local_library  # Ensure this is updated as per previous step

# Define Media Directory
MEDIA_DIR = os.path.join(os.path.dirname(__file__), "media")
os.makedirs(MEDIA_DIR, exist_ok=True)

app = FastAPI(title="CopyGuard AI API", version="1.0.0")

# CORS Middleware configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Range", "Accept-Ranges", "Content-Length", "Content-Type", "Content-Disposition"],
)

@app.get("/api/library")
async def get_music_library():
    """Returns the list of 10-15 songs available in the backend."""
    tracks = get_local_library()
    if not tracks:
        return {"status": "empty", "tracks": []}
    return {"status": "ok", "tracks": tracks}

@app.get("/media/{filename}")
async def serve_media(filename: str, request: Request):
    """Serve audio files with range request support and download capability."""
    # Security: prevent path traversal
    safe_name = os.path.basename(filename)
    path = os.path.join(MEDIA_DIR, safe_name)

    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="File not found")

    ext = os.path.splitext(safe_name)[1].lower()
    mime = {
        ".wav": "audio/wav", 
        ".mp3": "audio/mpeg",
        ".ogg": "audio/ogg", 
        ".flac": "audio/flac"
    }.get(ext, "audio/mpeg")

    file_size = os.path.getsize(path)
    range_header = request.headers.get("range")

    # Handle Range Requests (For the Playback seeking)
    if range_header:
        try:
            range_val = range_header.replace("bytes=", "")
            parts = range_val.split("-")
            start = int(parts[0]) if parts[0] else 0
            end = int(parts[1]) if parts[1] else file_size - 1
        except Exception:
            start, end = 0, file_size - 1

        end = min(end, file_size - 1)
        chunk_size = end - start + 1

        def iter_file():
            with open(path, "rb") as f:
                f.seek(start)
                remaining = chunk_size
                while remaining > 0:
                    data = f.read(min(65536, remaining))
                    if not data:
                        break
                    remaining -= len(data)
                    yield data

        return StreamingResponse(
            iter_file(),
            status_code=206,
            media_type=mime,
            headers={
                "Content-Range": f"bytes {start}-{end}/{file_size}",
                "Accept-Ranges": "bytes",
                "Content-Length": str(chunk_size),
                "Cache-Control": "public, max-age=86400",
            },
        )

    # Handle Full File Request (For Downloads)
    def iter_full():
        with open(path, "rb") as f:
            while True:
                data = f.read(65536)
                if not data:
                    break
                yield data

    # Use 'attachment' to force download, 'inline' to play in browser
    # We use 'attachment' here so the <a> tag download attribute works reliably
    return StreamingResponse(
        iter_full(),
        media_type=mime,
        headers={
            "Accept-Ranges": "bytes",
            "Content-Length": str(file_size),
            "Cache-Control": "public, max-age=86400",
            "Content-Disposition": f'attachment; filename="{safe_name}"',
        },
    )

# Include existing routers
app.include_router(auth.router)
app.include_router(predict.router)

_predictor = CopyGuardPredictor()

@app.on_event("startup")
def startup():
    init_db()

@app.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "ok",
        "model_loaded": _predictor.model is not None,
        "db_connected": db_ok,
        "version": "1.0.0",
    }
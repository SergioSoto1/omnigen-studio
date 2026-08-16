"""
File serving API routes.

GET /api/files/{filename} — Serve generated files from local storage
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from services.file_service import file_service

router = APIRouter(prefix="/api", tags=["files"])

# Map extensions to MIME types
MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
}


@router.get("/files/{filename}")
async def serve_file(filename: str):
    """Serve a generated file from local storage."""
    path = file_service.get_file_path(filename)

    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    # Determine content type
    suffix = path.suffix.lower()
    media_type = MIME_TYPES.get(suffix, "application/octet-stream")

    return FileResponse(
        path=str(path),
        media_type=media_type,
        filename=filename,
    )

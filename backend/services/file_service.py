"""
File service — handles downloading, storing, and serving generated files.
"""

import logging
import uuid
from pathlib import Path
from typing import Optional

import httpx

from config import settings

logger = logging.getLogger(__name__)


class FileService:
    """Manages local file storage for generated images and videos."""

    def __init__(self) -> None:
        self.storage_dir = settings.storage_dir

    def _generate_filename(self, extension: str = ".png") -> str:
        """Generate a unique filename."""
        return f"{uuid.uuid4().hex}{extension}"

    def _guess_extension(self, content_type: Optional[str], url: str) -> str:
        """Guess file extension from content type or URL."""
        if content_type:
            type_map = {
                "image/png": ".png",
                "image/jpeg": ".jpg",
                "image/webp": ".webp",
                "video/mp4": ".mp4",
                "video/webm": ".webm",
            }
            for mime, ext in type_map.items():
                if mime in content_type:
                    return ext

        # Guess from URL path
        url_lower = url.lower().split("?")[0]
        for ext in [".mp4", ".webm", ".png", ".jpg", ".jpeg", ".webp"]:
            if url_lower.endswith(ext):
                return ext

        return ".png"

    async def download_file(self, url: str) -> str:
        """
        Download a file from a remote URL and save it locally.

        Returns the filename (not the full path) for storage in the DB.
        URLs from providers often expire, so we always download immediately.
        """
        logger.info("Downloading file from %s", url[:100])

        async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()

        content_type = response.headers.get("content-type")
        extension = self._guess_extension(content_type, url)
        filename = self._generate_filename(extension)

        file_path = self.storage_dir / filename
        file_path.write_bytes(response.content)

        logger.info("File saved: %s (%d bytes)", filename, len(response.content))
        return filename

    def get_file_path(self, filename: str) -> Path:
        """Get the full path for a stored file."""
        return self.storage_dir / filename

    def delete_file(self, filename: str) -> bool:
        """Delete a stored file. Returns True if deleted."""
        path = self.storage_dir / filename
        if path.exists():
            path.unlink()
            logger.info("File deleted: %s", filename)
            return True
        return False


# Singleton
file_service = FileService()

"""
ByteDance Provider (Seedream for images, Seedance for video).

Implements the AIProvider interface for BytePlus ModelArk APIs.

API Reference:
- Base URL: https://ark.ap-southeast.bytepluses.com/api/v3
- Auth: Bearer token (API key)
- Image (Seedream): POST /images/generations — near-synchronous
- Video (Seedance): POST /contents/generations/tasks — async (task_id + polling)
- Video status: GET /contents/generations/tasks/{task_id}
"""

import logging
from typing import Any, Optional

import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from config import settings
from schemas.provider import ModelInfo
from services.providers.base import (
    AIProvider,
    GenerationResult,
    ResultType,
    TaskStatus,
)
from services.providers.registry import register_provider

logger = logging.getLogger(__name__)

BASE_URL = "https://ark.ap-southeast.bytepluses.com/api/v3"


class ByteDanceAPIError(Exception):
    """Raised when ByteDance API returns an error."""

    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        super().__init__(f"ByteDance API error {status_code}: {message}")


@register_provider("bytedance")
class ByteDanceProvider(AIProvider):
    """ByteDance provider using Seedream (images) and Seedance (video)."""

    @property
    def name(self) -> str:
        return "bytedance"

    @property
    def display_name(self) -> str:
        return "ByteDance"

    def is_configured(self) -> bool:
        return bool(settings.bytedance_api_key)

    def get_models(self) -> list[ModelInfo]:
        return [
            ModelInfo(
                id="seedream-3-0",
                name="Seedream 3.0",
                description="Fast image generation with good quality",
                supports_image=True,
                supports_video=False,
                supports_image_to_image=True,
                supports_image_to_video=False,
                default_aspect_ratio="1:1",
            ),
            ModelInfo(
                id="seedream-5-0-pro",
                name="Seedream 5.0 Pro",
                description="Highest quality image generation with typography support",
                supports_image=True,
                supports_video=False,
                supports_image_to_image=True,
                supports_image_to_video=False,
                default_aspect_ratio="1:1",
                max_prompt_length=600,
            ),
            ModelInfo(
                id="seedance-2-0",
                name="Seedance 2.0",
                description="Video generation with multimodal inputs",
                supports_image=False,
                supports_video=True,
                supports_image_to_image=False,
                supports_image_to_video=True,
                default_aspect_ratio="16:9",
            ),
        ]

    async def get_auth_headers(self) -> dict[str, str]:
        """ByteDance uses Bearer token authentication."""
        return {
            "Authorization": f"Bearer {settings.bytedance_api_key}",
            "Content-Type": "application/json",
        }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
    )
    async def _request(
        self,
        method: str,
        path: str,
        *,
        json_data: Optional[dict[str, Any]] = None,
        timeout: float = 60.0,
    ) -> dict[str, Any]:
        """Make an authenticated request to BytePlus ModelArk with retries."""
        headers = await self.get_auth_headers()

        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.request(
                method=method,
                url=f"{BASE_URL}{path}",
                headers=headers,
                json=json_data,
            )

        if response.status_code == 429:
            raise ByteDanceAPIError(429, "Rate limit exceeded — retrying")

        if response.status_code == 401:
            raise ByteDanceAPIError(401, "Authentication failed. Check BYTEDANCE_API_KEY.")

        if response.status_code >= 500:
            raise httpx.NetworkError(f"Server error {response.status_code}")

        data = response.json()

        if response.status_code >= 400:
            error_msg = data.get("error", {}).get("message", str(data))
            raise ByteDanceAPIError(response.status_code, error_msg)

        return data

    async def generate_image(
        self,
        prompt: str,
        model: str,
        *,
        negative_prompt: Optional[str] = None,
        aspect_ratio: str = "1:1",
        image_data: Optional[str] = None,
    ) -> GenerationResult:
        """
        Generate an image using Seedream.

        The Seedream API follows an OpenAI-compatible format and
        returns the image data directly (near-synchronous).
        """
        # Convert aspect ratio to size string
        size = self._aspect_ratio_to_size(aspect_ratio)

        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "size": size,
            "n": 1,
            "response_format": "url",
        }

        if negative_prompt:
            payload["negative_prompt"] = negative_prompt

        if image_data:
            payload["image"] = image_data

        logger.info("ByteDance: Generating image (model=%s)", model)
        data = await self._request("POST", "/images/generations", json_data=payload, timeout=120.0)

        # Seedream typically returns immediately with the image URL
        images = data.get("data", [])
        if images and images[0].get("url"):
            file_url = images[0]["url"]
            logger.info("ByteDance: Image generated immediately, url=%s", file_url[:80])
            return GenerationResult(
                result_type=ResultType.IMMEDIATE,
                file_url=file_url,
            )

        # Fallback: check for async task_id
        task_id = data.get("id") or data.get("task_id")
        if task_id:
            logger.info("ByteDance: Image task submitted, task_id=%s", task_id)
            return GenerationResult(
                result_type=ResultType.ASYNC,
                task_id=str(task_id),
                metadata={"generation_type": "image"},
            )

        raise ByteDanceAPIError(0, f"Unexpected response format: {data}")

    async def generate_video(
        self,
        prompt: str,
        model: str,
        *,
        negative_prompt: Optional[str] = None,
        aspect_ratio: str = "16:9",
        duration: int = 5,
        image_data: Optional[str] = None,
    ) -> GenerationResult:
        """
        Generate a video using Seedance.

        Video generation is always async — returns a task_id for polling.
        """
        content_parts: list[dict[str, Any]] = []

        # Add text prompt
        content_parts.append({
            "type": "text",
            "text": prompt,
        })

        # Add reference image if provided
        if image_data:
            content_parts.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{image_data}"},
            })

        payload: dict[str, Any] = {
            "model": model,
            "content": content_parts,
        }

        logger.info("ByteDance: Submitting video generation task (model=%s)", model)
        data = await self._request(
            "POST",
            "/contents/generations/tasks",
            json_data=payload,
            timeout=60.0,
        )

        task_id = data.get("id") or data.get("task_id")
        if not task_id:
            raise ByteDanceAPIError(0, f"No task_id in response: {data}")

        logger.info("ByteDance: Video task submitted, task_id=%s", task_id)
        return GenerationResult(
            result_type=ResultType.ASYNC,
            task_id=str(task_id),
            metadata={"generation_type": "video"},
        )

    async def check_task_status(self, task_id: str) -> TaskStatus:
        """Poll the status of a ByteDance async generation task."""
        data = await self._request("GET", f"/contents/generations/tasks/{task_id}")

        status = data.get("status", "").lower()

        if status in ("succeeded", "completed", "complete"):
            # Extract output URL
            output = data.get("output", {})
            file_url = None

            # Video output
            if isinstance(output, dict):
                video_list = output.get("video_list", [])
                if video_list:
                    file_url = video_list[0].get("url")
                if not file_url:
                    file_url = output.get("url")

            # Direct URL
            if not file_url:
                file_url = data.get("url") or data.get("result_url")

            return TaskStatus(
                is_complete=True,
                progress=100.0,
                file_url=file_url,
            )

        if status in ("failed", "error", "cancelled"):
            error_msg = data.get("error", {}).get("message", "Generation failed")
            return TaskStatus(
                is_failed=True,
                error_message=error_msg,
            )

        # Still processing
        return TaskStatus(
            is_complete=False,
            progress=None,
        )

    @staticmethod
    def _aspect_ratio_to_size(aspect_ratio: str) -> str:
        """Convert aspect ratio string to pixel dimensions for Seedream."""
        size_map = {
            "1:1": "1024x1024",
            "16:9": "1280x720",
            "9:16": "720x1280",
            "4:3": "1024x768",
            "3:4": "768x1024",
            "3:2": "1152x768",
            "2:3": "768x1152",
        }
        return size_map.get(aspect_ratio, "1024x1024")

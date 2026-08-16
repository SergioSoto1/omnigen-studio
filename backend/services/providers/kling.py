"""
Kling AI Provider.

Implements the AIProvider interface for Kling's image and video generation APIs.

API Reference:
- Base URL: https://api-singapore.klingai.com
- Auth: Bearer token
- All generations are async (task_id + polling)
- Image: POST /v1/images/generations
- Video (text): POST /v1/videos/text2video
- Video (image): POST /v1/videos/image2video
- Status: GET /v1/images/generations/{task_id} or /v1/videos/text2video/{task_id}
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

BASE_URL = "https://api-singapore.klingai.com"


class KlingAPIError(Exception):
    """Raised when Kling API returns an error."""

    def __init__(self, status_code: int, message: str, code: int = 0):
        self.status_code = status_code
        self.code = code
        super().__init__(f"Kling API error {status_code} (code={code}): {message}")


@register_provider("kling")
class KlingProvider(AIProvider):
    """Kling AI provider for image and video generation."""

    @property
    def name(self) -> str:
        return "kling"

    @property
    def display_name(self) -> str:
        return "Kling AI"

    def is_configured(self) -> bool:
        return bool(settings.kling_api_key)

    def get_models(self) -> list[ModelInfo]:
        return [
            ModelInfo(
                id="kling-v3",
                name="Kling v3.0",
                description="Latest Kling 3.0 model with cinematic detail and movement",
                supports_image=True,
                supports_video=True,
                supports_image_to_image=True,
                supports_image_to_video=True,
                default_aspect_ratio="16:9",
            ),
            ModelInfo(
                id="kling-v2",
                name="Kling v2.0",
                description="High detail generation model",
                supports_image=True,
                supports_video=True,
                supports_image_to_image=True,
                supports_image_to_video=True,
                default_aspect_ratio="16:9",
            ),
            ModelInfo(
                id="kling-v1-5",
                name="Kling v1.5",
                description="Improved quality and consistency",
                supports_image=True,
                supports_video=True,
                supports_image_to_image=True,
                supports_image_to_video=True,
                default_aspect_ratio="16:9",
            ),
            ModelInfo(
                id="kling-v1",
                name="Kling v1.0",
                description="Standard image and video generation",
                supports_image=True,
                supports_video=True,
                supports_image_to_image=True,
                supports_image_to_video=True,
                default_aspect_ratio="16:9",
            ),
        ]

    async def get_auth_headers(self) -> dict[str, str]:
        """Kling uses Bearer token authentication."""
        return {
            "Authorization": f"Bearer {settings.kling_api_key}",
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
        timeout: float = 30.0,
    ) -> dict[str, Any]:
        """Make an authenticated request to the Kling API with retries."""
        headers = await self.get_auth_headers()

        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.request(
                method=method,
                url=f"{BASE_URL}{path}",
                headers=headers,
                json=json_data,
            )

        if response.status_code == 429:
            raise KlingAPIError(429, "Rate limit exceeded — retrying")

        if response.status_code == 401:
            raise KlingAPIError(401, "Authentication failed. Check KLING_API_KEY.")

        if response.status_code >= 500:
            raise httpx.NetworkError(f"Server error {response.status_code}")

        data = response.json()

        if response.status_code >= 400:
            msg = data.get("message", str(data))
            code = data.get("code", 0)
            raise KlingAPIError(response.status_code, msg, code)

        return data

    async def generate_image(
        self,
        prompt: str,
        model: str,
        *,
        negative_prompt: Optional[str] = None,
        aspect_ratio: str = "16:9",
        image_data: Optional[str] = None,
    ) -> GenerationResult:
        """Submit an image generation task to Kling."""
        payload: dict[str, Any] = {
            "model_name": model,
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "n": 1,
        }

        if negative_prompt:
            payload["negative_prompt"] = negative_prompt

        if image_data:
            # Strip data URL prefix if present (e.g. data:image/png;base64,...)
            clean_image = image_data.split(",", 1)[1] if "," in image_data else image_data
            payload["image"] = clean_image

        logger.info("Kling: Submitting image generation task (model=%s)", model)
        data = await self._request("POST", "/v1/images/generations", json_data=payload)

        task_id = data.get("data", {}).get("task_id", "")
        if not task_id:
            raise KlingAPIError(0, f"No task_id in response: {data}")

        logger.info("Kling: Image task submitted, task_id=%s", task_id)
        return GenerationResult(
            result_type=ResultType.ASYNC,
            task_id=task_id,
            metadata={"generation_type": "image"},
        )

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
        """Submit a video generation task to Kling."""
        endpoint = "/v1/videos/image2video" if image_data else "/v1/videos/text2video"

        payload: dict[str, Any] = {
            "model_name": model,
            "prompt": prompt,
            "aspect_ratio": aspect_ratio,
            "duration": str(duration),
        }

        if negative_prompt:
            payload["negative_prompt"] = negative_prompt

        if image_data:
            clean_image = image_data.split(",", 1)[1] if "," in image_data else image_data
            payload["image"] = clean_image

        logger.info("Kling: Submitting video generation task (model=%s, endpoint=%s)", model, endpoint)
        data = await self._request("POST", endpoint, json_data=payload, timeout=60.0)

        task_id = data.get("data", {}).get("task_id", "")
        if not task_id:
            raise KlingAPIError(0, f"No task_id in response: {data}")

        logger.info("Kling: Video task submitted, task_id=%s", task_id)
        return GenerationResult(
            result_type=ResultType.ASYNC,
            task_id=task_id,
            metadata={"generation_type": "video", "endpoint": endpoint},
        )

    async def check_task_status(self, task_id: str) -> TaskStatus:
        """
        Poll the status of a Kling generation task.

        Kling uses different endpoints for image vs video status,
        but both follow the same response structure.
        We try the image endpoint first, then video.
        """
        # Try image endpoint first
        for path in [
            f"/v1/images/generations/{task_id}",
            f"/v1/videos/text2video/{task_id}",
            f"/v1/videos/image2video/{task_id}",
        ]:
            try:
                data = await self._request("GET", path)
                task_data = data.get("data", {})
                status = task_data.get("task_status", "").lower()

                if status in ("succeed", "completed", "complete"):
                    # Extract file URL from the result
                    images = task_data.get("task_result", {}).get("images", [])
                    videos = task_data.get("task_result", {}).get("videos", [])

                    file_url = None
                    if videos:
                        file_url = videos[0].get("url")
                    elif images:
                        file_url = images[0].get("url")

                    units = task_data.get("final_unit_deduction")
                    units_val = float(units) if units else None

                    return TaskStatus(
                        is_complete=True,
                        progress=100.0,
                        file_url=file_url,
                        metadata={"estimated_cost": units_val},
                    )

                if status in ("failed", "error"):
                    error_msg = task_data.get("task_status_msg", "Generation failed")
                    return TaskStatus(
                        is_failed=True,
                        error_message=error_msg,
                    )

                # Still processing
                progress = task_data.get("progress", None)
                return TaskStatus(
                    is_complete=False,
                    progress=float(progress) if progress is not None else None,
                )

            except KlingAPIError as e:
                if e.status_code == 404:
                    continue  # Try next endpoint
                raise

        # If no endpoint worked
        return TaskStatus(
            is_failed=True,
            error_message=f"Task {task_id} not found on any Kling endpoint",
        )

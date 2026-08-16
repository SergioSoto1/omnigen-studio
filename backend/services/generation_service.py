"""
Generation service — orchestrates the full generation workflow.

1. Receives a generation request
2. Resolves the provider from the registry
3. Calls the appropriate generation method
4. Handles immediate vs async results
5. Creates DB records and triggers polling for async jobs
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Generation, GenerationStatus, GenerationType, Job
from schemas.generation import GenerationRequest
from services.file_service import file_service
from services.providers.base import ResultType
from services.providers.registry import get_provider

logger = logging.getLogger(__name__)


class GenerationService:
    """Coordinates between API requests, providers, and the database."""

    async def start_generation(
        self,
        request: GenerationRequest,
        session: AsyncSession,
    ) -> Generation:
        """
        Start a new generation.

        Returns the Generation ORM object with status set appropriately:
        - COMPLETED if the provider returned an immediate result
        - SUBMITTED if the provider returned a task_id for polling
        """
        # 1. Get the provider (raises KeyError if not registered)
        provider = get_provider(request.provider)

        if not provider.is_configured():
            raise ValueError(
                f"Provider '{request.provider}' is not configured. "
                f"Set the API key in .env file."
            )

        # 2. Create the Generation record
        generation = Generation(
            provider=request.provider,
            model=request.model,
            prompt=request.prompt,
            generation_type=request.generation_type,
            status=GenerationStatus.PENDING,
            parameters={
                "negative_prompt": request.negative_prompt,
                "aspect_ratio": request.aspect_ratio,
                "duration": request.duration,
                "has_image": bool(request.image_data),
            },
        )
        session.add(generation)
        await session.flush()  # Get the ID

        # 3. Call the provider
        try:
            generation.status = GenerationStatus.SUBMITTED

            is_video = request.generation_type in (
                GenerationType.TEXT_TO_VIDEO,
                GenerationType.IMAGE_TO_VIDEO,
            )

            if is_video:
                result = await provider.generate_video(
                    prompt=request.prompt,
                    model=request.model,
                    negative_prompt=request.negative_prompt,
                    aspect_ratio=request.aspect_ratio or "16:9",
                    duration=request.duration or 5,
                    image_data=request.image_data,
                )
            else:
                result = await provider.generate_image(
                    prompt=request.prompt,
                    model=request.model,
                    negative_prompt=request.negative_prompt,
                    aspect_ratio=request.aspect_ratio or "16:9",
                    image_data=request.image_data,
                )

            # 4. Handle result
            if result.result_type == ResultType.IMMEDIATE:
                # Download and save immediately
                filename = await file_service.download_file(result.file_url)
                generation.file_path = filename
                generation.file_url = f"/api/files/{filename}"
                generation.status = GenerationStatus.COMPLETED
                generation.completed_at = datetime.now(timezone.utc)
                logger.info(
                    "Generation %d completed immediately (file=%s)",
                    generation.id,
                    filename,
                )

            elif result.result_type == ResultType.ASYNC:
                # Create a Job record for polling
                generation.status = GenerationStatus.PROCESSING
                job = Job(
                    generation_id=generation.id,
                    provider_task_id=result.task_id,
                    provider_name=request.provider,
                    status=GenerationStatus.PROCESSING,
                )
                session.add(job)
                logger.info(
                    "Generation %d submitted for async processing (task_id=%s)",
                    generation.id,
                    result.task_id,
                )

        except Exception as e:
            generation.status = GenerationStatus.FAILED
            generation.error_message = str(e)
            logger.error("Generation %d failed: %s", generation.id, e)

        return generation


# Singleton
generation_service = GenerationService()

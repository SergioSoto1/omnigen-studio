"""
Generation API routes.

POST /api/generate     — Start a new generation
GET  /api/jobs/{id}    — Check job status
GET  /api/jobs/{id}/stream — SSE stream for real-time status updates
"""

import asyncio
import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.engine import get_session
from database.models import Generation, GenerationStatus, Job
from schemas.generation import GenerationRequest, GenerationResponse, JobStatusResponse
from services.generation_service import generation_service
from services.providers.registry import get_provider

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["generation"])


@router.post("/generate", response_model=GenerationResponse)
async def start_generation(
    request: GenerationRequest,
    session: AsyncSession = Depends(get_session),
) -> GenerationResponse:
    """Start a new image or video generation."""
    try:
        generation = await generation_service.start_generation(request, session)
        await session.commit()

        return GenerationResponse(
            id=generation.id,
            status=generation.status,
            message=(
                "Generation completed"
                if generation.status == GenerationStatus.COMPLETED
                else "Generation started — poll for status"
            ),
        )

    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Generation failed: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Generation failed: {e}")


@router.get("/jobs/{generation_id}", response_model=JobStatusResponse)
async def get_job_status(
    generation_id: int,
    session: AsyncSession = Depends(get_session),
) -> JobStatusResponse:
    """Check the current status of a generation."""
    generation = await session.get(Generation, generation_id)
    if not generation:
        raise HTTPException(status_code=404, detail="Generation not found")

    elapsed = None
    if generation.created_at:
        end = generation.completed_at or datetime.now(timezone.utc)
        elapsed = (end - generation.created_at).total_seconds()

    # Get progress from job if exists
    progress = None
    result = await session.execute(
        select(Job).where(Job.generation_id == generation_id)
    )
    job = result.scalar_one_or_none()
    if job and generation.status == GenerationStatus.PROCESSING:
        # Estimate progress from poll count
        progress = min(95.0, (job.poll_count / 60) * 100)

    if generation.status == GenerationStatus.COMPLETED:
        progress = 100.0

    return JobStatusResponse(
        generation_id=generation.id,
        status=generation.status,
        progress=progress,
        file_url=generation.file_url,
        error_message=generation.error_message,
        elapsed_seconds=elapsed,
    )


@router.get("/jobs/{generation_id}/stream")
async def stream_job_status(
    generation_id: int,
    session: AsyncSession = Depends(get_session),
):
    """
    SSE endpoint for real-time generation status updates.

    Sends events until the generation is completed or failed.
    """
    generation = await session.get(Generation, generation_id)
    if not generation:
        raise HTTPException(status_code=404, detail="Generation not found")

    async def event_generator():
        while True:
            # Open a fresh session for each poll to get current data
            from database.engine import async_session_factory

            async with async_session_factory() as poll_session:
                gen = await poll_session.get(Generation, generation_id)
                if not gen:
                    yield _sse_event({"status": "error", "message": "Generation not found"})
                    break

                elapsed = None
                if gen.created_at:
                    end = gen.completed_at or datetime.now(timezone.utc)
                    elapsed = round((end - gen.created_at).total_seconds(), 1)

                event_data = {
                    "status": gen.status,
                    "file_url": gen.file_url,
                    "error_message": gen.error_message,
                    "elapsed_seconds": elapsed,
                }

                yield _sse_event(event_data)

                # Stop streaming if terminal state
                if gen.status in (GenerationStatus.COMPLETED, GenerationStatus.FAILED):
                    break

            await asyncio.sleep(2)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


def _sse_event(data: dict) -> str:
    """Format a dict as an SSE event string."""
    return f"data: {json.dumps(data)}\n\n"

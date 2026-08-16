"""
Background polling worker for async generation tasks.

Periodically checks all active jobs, polls their provider for status,
and handles completion (download file, update DB).

Uses exponential backoff between polls and respects max poll attempts.
"""

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from config import settings
from database.engine import async_session_factory
from database.models import Generation, GenerationStatus, Job
from services.file_service import file_service
from services.providers.registry import get_provider

logger = logging.getLogger(__name__)

# Track whether the worker is running
_running = False


async def poll_active_jobs() -> None:
    """
    Poll all active jobs once.

    This is called periodically by the polling loop.
    Each job is polled independently so one failure doesn't block others.
    """
    async with async_session_factory() as session:
        # Get all active jobs
        result = await session.execute(
            select(Job).where(
                Job.status.in_([
                    GenerationStatus.SUBMITTED,
                    GenerationStatus.PROCESSING,
                ])
            )
        )
        active_jobs = result.scalars().all()

        if not active_jobs:
            return

        logger.debug("Polling %d active jobs", len(active_jobs))

        for job in active_jobs:
            try:
                await _poll_single_job(job, session)
            except Exception as e:
                logger.error(
                    "Error polling job %d (task_id=%s): %s",
                    job.id,
                    job.provider_task_id,
                    e,
                )
                job.poll_count += 1
                job.last_polled_at = datetime.now(timezone.utc)

                # Mark as failed after too many attempts
                if job.poll_count >= settings.max_poll_attempts:
                    await _mark_job_failed(
                        job, session, f"Max poll attempts reached ({settings.max_poll_attempts})"
                    )

        await session.commit()


async def _poll_single_job(job: Job, session) -> None:
    """Poll a single job and handle the result."""
    provider = get_provider(job.provider_name)

    # Check status with the provider
    task_status = await provider.check_task_status(job.provider_task_id)

    job.poll_count += 1
    job.last_polled_at = datetime.now(timezone.utc)

    if task_status.is_complete and task_status.file_url:
        # Download the file
        filename = await file_service.download_file(task_status.file_url)

        # Update generation record
        generation = await session.get(Generation, job.generation_id)
        if generation:
            generation.file_path = filename
            generation.file_url = f"/api/files/{filename}"
            generation.status = GenerationStatus.COMPLETED
            generation.completed_at = datetime.now(timezone.utc)

            # Save estimated cost / units
            if task_status.metadata.get("estimated_cost") is not None:
                generation.estimated_cost = task_status.metadata["estimated_cost"]

            # Calculate duration
            if generation.created_at:
                delta = generation.completed_at - generation.created_at
                generation.duration_seconds = delta.total_seconds()

        # Mark job as done
        job.status = GenerationStatus.COMPLETED
        job.result_url = task_status.file_url

        logger.info(
            "Job %d completed: task_id=%s, file=%s",
            job.id,
            job.provider_task_id,
            filename,
        )

    elif task_status.is_failed:
        await _mark_job_failed(
            job,
            session,
            task_status.error_message or "Provider reported failure",
        )

    elif task_status.is_complete and not task_status.file_url:
        await _mark_job_failed(
            job, session, "Task completed but no file URL returned"
        )

    else:
        # Still processing
        job.status = GenerationStatus.PROCESSING
        logger.debug(
            "Job %d still processing (poll #%d, progress=%s)",
            job.id,
            job.poll_count,
            task_status.progress,
        )

        # Check max attempts
        if job.poll_count >= settings.max_poll_attempts:
            await _mark_job_failed(
                job,
                session,
                f"Max poll attempts reached ({settings.max_poll_attempts})",
            )


async def _mark_job_failed(job: Job, session, error_message: str) -> None:
    """Mark a job and its generation as failed."""
    job.status = GenerationStatus.FAILED

    generation = await session.get(Generation, job.generation_id)
    if generation:
        generation.status = GenerationStatus.FAILED
        generation.error_message = error_message
        generation.completed_at = datetime.now(timezone.utc)

    logger.warning(
        "Job %d failed: task_id=%s, reason=%s",
        job.id,
        job.provider_task_id,
        error_message,
    )


async def start_polling_loop() -> None:
    """Start the background polling loop. Runs until stopped."""
    global _running
    _running = True

    logger.info(
        "Polling worker started (interval=%ds, max_attempts=%d)",
        settings.poll_interval_seconds,
        settings.max_poll_attempts,
    )

    while _running:
        try:
            await poll_active_jobs()
        except Exception as e:
            logger.error("Polling loop error: %s", e)

        await asyncio.sleep(settings.poll_interval_seconds)


def stop_polling_loop() -> None:
    """Signal the polling loop to stop."""
    global _running
    _running = False
    logger.info("Polling worker stopped")

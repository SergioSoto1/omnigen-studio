"""
History API routes.

GET    /api/history       — List all generations with pagination
GET    /api/history/{id}  — Get single generation details
DELETE /api/history/{id}  — Delete generation and its file
"""

import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from database.engine import get_session
from database.models import Generation, GenerationType
from schemas.generation import GenerationDetail, HistoryListResponse
from services.file_service import file_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["history"])


@router.get("/history", response_model=HistoryListResponse)
async def list_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    provider: Optional[str] = Query(None),
    generation_type: Optional[GenerationType] = Query(None),
    session: AsyncSession = Depends(get_session),
) -> HistoryListResponse:
    """List generations with optional filtering and pagination."""
    # Build query
    query = select(Generation)

    if provider:
        query = query.where(Generation.provider == provider)
    if generation_type:
        query = query.where(Generation.generation_type == generation_type)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Paginate
    query = (
        query
        .order_by(desc(Generation.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    result = await session.execute(query)
    generations = result.scalars().all()

    return HistoryListResponse(
        items=[
            GenerationDetail(
                id=g.id,
                provider=g.provider,
                model=g.model,
                prompt=g.prompt,
                generation_type=g.generation_type,
                status=g.status,
                file_url=g.file_url,
                parameters=g.parameters,
                error_message=g.error_message,
                duration_seconds=g.duration_seconds,
                estimated_cost=g.estimated_cost,
                created_at=g.created_at,
                completed_at=g.completed_at,
            )
            for g in generations
        ],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/history/{generation_id}", response_model=GenerationDetail)
async def get_generation(
    generation_id: int,
    session: AsyncSession = Depends(get_session),
) -> GenerationDetail:
    """Get details of a single generation."""
    generation = await session.get(Generation, generation_id)
    if not generation:
        raise HTTPException(status_code=404, detail="Generation not found")

    return GenerationDetail(
        id=generation.id,
        provider=generation.provider,
        model=generation.model,
        prompt=generation.prompt,
        generation_type=generation.generation_type,
        status=generation.status,
        file_url=generation.file_url,
        parameters=generation.parameters,
        error_message=generation.error_message,
        duration_seconds=generation.duration_seconds,
        estimated_cost=generation.estimated_cost,
        created_at=generation.created_at,
        completed_at=generation.completed_at,
    )


@router.delete("/history/{generation_id}")
async def delete_generation(
    generation_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Delete a generation and its associated file."""
    generation = await session.get(Generation, generation_id)
    if not generation:
        raise HTTPException(status_code=404, detail="Generation not found")

    # Delete file if exists
    if generation.file_path:
        file_service.delete_file(generation.file_path)

    await session.delete(generation)
    return {"message": "Generation deleted"}

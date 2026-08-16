"""
Pydantic schemas for generation requests and responses.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from database.models import GenerationStatus, GenerationType


# ── Request Schemas ──────────────────────────────────────────────

class GenerationRequest(BaseModel):
    """Request to start a new generation."""

    provider: str = Field(..., description="Provider identifier (e.g. 'kling', 'bytedance')")
    model: str = Field(..., description="Model identifier within the provider")
    prompt: str = Field(..., min_length=1, max_length=2000, description="Text prompt")
    generation_type: GenerationType = Field(..., description="Type of generation")
    negative_prompt: Optional[str] = Field(None, max_length=1000)
    aspect_ratio: Optional[str] = Field("16:9", description="Aspect ratio (e.g. '16:9', '1:1')")
    duration: Optional[int] = Field(None, ge=1, le=30, description="Video duration in seconds")
    image_data: Optional[str] = Field(None, description="Base64-encoded source image for img2img/img2vid")


# ── Response Schemas ─────────────────────────────────────────────

class GenerationResponse(BaseModel):
    """Response after starting a generation."""

    id: int
    status: GenerationStatus
    message: str = "Generation started"

    model_config = {"from_attributes": True}


class JobStatusResponse(BaseModel):
    """Current status of a generation job."""

    generation_id: int
    status: GenerationStatus
    progress: Optional[float] = Field(None, ge=0, le=100)
    file_url: Optional[str] = None
    error_message: Optional[str] = None
    elapsed_seconds: Optional[float] = None

    model_config = {"from_attributes": True}


class GenerationDetail(BaseModel):
    """Full details of a completed/in-progress generation."""

    id: int
    provider: str
    model: str
    prompt: str
    generation_type: GenerationType
    status: GenerationStatus
    file_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    parameters: Optional[dict] = None
    error_message: Optional[str] = None
    duration_seconds: Optional[float] = None
    estimated_cost: Optional[float] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class HistoryListResponse(BaseModel):
    """Paginated list of generations."""

    items: list[GenerationDetail]
    total: int
    page: int
    page_size: int

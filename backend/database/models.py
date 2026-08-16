"""
SQLAlchemy ORM models for the generation platform.
"""

import enum
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import ForeignKey, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import JSON


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass


class GenerationStatus(str, enum.Enum):
    """Status of a generation task."""
    PENDING = "pending"
    SUBMITTED = "submitted"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class GenerationType(str, enum.Enum):
    """Type of content being generated."""
    TEXT_TO_IMAGE = "text_to_image"
    IMAGE_TO_IMAGE = "image_to_image"
    TEXT_TO_VIDEO = "text_to_video"
    IMAGE_TO_VIDEO = "image_to_video"


class Generation(Base):
    """A single generation request and its result."""

    __tablename__ = "generations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    provider: Mapped[str] = mapped_column(String(50), index=True)
    model: Mapped[str] = mapped_column(String(100))
    prompt: Mapped[str] = mapped_column(Text)
    generation_type: Mapped[str] = mapped_column(String(30), index=True)
    status: Mapped[str] = mapped_column(
        String(20), default=GenerationStatus.PENDING.value, index=True
    )

    # Result
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    file_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    thumbnail_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Metadata
    parameters: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(nullable=True)
    estimated_cost: Mapped[Optional[float]] = mapped_column(nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc)
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    # Relationships
    job: Mapped[Optional["Job"]] = relationship(
        "Job", back_populates="generation", uselist=False, cascade="all, delete-orphan"
    )


class Job(Base):
    """Tracks async polling jobs for providers that return task_ids."""

    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    generation_id: Mapped[int] = mapped_column(
        ForeignKey("generations.id", ondelete="CASCADE"), unique=True
    )
    provider_task_id: Mapped[str] = mapped_column(String(500))
    provider_name: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(
        String(20), default=GenerationStatus.SUBMITTED.value
    )
    last_polled_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    poll_count: Mapped[int] = mapped_column(default=0)
    result_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)

    # Relationships
    generation: Mapped["Generation"] = relationship("Generation", back_populates="job")

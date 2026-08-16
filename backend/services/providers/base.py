"""
Abstract base class for all AI providers.

Every provider must inherit from AIProvider and implement all abstract methods.
This ensures a uniform interface regardless of the underlying API differences.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from schemas.provider import ModelInfo, ProviderInfo


class ResultType(str, Enum):
    """Whether the generation result is immediately available or requires polling."""
    IMMEDIATE = "immediate"
    ASYNC = "async"


@dataclass
class GenerationResult:
    """
    Result returned by a provider after initiating a generation.

    - IMMEDIATE: `file_url` contains the downloadable URL right away.
    - ASYNC: `task_id` must be used with `check_task_status()` to poll for completion.
    """
    result_type: ResultType
    task_id: Optional[str] = None
    file_url: Optional[str] = None
    metadata: dict = field(default_factory=dict)


@dataclass
class TaskStatus:
    """Status of an async generation task being polled."""
    is_complete: bool = False
    is_failed: bool = False
    progress: Optional[float] = None  # 0-100
    file_url: Optional[str] = None
    error_message: Optional[str] = None
    metadata: dict = field(default_factory=dict)


class AIProvider(ABC):
    """
    Abstract interface that every AI provider must implement.

    Each provider handles its own authentication, endpoint logic,
    and response parsing. The generation service only interacts
    through this interface.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier for this provider (e.g. 'kling')."""
        ...

    @property
    @abstractmethod
    def display_name(self) -> str:
        """Human-readable name (e.g. 'Kling AI')."""
        ...

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if the required API keys are set."""
        ...

    @abstractmethod
    def get_models(self) -> list[ModelInfo]:
        """Return the list of models this provider offers."""
        ...

    def get_info(self) -> ProviderInfo:
        """Return full provider information including models."""
        return ProviderInfo(
            id=self.name,
            name=self.display_name,
            is_configured=self.is_configured(),
            models=self.get_models(),
        )

    @abstractmethod
    async def get_auth_headers(self) -> dict[str, str]:
        """
        Return authentication headers for API requests.
        Each provider implements its own auth mechanism.
        """
        ...

    @abstractmethod
    async def generate_image(
        self,
        prompt: str,
        model: str,
        *,
        negative_prompt: Optional[str] = None,
        aspect_ratio: str = "16:9",
        image_data: Optional[str] = None,
    ) -> GenerationResult:
        """Generate an image. May return immediate or async result."""
        ...

    @abstractmethod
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
        """Generate a video. Typically returns an async result with task_id."""
        ...

    @abstractmethod
    async def check_task_status(self, task_id: str) -> TaskStatus:
        """Poll the status of an async generation task."""
        ...

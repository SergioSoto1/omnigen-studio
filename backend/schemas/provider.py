"""
Pydantic schemas for provider information.
"""

from pydantic import BaseModel


class ModelInfo(BaseModel):
    """Information about a model offered by a provider."""

    id: str
    name: str
    description: str = ""
    supports_image: bool = True
    supports_video: bool = False
    supports_image_to_image: bool = False
    supports_image_to_video: bool = False
    default_aspect_ratio: str = "16:9"
    max_prompt_length: int = 2000


class ProviderInfo(BaseModel):
    """Information about an AI provider and its capabilities."""

    id: str
    name: str
    description: str = ""
    is_configured: bool = False
    models: list[ModelInfo] = []

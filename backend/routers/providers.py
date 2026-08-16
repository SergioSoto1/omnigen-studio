"""
Provider listing API routes.

GET /api/providers — List all registered providers with their capabilities
"""

from fastapi import APIRouter

from schemas.provider import ProviderInfo
from services.providers.registry import get_all_providers

router = APIRouter(prefix="/api", tags=["providers"])


@router.get("/providers", response_model=list[ProviderInfo])
async def list_providers() -> list[ProviderInfo]:
    """
    List all registered providers with their models and capabilities.

    The frontend uses this to dynamically build the provider/model selectors
    without hardcoding anything.
    """
    providers = get_all_providers()
    return [p.get_info() for p in providers]

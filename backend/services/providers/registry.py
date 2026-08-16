"""
Provider registry using the decorator pattern.

No if/else chains. To add a new provider:
1. Create a new file in services/providers/
2. Decorate the class with @register_provider("name")
3. Import it in services/providers/__init__.py

That's it.
"""

from typing import Type

from services.providers.base import AIProvider

# Internal registry — maps provider name → provider class
_PROVIDERS: dict[str, Type[AIProvider]] = {}


def register_provider(name: str):
    """
    Class decorator that registers a provider in the global registry.

    Usage:
        @register_provider("kling")
        class KlingProvider(AIProvider):
            ...
    """

    def decorator(cls: Type[AIProvider]) -> Type[AIProvider]:
        if name in _PROVIDERS:
            raise ValueError(f"Provider '{name}' is already registered")
        _PROVIDERS[name] = cls
        return cls

    return decorator


def get_provider(name: str) -> AIProvider:
    """
    Get an instantiated provider by name.

    Raises KeyError if the provider is not registered.
    """
    if name not in _PROVIDERS:
        available = ", ".join(_PROVIDERS.keys())
        raise KeyError(
            f"Provider '{name}' not found. Available providers: {available}"
        )
    return _PROVIDERS[name]()


def get_all_providers() -> list[AIProvider]:
    """Get instances of all registered providers."""
    return [cls() for cls in _PROVIDERS.values()]


def list_provider_names() -> list[str]:
    """List all registered provider identifiers."""
    return list(_PROVIDERS.keys())

"""Providers package — auto-imports all provider modules for registration."""

from services.providers import registry as _registry  # noqa: F401

# Import every provider module so that @register_provider decorators execute.
# When adding a new provider, just create the file — this block picks it up.
from services.providers import kling  # noqa: F401
from services.providers import bytedance  # noqa: F401

"""Provider-neutral headless agent adapters used by the engagement engine."""

from .base import AgentRunner, available_backends, get_runner
from .parsing import extract_json

__all__ = ["AgentRunner", "available_backends", "extract_json", "get_runner"]

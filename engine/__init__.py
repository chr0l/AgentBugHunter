"""Compatibility facade for the packaged :mod:`cbh.engine` implementation."""

from cbh.engine import Engine, Engagement, Scope, agent

A = agent

__all__ = ["A", "Engine", "Engagement", "Scope", "agent"]

"""Deterministic engagement engine.

All application and safety logic lives in this package. The top-level ``engine/``
directory exposes compatibility entry points for existing scripts and tests.

Public objects are loaded lazily so executing a module with ``runpy`` does not
pre-import the module it is about to execute.
"""

from __future__ import annotations

__all__ = ["Engine", "Engagement", "Scope", "agent"]


def __getattr__(name: str):
    import importlib

    if name == "Engine":
        return importlib.import_module(f"{__name__}.engine").Engine
    if name == "Engagement":
        return importlib.import_module(f"{__name__}.state").Engagement
    if name == "Scope":
        return importlib.import_module(f"{__name__}.scope").Scope
    if name == "agent":
        return importlib.import_module(f"{__name__}.agent")
    raise AttributeError(name)

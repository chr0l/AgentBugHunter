"""Portable harness discovery, installation, and diagnostics.

The public entry points are intentionally small:

    from cbh.harness import install, doctor, resolve_harnesses

Harness-specific path and configuration policy lives in this package rather than
in shell installers or the main CLI.
"""

from .installer import InstallResult, install, uninstall
from .registry import HARNESS_KEYS, detect_harnesses, resolve_harnesses
from .doctor import diagnose

__all__ = [
    "HARNESS_KEYS",
    "InstallResult",
    "detect_harnesses",
    "diagnose",
    "install",
    "resolve_harnesses",
    "uninstall",
]

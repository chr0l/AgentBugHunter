"""Harness definitions, path policy, and detection."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from .models import HarnessPaths, HarnessSpec, InstallScope


HARNESSES: dict[str, HarnessSpec] = {
    "claude": HarnessSpec(
        key="claude",
        display_name="Claude Code",
        aliases=("claude-code", "anthropic"),
        binaries=("claude",),
        supports_native_commands=True,
    ),
    "codex": HarnessSpec(
        key="codex",
        display_name="OpenAI Codex",
        aliases=("openai-codex",),
        binaries=("codex",),
    ),
    "cursor": HarnessSpec(
        key="cursor",
        display_name="Cursor",
        aliases=("cursor-agent",),
        binaries=("cursor-agent", "cursor"),
    ),
    "devin": HarnessSpec(
        key="devin",
        display_name="Devin",
        aliases=("devin-cli", "cognition"),
        binaries=("devin",),
    ),
}

HARNESS_KEYS = tuple(HARNESSES)


def _home(home: str | Path | None = None) -> Path:
    if home is not None:
        return Path(home).expanduser().resolve()
    return Path.home().resolve()


def _config_home(home: Path) -> Path:
    # XDG_CONFIG_HOME is honoured only when the resolved home is the active home.
    active_home = Path.home().resolve()
    configured = os.environ.get("XDG_CONFIG_HOME")
    if configured and home == active_home:
        return Path(configured).expanduser().resolve()
    if sys.platform.startswith("win"):
        return Path(os.environ.get("APPDATA", str(home / "AppData/Roaming")))
    return home / ".config"


def canonical_harness(value: str) -> str:
    needle = value.strip().lower()
    if needle in HARNESSES:
        return needle
    for key, spec in HARNESSES.items():
        if needle in spec.aliases:
            return key
    raise ValueError(f"unknown harness {value!r}; choose from {', '.join(HARNESS_KEYS)}")


def resolve_harnesses(
    values: str | list[str] | tuple[str, ...] | None,
    *,
    home: Path | None = None,
    project_root: Path | None = None,
) -> tuple[str, ...]:
    """Resolve comma-separated or repeated harness names.

    ``all`` returns selected harnesses in stable product order. ``auto`` returns
    harnesses detected by binary or configuration directory. An explicit request
    never silently drops a harness: an unknown name is an error.
    """
    if values is None:
        values = ("auto",)
    if isinstance(values, str):
        raw = [part.strip() for part in values.split(",") if part.strip()]
    else:
        raw = []
        for value in values:
            raw.extend(part.strip() for part in str(value).split(",") if part.strip())

    names: list[str] = []
    for value in raw:
        lowered = value.lower()
        if lowered == "all":
            names.extend(HARNESS_KEYS)
        elif lowered == "auto":
            names.extend(detect_harnesses(home=home, project_root=project_root))
        else:
            names.append(canonical_harness(value))
    return tuple(dict.fromkeys(names))


def detect_harnesses(
    *,
    home: Path | None = None,
    project_root: Path | None = None,
) -> tuple[str, ...]:
    home = _home(home)
    project_root = Path(project_root or Path.cwd()).expanduser().resolve()
    found: list[str] = []
    for key, spec in HARNESSES.items():
        if any(shutil.which(binary) for binary in spec.binaries):
            found.append(key)
            continue
        if any(_scope_paths(key, scope, home, project_root).root.exists()
               for scope in (InstallScope.USER, InstallScope.PROJECT)):
            found.append(key)
    return tuple(found)


def _scope_paths(
    harness: str,
    scope: InstallScope,
    home: Path,
    project_root: Path,
) -> HarnessPaths:
    if harness not in HARNESSES:
        raise ValueError(f"unknown harness {harness!r}")

    if scope is InstallScope.PROJECT:
        base = project_root
        if harness == "claude":
            root = base / ".claude"
            return HarnessPaths(
                harness, scope, root, root / "skills", root / "commands",
                base / "CLAUDE.md", base / ".mcp.json",
            )
        if harness == "codex":
            return HarnessPaths(
                harness, scope, base / ".codex", base / ".agents/skills", None,
                base / "AGENTS.md", base / ".codex/config.toml",
            )
        if harness == "cursor":
            return HarnessPaths(
                harness, scope, base / ".cursor", base / ".agents/skills", None,
                base / ".cursor/rules/cbh.mdc", base / ".cursor/mcp.json",
            )
        if harness == "devin":
            return HarnessPaths(
                harness, scope, base / ".devin", base / ".agents/skills", None,
                base / ".devin/rules/cbh.md", base / ".devin/mcp_config.json",
            )

    config = _config_home(home)
    if harness == "claude":
        root = home / ".claude"
        return HarnessPaths(
            harness, scope, root, root / "skills", root / "commands",
            home / ".claude/CLAUDE.md", home / ".claude.json",
        )
    if harness == "codex":
        codex_home = Path(os.environ.get("CODEX_HOME", str(home / ".codex"))).expanduser()
        return HarnessPaths(
            harness, scope, codex_home, home / ".agents/skills", None,
            codex_home / "AGENTS.md", codex_home / "config.toml",
        )
    if harness == "cursor":
        root = home / ".cursor"
        return HarnessPaths(
            harness, scope, root, home / ".agents/skills", None,
            root / "rules/cbh.mdc", root / "mcp.json",
        )
    if harness == "devin":
        root = config / "devin"
        return HarnessPaths(
            harness, scope, root, home / ".agents/skills", None,
            root / "AGENTS.md", root / "mcp_config.json",
        )
    raise AssertionError("unreachable harness path branch")


def harness_paths(
    harness: str,
    scope: InstallScope,
    *,
    home: str | Path | None = None,
    project_root: str | Path | None = None,
) -> HarnessPaths:
    return _scope_paths(
        canonical_harness(harness),
        scope,
        _home(home),
        Path(project_root or Path.cwd()).expanduser().resolve(),
    )

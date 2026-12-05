"""Typed configuration objects shared by the harness adapters."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Mapping, Sequence


class InstallScope(str, Enum):
    USER = "user"
    PROJECT = "project"


@dataclass(frozen=True)
class HarnessSpec:
    key: str
    display_name: str
    aliases: tuple[str, ...]
    binaries: tuple[str, ...]
    project_shared_skills: bool = False
    supports_native_commands: bool = False
    supports_mcp: bool = True


@dataclass(frozen=True)
class HarnessPaths:
    harness: str
    scope: InstallScope
    root: Path
    skills: Path
    commands: Path | None
    rules: Path
    mcp_config: Path | None


@dataclass(frozen=True)
class McpServer:
    name: str
    command: str | None = None
    args: tuple[str, ...] = ()
    env: Mapping[str, str] = field(default_factory=dict)
    url: str | None = None

    def as_stdio(self) -> dict:
        value: dict = {"command": self.command or "", "args": list(self.args)}
        if self.env:
            value["env"] = dict(self.env)
        return value

    def as_cursor(self) -> dict:
        if self.url:
            return {"url": self.url}
        return self.as_stdio()

    def as_devin(self) -> dict:
        if self.url:
            return {"url": self.url}
        return self.as_stdio()

    def as_claude(self) -> dict:
        if self.url:
            return {"type": "http", "url": self.url}
        return self.as_stdio()


@dataclass(frozen=True)
class InstallRequest:
    source_root: Path
    harnesses: tuple[str, ...]
    scope: InstallScope
    home: Path
    project_root: Path
    dry_run: bool = False
    with_commands: bool = True
    mcp_servers: tuple[McpServer, ...] = ()
    normalize_frontmatter: bool = False


@dataclass
class InstallResult:
    harness: str
    paths: list[Path] = field(default_factory=list)
    changed: list[Path] = field(default_factory=list)
    skipped: list[Path] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Diagnostic:
    harness: str
    display_name: str
    detected: bool
    installed: bool
    skills: int
    scope: InstallScope
    skills_path: Path
    rules_path: Path
    mcp_path: Path | None
    status: str
    details: Sequence[str] = ()

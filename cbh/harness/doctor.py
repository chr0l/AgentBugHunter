"""Read-only harness and bundle diagnostics."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from .models import Diagnostic, InstallScope
from .registry import HARNESSES, harness_paths


def _count_skills(path: Path) -> int:
    if not path.is_dir():
        return 0
    return sum(1 for _ in path.glob("*/SKILL.md"))


def diagnose(
    *,
    home: Path,
    project_root: Path,
    scope: InstallScope = InstallScope.USER,
    harnesses: tuple[str, ...] | None = None,
) -> list[Diagnostic]:
    results: list[Diagnostic] = []
    for harness in harnesses or tuple(HARNESSES):
        spec = HARNESSES[harness]
        paths = harness_paths(harness, scope, home=home, project_root=project_root)
        binary = next((found for name in spec.binaries if (found := shutil.which(name))), None)
        skills = _count_skills(paths.skills)
        details: list[str] = []
        if binary:
            details.append(f"binary: {binary}")
        if skills:
            details.append(f"skills: {skills}")
        if paths.rules.is_file():
            details.append(f"rules: {paths.rules}")
        if paths.mcp_config and paths.mcp_config.is_file():
            details.append(f"mcp: {paths.mcp_config}")
        if skills and (binary or paths.root.exists()):
            status = "ready"
        elif skills:
            status = "installed"
        elif binary or paths.root.exists():
            status = "harness-found-no-skills"
        else:
            status = "not-found"
        results.append(
            Diagnostic(
                harness=harness,
                display_name=spec.display_name,
                detected=bool(binary or paths.root.exists()),
                installed=bool(skills),
                skills=skills,
                scope=scope,
                skills_path=paths.skills,
                rules_path=paths.rules,
                mcp_path=paths.mcp_config,
                status=status,
                details=tuple(details),
            )
        )
    return results


def diagnostics_json(results: list[Diagnostic]) -> str:
    payload = []
    for item in results:
        payload.append(
            {
                "harness": item.harness,
                "display_name": item.display_name,
                "detected": item.detected,
                "installed": item.installed,
                "skills": item.skills,
                "scope": item.scope.value,
                "skills_path": str(item.skills_path),
                "rules_path": str(item.rules_path),
                "mcp_path": str(item.mcp_path) if item.mcp_path else None,
                "status": item.status,
                "details": list(item.details),
            }
        )
    return json.dumps(payload, indent=2)

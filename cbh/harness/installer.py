"""Install the portable CBH bundle into supported coding harnesses."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .content import CURSOR_RULE, DEVIN_RULE, MANAGED_RULE, render_command_skill
from .files import FileManager, tree_digest
from .mcp import merge_json_servers, render_toml_block
from .models import InstallRequest, InstallResult, InstallScope
from .registry import HARNESSES, harness_paths


MANIFEST_VERSION = 1


def _manifest_path(cbh_home: Path) -> Path:
    return cbh_home / "install-manifest.json"


def _load_manifest(path: Path) -> dict:
    if not path.is_file():
        return {"version": MANIFEST_VERSION, "records": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"version": MANIFEST_VERSION, "records": []}
    if not isinstance(data, dict) or data.get("version") != MANIFEST_VERSION:
        return {"version": MANIFEST_VERSION, "records": []}
    if not isinstance(data.get("records"), list):
        data["records"] = []
    return data


def _normalize_frontmatter(text: str) -> str:
    opening = text.find("---\n")
    if opening < 0:
        return text
    end = text.find("\n---\n", opening + 4)
    if end < 0:
        return text
    lines = text[opening + 4:end].splitlines()
    out: list[str] = []
    changed = False
    for line in lines:
        if re.match(r"^(sources|report_count):\s*", line):
            changed = True
            continue
        match = re.match(r"^description:\s*(.*?)\s*$", line)
        if match:
            value = match.group(1)
            quoted = len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'"
            inner = value[1:-1] if quoted else value
            if len(inner) > 1024:
                cut = inner[:1019].rsplit(" ", 1)[0].rstrip(" ,;:—-")
                escaped = cut.replace("\\", "\\\\").replace('"', '\\"')
                line = f'description: "{escaped}…"'
                changed = True
        out.append(line)
    if not changed:
        return text
    return text[:opening + 4] + "\n".join(out) + text[end:]


def _skill_source(source_root: Path) -> Path:
    source = source_root / "skills"
    if not source.is_dir() or not any(source.glob("*/SKILL.md")):
        raise FileNotFoundError(
            f"{source} does not contain a skill catalog. "
            "Run cbh install from a AgentBugHunter clone or plugin checkout."
        )
    return source


def _rule_content(harness: str) -> str:
    if harness == "cursor":
        return CURSOR_RULE
    if harness == "devin":
        return DEVIN_RULE
    return MANAGED_RULE


def _write_json_servers(
    files: FileManager,
    path: Path,
    harness: str,
    request: InstallRequest,
    result: InstallResult,
) -> None:
    if not request.mcp_servers:
        return
    servers = {
        server.name: server.as_claude() if harness == "claude" else server.as_cursor()
        for server in request.mcp_servers
    }
    try:
        merged = merge_json_servers(path, servers)
    except ValueError as exc:
        result.warnings.append(str(exc))
        return
    before = path.read_text(encoding="utf-8") if path.is_file() else None
    rendered = json.dumps(merged, indent=2, ensure_ascii=False) + "\n"
    if before != rendered:
        files.atomic_write(path, rendered)
        result.changed.append(path)


def _install_mcp(
    harness: str,
    paths,
    files: FileManager,
    request: InstallRequest,
    result: InstallResult,
) -> None:
    if not request.mcp_servers or paths.mcp_config is None:
        return
    path = paths.mcp_config
    if harness in ("cursor", "devin", "claude"):
        _write_json_servers(files, path, harness, request, result)
        return
    if harness == "codex":
        block = render_toml_block(request.mcp_servers)
        if files.upsert_block(path, "codex-mcp", block):
            result.changed.append(path)


def _write_command_skill(
    files: FileManager,
    destination: Path,
    content: str,
) -> bool:
    skill_file = destination / "SKILL.md"
    before = skill_file.read_text(encoding="utf-8") if skill_file.is_file() else None
    if before == content:
        return False
    if not files.dry_run:
        destination.mkdir(parents=True, exist_ok=True)
    files.atomic_write(skill_file, content)
    return True


def install(request: InstallRequest) -> list[InstallResult]:
    """Install skills, rules, commands, and optional MCP configs.

    Project-scoped Codex, Cursor, and Devin share ``.agents/skills`` so the same
    agent skill is not copied three times into a repository.
    """
    source_root = request.source_root.expanduser().resolve()
    source_skills = _skill_source(source_root)
    files = FileManager(
        home=request.home,
        project_root=request.project_root,
        dry_run=request.dry_run,
    )
    manifest_path = _manifest_path(files.cbh_home)
    manifest = _load_manifest(manifest_path)
    records_by_harness = {
        (record.get("harness"), record.get("scope")): record
        for record in manifest["records"]
        if isinstance(record, dict)
    }

    results: dict[str, InstallResult] = {
        harness: InstallResult(harness=harness) for harness in request.harnesses
    }
    prepared: dict[tuple[str, str], list[dict]] = {}

    for harness in request.harnesses:
        result = results[harness]
        spec = HARNESSES[harness]
        paths = harness_paths(
            harness,
            request.scope,
            home=request.home,
            project_root=request.project_root,
        )
        result.paths.extend([paths.skills, paths.rules])
        shared_key = (str(paths.skills.resolve()), request.scope.value)

        if shared_key not in prepared:
            owned: list[dict] = []
            for skill_dir in sorted(p for p in source_skills.iterdir() if p.is_dir()):
                destination = paths.skills / skill_dir.name
                if files.replace_tree(skill_dir, destination):
                    result.changed.append(destination)
                else:
                    result.skipped.append(destination)

            if request.normalize_frontmatter and not files.dry_run:
                for destination in paths.skills.glob("*/SKILL.md"):
                    original = destination.read_text(encoding="utf-8")
                    normalized = _normalize_frontmatter(original)
                    if normalized != original:
                        files.atomic_write(destination, normalized)
                        result.changed.append(destination)

            for skill_dir in sorted(p for p in source_skills.iterdir() if p.is_dir()):
                destination = paths.skills / skill_dir.name
                owned.append(
                    {
                        "path": str(destination),
                        "digest": tree_digest(destination) if destination.is_dir()
                        else tree_digest(skill_dir),
                    }
                )

            if request.with_commands and not spec.supports_native_commands:
                commands_dir = source_root / "commands"
                if commands_dir.is_dir():
                    for command in sorted(commands_dir.glob("*.md")):
                        name, content = render_command_skill(command)
                        destination = paths.skills / name
                        if _write_command_skill(files, destination, content):
                            result.changed.append(destination)
                        owned.append(
                            {
                                "path": str(destination),
                                "digest": tree_digest(destination)
                                if destination.is_dir() else "",
                            }
                        )
            elif request.with_commands and spec.supports_native_commands:
                commands_dir = source_root / "commands"
                if commands_dir.is_dir() and paths.commands is not None:
                    for command in sorted(commands_dir.glob("*.md")):
                        destination = paths.commands / command.name
                        if files.replace_file(command, destination):
                            result.changed.append(destination)
                        else:
                            result.skipped.append(destination)
            prepared[shared_key] = owned

        rule_content = _rule_content(harness)
        if files.upsert_block(paths.rules, "harness-rules", rule_content):
            result.changed.append(paths.rules)
        if harness == "cursor" and request.scope is InstallScope.USER:
            result.warnings.append(
                "Cursor Editor User Rules are configured in Cursor settings; "
                "the generated ~/.cursor/rules file is used by CLI/self-hosted workers. "
                "Use --project for an automatically loaded .cursor/rules/cbh.mdc."
            )
        _install_mcp(harness, paths, files, request, result)

        record = {
            "harness": harness,
            "scope": request.scope.value,
            "source_root": str(source_root),
            "skills_path": str(paths.skills),
            "owned": prepared[shared_key],
            "commands_path": str(paths.commands) if paths.commands else None,
            "command_files": [
                str(paths.commands / path.name)
                for path in sorted((source_root / "commands").glob("*.md"))
            ] if paths.commands and paths.commands.is_dir() else [],
            "rule_path": str(paths.rules),
            "rule_marker": "harness-rules",
            "mcp_path": str(paths.mcp_config) if paths.mcp_config else None,
            "mcp_servers": [server.name for server in request.mcp_servers],
        }
        records_by_harness[(harness, request.scope.value)] = record

    manifest["records"] = list(records_by_harness.values())
    if not request.dry_run:
        files.write_json(manifest_path, manifest)
    return [results[name] for name in request.harnesses]


def uninstall(
    *,
    home: Path,
    project_root: Path,
    harnesses: tuple[str, ...] | None = None,
    scope: InstallScope | None = None,
    dry_run: bool = False,
) -> list[InstallResult]:
    """Remove only manifest-owned files.

    Modified skill directories are retained and reported. This intentionally
    fails safe rather than deleting operator-authored changes.
    """
    files = FileManager(home=home, project_root=project_root, dry_run=dry_run)
    manifest_path = _manifest_path(files.cbh_home)
    manifest = _load_manifest(manifest_path)
    selected: list[dict] = []
    remaining: list[dict] = []
    wanted = set(harnesses or ())
    for record in manifest["records"]:
        if not isinstance(record, dict):
            continue
        if wanted and record.get("harness") not in wanted:
            remaining.append(record)
            continue
        if scope is not None and record.get("scope") != scope.value:
            remaining.append(record)
            continue
        selected.append(record)

    results = [
        InstallResult(harness=str(record.get("harness", "unknown")))
        for record in selected
    ]
    by_harness = {result.harness: result for result in results}
    other_skill_paths = {
        str(item.get("path"))
        for record in remaining
        for item in record.get("owned", [])
        if isinstance(item, dict)
    }
    other_rule_paths = {
        (record.get("rule_path"), record.get("rule_marker"))
        for record in remaining
    }
    for record in selected:
        result = by_harness[str(record.get("harness", "unknown"))]
        for item in record.get("owned", []):
            path = Path(str(item.get("path", "")))
            if not path.name or str(path) in other_skill_paths:
                continue
            if path.is_dir() and item.get("digest") and tree_digest(path) != item["digest"]:
                result.warnings.append(f"kept modified skill directory: {path}")
                continue
            if files.remove_tree(path):
                result.changed.append(path)
        for command in record.get("command_files", []):
            path = Path(command)
            if path.is_file() and files.remove_file(path):
                result.changed.append(path)
        rule_key = (record.get("rule_path"), record.get("rule_marker"))
        if rule_key not in other_rule_paths and record.get("rule_path"):
            path = Path(record["rule_path"])
            if files.remove_block(path, str(record.get("rule_marker"))):
                result.changed.append(path)
        mcp_path = record.get("mcp_path")
        if mcp_path and record.get("mcp_servers"):
            same_path = any(other.get("mcp_path") == mcp_path for other in remaining)
            if not same_path:
                path = Path(mcp_path)
                if path.suffix == ".toml":
                    if files.remove_block(path, "codex-mcp"):
                        result.changed.append(path)
                elif path.is_file():
                    try:
                        data = json.loads(path.read_text(encoding="utf-8"))
                        servers = data.get("mcpServers", {})
                        if isinstance(servers, dict):
                            for name in record["mcp_servers"]:
                                servers.pop(name, None)
                            files.write_json(path, data)
                            result.changed.append(path)
                    except (OSError, ValueError):
                        result.warnings.append(f"left unreadable MCP config: {path}")
        result.paths.append(Path(str(record.get("skills_path", ""))))

    manifest["records"] = remaining
    if not dry_run:
        files.write_json(manifest_path, manifest)
    return results

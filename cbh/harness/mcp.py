"""MCP server construction and provider-specific config rendering."""

from __future__ import annotations

import json
import os
from pathlib import Path

from .models import McpServer


def hackerone_server(source_root: Path) -> McpServer:
    env = {
        key: os.environ[key]
        for key in ("HACKERONE_API_USERNAME", "HACKERONE_API_TOKEN")
        if os.environ.get(key)
    }
    server = source_root / "mcp" / "hackerone" / "server.py"
    return McpServer(
        name="hackerone",
        command="python3",
        args=(str(server),),
        env=env,
    )


def burp_server(*, url: str | None = None, command: str | None = None,
                args: tuple[str, ...] = ()) -> McpServer:
    return McpServer(name="burp", command=command, args=args, url=url)


def discover_burp(home: Path) -> McpServer | None:
    """Reuse an existing Burp MCP definition from Claude's user config."""
    for candidate in (home / ".claude.json", home / ".claude/settings.json"):
        if not candidate.is_file():
            continue
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        stack = [data]
        while stack:
            value = stack.pop()
            if isinstance(value, dict):
                for key, item in value.items():
                    if (
                        key.lower() == "burp"
                        and isinstance(item, dict)
                        and (item.get("command") or item.get("url"))
                    ):
                        return McpServer(
                            name="burp",
                            command=str(item["command"]) if item.get("command") else None,
                            args=tuple(str(arg) for arg in item.get("args", [])),
                            env={str(k): str(v) for k, v in item.get("env", {}).items()},
                            url=str(item["url"]) if item.get("url") else None,
                        )
                    if isinstance(item, (dict, list)):
                        stack.append(item)
            elif isinstance(value, list):
                stack.extend(item for item in value if isinstance(item, (dict, list)))
    return None


def merge_json_servers(path: Path, servers: dict[str, dict]) -> dict:
    if path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"{path} must contain a JSON object")
    else:
        data = {}
    existing = data.setdefault("mcpServers", {})
    if not isinstance(existing, dict):
        raise ValueError(f"{path}: mcpServers must contain an object")
    existing.update(servers)
    return data


def render_toml_block(servers: tuple[McpServer, ...]) -> str:
    lines = ["# Managed by cbh. Edit outside this block for local customizations."]
    for server in servers:
        lines.extend(("", f"[mcp_servers.{server.name}]"))
        if server.url:
            lines.append(f"url = {json.dumps(server.url)}")
        else:
            lines.append(f"command = {json.dumps(server.command or '')}")
            lines.append("args = [" + ", ".join(json.dumps(a) for a in server.args) + "]")
        if server.env:
            lines.extend(("", f"[mcp_servers.{server.name}.env]"))
            for key, value in server.env.items():
                lines.append(f"{json.dumps(key)} = {json.dumps(value)}")
    return "\n".join(lines)

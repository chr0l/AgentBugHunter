"""Agent runner interface and provider registry."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from abc import ABC
from pathlib import Path
from typing import Iterable

from .parsing import extract_json


class AgentRunner(ABC):
    key = ""
    binaries: tuple[str, ...] = ()

    def command(
        self,
        task: str,
        *,
        model: str | None,
        max_turns: int,
        skills_on: bool,
        cwd: Path,
    ) -> tuple[list[str], dict]:
        raise NotImplementedError

    def parse(
        self,
        stdout: str,
        stderr: str,
        returncode: int,
        elapsed: float,
        context: dict,
    ) -> dict:
        result = stdout.strip()
        return {
            "result": result,
            "error": None if returncode == 0 else f"exit:{returncode}",
            "duration_s": round(elapsed, 1),
            "stderr": stderr[-500:] if stderr else "",
        }

    def available(self) -> str | None:
        override = os.environ.get(f"CBH_{self.key.upper()}_BIN")
        if override:
            return override
        return next((found for name in self.binaries if (found := shutil.which(name))), None)

    def run(
        self,
        task: str,
        *,
        model: str | None = None,
        max_turns: int = 40,
        timeout: int = 600,
        skills_on: bool = False,
        cwd: Path | None = None,
    ) -> dict:
        started = time.time()
        cwd = (cwd or Path.cwd()).resolve()
        command, context = self.command(
            task,
            model=model,
            max_turns=max_turns,
            skills_on=skills_on,
            cwd=cwd,
        )
        return self._execute(command, cwd=cwd, timeout=timeout, started=started, context=context)

    def _execute(
        self,
        command: list[str],
        *,
        cwd: Path,
        timeout: int,
        started: float,
        context: dict,
    ) -> dict:
        try:
            process = subprocess.run(
                command,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return {
                "result": "",
                "error": "timeout",
                "duration_s": round(time.time() - started, 1),
            }
        except (FileNotFoundError, OSError) as exc:
            return {
                "result": "",
                "error": f"exec:{exc}",
                "duration_s": round(time.time() - started, 1),
            }
        return self._finalize(self.parse(
            process.stdout,
            process.stderr,
            process.returncode,
            time.time() - started,
            context,
        ))

    @staticmethod
    def _finalize(result: dict) -> dict:
        text = result.get("result", "").lower()
        if (
            ("usage limit" in text or "session limit" in text)
            and extract_json(result.get("result", "")) is None
        ):
            result["error"] = "rate-limited"
        return result


class ClaudeRunner(AgentRunner):
    key = "claude"
    binaries = ("claude",)

    def command(self, task, *, model, max_turns, skills_on, cwd):
        binary = os.environ.get("CBH_CLAUDE_BIN") or "claude"
        config = Path(os.environ.get("CBH_BURP_MCP_CONFIG", cwd / "burp-mcp.json"))
        has_burp = config.is_file()
        allowed_tools = [
            "Bash(curl:*)", "Bash(python3:*)", "Bash(jq:*)",
            "Bash(openssl:*)", "Bash(base64:*)",
        ]
        if has_burp:
            allowed_tools.extend(
                [
                    "mcp__burp__send_http1_request",
                    "mcp__burp__send_http2_request",
                    "mcp__burp__get_collaborator_interactions",
                    "mcp__burp__generate_collaborator_payload",
                ]
            )
        command = [
            binary,
            "-p",
            task,
            "--mcp-config",
            str(config) if has_burp else '{"mcpServers":{}}',
            "--strict-mcp-config",
            "--permission-mode",
            "bypassPermissions",
            "--allowedTools",
            " ".join(allowed_tools),
            "--max-turns",
            str(max_turns),
            "--output-format",
            "json",
        ]
        if model:
            command.extend(["--model", model])
        if not skills_on:
            command.append("--disable-slash-commands")
        return command, {}

    def parse(self, stdout, stderr, returncode, elapsed, context):
        try:
            data = json.loads(stdout)
            result = data.get("result") or ""
            error = None
            lowered = result.lower()
            limited = "usage limit" in lowered or "session limit" in lowered
            if limited and (data.get("is_error") or returncode):
                error = "rate-limited"
            elif data.get("is_error"):
                error = data.get("subtype") or "agent-error"
            elif returncode:
                error = f"exit:{returncode}"
            return {
                "result": result,
                "cost_usd": data.get("total_cost_usd"),
                "num_turns": data.get("num_turns"),
                "error": error,
                "duration_s": round(elapsed, 1),
            }
        except Exception as exc:
            return {
                "result": stdout[:300],
                "error": f"parse:{exc}",
                "duration_s": round(elapsed, 1),
            }


class _LastMessageRunner(AgentRunner):
    def _message_from_events(self, events: Iterable[dict]) -> str:
        messages: list[str] = []
        for event in events:
            item = event.get("item")
            if isinstance(item, dict):
                kind = item.get("type") or item.get("item_type")
                if kind in ("agent_message", "assistant_message", "message"):
                    text = item.get("text") or item.get("content") or item.get("message")
                    if isinstance(text, str):
                        messages.append(text)
            for key in ("result", "message", "text"):
                value = event.get(key)
                if isinstance(value, str) and key == "result":
                    messages.append(value)
        return messages[-1] if messages else ""


class CodexRunner(_LastMessageRunner):
    key = "codex"
    binaries = ("codex",)

    def command(self, task, *, model, max_turns, skills_on, cwd):
        binary = os.environ.get("CBH_CODEX_BIN") or "codex"
        command = [binary, "exec", "--json", "--color", "never", "-C", str(cwd)]
        if model:
            command.extend(["--model", model])
        command.extend(["--output-last-message", "__CBH_LAST_MESSAGE__"])
        sandbox = os.environ.get("CBH_CODEX_SANDBOX")
        approval = os.environ.get("CBH_CODEX_APPROVAL")
        if sandbox:
            command.extend(["--sandbox", sandbox])
        if approval:
            command.extend(["--ask-for-approval", approval])
        command.append(task)
        return command, {"last_message_placeholder": "__CBH_LAST_MESSAGE__"}

    def run(self, task, *, model=None, max_turns=40, timeout=600,
            skills_on=False, cwd=None):
        import tempfile
        import time

        cwd = (cwd or Path.cwd()).resolve()
        started = time.time()
        with tempfile.TemporaryDirectory(prefix="cbh-codex-") as temp:
            last_message = Path(temp) / "last-message.md"
            command, context = self.command(
                task,
                model=model,
                max_turns=max_turns,
                skills_on=skills_on,
                cwd=cwd,
            )
            command = [
                str(last_message) if arg == "__CBH_LAST_MESSAGE__" else arg
                for arg in command
            ]
            result = self._execute(
                command,
                cwd=cwd,
                timeout=timeout,
                started=started,
                context=context,
            )
            if last_message.is_file():
                message = last_message.read_text(encoding="utf-8").strip()
                if message:
                    result["result"] = message
            return self._finalize(result)

    def parse(self, stdout, stderr, returncode, elapsed, context):
        from .parsing import parse_json_stream
        events = []
        for line in stdout.splitlines():
            try:
                value = json.loads(line)
            except ValueError:
                continue
            if isinstance(value, dict):
                events.append(value)
        message = self._message_from_events(events)
        terminal = parse_json_stream(stdout)
        if not message and terminal:
            message = self._message_from_events([terminal])
        error = None if returncode == 0 else f"exit:{returncode}"
        if any(event.get("type") == "error" or event.get("error") for event in events):
            error = "agent-error"
        return {
            "result": message or stdout.strip(),
            "error": error,
            "duration_s": round(elapsed, 1),
            "stderr": stderr[-500:] if stderr else "",
        }


class CursorRunner(_LastMessageRunner):
    key = "cursor"
    binaries = ("cursor-agent", "cursor")

    def command(self, task, *, model, max_turns, skills_on, cwd):
        binary = os.environ.get("CBH_CURSOR_BIN") or self.available() or "cursor-agent"
        command = [binary, "-p", "--output-format", "json"]
        if model:
            command.extend(["--model", model])
        if os.environ.get("CBH_CURSOR_FORCE") == "1":
            command.append("--force")
        command.append(task)
        return command, {}

    def parse(self, stdout, stderr, returncode, elapsed, context):
        from .parsing import parse_json_stream
        data = parse_json_stream(stdout)
        if data:
            result = data.get("result") or self._message_from_events([data]) or stdout
            error = "agent-error" if data.get("is_error") else None
        else:
            result = stdout.strip()
            error = None
        if error is None and returncode:
            error = f"exit:{returncode}"
        return {
            "result": str(result),
            "error": error,
            "duration_s": round(elapsed, 1),
            "stderr": stderr[-500:] if stderr else "",
        }


class DevinRunner(AgentRunner):
    key = "devin"
    binaries = ("devin",)

    def command(self, task, *, model, max_turns, skills_on, cwd):
        binary = os.environ.get("CBH_DEVIN_BIN") or "devin"
        command = [binary, "-p"]
        if model:
            command.extend(["--model", model])
        command.extend(["--", task])
        return command, {}


_RUNNERS: dict[str, type[AgentRunner]] = {
    "claude": ClaudeRunner,
    "codex": CodexRunner,
    "cursor": CursorRunner,
    "devin": DevinRunner,
}


def get_runner(name: str | None = None) -> AgentRunner:
    key = (name or os.environ.get("CBH_AGENT") or "claude").strip().lower()
    if key not in _RUNNERS:
        raise ValueError(f"unknown agent backend {key!r}; choose from {', '.join(_RUNNERS)}")
    return _RUNNERS[key]()


def available_backends() -> dict[str, str | None]:
    return {key: cls().available() for key, cls in _RUNNERS.items()}

#!/usr/bin/env python3
"""Compatibility wrapper for provider-neutral agent adapters.

New code should import from :mod:`cbh.agents`. This module keeps the legacy
``engine/agent.py`` script/import path working for existing automations.
"""

from __future__ import annotations

import subprocess
import os

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cbh.agents import AgentRunner, available_backends, get_runner
from cbh.agents.parsing import extract_json
from cbh.agents.runner import CLAUDE_DEFAULT_MODEL
from cbh.agents.runner import run_agent as _run_agent

MCP_CONFIG = os.path.join(_REPO_ROOT, "engine", "burp-mcp.json")
BURP_TOOLS = [
    "mcp__burp__send_http1_request",
    "mcp__burp__send_http2_request",
    "mcp__burp__get_collaborator_interactions",
    "mcp__burp__generate_collaborator_payload",
]
SHELL_TOOLS = [
    "Bash(curl:*)",
    "Bash(python3:*)",
    "Bash(jq:*)",
    "Bash(openssl:*)",
    "Bash(base64:*)",
]


def run_agent(task, skills_on=False, model=CLAUDE_DEFAULT_MODEL,
              max_turns=40, timeout=600, backend=None):
    """Legacy-compatible facade with the historic selectable Burp config."""
    selected = backend or os.environ.get("CBH_AGENT") or "claude"
    key = "CBH_BURP_MCP_CONFIG"
    previous = os.environ.get(key)
    try:
        if selected == "claude":
            os.environ[key] = MCP_CONFIG
        return _run_agent(
            task,
            skills_on=skills_on,
            model=model,
            max_turns=max_turns,
            timeout=timeout,
            backend=backend,
        )
    finally:
        if previous is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = previous

__all__ = [
    "AgentRunner",
    "CLAUDE_DEFAULT_MODEL",
    "available_backends",
    "extract_json",
    "get_runner",
    "run_agent",
    "subprocess",
]


if __name__ == "__main__":
    assert extract_json('blah ```json\n[{"a":1}]\n``` end') == [{"a": 1}]
    assert extract_json('text {"x": "y"} more') == {"x": "y"}
    assert extract_json("no json here") is None
    assert extract_json('first {"a":1} then ```json\n{"b":2}\n```') == {"b": 2}
    print("agent.py extractor self-test: PASS")
    print("agent backends:", available_backends())

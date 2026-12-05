"""Compatibility facade for engine call sites."""

from __future__ import annotations

import os

from .base import get_runner


CLAUDE_DEFAULT_MODEL = "claude-sonnet-4-6"


def run_agent(
    task,
    skills_on=False,
    model=CLAUDE_DEFAULT_MODEL,
    max_turns=40,
    timeout=600,
    backend=None,
):
    runner = get_runner(backend)
    selected_model = model
    if runner.key != "claude" and model == CLAUDE_DEFAULT_MODEL:
        selected_model = os.environ.get(f"CBH_{runner.key.upper()}_MODEL")
    return runner.run(
        task,
        model=selected_model,
        max_turns=max_turns,
        timeout=timeout,
        skills_on=skills_on,
    )

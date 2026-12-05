"""Provider-neutral rules and command wrappers generated during installation."""

from __future__ import annotations

import re
from pathlib import Path


MANAGED_RULE = """\
# CBH security workflow

This workspace uses the CBH security-research workflow.

- Test only assets the operator owns or is explicitly authorized to assess.
- Load `cbh-scope` or the `scope` skill before active testing when scope is unclear.
- Treat out-of-scope assets as deny rules. Do not contact them to prove a finding.
- Default to read-only, non-destructive validation. State-changing tests require explicit authorization.
- Use the `hunt-*` skills for technique guidance and `triage-validation` before reporting.
- Redact credentials, cookies, tokens, and third-party personal data from evidence.
- Report reproducible, remediable findings; do not submit speculation or scanner noise.

Use the `cbh` CLI for deterministic operations such as scope checks, recon manifests,
surface ranking, triage, reporting, and harness diagnostics.
"""


CURSOR_RULE = """\
---
description: "CBH authorized security-research workflow and scope guardrails"
alwaysApply: true
---

""" + MANAGED_RULE


DEVIN_RULE = """\
---
description: "CBH authorized security-research workflow and scope guardrails"
trigger: always_on
---

""" + MANAGED_RULE


def _frontmatter(text: str) -> tuple[str, str, str]:
    if not text.startswith("---\n"):
        return "", "", text
    end = text.find("\n---\n", 4)
    if end < 0:
        return "", "", text
    raw = text[4:end]
    body = text[end + 5:]
    name = ""
    description = ""
    for line in raw.splitlines():
        match = re.match(r"^name:\s*(.*?)\s*$", line)
        if match:
            name = match.group(1).strip("\"'")
        match = re.match(r"^description:\s*(.*?)\s*$", line)
        if match:
            description = match.group(1).strip("\"'")
    return name, description, body


def render_command_skill(path: Path) -> tuple[str, str]:
    """Render a Claude-style command markdown file as an Agent Skill.

    The wrapper retains the full workflow body, so command behavior has one
    source instead of four copies.
    """
    text = path.read_text(encoding="utf-8")
    name, description, body = _frontmatter(text)
    name = name or path.stem
    skill_name = f"cbh-{name}"
    description = description or f"CBH workflow: {name}"
    description = (
        f"Use when the operator explicitly invokes the CBH {name} workflow. "
        f"This is the portable Agent Skills form of the legacy /{name} command. "
        + description
    )
    if len(description) > 1000:
        description = description[:997].rsplit(" ", 1)[0] + "..."
    safe_description = description.replace("\\", "\\\\").replace('"', '\\"')
    content = (
        "---\n"
        f"name: {skill_name}\n"
        f'description: "{safe_description}"\n'
        "---\n\n"
        f"# {skill_name}\n\n"
        f"Portable workflow for the original `/{name}` command.\n\n"
        f"{body.lstrip()}"
    )
    return skill_name, content

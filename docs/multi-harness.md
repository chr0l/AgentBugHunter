---
title: Multi-harness install
nav_order: 3
description: Install and validate the AgentBugHunter workflow in Claude Code, OpenAI Codex, Cursor, and Devin.
---

# Multi-harness install

AgentBugHunter uses one Agent Skills catalog and four small harness adapters. The adapter model matters because the products differ in where they discover skills, how persistent rules are loaded, and where MCP credentials must live.

## Supported products

| Harness | User skills | Project skills | Persistent rules | MCP |
|---|---|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` | `CLAUDE.md` | `~/.claude.json` or project `.mcp.json` |
| OpenAI Codex | `~/.agents/skills/` | `.agents/skills/` | `~/.codex/AGENTS.md` or project `AGENTS.md` | `~/.codex/config.toml` |
| Cursor | `~/.agents/skills/` | `.agents/skills/` | `.cursor/rules/*.mdc`; user-wide rules use Cursor settings | `~/.cursor/mcp.json` |
| Devin CLI | `~/.agents/skills/` | `.agents/skills/` or `.devin/skills/` | `~/.config/devin/AGENTS.md` or `.devin/rules/` | `~/.config/devin/mcp_config.json` |
| Hosted Devin | repository `.agents/skills/` | `.agents/skills/` | repository `AGENTS.md` | Devin organization configuration |

Cursor, Codex, and Devin intentionally share `~/.agents/skills` in user scope and `.agents/skills` in project scope. Installing one catalog avoids duplicate skill names and prevents three copies from drifting.

The repository also ships a root `plugin.json` for Agent Plugins hosts, a
`.claude-plugin/plugin.json` Claude compatibility manifest, and a
`.cursor-plugin/plugin.json` Cursor-specific manifest with native commands and
Cursor's plugin-root MCP variable.

## Canonical install

From a AgentBugHunter clone:

```bash
python3 -m pip install -e .
cbh install --harness all --scope user
cbh doctor --harness all
```

Install into the current repository instead:

```bash
cbh install --harness claude,codex,cursor,devin --project
cbh doctor --harness all --project
```

Use `--dry-run` to inspect every target without writing:

```bash
cbh install --harness all --project --dry-run
```

Use `--project-root PATH` when installing from outside the target repository:

```bash
cbh install --harness all --project --project-root ~/engagements/acme
```

## What gets installed

### Skills

All 85 `SKILL.md` packages are copied or refreshed from the canonical `skills/` catalog.

Codex, Cursor, and Devin receive the catalog in `.agents/skills` for project installs. Claude receives `.claude/skills`.

### Workflows

Claude receives the original files under `.claude/commands`.

The other harnesses receive portable `cbh-*` Agent Skills generated from the same command bodies:

```text
cbh-hunt
cbh-recon
cbh-scope
cbh-surface
cbh-triage
cbh-validate
cbh-report
```

Invoke them according to the harness interface: `/cbh-scope` in Cursor or Devin, `$cbh-scope` in Codex, or select the skill from the skills list.

### Rules

The installer adds one managed block:

- `CLAUDE.md` for Claude
- `AGENTS.md` for Codex and Devin
- `.cursor/rules/cbh.mdc` for Cursor

Cursor Editor User Rules are managed in Cursor's settings rather than a guaranteed
global file. Use project scope when you need the rule to load automatically in the
editor, CLI, and repository-based cloud agents.

The block covers authorization, deny-wins scope, read-only defaults, evidence redaction, and validation-before-reporting. Re-running the installer updates only the managed block.

### MCP

The MCP adapter writes native configuration rather than maintaining separate handwritten examples:

```bash
# Keyless public HackerOne tools
cbh install --harness all --scope user --mcp hackerone

# Existing Burp MCP definition from Claude's config
cbh install --harness all --scope user --mcp burp

# Burp Streamable HTTP endpoint
cbh install --harness all --scope user \
  --mcp burp --burp-url http://127.0.0.1:9876/mcp
```

The in-repo HackerOne MCP remains keyless for public tools. If `HACKERONE_API_USERNAME` and `HACKERONE_API_TOKEN` are present, the installer carries them into the generated adapter configuration.

Hosted Cursor Cloud Agents and hosted Devin sessions do not read local-home MCP files. Configure those servers through the product's organization or cloud configuration screen.

## Doctor and uninstall

```bash
cbh doctor --harness all --all-scopes
cbh doctor --harness all --project --json
cbh uninstall --harness all --scope user --dry-run
cbh uninstall --harness all --scope user
```

The uninstaller reads `~/.cbh/install-manifest.json`, removes only files recorded by this bundle, and keeps modified skill directories for manual review. Set `CBH_HOME` to relocate the manifest and backups.

## Offline and managed environments

The installation commands do not require network access. The HackerOne MCP starts without credentials for its public tools.

For a Cursor or Devin Cloud repository, commit `.agents/skills` and `AGENTS.md` when the organization permits third-party skills. Review skill scripts before enabling them because Agent Skills can execute repository code through the host agent.

## Legacy installers

`scripts/install.sh` and `scripts/install.ps1` remain as compatibility paths for older setups. New environments should use `cbh install`, which provides the same behavior on macOS, Linux, and Windows and also manages Cursor and Devin.

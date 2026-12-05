# Changelog

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning is loosely [SemVer](https://semver.org/) at the bundle level.

## [1.0.0] - 2026-12-03

Initial release.

### Added
- **85 agent skills + 16 slash commands** covering recon, per-class vulnerability
  hunting (`hunt-*`), enterprise identity/infrastructure attack chains, red-team
  tradecraft, triage, and reporting — see `docs/skills.md` for the full catalog
  and `docs/credits.md` for attribution.
- **Portable harness architecture for Claude Code, Codex, Cursor, and Devin.**
  A provider-neutral harness package with shared discovery, idempotent
  installation, managed rules, MCP writers, ownership manifests, uninstall, and
  `cbh doctor`. Project installs use `.agents/skills` for Codex/Cursor/Devin and
  `.claude/skills` for Claude, with portable `cbh-*` workflow skills generated for
  non-Claude harnesses.
- **Provider-neutral headless agent adapters.** `cbh` and the engagement engine
  select Claude, Codex, Cursor, or Devin execution while preserving the same
  deterministic scope, read-only, evidence, and validation controls.
- **Deterministic scope engine** (`cbh.engine.scope`) — fail-closed host/CIDR/IDN
  matching, `cbh scope import` to fill `scope.md` from a program's published
  scope, and a `Scope.warnings` channel for malformed rule sources.
- **Recon pipeline** (`cbh.engine.recon`) with scope-gated HTTP fetches, OpenAPI
  auth sweeps, and platform/OIDC discovery.
- **`cbh` CLI** — `recon`, `scope`, `triage`, `report`, `diff`, `doctor`, and the
  7-Question Gate for pre-submission validation.
- **Regression diffing** (`cbh diff`) — compares the current recon manifest
  against the last snapshot and surfaces only what changed since the last run.
- **Attack-metrics ledger** (opt-in, `--use-metrics`) and **autopilot memory**
  (opt-in, `--use-memory`) — leak-proof, generic counters and cross-engagement
  ledger, both off by default so a plain run pools nothing target-identifying.
- **Claude Code plugin marketplace** manifests (`.claude-plugin/`), a portable
  Agent Plugins manifest (`plugin.json`, `mcp.json`), and native installers for
  macOS/Linux (`scripts/install.sh`) and Windows (`scripts/install.ps1`).
- **Burp Suite + HackerOne MCP integrations**, and multi-harness MCP config
  translation (`scripts/setup_harness_mcp.py`) for OpenCode, Codex, and Hermes.
- **681 disclosed-report patterns**, individually cited and content-verified
  against public HackerOne disclosures — see `docs/disclosed-reports/`.
- **Evidence hygiene and redaction** — the verifier's captured-body redaction
  strips AWS credentials, session/access/refresh tokens, client secrets,
  private keys, passwords, and CSRF tokens before anything touches local state.
- **CI** — skill linting, leak-guard scanning, install smoke tests, doc-count
  checks, and an eval harness (`.github/workflows/`).

[1.0.0]: https://github.com/chr0l/AgentBugHunter/releases/tag/v1.0.0

# CBH repository instructions

This repository is a portable security-research bundle for Claude Code, OpenAI Codex, Cursor, and Devin.

## Architecture

- `skills/` is the canonical Agent Skills catalog.
- `commands/` contains the canonical workflow prompt bodies used to generate portable command skills.
- `cbh/engine/` contains the packaged deterministic runtime.
- `cbh/harness/` contains harness discovery, installer, rules, MCP, and diagnostics.
- `cbh/agents/` contains provider-neutral headless-agent adapters.
- `engine/` contains compatibility wrappers only.

Keep policy in `cbh.engine.scope` and the harness manifest. Do not add Claude-only behavior to shared modules.

## Development

Run the deterministic checks before completing a change:

```bash
python3 engine/agent.py
python3 engine/recon.py
python3 engine/scope.py --selftest
python3 engine/state.py
python3 engine/memory.py
python3 scripts/lint_skills.py
python3 scripts/gen_skill_index.py --check
python3 scripts/gen_skill_catalog.py --check
python3 scripts/check_doc_counts.py
PYTHONPATH='.:engine' python3 -m unittest discover -s engine
PYTHONPATH='.:engine' python3 -m unittest discover -s tests
```

Do not weaken scope, deny-wins, read-only, evidence-redaction, or validation gates to make a test pass.

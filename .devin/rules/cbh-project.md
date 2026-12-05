---
description: "CBH repository architecture and verification requirements"
trigger: always_on
---

# CBH repository rules

- Use the canonical `skills/` catalog and avoid creating harness-specific copies.
- Put runtime behavior in `cbh/`; treat top-level `engine/` modules as compatibility wrappers.
- Keep harness policy in `cbh/harness/` and provider execution in `cbh/agents/`.
- Preserve deterministic scope enforcement, deny-wins behavior, and read-only defaults.
- Run the checks listed in `AGENTS.md` before considering a change complete.

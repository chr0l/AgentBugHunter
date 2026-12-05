---
title: Home
layout: home
nav_order: 1
description: A portable security-research workflow for Claude Code, OpenAI Codex, Cursor, and Devin.
permalink: /
---

<!-- The landing page is rendered by docs/_layouts/home.html (bespoke hero).
     The content below is a no-JS / crawler fallback only. -->

# claude-bughunter
{: .fs-9 }

A portable [Agent Skills](https://agentskills.io) bundle with deterministic
scope, recon, validation, and reporting for Claude Code, OpenAI Codex, Cursor,
and Devin. The host agent supplies judgment; `cbh` enforces boundaries.
{: .fs-6 .fw-300 }

[Get started](#quickstart){: .btn .btn-primary .mr-2 }
[Browse the skill catalog](./skills.html){: .btn }
[View on GitHub](https://github.com/eltlh/AgentBugHunter){: .btn }

---

## What you get

- **85 skills** across recon, 58 web-app vuln-class + framework skills, enterprise
  platform attack, red-team tradecraft, and reporting — all **auto-loading by topic**,
  no invocation by name.
- **681 disclosed-report patterns** curated from public HackerOne reports — 633 now individually cited & auditable.
- **Enterprise attack matrices** — M365/Entra, Okta, SharePoint, vCenter, SSL-VPN,
  Android APK, supply-chain — with current 2024–2026 CVE chains.
- **Reporting + validation** — 7-Question Gate, VRT mapping, evidence hygiene,
  and a client-facing red-team deliverable format.
- **Burp MCP integration** and an engagement-folder scaffold.

## Quickstart

```bash
git clone https://github.com/eltlh/AgentBugHunter.git
cd AgentBugHunter
python3 -m pip install -e .
cbh install --harness all --scope user
cbh doctor --harness all
```

Then open Claude Code, Codex, Cursor, or Devin and describe what you're testing —
the relevant skill loads automatically:

```
> I'm testing acme.com, an in-scope HackerOne target. Start recon and
  rank the attack surface.
```

See the full [Installation guide](https://github.com/eltlh/AgentBugHunter/blob/main/INSTALL.md)
and [Usage guide](https://github.com/eltlh/AgentBugHunter/blob/main/USAGE.md).

## Stay in scope

This bundle is for assets you **own** or are **authorized to assess** (in-scope
bug-bounty programs, signed-RoE pentests, CTFs, your own lab). It ships
validation gates that auto-trigger on ambiguity. See the
[Security policy](https://github.com/eltlh/AgentBugHunter/blob/main/SECURITY.md).

---

## Sponsored by

[ApiSmart](https://www.apismart.ai/) unifies leading LLM, image, and video models
through one OpenAI-compatible API. Use one key to switch models, simplify billing,
and improve reliability with automatic failover.

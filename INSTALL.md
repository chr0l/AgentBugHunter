# Installation Guide

Step-by-step setup for the portable AgentBugHunter workflow across Claude Code, OpenAI Codex, Cursor, and Devin.

## Prerequisites

- **One supported harness** — Claude Code, OpenAI Codex, Cursor, or Devin
- **macOS, Linux, or Windows**
- **Python 3.9+** — for the `cbh` runtime and cross-platform installer

### Optional (recommended but not required)

- **Burp Suite** Professional or Community — https://portswigger.net/burp. `cbh --burp` routes traffic through Burp's proxy. Without Burp, the CLI runs in curl-only mode and everything still works.
- **Burp MCP Server** (BApp Store extension) — adds conversational request work to any supported harness. Optional.
- **`subfinder`** (ProjectDiscovery) — improves passive subdomain enum. Without it, `cbh recon` falls back to crt.sh alone.
- **Java** — required for Burp MCP if you install it.

### Choose your operating mode

| Mode | What you need | Best for |
|---|---|---|
| **Curl-only** | Just Python 3.9+ | Quick hunts, scripted automation, no GUI |
| **Burp proxy** (`cbh --burp`) | Add Burp Suite Pro/Community | All `cbh` traffic logged in Burp; one click to Repeater |
| **Burp MCP** (conversational) | Burp Pro + MCP extension + a supported harness | Maximum LLM-driven request analysis |

All three modes are first-class supported. The skills + CLI work identically across them — you pick based on what you have installed and how you like to work.

## Step 1 — Clone this repo

```bash
# macOS / Linux
mkdir -p ~/security-research && cd ~/security-research

# Windows (PowerShell)
New-Item -ItemType Directory -Force -Path "$HOME\security-research"
cd "$HOME\security-research"

# both
git clone https://github.com/chr0l/AgentBugHunter.git
cd AgentBugHunter
```

## Step 2 — Install the runtime and harness adapters

```bash
python3 -m pip install -e .

# User-wide install for all four products
cbh install --harness all --scope user
cbh doctor --harness all

# Or install into the current repository only
cbh install --harness all --project
cbh doctor --harness all --project
```

This installs:
- All 85 skills.
- Provider-native rules and MCP configuration.
- Claude slash commands.
- Portable `cbh-*` workflow skills for Codex, Cursor, and Devin.
- An ownership manifest used by `cbh doctor` and `cbh uninstall`.

Existing differing files are backed up under `~/.cbh/backups/`. Re-runs are idempotent.

The original `scripts/install.sh` and `scripts/install.ps1` remain compatibility paths. See [`docs/multi-harness.md`](docs/multi-harness.md) for the full compatibility matrix and adapter behavior.

## Step 3 — (Optional) Set up Burp MCP

**Skip this step if you don't have Burp Suite Pro.** The bundle works fine in curl-only mode (`cbh recon target.com` etc.). Set this up later when/if you adopt Burp.

In Burp Suite:
1. Go to **Extensions** → **BApp Store** → search for "MCP Server" → Install
2. Confirm the **Output** tab shows: `Started MCP server on 127.0.0.1:9876`
3. Note the path it extracted the proxy JAR to (typically `~/.BurpSuite/mcp-proxy/mcp-proxy-all.jar`)

In your terminal:

```bash
# Preferred: wire the HTTP endpoint into every supported harness
cbh install --harness all --scope user \
  --mcp burp --burp-url http://127.0.0.1:9876/mcp

# Claude-only stdio compatibility
claude mcp add burp -s user -- java -jar ~/.BurpSuite/mcp-proxy/mcp-proxy-all.jar
```

```powershell
# Windows (PowerShell)
claude mcp add burp -s user -- java -jar "$HOME\.BurpSuite\mcp-proxy\mcp-proxy-all.jar"
```

Verify in a fresh `claude` session:

```
/mcp
```

You should see `burp · ✓ connected`.

## Step 4 — (Optional) Refresh vendored skills from upstream

The bundle ships a frozen snapshot of shuvonsec's skills. To pull the latest from upstream and re-bundle:

```bash
# macOS / Linux
chmod +x scripts/install-community-skills.sh
./scripts/install-community-skills.sh

# Windows (PowerShell)
pwsh ./scripts/install-community-skills.ps1
```

This clones `shuvonsec/claude-bug-bounty` into `~/security-research/community-skills/` and runs its installer. Useful when you want fresher hunt patterns; not needed for first-time setup.

> **Windows note:** the upstream `shuvonsec/claude-bug-bounty` ships its own bash
> installer. `install-community-skills.ps1` runs it through Git-for-Windows `bash`
> if available, and skips it (with a notice) otherwise. Install Git for Windows
> (https://git-scm.com).

## Step 5 — (Optional) Set up the skill regenerator

If you want to regenerate `hunt-*` per-class skills from fresh disclosed HackerOne reports periodically:

```bash
cd ~/security-research
git clone https://github.com/shuvonsec/public-skills-builder.git
cd public-skills-builder

# Need Python 3.10+ — use Homebrew on macOS
brew install python@3.12
/opt/homebrew/bin/python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt 2>/dev/null || pip install anthropic httpx pydantic requests

# Configure API keys
cp .env.example .env
# Edit .env:
#   ANTHROPIC_API_KEY=sk-ant-...
#   H1_API_KEY=your_h1_username:your_h1_token
```

> **Important**: Anthropic API and Claude Max are separate billing systems. Max gives you Claude Code access; the API is pay-per-token. You need both keys (`console.anthropic.com/billing` for the API key) to run the generator.

Run the generator:

```bash
python3 public_skills_builder.py --source h1-public --program shopify --limit 200
```

Other H1 programs with high disclosed-report counts: `gitlab`, `hackerone`, `mail-ru`, `valve`, `uber`, `twitter`. The generator outputs flat `.md` files in `skills/` — you'll need to wrap each in its own folder structure (`hunt-name/SKILL.md`) before installing to `~/.claude/skills/`.

### Known issues with public-skills-builder

| Issue | Fix |
|---|---|
| `unsupported operand type: str \| None` | Python <3.10 — install 3.12 via Homebrew |
| `Filter parameters must contain at least one program handle` | Add `--program <handle>` |
| `Could not fetch ngalongc/bug-bounty-reference` | Hardcoded `master` branch URLs — patch script to try `main` first |

## Step 6 — Smoke-test

Open a fresh `claude` session in any folder:

```bash
claude
```

Try a hunt-class trigger test:

```
I have a reflected user input that's rendered into the page HTML — testing for XSS. What payloads should I try?
```

Expected: Claude triggers `hunt-xss` and walks you through detection patterns + payloads.

Try the validation flow:

```
/triage
```

Then describe a hypothetical finding. Expected: Claude runs the 7-Question Gate.

Try the engagement scaffold:

```bash
hunt acme-test
ls ~/Targets/acme-test/
```

Expected: a complete folder with `CLAUDE.md`, `scope.md`, `findings/`, `evidence/`, `submissions.txt`, `notes.md`, `.gitignore`.

If all three smoke tests pass, you're set up.

## Step 7 — Cleanup

Delete the test target:

```bash
# macOS / Linux
rm -rf ~/Targets/acme-test

# Windows (PowerShell)
Remove-Item -Recurse -Force "$HOME\Targets\acme-test"
```

Then go find a real program and put it to work. See [USAGE.md](USAGE.md) for the full workflow walkthrough.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `/mcp` doesn't show burp | Burp Suite not running, or extension not loaded | Re-open Burp, confirm Extensions tab shows MCP Server with "Loaded" checked |
| `hunt: command not found` (macOS/Linux) | Shell didn't pick up the `source` line | Restart your terminal, or `source ~/.zshrc` |
| `hunt` not recognized (Windows) | PowerShell didn't load the profile | Open a new PowerShell window, or `. $PROFILE`; check execution policy is `RemoteSigned` or less restrictive (`Get-ExecutionPolicy -List`) |
| Skills don't trigger as expected | Description-field keyword mismatch | Mention the bug class explicitly in your prompt (e.g., "I'm testing IDOR on this endpoint") |
| `burp - get_proxy_history_regex` returns empty | Burp's proxy history is empty for that target | Browse the target through Burp first to populate history |
| Python build errors during step 5 | Using system Python 3.9 | macOS: use Homebrew Python 3.12 (`/opt/homebrew/bin/python3.12 -m venv .venv`); Windows: use the official python.org installer or `py -3.12 -m venv .venv` |

## Uninstall

The installer writes a manifest of exactly what it placed (under
`~/.claude/.skill-manifests/claude-bughunter.txt`). Remove that footprint — and
**only** that footprint — with:

```bash
# macOS / Linux
bash scripts/install.sh --uninstall

# Windows (PowerShell)
pwsh ./scripts/install.ps1 -Uninstall
```

This removes the bundle's skills, slash commands, the `hunt.sh`/`hunt.ps1` script, and its
shell-rc source line. Extra harness copies are removed only when the installer
recorded that it installed to the harness. If you installed extra harness copies
with an older installer, remove those copies manually. Skills you also installed from the **sister bundle**
[OSINT-Agent](https://github.com/chr0l/OSINT-Agent) — `offensive-osint`
and `osint-methodology` — are **kept** if OSINT-Agent's manifest still claims them,
so uninstalling one bundle never breaks the other. (Install backups under
`~/.claude/install-backups/` are left in place; delete them manually if you want.)

If you installed via the **plugin** instead of the script: `/plugin uninstall claude-bughunter@chr0l`.

Burp MCP, if you wired it, is removed separately: `claude mcp remove burp`.

# Claw Code Lab — Patrick's working setup

Everything built and proven on 2026-11-30 for running **Claw Code** (the open-source
Claude-Code-style agent harness) at zero cost, plus the tests that verified it.

## What's here

- `bridge/openrouter_bridge.py` — the local loopback bridge. Claw Code's own outbound
  HTTP fails on this VM (its proxied client silently falls back to a direct connection,
  and direct egress here is intercepted), so claw talks to this bridge on 127.0.0.1 and
  the bridge carries requests out through the VM's egress proxy. One instance per provider:
  - OpenRouter: port 8799, `BRIDGE_UPSTREAM=https://openrouter.ai/api`
  - Groq: port 8800, `BRIDGE_UPSTREAM=https://api.groq.com/openai`, plus `BRIDGE_UA`
    set to a browser User-Agent (Groq's Cloudflare bans the default Python UA, error 1010).
- `connectors/` — small verifier helpers for the stored API credentials. They fetch a
  short-lived surrogate from the vault at runtime; **no real key is ever in this repo**.
- `tests/` — the throwaway test folders and their outputs:
  - `throwaway-test/` — Code Reviewer persona vs a confessing fixture (4 planted issues).
  - `throwaway-blind/` — Code Reviewer persona, blind: 7 planted issues, **7/7 found cold**.
  - `throwaway-awesome/` — claw explains the awesome-llm-apps web scraper app and lists
    beginner tripwires. Also proved claw refuses to read files outside its workspace.

## Providers (both free, keys in the Secure Vault — never in chat or code)

- **OpenRouter** (connector `custom.openrouter`): free models, one shared account bucket
  of ~50 free requests/day across all `:free` models. Model used: `nvidia/nemotron-3-ultra-550b-a55b:free`.
- **Groq** (connector `custom.groq`): separate free daily tank, very fast (~2s responses).
  Model used: `openai/gpt-oss-120b` (Llama 3.3 70B is no longer in Groq's free catalog).
- **Anthropic** (connector `custom.anthropic`): key stored and verified, but the account
  has no credit yet — adding $5–10 in the Console switches claw to a real Claude brain
  with no other setup.

## The libraries (forks under this account)

- Claw Code itself: https://github.com/Patrick80801/claw-code-test (private mirror)
- Agent personas (232 specialists): https://github.com/Patrick80801/agency-agents
  (fork of msitarzewski/agency-agents, MIT)
- App templates (100+ apps): https://github.com/Patrick80801/awesome-llm-apps
  (fork of Shubhamsaboo/awesome-llm-apps, Apache-2.0)

## How a claw run is wired

```bash
# OpenRouter tank
OPENAI_BASE_URL=http://127.0.0.1:8799/v1 OPENAI_API_KEY=<surrogate> \
  claw prompt --model "openai/nvidia/nemotron-3-ultra-550b-a55b:free" --permission-mode read-only "…"

# Groq tank
OPENAI_BASE_URL=http://127.0.0.1:8800/v1 OPENAI_API_KEY=<surrogate> \
  claw prompt --model "openai/openai/gpt-oss-120b" --permission-mode read-only "…"
```

Personas from agency-agents are plain markdown; claw's own agent files are TOML
(name/description/model/effort only), so a persona is supplied as the task's
instructions — the pattern used in `tests/`.

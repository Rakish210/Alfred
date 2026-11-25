---
name: model-router
description: "Use when selecting an AI model by difficulty with fallback."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [model, router, fallback, free]
    related_skills: [agentmail, csb-mekanik-birim-fiyat]
---

# Model Router

## When to Use

Use `/opt/data/Alfredx/scripts/model_router.py` when a task (cron job, agent run, script) needs to pick a model by difficulty and fall back on errors (context full, unreachable, timeout, API error). Alfred (the chat agent) itself does not switch models mid-session; routing applies to delegated task execution.

## Gateway / proxy evaluation

When comparing inference gateways (LiteLLM, OmniRoute, Portkey, One API...) against calling providers directly, or deciding whether a gateway layer is worth keeping, follow `references/gateway-evaluation.md`: isolated trial install, identical-workload benchmark matrix, tail-latency and quota behavior, RAM cost, and stop-vs-down backup practice.

## Raising free-model output quality

When the user wants free/cheap-model output to rival paid models without switching models, follow `references/free-model-quality.md` — the levers (context, verification, measurement) in priority order and how to delegate the work.

## Standing rules

- Free models: full freedom, no notification needed. Aim for best quality.
- Paid models: never switch without explicit user approval.
- `MODEL_TABLE` in the router is the single source of truth for model IDs; `agents_list.md` references it instead of keeping a duplicate table. Verify the router path exists before invoking it — an obsolete path breaks every routing call.

## Procedure

1. Invoke from terminal or a cron prompt:
   ```
   cd /opt/data/Alfredx && python3 scripts/model_router.py --agent <Byte|Davinci|Nota|Atlas> --difficulty <Kolay|Orta|Zor|Çok Zor> --prompt "..."
   ```
   Output: `MODEL: <id>` then the reply text; exit 1 on total failure.
2. Or import in Python:
   ```python
   from model_router import call_model, select_model
   model, text, err = call_model("Byte", "Zor", prompt, context_tokens=...)
   ```
   `call_model` tries primary then fallbacks, returns `(model_used, text, error)`.
3. `select_model(agent, difficulty, context_tokens=0, attempted=[])` returns `(primary, fallback_list)` for custom orchestration.
4. `--list-providers` prints available providers/keys (diagnostic).

## Pitfalls

- Model IDs in `MODEL_TABLE` must be **real provider IDs** with the full suffix (e.g. `reflection/beam-1.0-501b-a23b`), never a shorthand without it. Mismatched IDs cause 404/401.
- Provider routing: try OpenRouter first for all models; Nous only if a valid token exists in `/opt/data/auth.json` (access_token) or env (`NOUS`/`NOUS_API_KEY`). Do not pass the OpenRouter key to Nous — it 401s.
- On failure inside the provider loop, use `continue` (not `break`) so the Nous fallback is actually attempted.
- The Nous free model id is `reflection/beam-1.0-501b-a23b` (no `:free` on Nous; `:free` is an OpenRouter suffix).
- Keys loaded from `/opt/data/.env`; never hardcode.
- After changing any document that cites the router, run `cd /opt/data/Alfredx && python3 scripts/model_router.py --self-test` and grep the docs for obsolete paths; a duplicate model ID or stale path silently breaks every delegated model choice.
- Router uses stdlib `urllib` only.

## Vision provider notes

- `gemini-2.5-flash` is no longer available to new users on Google AI Studio; `gemini-3.8-flash` is text-only;
  `gemini-3.1-flash-image` works but has a 0 free-tier quota (requires billing).
- OpenRouter vision models (e.g. `nvidia/nemotron-3.5-super-vl:free`) work via direct REST, but the Hermes
  `vision_analyze` tool's openrouter provider returns 401 "User not found." Workaround: call the OpenRouter
  REST API directly from a script with a base64-encoded image. Verify the key with a text-only call first.

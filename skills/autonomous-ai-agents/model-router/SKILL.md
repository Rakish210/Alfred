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

When the user wants free/cheap-model output to rival paid models without switching models, follow `references/free-model-quality.md` — the levers (context, verification, measurement) in priority order and how to delegate the work. The same reference covers diagnosing a model switch that makes the assistant drop "Şef/Alfred" address or named-agent delegation.

## Standing rules

- Free models: full freedom, no notification needed. Aim for best quality.
- Paid models: never switch without explicit user approval.
- **Model-switch identity preservation**: When a model switch occurs (automatic fallback, explicit `--model` change, or gateway prepend), the system prompt MUST still contain the USER PROFILE and MEMORY markers. After a switch, a weaker model can revert to the default `SOUL.md` identity ("Hermes Agent") and drop the user's "Şef/Alfred" address and named-agent delegation rule — even though the same prompt was sent. Treat this as model adherence, not memory loss.
- **Diagnosis**: Build the prompt locally with `from run_agent import AIAgent` + `from agent.system_prompt import build_system_prompt` (`cd /opt/hermes`, `HERMES_HOME=/opt/data`, `/opt/hermes/.venv/bin/python`) and confirm that `USER PROFILE (who the user is)`, `MEMORY (your personal notes)` and the standing-rule lines are present for each model name. Run the same short question through `hermes chat -Q --oneshot -m <model> -q "<question>"` for each model and compare answers.
- **Fix (least invasive first)**: Put a one-line persona/rule in `SOUL.md` (stable identity tier) **and** add a per-turn brief. Hermes injects a `pre_llm_call` hook result `{"context": "..."}` into the user message of every turn (`agent/turn_context.py`), and a `hooks:` shell hook can emit that JSON on stdout (`agent/shell_hooks.py`). Keep the brief to 1-2 lines; the user message is more salient to weak models than the volatile memory tail.
- Do not fix persona/rule adherence by pinning `model.default` unless Şef explicitly asks. Preserve fallback and deliberate model switches; strengthen `SOUL.md` plus a per-turn brief instead (see `references/free-model-quality.md` → Persona and standing-rule adherence).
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
NouS token refresh: refresh tokens expire. When expired, `hermes auth status nous` shows `logged out` and `nous` disappears from `hermes auth list` — model calls then fail with 404. Re-authenticate with `hermes auth add nous` (portal: https://portal.nousresearch.com/manage-subscription).

Headless/VPS limitation: In headless server environments (no browser/TTY), `hermes auth add nous` uses a device-code OAuth flow that times out without manual portal completion. The portal UI may show "Hermes is connected" but `auth.json` `last_auth_error` may persist, and `hermes auth list` may still show `nous: []`.

**November 2026 token expiration pattern** (from real VPS session): Refresh tokens expire on a fixed date (25 Kasım 2026 in this session). When expired, `hermes auth status nous` shows `logged out` and `nous` disappears from `hermes auth list` — model calls then fail with 404 Not Found. The `auth.json` `last_auth_error.at` field retains the original expiration timestamp.

**Verification method** (authoritative in headless): Always confirm token status via `cat /opt/data/auth.json` — check that `nous.last_auth_error` is absent or `null`, and that a valid `refresh_token` or equivalent credential is present. The `hermes auth status` UI command may lie in headless setups; the JSON file is authoritative.

**If auth add fails in headless VPS**: When `hermes auth add nous` times out in a headless VPS (device code flow expires before browser interaction), the `nous` provider remains absent from `hermes auth list`. In this case:
1. Check `auth.json` for any remaining valid credentials
2. Consider NVIDIA provider (`upstage/solar-mini4` via `NVIDIA_API_KEY`) as fallback — `MODEL_TABLE` entry `google/gemma-4-26b-a4b-it` / `upstage/solar-mini4` still works without OAuth
3. Do NOT assume the model will work until `hermes auth status nous` shows `Connected` and model router tests succeed
4. As last resort: copy a known-working `auth.json` from a local/functional Hermes installation

**Headless OAuth workaround**: If a browser is available on the VPS, run `hermes auth add nous` interactively and complete the portal sign-in. If no browser is available, the only reliable paths are (a) copying a functional local `auth.json`, or (b) falling back to the NVIDIA provider with `upstage/solar-mini4`.

**Verification method**: Always confirm token status via `cat /opt/data/auth.json` — check that `nous.last_auth_error` is absent or `null`, and that `nous.refresh_token` or equivalent credential is present. The `hermes auth status` UI command may lie in headless setups; the JSON file is authoritative.

**If auth add fails**: When `hermes auth add nous` times out in a headless VPS, the `nous` provider remains absent from `hermes auth list`. In this case: (a) check `auth.json` for any remaining valid credentials; (b) consider NVIDIA provider (`upstage/solar-mini4` via `NVIDIA_API_KEY`) as fallback; (c) do NOT assume the model will work until `hermes auth status nous` shows `Connected` and model router tests succeed.
- On failure inside the provider loop, use `continue` (not `break`) so the Nous fallback is actually attempted.
- The Nous free model id is `reflection/beam-1.0-501b-a23b` (no `:free` on Nous; `:free` is an OpenRouter suffix).
- **OpenRouter error codes**: `403 Forbidden` means the API key lacks permission for that specific model in OpenRouter — check the OpenRouter dashboard for model access grants. `404 Not Found` means the model ID is incorrect, outdated, or has been removed from OpenRouter — verify the exact ID in `MODEL_TABLE`.
- After API errors, the router automatically attempts fallbacks in `MODEL_TABLE` — model switching is intentional fallback behavior, not a bug.
- The Nous free model id is `reflection/beam-1.0-501b-a23b` (no `:free` on Nous; `:free` is an OpenRouter suffix).
- Keys loaded from `/opt/data/.env`; never hardcode.
- After changing any document that cites the router, run `cd /opt/data/Alfredx && python3 scripts/model_router.py --self-test` and grep the docs for obsolete paths; a duplicate model ID or stale path silently breaks every delegated model choice.
- Router uses stdlib `urllib` only.

- **Cron model default**: When cron jobs set `model: null, provider: null` (as in `/opt/data/cron/jobs.json`), they execute using the `config.yaml` default model rather than the model-router's `MODEL_TABLE` selection. The router's primary/fallback model chain is not active for these jobs. If a cron job requires router-based model selection, the model router must be called explicitly via the job's prompt or associated script. This design choice prevents unintended fallback behavior during scheduled execution but means router-level token or permission issues will not auto-trigger.

- `gemini-2.5-flash` is no longer available to new users on Google AI Studio; `gemini-3.8-flash` is text-only;
  `gemini-3.1-flash-image` works but has a 0 free-tier quota (requires billing).
- OpenRouter vision models (e.g. `nvidia/nemotron-3.5-super-vl:free`) work via direct REST, but the Hermes
  `vision_analyze` tool's openrouter provider returns 401 "User not found." Workaround: call the OpenRouter
  REST API directly from a script with a base64-encoded image. Verify the key with a text-only call first.

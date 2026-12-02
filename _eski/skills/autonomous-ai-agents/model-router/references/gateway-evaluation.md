# Inference Gateway Evaluation

## When
Evaluating whether an OpenAI-compatible gateway (LiteLLM, OmniRoute, Portkey, One API...) adds value over calling providers directly (OpenRouter, Gemini, Nous), or comparing two gateways head-to-head.

## Trial setup (isolated, reversible)
- Separate compose project name + directory (e.g. `<host>/litellm-trial`), loopback-only host port, explicit `mem_limit`.
- Attach the agent container's docker network so Hermes reaches the gateway internally (e.g. `http://<container>:<port>`) with nothing exposed publicly.
- Never reuse or modify a production stack's config; keep the trial `.env`/config intact for instant restart.
- Verify health and the reachable URL before benchmarking.

## Benchmark matrix
- Same upstream model ID through every path (direct provider vs gateway); >=3 runs per cell.
- Interleave calls across paths so rate-limit windows affect all paths equally.
- Report p50 / p95 / max wall time, usage prompt+completion tokens, and status/error text. Verify success by reading the message content, not by HTTP 200 alone.

## Findings to expect (verify, don't assume)
- Prompt tokens are usually identical across paths → gateways typically do NOT save tokens. Compression features are frequently OFF by default; confirm the actual setting before claiming savings.
- Gateways can add queueing tails from per-model rate limits auto-read from provider metadata; medians hide these. Always report tail separately.
- Resilience value = fallback across providers when one hits quota/429/503. Test fallback explicitly by pointing a route at a depleted key.
- Each gateway container costs hundreds of MB RAM; on small VPS measure `free -m` before/after and record.

## Decision criteria
- No token savings + added latency/tail → keep a gateway only if resilience or telemetry is worth the RAM; otherwise stop the trial.
- Free-tier provider quotas (daily/weekly request caps, fixed reset times) will cut long benchmarks short — size workloads around them or rotate providers; quota exhaustion is not a gateway bug.

## Backup practice
Park a service without losing configuration via `docker compose stop` (no RAM, instant restart) — not `down`/`rm`. Record the exact restart command.

# Cost and usage reporting recipe

Use when a report shows tokens and cost (daily cost job, usage summaries).

## Data source
- Read `state.db → session_model_usage`: tokens, `api_call_count`, model, `billing_provider`, `billing_base_url`, `actual_cost_usd`, `estimated_cost_usd`, `cost_status`, `last_seen`.
- Open the DB read-only (`sqlite3.connect("file:...?mode=ro", uri=True)`). Keep an optional `--db` argument for tests on copies.
- Cost priority: non-zero `actual_cost_usd`, then non-zero `estimated_cost_usd`.
- Classify free usage before computing spend: `:free` model suffix, plus an explicit allowlist of quota-backed lanes (provider + `billing_base_url`) and free model names the user has confirmed. A row with `actual_cost_usd > 0` is never free regardless of allowlist. A tariff estimate on a free lane is informational, not invoiced, and stays out of the paid total.
- A non-zero cost field with no local tariff match is an unreadable cost, not a guessed rate and not a confirmed zero.

## No invented prices
- Never fall back to a flat `$X / 1M tokens` when cost fields are zero. Zero cost on free models is a valid result.
- For paid models, resolve unit prices only from local authoritative tables: `/opt/hermes/agent/usage_pricing.py` (`_OFFICIAL_DOCS_PRICING`, official docs snapshot), `/opt/hermes/hermes_cli/models_pricing.py`, `/opt/hermes/hermes_cli/model_cost_guard.py`. Use the Hermes venv Python if the module needs its dependencies.
- If no price matches, write "tariff unavailable locally"; never substitute a guessed rate.

## Windows and labels
- Daily = last 24 hours; weekly = current ISO week, Monday 00:00 through Sunday 23:59; monthly = first day of the month through now.
- Include the ISO week number in the weekly label; do not print exact window timestamps in the user-facing report.
- The header states the timezone offset; the computation still uses the exact windows above.

## Output shape (this user's recurring report)
- Print one header with date + timezone, then exactly one line each for daily, weekly and monthly: `Günlük: $X.XX`, `Haftalık (N. hafta): $X.XX`, `Aylık: $X.XX`.
- Append at most one note line naming free lanes and, only if it happened, a plain-language caveat that a paid cost could not be read.
- Omit call counts, token totals, model names, per-model breakdowns, row counts, `cost_status` counts and tariff-source lists. Keeping those fields but making the lines shorter is not simplification — cut the fields.
- Make the cron prompt say the script output goes verbatim, no expansion, no reformatting, no re-adding removed metrics.

## Missing data
- Never convert an unreadable paid cost into a reported zero. Say once, in plain language, that a paid cost could not be read and the total may be short.

## Verification
- Check the rendered output has the exact line count and contains no call/token/row-count text, and that the caveat line disappears when every paid cost is readable.
- Trigger the cron job once (`hermes cron run <id>`) and re-read `jobs.json` to confirm `last_status=ok` and no delivery error — a correct script does not guarantee the scheduled job delivers it. Verify the prompt still forbids expansion.

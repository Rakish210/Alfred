# Cost and usage reporting recipe

Use when a report shows tokens and cost (daily cost job, usage summaries).

## Data source
- Read `state.db → session_model_usage`: tokens, `api_call_count`, model, `billing_provider`, `billing_base_url`, `actual_cost_usd`, `estimated_cost_usd`, `cost_status`, `last_seen`.
- Open the DB read-only (`sqlite3.connect("file:...?mode=ro", uri=True)`). Keep an optional `--db` argument for tests on copies.
- Cost priority: non-zero `actual_cost_usd`, then non-zero `estimated_cost_usd`. If both are zero and every model ends with `:free`, print zero with that reason.

## No invented prices
- Never fall back to a flat `$X / 1M tokens` when cost fields are zero. Zero cost on free models is a valid result.
- For paid models, resolve unit prices only from local authoritative tables: `/opt/hermes/agent/usage_pricing.py` (`_OFFICIAL_DOCS_PRICING`, official docs snapshot), `/opt/hermes/hermes_cli/models_pricing.py`, `/opt/hermes/hermes_cli/model_cost_guard.py`. Use the Hermes venv Python if the module needs its dependencies.
- If no price matches, write "tariff unavailable locally"; never substitute a guessed rate.

## Windows and labels
- Daily = last 24 hours; weekly = current ISO week, Monday 00:00 through Sunday 23:59; monthly = first day of the month through now.
- Convert boundaries to UTC+7 for this user; state the offset and the exact window in the report.
- If `last_seen` is an epoch number, compare float timestamps and label every window in local time.
- Include the ISO week number and a human range (e.g. `47. hafta (16 Kasım – 22 Kasım 2026)`) and a month label (`Kasım-2026`).

## Missing data
- Count rows whose `cost_status` is NULL/unknown and report that count in every section.
- Include a row-count/window note when history is short so older totals are not compared as if complete.

## Verification
- Run the script against the live DB read-only: all-free usage must produce zero, never a derived dollar amount.
- Copy `state.db` to scratch, add a synthetic paid row with a known `estimated_cost_usd`, run with `--db`, and confirm the paid-model detail and tariff line appear. Never write synthetic rows to the live DB.
- The cron prompt must say to send the script output verbatim — no first-two-lines extraction, no reformatting, no truncation.

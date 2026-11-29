---
name: quality-standards
description: 'Use for data/file/email tasks. Prevents fabricated data.'
version: 1.0.0
author: Hermes Agent
category: productivity
license: MIT
metadata:
  hermes:
    tags: [quality, standards, data, verification]
    related_skills: []
---

## When to Use

- Starting any task involving data lookup, file creation, or sending.
- Before fabricating, estimating, or generating placeholder data.
- When multiple data sources might be available (local vs web).

# Quality Standards (Anti-Fabrication Rules)

## Before Starting Any Task

1. **Use an agent (delegate_task)** — NEVER do the task yourself. Always delegate to an agent. This is a hard rule, no exceptions.
2. **Check local files first** — Search /opt/data and relevant directories for existing files before going to the web. Use search_files or terminal (find).
3. **Never fabricate data or test output** — If real data cannot be found, tell the user. Do not invent numbers, prices, names, content, test results, or command output; run the command and read the real result.
4. **Verify the requested period** — Note the requested month/date. Confirm the data used matches that period.
5. **Use simplest format available** — If JSON exists, use JSON. Don't parse PDFs when JSON is available.
6. **Verify output before sending** — Read back the created file. Confirm row count, columns, and content match expectations.

**Kod görevleri:** `test-driven-development` → "Byte Doğrulama Döngüsü" (TEST → KANIT → REVIEW → RAPOR) — test/komut çıktısını uydurma, gerçek çıktıyı oku.

## Cost and usage reporting
- Never derive a price from a flat token rate: use recorded `actual_cost_usd` first, then `estimated_cost_usd`.
- Unit prices for paid models come only from local authoritative pricing tables; if no match exists, the cost is unreadable — never guess a rate and never present an unreadable cost as a confirmed zero. Add one plain-language caveat at the end if that happened.
- `:free` in the model name is not the only free case: quota-backed tiers (e.g. Google AI Studio, provider free allowances) use ordinary model names. Keep an explicit allowlist keyed by provider + base_url or by model name, confirmed by the user, and exclude those rows from paid totals; show a tariff estimate for them only as "not invoiced", never as spend.
- Label the window explicitly (daily/weekly/monthly, timezone) in the data model, but keep the user-facing line to the amount.
- Verify with a copied DB containing a synthetic paid row, never by writing synthetic data into the live DB.
- See `references/cost-and-usage-reporting.md` for the windowing, output-shape and verification recipe.

### User-facing report shape (this user)
- A recurring cost report is **one header + one line per period (daily/weekly/monthly) + at most one short note**. No call counts, token counts, model lists, row counts, field names (`cost_status`), tariff-source dumps or explanatory paragraphs — the user reads the amounts and nothing else.
- When a note is unavoidable, write the consequence in plain language ("one paid model's cost could not be read"), not the diagnostic behind it.
- Do not shrink a long report by merely shortening each line: cut the fields entirely. If the user says the report is unreadable, remove metrics rather than rephrasing them.
- Keep the cron prompt enforcing verbatim delivery AND forbidding the agent from expanding, reformatting or adding the removed metrics back.

## Data Lookup Priority

1. Local files (JSON, CSV, XLSX)
2. Web search (only if local not found)
3. PDF extraction (last resort)
4. Binary attachments: list archive members with Python `zipfile` from the stdlib rather than assuming `unzip` exists. If asked to describe image members, extract only to a scratch dir, run `vision_analyze` on each local image path, then delete the extraction dir after answering — leftover copies violate the user's cleanup convention.

## External data pipelines (datasets assembled from web sources)

When the deliverable is a dataset built from external sources, do this before generating files:

1. **Access audit first** — for every planned field, record whether the source is freely accessible, credential/payment-gated, or unavailable. If a required source needs credentials/payment, treat those fields as unavailable: leave them `NULL`, lower the quality flag, and ask the user for an export or for approval to proceed with degraded data. Never approximate a gated source and then label it as measured.
2. **Separate four layers** — a fact (a station's temperature), a compiled dataset (the row-per-district table), a delivery service (the API), and a licence. "Not secret" and "the state publishes it" only address the fact layer; commercial reuse is governed by the dataset licence and the service terms.
3. **Check for multiple licence regimes in one product family** — an open/free tier can sit beside a restrictive tier. Verify the exact product/tier you download, not the brand name.
4. **Attribution is not payment, and attribution is not permission** — free licences can still require attribution; adding attribution does not convert a non-commercial licence into a commercial one. When in doubt, use a public-domain/open-data source and compute the value yourself.
5. **Label derived values honestly** — if a column is copied from a coarser administrative unit, interpolated, or taken from reanalysis, say so in a `method`/`quality` field. Keep measured, estimated, and placeholder values distinct; per-parameter quality flags beat one row-level flag.
6. **Verify before delivery** — count rows, duplicate keys, nulls per column, and value distributions. A missing source must be visible in the output, not silently filled.

See `references/geospatial-climate-data-sources.md` for licensing, DEM accuracy, and climate-design-data depth.

## Absolute-claim discipline

Never write "none / no / zero / 100%" from a sampled check. Only a full scan (exhaustive file walk, AST over every module, all routes exercised) licenses an absolute claim; otherwise write "no occurrences found in the checked set". Apply the same bar to user-facing docs (README) as to self-reports — an honest self-report does not excuse an overstated README. Scores such as X/10 require direct evidence; an HTTP 200 or a passing TestClient call is not visual-UX evidence, so mark unverified items as unverified instead of scoring them.

## Method-level verification

A correct number is not proof of a correct method. For calculation/domain work, check the formula family and the standard's scope against an external method reference (formula, inputs, coefficients, source), not merely the presence of a standard name. A standard label attached to a different formula is a defect even when the output is numerically self-consistent. Keep method references in a version-controlled glossary so the next task reads the method instead of relying on model memory.

## Red Flags (Stop and Reassess)

- Writing code that generates fake/random data
- Using a different month/year than requested
- Creating files without verifying content
- Overcomplicating simple tasks
- Filtering too broadly (including unrelated sections)
- Shifting columns in data (description leaking into unit field)
- Doing the task yourself instead of using an agent
- Expanding scope beyond what was requested (e.g., all months when only one was asked, all sections when one was asked) — confirm scope with the user before broadening
- Raising permission/approval concerns for tools that work in the VPS environment; just run the tool and report actual errors
- Tanım and Açıklama being duplicates of each other

## Excel Formatting Preferences

- Professional appearance: title row (merged, styled), header row (fill color + bold), borders on all cells, number format for prices, column widths, freeze panes.
- Center-align: Sıra No, Birim, Birim Fiyat (TL), Montaj Bedeli (TL) columns.
- Middle vertical alignment (Alignment vertical='center') on ALL cells.
- Row height: 28 for all data rows (headers excluded, keep header height as is).
- Column widths: auto-fit to longest content (no arbitrary fixed widths; use max(len) + padding, capped reasonably).
- Filters: apply auto_filter on the header row (ws.auto_filter.ref = header range).
- Açıklama column must NOT contain "Bölüm:" prefix — plain text only.
- Tanım column must include meaningful context (e.g., "25x40 cm vidalı lavabo" not just "25x40 cm vidalı").
- Açıklama must be separate from Tanım — not a duplicate. Açıklama contains section/ölçü info, Tanım contains the item description.
- Split section names at '(Ölçü:' to separate name from ölçü info.

## PDF Parsing Lessons

- Multi-line descriptions: join with space, don't assign continuation lines to wrong fields.
- Adjacent poz merge: PDF extraction can merge consecutive poz rows; validate each poz maps to one distinct row.
- Derived positions: PDF may reference base poz with adjustment rule (%10 eksiltilerek); create derived pozlar with adjusted values.
- Section headers: any non-poz, non-unit, non-price line with 9+ chars that doesn't start with '(' and doesn't contain header keywords (Güncel, Endeks, Birim, Fiyat, Montaj, TÜİK).
- Poz numbers can have descriptions on the same line (e.g., '25.100.1001 25x40 cm vidalı').
- JSON field semantics can be inconsistent (birim_fiyat vs montaj_bedeli) — verify against PDF.
- Always verify parsed JSON against original PDF before using.

## Lessons Learned (Mekanik Birim Fiyat Çalışmaları)

- Derived prices (e.g., %10 discounted) must be Excel FORMULAS referencing the source row, not hardcoded values — hardcoded values get stale and may be miscalculated.
- Header/title poz rows (no price, e.g. 25.175.1000) must be EXCLUDED from Excel output — only priced positions.
- When JSON parsing may be incomplete (merged lines), cross-check with PDF pages (PyMuPDF) before finalizing.
- Derived position numbers (e.g., 25.175.1001-1012) must be explicitly created with correct descriptions, not assumed from JSON.
- Scope discipline: only requested month + section. Do not expand to all months/sections without user confirmation.
- Açıklama column: plain text, no "Bölüm:" prefix. Tanım = "{Kategori} - {açıklama}".
- Always verify row count and sample values against source before sending.

- Ask the user rather than guessing
- Report what was found vs. what was requested
- Never silently substitute fabricated data for missing real data

## Known Data Sources

- CSB mekanik birim fiyat: /opt/data/Mekanik Birim Fiyat/ — 3 months of JSON + PDF files
- AgentMail API key: in /opt/data/.env as AGENTMAIL_API_KEY
- AgentMail inbox: krc_info@agentmail.to
- Email recipients: melih-karaca@hotmail.com (PDF + Excel), ayhanarslanselfbox@gmail.com (PDF only)

## Related Skills

- csb-mekanik-birim-fiyat: CSB monthly birim fiyat automation, JSON parsing, Excel export, email sending.
- agentmail: Email sending via REST API with attachments.

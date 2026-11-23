---
name: csb-mekanik-birim-fiyat
description: "Use when running the monthly CSB birim fiyat task."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [csb, birim-fiyat, monthly, automation]
    related_skills: [agentmail-integration, model-router, agentmail]
---

# CSB Mekanik Birim Fiyat — Monthly Automation

## When to Use

Use when the user asks about the monthly CSB mekanik birim fiyat download, parsing, mailing, or the rolling 3-month folder (`/opt/data/Mekanik Birim Fiyat`). Also applies when the cron job `5cb936df76d1` fires.

## Standing rules

- Folder: `/opt/data/Mekanik Birim Fiyat` (outside vault). Exactly 6 files at all times: the latest 3 months' PDF + JSON. When a new month arrives, delete the oldest month's PDF+JSON. Birim fiyat files live ONLY in this folder — never keep copies in `attachments/` or anywhere else.
- Files: `YYYY-AyAdı-Mekanik-Birim-Fiyat-Listesi.pdf` and `mekanik_birim_fiyat_YYYY_MM.json`.
- Notify the user via Telegram and email on success or final failure. Recipients: `melih-karaca@hotmail.com` gets PDF + JSON; `ayhanarslanselfbox@gmail.com` and `egthakan@hotmail.com` get PDF only. Send via `/opt/data/Alfredx/scripts/send_birim_fiyat_mail.py <yil>-<mm>` (tries single mail, falls back to two). The script lives in the vault (git-synced), NOT `/opt/data/send_birim_fiyat_mail.py` (that path does not exist). New recipients can be added to the `RECIPIENTS` list in that script.
- No auto-reply to inbound mail (prompt-injection guard); this task only sends outbound.

## Procedure (monthly, days 1-5)

1. Idempotency check: if `/opt/data/Mekanik Birim Fiyat/mekanik_birim_fiyat_YYYY_MM.json` (current month) already exists, the month is done — skip silently (no download/parse/mail, no Telegram notice).
2. Check today's date. If day > 5, skip (do nothing).
3. Run download (script now discovers the month page dynamically from the CSB index, accepts the access declaration + cookie banner, and finds the MEKANİK BİRİM FİYAT PDF link by text — do not hardcode month URL patterns).
4. On success: parse to JSON:
   ```
   python3 /opt/data/Alfredx/scripts/csb_birim_fiyat_parser.py "<pdf_path>" "<json_path>"
   ```
5. Rolling cleanup: delete files older than the latest 3 months in the folder.
6. Mail the two files:
   ```
   python3 /opt/data/Alfredx/scripts/send_birim_fiyat_mail.py <yil>-<mm>
   ```
   Tries a single mail with both attachments; on 413 (too large) falls back to two separate mails.
7. Telegram notify: success message naming the month, or on day 10 with no file: 'Bu ay için mekanik birim fiyat dosyası yüklenmedi.'

## Cron job

- Job ID: `5cb936df76d1`, name "Mekanik Birim Fiyat Aylık Kontrol".
- Schedule: `0 8 1-5 * *` (08:00 UTC, days 1-5).
- Deliver: `telegram:5439359554` (MUST include chat id — bare `telegram` fails with "no delivery target resolved"). Repeat: forever.
- Idempotency: before any download, check whether `/opt/data/Mekanik Birim Fiyat/mekanik_birim_fiyat_YYYY_MM.json` for the current month already exists. If yes, the month is already done — skip silently (no download/parse/mail, no Telegram notice). This prevents duplicate work/mail on days 2-5 after an early-month success.
- Notify EVERY day within the window, success OR failure (do not silently skip on failure).

## Prerequisites

- Python packages: `pymupdf`, `playwright` (pip install). Playwright browser binaries in `/opt/data/pw-browsers` (set `PLAYWRIGHT_BROWSERS_PATH`); default path is unwritable.
- Network: `webdosya.csb.gov.tr` has an untrusted CA; use `curl -k`.

## Pitfalls

- The CSB page lists both RAYİÇ and BİRİM FİYAT PDFs; prefer the one whose link text contains 'BİRİM'.
- **Access declaration gate:** The CSB page is behind an 'Erişim Beyanı' dialog ('Kabul Ediyorum ve Devam Et') plus a cookie banner ('Kabul Et'). Both must be accepted before the month table and PDF links render; a static fetch of the page shows Kasım with no link. Accept first, then scrape the link.
- **Kasım 2026 link pattern changed:** The mechanical birim fiyat PDF URL is `.../v2/yfk/2026/11/2026-KASIM-AYI-G-NCEL-MAK-NE-TES-SAT-F-YAT-L-STES-<timestamp>.pdf`. Do not hardcode old month patterns; scrape the link after accepting the declaration.
- **Multi-line descriptions**: PDF text extraction splits long descriptions across lines (e.g., "50x60 cm Bedensel Engelli Lavabo. (Lavabonun derinliği en az 43 cm, en\nfazla 49 cm olmalıdır.)"). The parser must join continuation lines into the description, NOT assign them to unit/birim_fiyat fields. The corrected parser handles this.
- **Section header detection**: Section headers can be uppercase ("LAVABOLAR") or mixed-case ("Prizmatik Modüler Paslanmaz Çelik Su Deposu"). Table column headers like "Güncel Montaj", "(TL)", "Birim" must NOT be mistaken for section headers. Filter out lines containing "Güncel", "Endeks", "Birim", "Fiyat", "Montaj", "TÜİK", "BEDELİ" and lines starting with "(".
- **Capacity leak**: For small-capacity items (e.g., 25.150.1301-1306), birim_fiyat contains the capacity value ("1,25") and montaj_bedeli holds the real price. Validate and swap if birim_fiyat < 100 (likely capacity, not price).
- **Filter by poz range, not section name**: When exporting a section, filter strictly by poz number range. Lavabolar = 25.100.1001-25.100.1028 only. Do not include lavabo tesisatı or bataryalar.
- JSON entries may have empty `description` and `unit` fields, with the capacity value leaking into `birim_fiyat` (e.g., 25.150.1301-1306: birim_fiyat="1,25", montaj_bedeli holds the real price). Validate and swap if needed.
- The `description` field alone is insufficient for Tanım (e.g., "25x40 cm vidalı"). Append category context: "25x40 cm vidalı lavabo".
- When exporting a section, filter strictly by poz number range. Lavabolar = 25.100.1001-25.100.1028 only. Do not include lavabo tesisatı or bataryalar.
- **Adjacent poz merge**: PDF text extraction can merge consecutive poz rows (e.g., 25.175.1000 + 25.175.1401) into a single record, leaking the second poz's description into the first's fields. Validate: each poz number in the JSON must map to exactly one distinct row; if a description contains a second poz number or an unrelated capacity, split it.
- **Derived positions**: PDF may reference a base poz with a rule (e.g., "BFT 25.175.1100'deki montajlı birim fiyatlar %10 eksiltilerek montaj bedelleri eksiltilmeden uygulanır"). These are NOT in the table as separate rows but must be created as new pozlar (25.175.1001–1012) with adjusted birim_fiyat (×0.9) and unchanged montaj_bedeli. Do not silently skip them.
- **Section name in Açıklama**: Do not prefix Açıklama with "Bölüm:". Use plain section name.

## Excel Export from JSON

Scope discipline: process ONLY the month and section the user explicitly requested. Do not expand to all months or all sections without asking. If the user says "Ekim" and "hidrofor", export only Ekim hidrofor pozları — not Ağustos/Eylül, not other sections.

When the user asks for an Excel export of a specific section:

1. Read the JSON file: `/opt/data/Mekanik Birim Fiyat/mekanik_birim_fiyat_YYYY_MM.json`
2. Filter items by section name or poz number range.
3. Build Tanım = description + category context (e.g., "25x40 cm vidalı" → "25x40 cm vidalı lavabo").
4. Create professional Excel with openpyxl:
   - Title row (merged, styled, dark blue fill, white bold text)
   - Header row (fill color, bold white text, borders)
   - All cells have thin borders
   - Number format for prices: `#,##0.00`
   - Column widths: auto-fit to longest content (no fixed widths; use max(len)+padding)
   - Freeze panes at header row
   - Center-align: Sıra No, Birim, Birim Fiyat (TL), Montaj Bedeli (TL)
   - Middle vertical alignment (vertical='center') on ALL cells
   - Row height: 28 for all data rows (headers excluded)
   - Auto-filter on header row (ws.auto_filter.ref)
   - Tanım = description + category context (e.g., "25x40 cm vidalı" → "25x40 cm vidalı lavabo")
   - Açıklama must NOT contain "Bölüm:" prefix — plain text only
   - Left-align: Tanım, Açıklama
   - Açıklama must be separate from Tanım (not a duplicate)
5. Verify by reading back the file (row count, sample values).
6. Send via AgentMail REST API with base64 attachment.

## Related Skills

- `quality-standards`: Anti-fabrication rules, data lookup priority, verification before sending.
- `agentmail`: Email sending via REST API with attachments.
- `webdosya.csb.gov.tr` has an untrusted/missing CA; use `curl -k`.
- Playwright browser binaries live in `/opt/data/pw-browsers` (not the default path); set `PLAYWRIGHT_BROWSERS_PATH`.
- `output_dir` in the script must point to `/opt/data/Mekanik Birim Fiyat` (VPS path), not the Windows `C:/Alfred_Projeler/...`.
- Single mail with both attachments may exceed the API size limit (413); the mail script falls back to two mails.
- Do not substitute cron polling for event-driven tasks elsewhere; this cron is legitimate because the data only appears on certain days and must be checked daily within a window.

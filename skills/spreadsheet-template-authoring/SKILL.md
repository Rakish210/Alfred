---
name: spreadsheet-template-authoring
description: "Use when creating Excel templates with openpyxl."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [excel, openpyxl, templates, formulas, calendar]
    related_skills: []
---

# Spreadsheet Template Authoring

## When to Use

- User asks for an Excel (.xlsx/.xlsm) template with calendars, schedules, task tracking, or formula-driven views.
- Need to generate or modify workbooks programmatically with openpyxl.

## Procedure

1. Use openpyxl with real Python types: dates as `datetime.date`, times as `datetime.time`, not strings.
2. Apply number formats (`yyyy-mm-dd`, `hh:mm`) after writing values.
3. Add data validation for dropdowns (categories, statuses, months).
4. Style headers and set column widths; wrap text for note cells.
5. For dynamic views, prefer formulas that Excel can store safely:
   - Use English function names and comma separators in formula strings (XLSX stores formulas in US/English syntax).
   - Avoid locale-specific array constants (e.g. `{"Ocak";...}`); use a helper table (Months sheet) + `MATCH`/`VLOOKUP`.
   - Avoid whole-column dynamic arrays (`FILTER`) if targeting older Excel; prefer `INDEX`/`MATCH`/`IF`.
   - Set `wb.calculation.fullCalcOnLoad = True` so Excel recalculates on open.
6. For calendars, keep day-number cells and note cells separate; allow multiple note slots per day.
7. Deliver the file via `MEDIA:` and ask for feedback.

## Pitfalls

- XLSX formulas must use English function names and commas, even if the user's Excel is Turkish; localized names/semicolons can trigger repair or #NAME? errors.
- `FILTER`/`TEXTJOIN` may be unavailable in older Excel; use `INDEX`/`MATCH` for broad compatibility.
- Array formulas or whole-column references can be stripped by Excel repair; simplify and test.
- Always store dates/times as real types, not strings, or comparisons and number formats fail.
- Calendar formulas referencing Events ranges require the Events sheet to have contiguous data rows.
- Single-sheet month dropdown with user-entered notes requires VBA/macros; without macros use separate monthly sheets or stacked months.
- If users will type notes directly in calendar cells, formulas cannot both display and accept input; use static grids or split day-number and note cells.

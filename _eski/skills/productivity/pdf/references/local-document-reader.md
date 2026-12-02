# Local document reader (multi-format → Markdown)

Use when a task needs local PDF/Word/Excel/PowerPoint text in Markdown, especially page/slide/sheet-level reading or replacement of a document-conversion plugin.

## Build order

1. Start with one argparse CLI in the persistent scripts directory that writes Markdown to stdout. No MCP, no config change, no new dependencies in the first pass.
2. Prove the text-layer path on one real domain document and on tiny synthetic DOCX/XLSX fixtures before adding OCR or exotic formats.
3. Add OCR only after the text-layer path is verified. Keep OCR as a routing decision, not as the default path.

## Format decision table

| Format | Reader | Partial selection |
|---|---|---|
| PDF | PyMuPDF text layer, pymupdf4llm for Markdown | `--pages` accepting single pages and ranges (`2-5,9`) |
| DOCX | python-docx headings/tables | paragraph or table index |
| XLSX | openpyxl, `data_only=True` | `--sheets`; repeat merged-cell values into every covered row so rows stay distinguishable |
| PPTX | `zipfile` + `lxml` over `ppt/slides/slideN.xml` `<a:t>` nodes when python-pptx is unavailable | slide number |
| CSV / HTML / ODT / EPUB | stdlib `csv`, `html.parser`, `zipfile` + XML | row or section |
| RTF / HWP / legacy `.doc`/`.ppt` | dedicated parser needed | defer to a later phase |

## OCR routing

- Detect a page with no text layer but with images; render at 300 dpi and send only those pages to OCR.
- Emit an explicit `OCR` marker or warning on recovered pages. Never fabricate text and never report an empty text layer as "no content".
- Choose the OCR engine by tradeoff, not habit: lightweight offline ONNX model for volume; system Tesseract when language coverage matters; high-quality layout/equation extractor for hard documents; vision analysis per page for a handful of scans.
- Keep OCR output out of the vault as a cache artifact; only the reader script belongs in git.

## Deployed reader in this setup

- Path: `/opt/data/Alfredx/scripts/docread.py` (vault, git-synced). Invoke with `python3`, whose site-packages already carry pymupdf/pymupdf4llm, python-docx, openpyxl and the OCR engines.
- Usage: `python3 docread.py FILE [--pages 1-3,5] [--sheets "Name,2"] [--slides 2-3] [--max-chars N] [--no-ocr] [--engine auto|rapidocr|marker]`. Markdown goes to stdout; warnings are emitted as blockquote lines inside that Markdown.
- The header records selected pages/sheets, engine and OCR pages — keep it when diffing outputs between runs.
- Legacy `.doc/.ppt/.xls/.xlsb/.hwp/.dot/.rtf` return an explicit unsupported-format warning with exit 0, not a crash or fabricated text.
- To validate an engine change, run the same scanned fixture with and without it: the fallback warning must disappear, the recognized text must be real, and a text-layer document must stay byte-identical on the fast path.

## Pitfalls

- Import `pymupdf`, not deprecated `fitz`, in new code — the alias warns and may be removed.
- Carry the same page-number convention across formats; document whether selection is 0- or 1-based and convert once at the boundary.
- Bound output with `--max-chars` so one large sheet cannot flood the conversation context.
- A converted document's fidelity claims must be tested against a real file from the user's domain, not only a synthetic fixture.
- Verify with concrete evidence: exact command, output byte count, and first lines of returned Markdown. Report those, not a description of what the script should do.
- Exercise boundary inputs (out-of-range page/sheet selections, empty file, missing file) before committing; warning and exit-code paths hide nested-logic bugs that a clean happy-path run never touches.

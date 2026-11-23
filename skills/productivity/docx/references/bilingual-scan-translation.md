# Bilingual scan to Word deliverable (one or two pages)

Use when the user supplies scanned or photographed documents and asks for one Word file per source: either translation only (single page) or original text on page 1 plus professional translation on page 2.

## Standing rules for this user

- Page 1: transcribe the source verbatim, including words in other languages that appear in the original. Do not translate or "correct" them.
- Page 2: translate ONLY from the requested source language. Other-language words present in the original must not be repeated or translated on page 2.
- One font (Times New Roman) and one color (black) for the entire file. No decorative frames, stamps, logos, illustrations, or source image as background unless explicitly requested.
- Approximate only position and size: centered headings, larger title/name, smaller body, spacers for vertical rhythm, two-column signature block.
- Handwritten signatures are represented by the literal text `<Signature>`.
- Follow the user's latest page-count decision. A translation-only request means one page: no original page, no forced break, and no empty second page. Verify `page_count == 1` and zero page breaks.
- Never fabricate unreadable stamp or signature text; omit it or report it as unclear.
- Output naming follows `<prefix>_<source stem>.docx`; deliver into `/opt/data/Alfredx/Belgeler/` per the vault document rule. Keep verification PDFs outside the delivery folder.

## Translation quality rules

- For Kazakh institutional abbreviations in a Russian source, translate the legal type from Russian and do not carry the Kazakh abbreviation into English: `КГУ` → `Communal State Institution`, `КГКП` → `Communal State Treasury Enterprise`.
- Award grammar: `is awarded to <Name>, a <grade> student ...` — never `is awarded student of ...`. Keep the rationale as one natural sentence and retain source details (competition, forum name, department) that affect meaning.
- When the user supplies corrected wording, apply it verbatim to the affected files and re-verify all files; do not preserve an earlier deliverable's phrasing.

## Procedure

1. Extract images from the archive into a scratch directory (`zipfile` works when `unzip` is unavailable).
2. Use `vision_analyze` on each image for verbatim transcription and layout notes; cross-check names and numbers against any user-provided reference text. Local OCR is not reliable for Cyrillic.
3. Build a JSON spec with `page1` and `page2` block arrays (`centered_title`, `centered_text`, `paragraph`, `spacer`, `signature_table`). Omit the `color` key entirely.
4. Render with a dedicated builder that binds Times New Roman on all four `rFonts` at both style and run level. Use its two-page mode (forced `page_break`) only when the original page is requested; use its single-page mode for translation-only output.
5. Verify: `docx_read --text/--structure`, `docx_validate`, Gotenberg office to PDF, and PyMuPDF `page_count` equal to the requested page count. In two-page mode assert page 1 contains the source script, page 2 contains none of it, and `<Signature>` appears on both pages; in single-page mode assert zero Cyrillic characters, zero page breaks, and `<Signature>` present.
6. Commit the final docx to the vault and log the outcome; move verification artifacts back to scratch.

## Pitfalls

- Do not let page 2 inherit other-language headings from page 1; strip them explicitly before building the spec.
- Do not rely on `docx_create.py` for this class: it lacks alignment and full `rFonts` binding.
- A page break does not guarantee two pages; verify with a renderer and reduce spacers or font sizes if the body overflows.
- Reusing a two-page spec after the original page is dropped leaves a blank page 2 even when page 2 is empty; switch to the builder's single-page mode instead of deleting blocks by hand.
- Report conflicting name or institution readings from vision instead of silently choosing one; keep page 1 faithful to the user's reference and normalize only in the translation when instructed.
- Do not silently keep a previously delivered institution mistranslation when the user supplies the correct legal term; regenerate and re-verify every affected file.

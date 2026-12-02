---
name: web-file-conversion
description: "Use when converting files via browser-based converters."
version: 1.0.0
author: Hermes
license: MIT
metadata:
  hermes:
    tags: [browser, file-conversion, convertio]
    related_skills: []
---

# Web File Conversion

## When to Use

- User asks to convert a file using a browser-based converter such as Convertio.
- **User preference (updated):** Convertio is used **only** for raster→DXF conversions (jpg/png → DXF). For all other conversions, prefer the appropriate tool: Gotenberg (PDF/Office high-fidelity), Python libraries (data-driven/batch), or other methods. Do NOT default to Convertio for general file conversion.
- Need to upload a local file, select an output format, run conversion, and download the result.

## Procedure (Convertio example)

1. Open the dedicated conversion URL when available (e.g. `https://convertio.co/jpg-dxf/`); it preselects input/output formats and avoids manual category navigation.
2. Upload with `upload_file('#pc-upload-add', '/path/to/input')` (hidden file input). Wait ~3-5s.
3. Confirm the output format is selected; if using the generic homepage, open the format dropdown and click the desired format (formats may be grouped by category tabs such as Image/Document).
4. Click the Convert button (`button` with text `Convert`/`Dönüştür`).
5. Poll page text for `Download`/`İndir`/`FINISHED` (conversion can take ~10-30s).
6. Extract the download anchor `href` and fetch it with `curl -sL "<url>" -o /opt/data/<name>.<ext>`.
7. Verify file exists and inspect first bytes/header before delivering via `MEDIA:`.

## Pitfalls

- Do not assume the generic homepage has the output format visible; dedicated `/from-to/` URLs reduce manual selection errors.
- Format lists can be category-tabbed; if DXF (or another format) is not in the first tab, click the relevant category tab (e.g. Document/Belge).
- Browser downloads may not land in a predictable directory; capture the anchor `href` and download with curl instead of relying on browser download handling.
- Convertio does not support MD→PDF (returns "We can't convert files in the direction MD->PDF yet"). For markdown→PDF/docx, fall back to python-docx (available) with a small parser, or install `markdown` + `reportlab`/`fpdf` via pip. Do not retry Convertio for this direction.
- Always verify the downloaded file (size + header/content) before telling the user conversion succeeded.

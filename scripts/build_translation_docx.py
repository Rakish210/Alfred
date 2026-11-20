#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a translation .docx from a JSON spec.

Default: 2 pages (original page + English page) with a forced page break.
``--single-page``: only the spec's ``page2`` blocks, printed as one page
with no page-break paragraph.  All other behaviour is unchanged.

The helper is deliberately generic: it never reads the certificate JPEGs and
contains no document-specific text.  A caller supplies a JSON spec describing
page 1 and page 2 as ordered blocks; this script lays them out on one A4
document with a forced page break in between, binds Times New Roman on all
four rFonts attributes (ascii / hAnsi / eastAsia / cs) at style AND run level
so Cyrillic text is covered, and writes:

    /opt/data/Alfredx/Belgeler/Translate_RU-EN_<name>.docx

Verification (on by default, disable with --no-verify):
  * docx_read.py --text        (full text as JSON)
  * docx_read.py --structure   (outline / counts as JSON)
  * docx_validate.py           (package health-check)
  * if GOTENBERG_URL is set: gotenberg_convert.py office -> PDF, then
    PyMuPDF page_count must be exactly 2 (1 with --single-page).

Example spec (dummy text only -- replace with real content in the real task):

{
  "name": "example",
  "page": {"width_mm": 210, "height_mm": 297,
           "margins_mm": {"top": 20, "bottom": 20, "left": 20, "right": 20}},
  "page1": [
    {"type": "centered_title", "text": "ПРИМЕР ДОКУМЕНТ", "size_pt": 16, "bold": true},
    {"type": "spacer", "lines": 1},
    {"type": "centered_text", "text": "Сертификат образец", "size_pt": 12},
    {"type": "paragraph", "text": "Если ___ подписано в городе Moscow.", "size_pt": 12},
    {"type": "signature_table", "border": false,
     "rows": [["Подпись", "Дата"], ["____________", "___ / ___ / ____"]],
     "size_pt": 11}
  ],
  "page2": [
    {"type": "centered_title", "text": "SAMPLE DOCUMENT", "size_pt": 16, "bold": true},
    {"type": "spacer", "lines": 1},
    {"type": "centered_text", "text": "Sample certificate (translation)", "size_pt": 12},
    {"type": "paragraph", "text": "If ___ signed in the city of Moscow.", "size_pt": 12},
    {"type": "signature_table", "border": false,
     "rows": [["Signature", "Date"], ["____________", "___ / ___ / ____"]],
     "size_pt": 11}
  ]
}

Supported block types (minimum set):
  centered_title   centered paragraph, use for headings
  centered_text    centered paragraph, use for subheadings / centered lines
  paragraph        normal paragraph; alignment: left|center|right|justify
  spacer           empty line(s); "lines": N (default 1), optional size_pt
  signature_table  two-column table; "rows": [[left, right], ...]
                   (or "left"/"right" for a single row), optional
                   "widths_mm": [a, b], "border": true/false,
                   "cell_alignment", plus the common text formatting keys.

Common per-block keys: text, size_pt, bold, italic, underline, color
("RRGGBB", optional leading '#'), alignment.  Text may contain "\\n" for
line breaks.  Run-level formatting is applied to every run, including table
cells; block-level defaults can be overridden per run with "runs": [...] using
the same keys.

Usage examples:
  python3 build_translation_docx.py spec.json --name dummy
  python3 build_translation_docx.py spec.json --name dummy --no-verify
  python3 build_translation_docx.py spec.json --name dummy --single-page --verify
  python3 build_translation_docx.py --help
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

FONT = "Times New Roman"
DEFAULT_OUT_DIR = Path("/opt/data/Alfredx/Belgeler")
DOCX_SKILL = Path("/opt/data/skills/productivity/docx/scripts")
GOTENBERG_CLIENT = Path("/opt/data/Alfredx/scripts/gotenberg_convert.py")
RFONT_ATTRS = ("ascii", "hAnsi", "eastAsia", "cs")

ALIGNMENTS = {
    "left": WD_ALIGN_PARAGRAPH.LEFT,
    "center": WD_ALIGN_PARAGRAPH.CENTER,
    "centered": WD_ALIGN_PARAGRAPH.CENTER,
    "right": WD_ALIGN_PARAGRAPH.RIGHT,
    "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
}


# --------------------------------------------------------------------------- #
# font binding helpers
# --------------------------------------------------------------------------- #
def _get_or_add_rFonts(rPr):
    """Return w:rFonts in rPr, creating it in schema-correct position."""
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rStyle = rPr.find(qn("w:rStyle"))
        if rStyle is not None:
            rStyle.addnext(rFonts)
        else:
            rPr.insert(0, rFonts)
    return rFonts


def bind_font_rPr(rPr, font: str = FONT):
    """Set all four rFonts attributes on an existing w:rPr element."""
    rFonts = _get_or_add_rFonts(rPr)
    for attr in RFONT_ATTRS:
        rFonts.set(qn("w:" + attr), font)
    # Theme attributes outrank explicit font names in some renderers; drop any
    # leftover *Theme hint so Times New Roman is the single effective font.
    for attr in list(rFonts.attrib):
        if attr.rsplit("}", 1)[-1].lower().endswith("theme"):
            del rFonts.attrib[attr]
    return rFonts


def bind_font_on_run(run, font: str = FONT):
    bind_font_rPr(run._element.get_or_add_rPr(), font)


def bind_font_on_style(style, font: str = FONT):
    bind_font_rPr(style.element.get_or_add_rPr(), font)


def bind_document_defaults(doc, font: str = FONT):
    """Set docDefaults rPrDefault rFonts to font (covers every inherited style)."""
    styles_el = doc.styles.element
    doc_defaults = styles_el.find(qn("w:docDefaults"))
    if doc_defaults is None:
        doc_defaults = OxmlElement("w:docDefaults")
        styles_el.insert(0, doc_defaults)
    rpr_default = doc_defaults.find(qn("w:rPrDefault"))
    if rpr_default is None:
        rpr_default = OxmlElement("w:rPrDefault")
        doc_defaults.insert(0, rpr_default)
    rPr = rpr_default.find(qn("w:rPr"))
    if rPr is None:
        rPr = OxmlElement("w:rPr")
        rpr_default.append(rPr)
    bind_font_rPr(rPr, font)


# --------------------------------------------------------------------------- #
# formatting helpers
# --------------------------------------------------------------------------- #
def _effective(block: dict, run_spec: dict, key: str, default=None):
    if key in run_spec:
        return run_spec[key]
    return block.get(key, default)


def _apply_run_format(run, block: dict, spec: dict, align_for_children: bool = False):
    """Apply common formatting keys to a run, then bind TNR on all rFonts."""
    size = _effective(block, spec, "size_pt")
    if size is not None:
        run.font.size = Pt(float(size))
    for key, attr in (("bold", "bold"), ("italic", "italic"),
                      ("underline", "underline")):
        val = _effective(block, spec, key)
        if val is not None:
            setattr(run.font, attr, bool(val))
    color = _effective(block, spec, "color")
    if color:
        hexstr = str(color).lstrip("#")
        if len(hexstr) == 6:
            run.font.color.rgb = RGBColor.from_string(hexstr)
    bind_font_on_run(run)


def _resolve_alignment(block: dict, default=None):
    value = block.get("alignment", default)
    if value is None:
        return None
    if isinstance(value, int):
        return value
    return ALIGNMENTS.get(str(value).lower().strip())


def _add_text_runs(para, block: dict, text: str, overrides: dict | None = None):
    """Add text to a paragraph, splitting embedded newlines into w:br."""
    overrides = overrides or {}
    runs = block.get("runs")
    if runs and overrides == {}:
        for r in runs:
            _add_single_run(para, block, str(r.get("text", "")), r)
        return
    _add_single_run(para, block, str(text), overrides)


def _add_single_run(para, block: dict, text: str, spec: dict):
    parts = str(text).split("\n")
    for idx, part in enumerate(parts):
        if idx:
            run = para.add_run()
            run.add_break()  # line break inside the paragraph
            _apply_run_format(run, block, spec)
        if part:
            run = para.add_run(part)
            _apply_run_format(run, block, spec)
    # Guarantee at least one run exists so run-level rFonts is provable.
    if not parts or (len(parts) == 1 and not parts[0]):
        run = para.add_run("")
        _apply_run_format(run, block, spec)


def _add_paragraph(doc, block: dict, default_align=None):
    para = doc.add_paragraph()
    align = _resolve_alignment(block, default_align)
    if align is not None:
        para.alignment = align
    _add_text_runs(para, block, block.get("text", ""))
    return para


def _add_spacer(doc, block: dict):
    lines = int(block.get("lines", 1) or 1)
    for _ in range(max(1, lines)):
        para = doc.add_paragraph()
        align = _resolve_alignment(block)
        if align is not None:
            para.alignment = align
        if block.get("size_pt") is not None:
            para.paragraph_format.line_spacing = 1.0
        # Empty run: keeps the paragraph, and carries bound TNR rFonts.
        run = para.add_run("")
        _apply_run_format(run, block, {})
        if block.get("size_pt") is not None:
            run.font.size = Pt(float(block["size_pt"]))


def _add_signature_table(doc, block: dict):
    rows = block.get("rows")
    if not rows:
        if "left" in block or "right" in block:
            rows = [[block.get("left", ""), block.get("right", "")]]
        else:
            rows = []
    ncols = 2
    table = doc.add_table(rows=0, cols=ncols)
    table.autofit = False
    if block.get("border"):
        table.style = "Table Grid"

    widths = block.get("widths_mm")
    cell_align = _resolve_alignment(block, block.get("cell_alignment"))

    for row in rows:
        if not isinstance(row, (list, tuple)):
            row = [row, ""]
        cells = table.add_row().cells
        for i in range(ncols):
            text = str(row[i]) if i < len(row) else ""
            cell = cells[i]
            if widths and i < len(widths):
                cell.width = Mm(float(widths[i]))
            para = cell.paragraphs[0]
            if cell_align is not None:
                para.alignment = cell_align
            _add_text_runs(para, block, text)
            # Guarantee a run even for empty cells.
            if not para.runs:
                run = para.add_run("")
                _apply_run_format(run, block, {})


BLOCK_TYPES = {
    "centered_title", "centered_text", "paragraph", "spacer", "signature_table"
}


def add_block(doc, block: dict):
    btype = str(block.get("type", "")).lower()
    if btype not in BLOCK_TYPES:
        raise ValueError(
            f"unknown block type {btype!r}; accepted: {sorted(BLOCK_TYPES)}")
    if btype == "centered_title":
        _add_paragraph(doc, block, WD_ALIGN_PARAGRAPH.CENTER)
    elif btype == "centered_text":
        _add_paragraph(doc, block, WD_ALIGN_PARAGRAPH.CENTER)
    elif btype == "paragraph":
        _add_paragraph(doc, block)
    elif btype == "spacer":
        _add_spacer(doc, block)
    elif btype == "signature_table":
        _add_signature_table(doc, block)


# --------------------------------------------------------------------------- #
# document build
# --------------------------------------------------------------------------- #
def get_pages(spec: dict):
    if "page1" in spec or "page2" in spec:
        p1 = spec.get("page1", [])
        p2 = spec.get("page2", [])
    elif "pages" in spec:
        pages = spec["pages"]
        if isinstance(pages, dict):
            p1 = pages.get("1", pages.get("page1", []))
            p2 = pages.get("2", pages.get("page2", []))
        elif isinstance(pages, list) and len(pages) == 2:
            p1, p2 = pages
        else:
            raise ValueError("'pages' must be a 2-item list or an object with keys 1 and 2")
    else:
        raise ValueError("spec must define 'page1'/'page2' or 'pages'")
    if not isinstance(p1, list) or not isinstance(p2, list):
        raise ValueError("page 1 and page 2 must both be JSON arrays of blocks")
    return p1, p2


def build(spec: dict, output: Path, single_page: bool = False) -> dict:
    page1, page2 = get_pages(spec)
    doc = Document()

    page_cfg = spec.get("page", {})
    section = doc.sections[0]
    section.page_width = Mm(float(page_cfg.get("width_mm", 210)))
    section.page_height = Mm(float(page_cfg.get("height_mm", 297)))
    margins = page_cfg.get("margins_mm", {})
    for side in ("top", "bottom", "left", "right"):
        setattr(section, side + "_margin",
                Mm(float(margins.get(side, 20))))

    # Bind TNR everywhere: document defaults -> Normal style -> every run.
    bind_document_defaults(doc)
    bind_font_on_style(doc.styles["Normal"])
    dpf = None
    try:
        dpf = doc.styles["Default Paragraph Font"]
    except KeyError:
        pass
    if dpf is not None:
        bind_font_on_style(dpf)
    doc.styles["Normal"].font.name = FONT

    # Backward-compatible default: page 1, a forced page break, then page 2.
    # --single-page: print only page2 as one page; no break paragraph at all.
    if not single_page:
        for block in page1:
            add_block(doc, block)

        brk = doc.add_paragraph()
        brk_run = brk.add_run()
        brk_run.add_break(WD_BREAK.PAGE)
        bind_font_on_run(brk_run)

    for block in page2:
        add_block(doc, block)

    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output))
    return {"output": str(output), "single_page": bool(single_page),
            "page1_blocks": 0 if single_page else len(page1),
            "page2_blocks": len(page2)}


# --------------------------------------------------------------------------- #
# verification
# --------------------------------------------------------------------------- #
def _run(cmd: list[str]) -> dict:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return {"command": cmd, "exit_code": proc.returncode,
            "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}


def count_page_breaks(docx_path: Path) -> int:
    """Fallback structural proof: number of w:br w:type='page' in document.xml."""
    import zipfile
    from lxml import etree
    with zipfile.ZipFile(docx_path) as zf:
        root = etree.fromstring(zf.read("word/document.xml"))
    return len(root.findall(".//" + qn("w:br") +
                            "[@" + qn("w:type") + "='page']"))


def verify(output: Path, want_pdf: bool = True, single_page: bool = False) -> dict:
    py = sys.executable
    expected_pages = 1 if single_page else 2
    expected_breaks = 0 if single_page else 1
    checks = []

    for flag in ("--text", "--structure"):
        res = _run([py, str(DOCX_SKILL / "docx_read.py"), str(output), flag])
        checks.append({"name": "docx_read " + flag, **res,
                       "ok": res["exit_code"] == 0})
    res = _run([py, str(DOCX_SKILL / "docx_validate.py"), str(output)])
    checks.append({"name": "docx_validate", **res,
                   "ok": res["exit_code"] == 0})

    page_count = None
    gotenberg_error = None
    pdf_path = output.with_name(output.stem + "_verify.pdf")
    if want_pdf and os.environ.get("GOTENBERG_URL", "").strip():
        res = _run([py, str(GOTENBERG_CLIENT), "office",
                    str(output), str(pdf_path)])
        checks.append({"name": "gotenberg office->pdf", **res,
                       "ok": res["exit_code"] == 0})
        if res["exit_code"] == 0 and pdf_path.exists():
            try:
                import pymupdf  # PyMuPDF >= 1.24; avoids fitz deprecation warning
                doc = pymupdf.open(str(pdf_path))
                page_count = doc.page_count
                doc.close()
            except Exception as exc:  # pragma: no cover - environment issue
                gotenberg_error = f"PyMuPDF open failed: {exc}"
        else:
            gotenberg_error = (res["stderr"] or res["stdout"] or
                               "gotenberg conversion returned no PDF")
    elif want_pdf:
        gotenberg_error = "GOTENBERG_URL is not set; PDF verification skipped"

    breaks = count_page_breaks(output)
    ok = (all(c["ok"] for c in checks) and breaks == expected_breaks and
          (page_count == expected_pages if (want_pdf and not gotenberg_error) else True))
    if want_pdf and page_count is not None:
        ok = ok and page_count == expected_pages

    # First readable lines of docx_read --text output, for a compact report.
    first_lines = []
    text_check = next((c for c in checks if c["name"] == "docx_read --text"), None)
    if text_check and text_check["stdout"]:
        first_lines = text_check["stdout"].splitlines()[:4]

    return {"ok": bool(ok), "page_count": page_count,
            "expected_pages": expected_pages, "page_break_count": breaks,
            "expected_page_breaks": expected_breaks, "checks": checks,
            "gotenberg_error": gotenberg_error,
            "docx_read_first_lines": first_lines,
            "pdf_path": str(pdf_path) if pdf_path.exists() else None}


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="build_translation_docx.py",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=("Build an A4 .docx from a JSON spec. Default: page 1 original "
                     "text, page 2 translation, forced page break. With "
                     "--single-page: only page2 blocks, one page, no page break. "
                     "Times New Roman bound on all four rFonts at style and run "
                     "level."),
        epilog=("Spec example and accepted block types: see the module docstring "
                "at the top of this file.\n"
                "Output: /opt/data/Alfredx/Belgeler/Translate_RU-EN_<name>.docx\n"
                "Exit codes: 0 ok, 1 spec/build error, 2 verification failure."))
    ap.add_argument("spec", help="path to the JSON spec file (UTF-8)")
    ap.add_argument("--name", default=None,
                    help="output name suffix; default: spec 'name' or spec filename stem")
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR),
                    help=f"output folder (default: {DEFAULT_OUT_DIR})")
    ap.add_argument("--verify", dest="verify", action="store_true", default=True,
                    help="run docx_read / docx_validate / Gotenberg+PyMuPDF checks (default)")
    ap.add_argument("--no-verify", dest="verify", action="store_false",
                    help="skip all verification after building")
    ap.add_argument("--no-pdf", dest="want_pdf", action="store_false", default=True,
                    help="verify docx only; do not convert to PDF even if GOTENBERG_URL is set")
    ap.add_argument("--single-page", action="store_true", default=False,
                    help="print only spec 'page2' as one page; no page-break "
                         "paragraph; verification expects page_count == 1 and "
                         "page_break_count == 0 (default: 2-page build unchanged)")
    args = ap.parse_args(argv)

    spec_path = Path(args.spec)
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(json.dumps({"ok": False, "error": f"cannot read spec: {exc}"},
                         ensure_ascii=False), file=sys.stderr)
        return 1

    name = args.name or spec.get("name") or spec_path.stem
    name = str(name).strip().replace(".docx", "")
    if not name:
        name = "unnamed"
    output = Path(args.out_dir) / f"Translate_RU-EN_{name}.docx"

    try:
        built = build(spec, output, single_page=args.single_page)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": f"build failed: {exc}"},
                         ensure_ascii=False), file=sys.stderr)
        return 1

    report = {"ok": True, **built}
    if args.verify:
        v = verify(output, want_pdf=args.want_pdf, single_page=args.single_page)
        report["verify"] = v
        if not v["ok"]:
            report["ok"] = False
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

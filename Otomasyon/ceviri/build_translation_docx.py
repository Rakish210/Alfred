#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""JSON spec -> çeviri .docx üretir (A4, Times New Roman, tek/iki sayfa).

Varsayılan kurgu: önce ``page1`` blokları (asıl metin), ardından zorunlu bir
sayfa kırılması, sonra ``page2`` blokları (çeviri). ``--single-page`` verilirse
yalnız ``page2`` blokları tek sayfa olarak yazılır ve sayfa kırılması eklenmez.

Tüm metin Times New Roman'a bağlanır: belge varsayılanları, Normal stili ve her
run düzeyinde dört ``w:rFonts`` özniteliği (ascii / hAnsi / eastAsia / cs)
birlikte set edilir; böylece Kiril alfabesi de kapsanır.

Çıktı yolu: ``ALFRED_KASA`` ortam değişkeni + ``\\05_Arsiv``; değişken yoksa
Windows'ta ``C:\\Alfred\\AlfredObsidian\\05_Arsiv``, diğer sistemlerde
``/srv/alfred/AlfredObsidian/05_Arsiv``. Dosya adı:
``Ceviri - <spec adı veya dosya adı> - YYYY-MM-DD.docx``.

Desteklenen blok türleri:
    centered_title   ortalanmış başlık
    centered_text    ortalanmış metin
    paragraph        normal paragraf; "alignment": left|center|right|justify
    spacer           boş satır(lar); "lines": N (varsayılan 1)
    signature_table  iki sütunlu tablo; "rows": [[sol, sağ], ...] veya
                     "left"/"right"; isteğe bağlı "widths_mm", "border",
                     "cell_alignment"

Ortak anahtarlar: text, size_pt, bold, italic, underline, color ("RRGGBB"),
alignment. Metinde "\\n" satır sonu üretir. Blok varsayılanları ``runs`` listesiyle
run bazında ezilebilir.

Kullanım:
    python build_translation_docx.py spec.json
    python build_translation_docx.py spec.json --single-page
    python build_translation_docx.py spec.json --out-dir C:\\tmp
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import zipfile
from datetime import date
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

FONT = "Times New Roman"
RFONT_ATTRS = ("ascii", "hAnsi", "eastAsia", "cs")
ARSIV_KLASORU = "05_Arsiv"
VARSAYILAN_KASA_WINDOWS = Path(r"C:\Alfred\AlfredObsidian")
VARSAYILAN_KASA_LINUX = Path("/srv/alfred/AlfredObsidian")
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

ALIGNMENTS = {
    "left": WD_ALIGN_PARAGRAPH.LEFT,
    "center": WD_ALIGN_PARAGRAPH.CENTER,
    "centered": WD_ALIGN_PARAGRAPH.CENTER,
    "right": WD_ALIGN_PARAGRAPH.RIGHT,
    "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
}

BLOCK_TYPES = {
    "centered_title", "centered_text", "paragraph", "spacer", "signature_table"
}

# Windows dosya adlarında yasak karakterler; tek yerde tutulur.
GECERSIZ_AD_KARAKTERI = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


# --------------------------------------------------------------------------- #
# çıktı yolu
# --------------------------------------------------------------------------- #
def arsiv_klasoru() -> Path:
    """Çeviri arşiv klasörünü döndürür: kasa kökü + ``05_Arsiv``."""
    kasa = os.environ.get("ALFRED_KASA", "").strip()
    if kasa:
        return Path(kasa) / ARSIV_KLASORU
    if os.name == "nt":
        return VARSAYILAN_KASA_WINDOWS / ARSIV_KLASORU
    return VARSAYILAN_KASA_LINUX / ARSIV_KLASORU


def _dosya_adi_temizle(ad: str) -> str:
    """Dosya adında yasak karakterleri tireye çevirir, kenar işaretlerini atar."""
    temiz = GECERSIZ_AD_KARAKTERI.sub("-", str(ad)).strip(" .-")
    return temiz or "isimsiz"


def cikti_yolu(
    spec: dict[str, Any],
    spec_yolu: Path,
    ad: str | None = None,
    tarih: date | None = None,
) -> Path:
    """Çıktı .docx yolunu üretir: ``Ceviri - <ad> - YYYY-MM-DD.docx``.

    Ad sırası: açık ``ad``, spec ``name`` alanı, spec dosya adı. Kök klasör
    ``arsiv_klasoru()`` ile belirlenir; tarih verilmezse bugün kullanılır.
    """
    ham = ad or spec.get("name") or spec_yolu.stem
    temiz = _dosya_adi_temizle(str(ham).replace(".docx", ""))
    gun = tarih or date.today()
    return arsiv_klasoru() / f"Ceviri - {temiz} - {gun.isoformat()}.docx"


# --------------------------------------------------------------------------- #
# font bağlama
# --------------------------------------------------------------------------- #
def _get_or_add_rFonts(rPr):
    """rPr içindeki w:rFonts'u şema sırasına uygun konumda döndürür/ekler."""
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
    """Mevcut w:rPr üzerinde dört rFonts özniteliğini de fonta bağlar."""
    rFonts = _get_or_add_rFonts(rPr)
    for attr in RFONT_ATTRS:
        rFonts.set(qn("w:" + attr), font)
    # Tema ipuçları bazı görüntüleyicilerde açık font adını ezer; temizlenir.
    for attr in list(rFonts.attrib):
        if attr.rsplit("}", 1)[-1].lower().endswith("theme"):
            del rFonts.attrib[attr]
    return rFonts


def bind_font_on_run(run, font: str = FONT):
    """Run düzeyinde fontu bağlar."""
    bind_font_rPr(run._element.get_or_add_rPr(), font)


def bind_font_on_style(style, font: str = FONT):
    """Stil düzeyinde fontu bağlar."""
    bind_font_rPr(style.element.get_or_add_rPr(), font)


def bind_document_defaults(doc, font: str = FONT):
    """docDefaults -> rPrDefault -> rPr içindeki rFonts'u fonta bağlar."""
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
# biçimlendirme yardımcıları
# --------------------------------------------------------------------------- #
def _effective(block: dict, run_spec: dict, key: str, default=None):
    """Run bazlı değer varsa onu, yoksa blok değerini, yoksa varsayılanı döndürür."""
    if key in run_spec:
        return run_spec[key]
    return block.get(key, default)


def _apply_run_format(run, block: dict, spec: dict):
    """Ortak biçim anahtarlarını run'a uygular ve TNR'yi bağlar."""
    size = _effective(block, spec, "size_pt")
    if size is not None:
        run.font.size = Pt(float(size))
    for key in ("bold", "italic", "underline"):
        val = _effective(block, spec, key)
        if val is not None:
            setattr(run.font, key, bool(val))
    color = _effective(block, spec, "color")
    if color:
        hexstr = str(color).lstrip("#")
        if len(hexstr) == 6:
            run.font.color.rgb = RGBColor.from_string(hexstr)
    bind_font_on_run(run)


def _resolve_alignment(block: dict, default=None):
    """alignment anahtarını WD_ALIGN_PARAGRAPH değerine çevirir."""
    value = block.get("alignment", default)
    if value is None:
        return None
    if isinstance(value, int):
        return value
    return ALIGNMENTS.get(str(value).lower().strip())


def _add_text_runs(para, block: dict, text: str, overrides: dict | None = None):
    """Paragrafa metin ekler; satır sonlarını w:br olarak böler.

    Blokta ``runs`` listesi varsa ve run bazlı ezme yoksa her run ayrı yazılır.
    """
    overrides = overrides or {}
    runs = block.get("runs")
    if runs and overrides == {}:
        for r in runs:
            _add_single_run(para, block, str(r.get("text", "")), r)
        return
    _add_single_run(para, block, str(text), overrides)


def _add_single_run(para, block: dict, text: str, spec: dict):
    """Tek metin parçasını run(lar) olarak ekler; boş metinde de run bırakır."""
    parts = str(text).split("\n")
    for idx, part in enumerate(parts):
        if idx:
            run = para.add_run()
            run.add_break()
            _apply_run_format(run, block, spec)
        if part:
            run = para.add_run(part)
            _apply_run_format(run, block, spec)
    # Run düzeyinde rFonts kanıtlanabilsin diye en az bir run garanti edilir.
    if not parts or (len(parts) == 1 and not parts[0]):
        run = para.add_run("")
        _apply_run_format(run, block, spec)


def _add_paragraph(doc, block: dict, default_align=None):
    """Metin bloğunu paragraf olarak ekler ve döndürür."""
    para = doc.add_paragraph()
    align = _resolve_alignment(block, default_align)
    if align is not None:
        para.alignment = align
    _add_text_runs(para, block, block.get("text", ""))
    return para


def _add_spacer(doc, block: dict):
    """``lines`` sayısı kadar boş paragraf ekler."""
    lines = int(block.get("lines", 1) or 1)
    for _ in range(max(1, lines)):
        para = doc.add_paragraph()
        align = _resolve_alignment(block)
        if align is not None:
            para.alignment = align
        if block.get("size_pt") is not None:
            para.paragraph_format.line_spacing = 1.0
        run = para.add_run("")
        _apply_run_format(run, block, {})
        if block.get("size_pt") is not None:
            run.font.size = Pt(float(block["size_pt"]))


def _add_signature_table(doc, block: dict):
    """İki sütunlu imza/tarih tablosunu ekler."""
    rows = block.get("rows")
    if not rows:
        if "left" in block or "right" in block:
            rows = [[block.get("left", ""), block.get("right", "")]]
        else:
            rows = []
    table = doc.add_table(rows=0, cols=2)
    table.autofit = False
    if block.get("border"):
        table.style = "Table Grid"

    widths = block.get("widths_mm")
    cell_align = _resolve_alignment(block, block.get("cell_alignment"))

    for row in rows:
        if not isinstance(row, (list, tuple)):
            row = [row, ""]
        cells = table.add_row().cells
        for i in range(2):
            text = str(row[i]) if i < len(row) else ""
            cell = cells[i]
            if widths and i < len(widths):
                cell.width = Mm(float(widths[i]))
            para = cell.paragraphs[0]
            if cell_align is not None:
                para.alignment = cell_align
            _add_text_runs(para, block, text)
            if not para.runs:
                run = para.add_run("")
                _apply_run_format(run, block, {})


def add_block(doc, block: dict):
    """Tek bir spec bloğunu belgeye ekler; bilinmeyen türde hata verir."""
    btype = str(block.get("type", "")).lower()
    if btype not in BLOCK_TYPES:
        raise ValueError(
            f"unknown block type {btype!r}; accepted: {sorted(BLOCK_TYPES)}")
    if btype in ("centered_title", "centered_text"):
        _add_paragraph(doc, block, WD_ALIGN_PARAGRAPH.CENTER)
    elif btype == "paragraph":
        _add_paragraph(doc, block)
    elif btype == "spacer":
        _add_spacer(doc, block)
    else:
        _add_signature_table(doc, block)


# --------------------------------------------------------------------------- #
# belge üretimi
# --------------------------------------------------------------------------- #
def get_pages(spec: dict) -> tuple[list, list]:
    """Spec'ten ``page1`` ve ``page2`` blok listelerini çıkarır."""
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
            raise ValueError(
                "'pages' must be a 2-item list or an object with keys 1 and 2")
    else:
        raise ValueError("spec must define 'page1'/'page2' or 'pages'")
    if not isinstance(p1, list) or not isinstance(p2, list):
        raise ValueError("page 1 and page 2 must both be JSON arrays of blocks")
    return p1, p2


def _sayfa_ayarlari(doc, spec: dict):
    """A4 ve kenar boşluklarını spec'ten uygular."""
    page_cfg = spec.get("page", {})
    section = doc.sections[0]
    section.page_width = Mm(float(page_cfg.get("width_mm", 210)))
    section.page_height = Mm(float(page_cfg.get("height_mm", 297)))
    margins = page_cfg.get("margins_mm", {})
    for side in ("top", "bottom", "left", "right"):
        setattr(section, side + "_margin", Mm(float(margins.get(side, 20))))


def _fontlari_bagla(doc):
    """Belge genelinde TNR'yi bağlar: docDefaults, Normal, Default Paragraph Font."""
    bind_document_defaults(doc)
    bind_font_on_style(doc.styles["Normal"])
    try:
        dpf = doc.styles["Default Paragraph Font"]
    except KeyError:
        dpf = None
    if dpf is not None:
        bind_font_on_style(dpf)
    doc.styles["Normal"].font.name = FONT


def build(spec: dict, output: Path, single_page: bool = False) -> dict:
    """Spec'ten .docx üretir ve özet sözlük döndürür.

    ``single_page`` doğruysa yalnız ``page2`` yazılır, sayfa kırılması eklenmez.
    """
    page1, page2 = get_pages(spec)
    doc = Document()
    _sayfa_ayarlari(doc, spec)
    _fontlari_bagla(doc)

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
# yerel doğrulama (ağ yok)
# --------------------------------------------------------------------------- #
def _document_xml(docx_path: Path) -> ElementTree.Element:
    """docx paketinden word/document.xml kök elemanını okur."""
    with zipfile.ZipFile(docx_path) as zf:
        return ElementTree.fromstring(zf.read("word/document.xml"))


def _sayfa_kirilmasi(root: ElementTree.Element) -> int:
    """Kök eleman içindeki w:br[@w:type='page'] sayısını döndürür."""
    return sum(
        1 for br in root.iter(f"{{{W_NS}}}br")
        if br.get(f"{{{W_NS}}}type") == "page"
    )


def count_page_breaks(docx_path: Path) -> int:
    """docx içindeki zorunlu sayfa kırılması sayısını döndürür."""
    return _sayfa_kirilmasi(_document_xml(docx_path))


def font_report(docx_path: Path) -> dict:
    """document.xml'deki w:rFonts öğelerini denetler.

    Dönen sözlük: toplam öğe sayısı ve dört özniteliği de ``FONT`` olmayan
    öğe sayısı.
    """
    root = _document_xml(docx_path)
    total = 0
    uygunsuz = 0
    for rf in root.iter(qn("w:rFonts")):
        total += 1
        if any(rf.get(qn("w:" + attr)) != FONT for attr in RFONT_ATTRS):
            uygunsuz += 1
    return {"rfonts": total, "uygunsuz": uygunsuz}


def verify(output: Path, single_page: bool = False) -> dict:
    """Çıktıyı yerel olarak doğrular: dosya, sayfa kırılması, font bağlaması."""
    expected_breaks = 0 if single_page else 1
    checks: list[dict[str, Any]] = [
        {"name": "dosya_var", "ok": output.is_file()},
    ]
    breaks = None
    if output.is_file():
        breaks = count_page_breaks(output)
        fonts = font_report(output)
        checks.append({"name": "sayfa_kirilmasi", "ok": breaks == expected_breaks,
                       "beklenen": expected_breaks, "bulunan": breaks})
        checks.append({"name": "font_baglamasi", "ok": fonts["uygunsuz"] == 0,
                       **fonts})
    return {"ok": all(c["ok"] for c in checks),
            "expected_page_breaks": expected_breaks,
            "page_break_count": breaks, "checks": checks}


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def _arg_ayristir(argv: list[str] | None) -> argparse.Namespace:
    """Komut satırı argümanlarını ayrıştırır."""
    ap = argparse.ArgumentParser(
        prog="build_translation_docx.py",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=("JSON spec'ten A4 .docx üretir. Varsayılan: page1 + zorunlu "
                     "sayfa kırılması + page2. --single-page: yalnız page2, tek "
                     "sayfa. Tüm run'larda Times New Roman bağlanır."),
        epilog=("Blok türleri ve spec örneği: modül docstring'i.\n"
                "Çıktı: <kasa>/05_Arsiv/Ceviri - <ad> - YYYY-MM-DD.docx\n"
                "Çıkış kodları: 0 başarılı, 1 spec/üretim hatası, 2 doğrulama hatası."))
    ap.add_argument("spec", help="JSON spec dosyası (UTF-8)")
    ap.add_argument("--name", default=None,
                    help="çıktı adı; varsayılan: spec 'name' veya dosya adı")
    ap.add_argument("--out-dir", default=None,
                    help="çıktı klasörü (varsayılan: <kasa>/05_Arsiv)")
    ap.add_argument("--verify", dest="verify", action="store_true", default=True,
                    help="üretim sonrası yerel doğrulama (varsayılan)")
    ap.add_argument("--no-verify", dest="verify", action="store_false",
                    help="doğrulamayı atla")
    ap.add_argument("--single-page", action="store_true", default=False,
                    help="yalnız page2'yi tek sayfa yaz; sayfa kırılması yok")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI giriş noktası; JSON rapor basar ve çıkış kodu döndürür."""
    args = _arg_ayristir(argv)
    spec_yolu = Path(args.spec)
    try:
        spec = json.loads(spec_yolu.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": f"cannot read spec: {exc}"},
                         ensure_ascii=False), file=sys.stderr)
        return 1

    if args.out_dir:
        output = Path(args.out_dir) / cikti_yolu(spec, spec_yolu, args.name).name
    else:
        output = cikti_yolu(spec, spec_yolu, args.name)

    try:
        built = build(spec, output, single_page=args.single_page)
    except Exception as exc:  # spec veya python-docx hatası
        print(json.dumps({"ok": False, "error": f"build failed: {exc}"},
                         ensure_ascii=False), file=sys.stderr)
        return 1

    report: dict[str, Any] = {"ok": True, **built}
    if args.verify:
        v = verify(output, single_page=args.single_page)
        report["verify"] = v
        if not v["ok"]:
            report["ok"] = False
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

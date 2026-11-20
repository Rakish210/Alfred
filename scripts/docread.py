#!/usr/bin/env python3
"""docread - yerel belge okuyucu (v0.3.0 / Faz 2). Çıktı: Markdown -> stdout.

Kullanım:
    python3 docread.py DOSYA [--pages 1-3,5] [--sheets "Sayfa1,2"] [--slides 1-3]
                        [--max-chars 20000] [--no-ocr] [--engine auto|rapidocr|marker]

Faz 1 (korundu):
    PDF/DOCX/XLSX -> Markdown. PDF metin katmanı yoksa 300 dpi'da render edilip
    rapidocr_onnxruntime ile OCR; "OCR ile okundu" imzası + güven bilgisi basılır.
    OCR yoksa/başarısızsa sayfa BOŞ bırakılır - asla uydurma metin üretilmez.
    pymupdf4llm'in gizli OCR'i kapatılır (use_ocr=False). XLSX birleşmiş hücreleri
    kapsadığı tüm satırlara tekrarlanır.

Faz 2 (yeni):
    PPTX   : zipfile + XML, ppt/slides/slideN.xml icindeki <a:t> metinleri; --slides
    CSV    : stdlib csv, Markdown tablo
    HTML   : stdlib html.parser, basit Markdown (baslik/paragraf/liste)
    ODT    : zipfile + content.xml (text:h / text:p)
    EPUB   : zipfile + OPF/spine + XHTML bolumler
    HWPX   : zipfile + Contents/section*.xml (hp:p / hp:t) - en iyi çaba
    Desteklenmeyen ikili bicimler (.doc/.ppt/.xls/.hwp): acik "desteklenmiyor"
    uyarisi basılır; çökme yok, uydurma metin yok.

    --engine auto     : rapidocr varsayılan; marker yalnızca rapidocr güveni
                        dusukse VE marker kuruluysa devreye girer (opsiyonel).
    --engine rapidocr : her zaman hafif ONNX OCR (Faz 1 davranışı).
    --engine marker   : marker-pdf ile yüksek kaliteli dönüşüm; kurulu değilse
                        acik uyarı + rapidocr'a güvenli düşüş.

marker-pdf OPSİYONELDİR. Kurulum: python3 -m pip install --user marker-pdf
(Yaklaşık 3-5 GB + ilk kullanımda ~2.5 GB model indirmesi). Kurulamazsa betik
asla sahte başarı bildirmez; import hatasını tam olarak raporlar.

MCP veya yapılandırma değişmez. Tüm cikti stdout'a gider.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import importlib
import io
import os
import posixpath
import re
import sys
import zipfile
from datetime import date, datetime
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

__version__ = "0.3.0"


# --------------------------------------------------------------------------- #
# yardımcılar (Faz 1)
# --------------------------------------------------------------------------- #
@contextlib.contextmanager
def _quiet_pymupdf4llm():
    """pymupdf4llm'in fd 1'e bastigi OCR uyarisini bastir (stdout temiz kalsin)."""
    buf = io.StringIO()
    devnull = os.open(os.devnull, os.O_WRONLY)
    saved = os.dup(1)
    try:
        os.dup2(devnull, 1)
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            yield
    finally:
        os.dup2(saved, 1)
        os.close(saved)
        os.close(devnull)


def _local(tag: str) -> str:
    """XML etiketinden namespace'i sipar, yerel adi dondur."""
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _decode(data: bytes) -> str:
    """Belirli bir encoding'e gore metin coz; uydurma yerine en yakin cozum."""
    for enc in ("utf-8-sig", "utf-8", "cp1254", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass
    return data.decode("utf-8", "replace")


# --------------------------------------------------------------------------- #
# OCR (Faz 1) - yalnızca metin katmanı olmayan sayfalar için
# --------------------------------------------------------------------------- #
_OCR_DPI = 300
_LOW_CONF = 0.60          # sayfa ortalaması için uyarı eşiği
_LOW_LINE_CONF = 0.50     # tek satır için uyarı eşiği
_OCR_ENGINE = None
_OCR_TRIED = False
_OCR_ERROR = ""


def _get_ocr_engine():
    """RapidOCR motorunu tembel olarak yükler; yoksa açık hata fırlatır."""
    global _OCR_ENGINE, _OCR_TRIED, _OCR_ERROR
    if _OCR_TRIED:
        if _OCR_ENGINE is None:
            raise RuntimeError("OCR motoru kullanılamıyor: " + _OCR_ERROR)
        return _OCR_ENGINE
    _OCR_TRIED = True
    try:
        with _quiet_pymupdf4llm():
            from rapidocr_onnxruntime import RapidOCR

            _OCR_ENGINE = RapidOCR()
    except Exception as exc:
        _OCR_ERROR = (
            f"{type(exc).__name__}: {exc} | kurulum: "
            "python3 -m pip install --user rapidocr_onnxruntime "
            "opencv-python-headless"
        )
        raise RuntimeError("OCR motoru başlatılamadı: " + _OCR_ERROR) from None
    return _OCR_ENGINE


def _page_needs_ocr(page) -> bool:
    """Metin katmanı yok ama görüntü var mı? (boş sayfa değil)."""
    if page.get_text("text").strip():
        return False
    try:
        if page.get_images(full=True):
            return True
    except Exception:
        pass
    try:
        return bool(page.get_image_info())
    except Exception:
        return False


def _ocr_page(page, engine):
    """Sayfayı 300 dpi render edip OCR'lar. Uydurma yapmaz, hata fırlatabilir.

    Donüş: (metin, ortalama_güven_0-1, satır_sayısı, düşük_güvenli_satır_sayısı)
    """
    import numpy as np
    import pymupdf

    pix = page.get_pixmap(dpi=_OCR_DPI, colorspace=pymupdf.csRGB, alpha=False)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
        pix.height, pix.width, pix.n
    )
    with _quiet_pymupdf4llm():
        result, _elapse = engine(img)
    if not result:
        return "", 0.0, 0, 0
    lines, scores, low = [], [], 0
    for item in result:
        try:
            text = str(item[1]).strip()
            score = float(item[2])
        except (IndexError, TypeError, ValueError):
            continue
        if not text:
            continue
        lines.append(text)
        scores.append(score)
        if score < _LOW_LINE_CONF:
            low += 1
    if not lines:
        return "", 0.0, 0, 0
    return "\n".join(lines), sum(scores) / len(scores), len(lines), low


# --------------------------------------------------------------------------- #
# marker-pdf (Faz 2) - TAMAMEN OPSIYONEL, yumuşak import
# --------------------------------------------------------------------------- #
_MARKER_CONVERTER = None
_MARKER_TRIED = False
_MARKER_ERROR = ""


def _get_marker_converter():
    """markerPdf donusturucuyu tembel yükler. Kurulu degilse None dondurur.

    Asla sahte basari bildirmez: hatayi _MARKER_ERROR icinde saklar.
    """
    global _MARKER_CONVERTER, _MARKER_TRIED, _MARKER_ERROR
    if _MARKER_TRIED:
        return _MARKER_CONVERTER
    _MARKER_TRIED = True
    try:
        with _quiet_pymupdf4llm():
            PdfConverter = importlib.import_module(
                "marker.converters.pdf"
            ).PdfConverter
            create_model_dict = importlib.import_module(
                "marker.models"
            ).create_model_dict
            artifact_dict = create_model_dict()
            _MARKER_CONVERTER = PdfConverter(artifact_dict=artifact_dict)
    except Exception as exc:
        _MARKER_ERROR = f"{type(exc).__name__}: {exc}"
        _MARKER_CONVERTER = None
    return _MARKER_CONVERTER


def _marker_pdf_markdown(path: str, converter):
    """marker ile PDF -> Markdown. Hata olursa bos metin + acik uyarı."""
    warnings = []
    try:
        with _quiet_pymupdf4llm():
            text_from_rendered = importlib.import_module(
                "marker.output"
            ).text_from_rendered
            rendered = converter(str(path))
            result = text_from_rendered(rendered)
        if isinstance(result, tuple):
            text = result[0] if result else ""
        elif isinstance(result, dict):
            text = result.get("markdown") or result.get("text") or ""
        else:
            text = str(result)
        return str(text or ""), warnings
    except Exception as exc:
        warnings.append(
            "marker dönüşümü başarısız "
            f"({type(exc).__name__}: {exc}); metin uydurulmaz."
        )
        return "", warnings


# --------------------------------------------------------------------------- #
# ortak tablo / aralık yardımcıları (Faz 1)
# --------------------------------------------------------------------------- #
def _pdf_markdown(doc, pages):
    """pymupdf4llm ile Markdown üretir; onun gizli OCR'ini kapatır.

    Eski pymupdf4llm sürümleri ``use_ocr`` bilmiyorsa ikinci deneme yapılır.
    """
    import pymupdf4llm

    kwargs = {"pages": pages, "use_ocr": False}
    with _quiet_pymupdf4llm():
        try:
            return pymupdf4llm.to_markdown(doc, **kwargs)
        except TypeError:
            kwargs.pop("use_ocr", None)
            return pymupdf4llm.to_markdown(doc, **kwargs)


def _cell(value) -> str:
    """Tablo hücresini Markdown icin güvenli hale getirir (forestap uydurmaz)."""
    if value is None:
        return ""
    if isinstance(value, (datetime, date)):
        s = value.isoformat()
    else:
        s = str(value)
    s = s.replace("|", "\\|")
    s = s.replace("\r\n", " ").replace("\r", " ").replace("\n", "<br>")
    return s.strip()


def _table(rows) -> str:
    """Ilk satıri baslik kabul ederek Markdown tablosu uretir."""
    rows = [list(r) for r in rows]
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    head = "| " + " | ".join(_cell(v) for v in rows[0]) + " |"
    sep = "|" + "|".join(["---"] * width) + "|"
    body = ["| " + " | ".join(_cell(v) for v in r) + " |" for r in rows[1:]]
    return "\n".join([head, sep] + body)


def _parse_pages(spec: str, page_count: int):
    """'1-3,5,8-' -> 0-tabanlı siralı indeks listesi + uyarilar.

    PDF sayfaları ve PPTX slaytları icin yeniden kullanılır (ikisi de 1-tabanlı).
    """
    if not spec or not spec.strip():
        return list(range(page_count)), []
    picked, notes = set(), []
    for token in spec.split(","):
        token = token.strip()
        if not token:
            continue
        try:
            if "-" in token:
                a, b = token.split("-", 1)
                start = int(a) if a.strip() else 1
                end = int(b) if b.strip() else page_count
            else:
                start = end = int(token)
        except ValueError:
            raise ValueError(f"geçersiz sayfa ifadesi: {token!r}") from None
        if start < 1 or end < start:
            raise ValueError(f"geçersiz sayfa aralığı: {token!r}")
        if end > page_count:
            notes.append(
                f"{token!r} aralığı belge sonuna ({page_count}. sayfa) kırkıldı."
            )
        for p in range(start, min(end, page_count) + 1):
            picked.add(p - 1)
    if not picked:
        raise ValueError("hiçbir sayfa seçilmedi.")
    return sorted(picked), notes


# --------------------------------------------------------------------------- #
# PDF (Faz 1 + Faz 2 --engine)
# --------------------------------------------------------------------------- #
def read_pdf(path: str, pages_spec: str | None, ocr_enabled: bool = True,
             engine: str = "auto"):
    import pymupdf

    doc = pymupdf.open(path)
    try:
        total = doc.page_count
        idxs, notes = _parse_pages(pages_spec or "", total)
        warnings = list(notes)

        # Açıkça marker istendiyse once onu dene; kurulu degilse rapidocr'a düs.
        if engine == "marker":
            conv = _get_marker_converter()
            if conv is None:
                warnings.append(
                    "marker motoru kullanılamıyor"
                    + (f" ({_MARKER_ERROR})" if _MARKER_ERROR else "")
                    + "; güvenli olarak rapidocr'a düşüldü. Kurulum: "
                    "python3 -m pip install --user marker-pdf"
                )
            else:
                text, mwarn = _marker_pdf_markdown(path, conv)
                warnings.extend(mwarn)
                meta = f"PDF | {total} sayfa | motor: marker"
                if pages_spec and pages_spec.strip():
                    meta += f" | --pages {pages_spec} (marker tüm belgeyi okur)"
                if not ocr_enabled:
                    warnings.append(
                        "--no-ocr marker motorunu etkilemez; taranmış sayfalar "
                        "marker tarafından OCR edilebilir."
                    )
                return text.rstrip() + "\n", warnings, meta

        blocks, ocr_done, low_pages = [], [], []
        for i in idxs:
            page = doc[i]
            plain = page.get_text("text").strip()

            if plain:
                # Normal metin katmanı: pymupdf4llm (kendi gizli OCR'i kapalı).
                try:
                    md = _pdf_markdown(doc, [i])
                except Exception:
                    md = ""
                md = (md or "").strip()
                blocks.append(md if md else plain)  # güvenli yedek, uydurma yok
                continue

            if not _page_needs_ocr(page):
                blocks.append(
                    f"### Sayfa {i + 1}\n\n_(Boş sayfa; metin katmanı ve görüntü yok.)_"
                )
                warnings.append(f"{i + 1}. sayfa boş (metin katmanı ve görüntü yok).")
                continue

            if not ocr_enabled:
                blocks.append(
                    f"### Sayfa {i + 1}\n\n_(OCR devre dışı; metin uydurulmaz.)_"
                )
                warnings.append(
                    f"{i + 1}. sayfa metin katmanı içermiyor; --no-ocr olduğu için "
                    "okunmadı (metin uydurulmaz)."
                )
                continue

            try:
                engine_obj = _get_ocr_engine()
                text, conf, nlines, low = _ocr_page(page, engine_obj)
            except Exception as exc:
                blocks.append(
                    f"### Sayfa {i + 1}\n\n_(OCR başarısız; sayfa boş bırakıldı, "
                    "metin uydurulmaz.)_"
                )
                warnings.append(
                    f"{i + 1}. sayfa OCR edilemedi ({type(exc).__name__}: {exc}); "
                    "sayfa boş bırakıldı, metin uydurulmaz."
                )
                continue

            if not text:
                blocks.append(
                    f"### Sayfa {i + 1}\n\n_(OCR ile metin bulunamadı; "
                    "metin uydurulmaz.)_"
                )
                warnings.append(
                    f"{i + 1}. sayfa görüntü içeriyor ama OCR ile metin "
                    "bulunamadı; metin uydurulmaz."
                )
                continue

            note = f"_OCR: {nlines} satır, ort. güven %{conf * 100:.0f}"
            if low:
                note += f", {low} düşük güvenli satır"
            low_conf = conf < _LOW_CONF or low > 0
            heading = f"### Sayfa {i + 1} — OCR ile okundu"
            if low_conf:
                heading += " (DÜŞÜK GÜVEN)"
            block = f"{heading}\n\n{note}\n\n"
            if low_conf:
                block += (
                    "> ⚠ **[docread] OCR UYARISI:** OCR sonucu düşük güvenli "
                    f"(ort. %{conf * 100:.0f}, {low} satır <%{_LOW_LINE_CONF * 100:.0f}); "
                    "metin hatalı olabilir, kaynakla kontrol edin.\n\n"
                )
                warnings.append(
                    f"{i + 1}. sayfa OCR güveni düşük (ort. %{conf * 100:.0f}); "
                    "sonuç kontrol edilmeli."
                )
                low_pages.append(i + 1)
            blocks.append(block + text)
            ocr_done.append(i + 1)

        # auto: düşük güvenli sayfa varsa VE marker kuruluysa yükselt.
        if engine == "auto" and low_pages and ocr_enabled:
            conv = _get_marker_converter()
            if conv is not None:
                marker_text, mwarn = _marker_pdf_markdown(path, conv)
                if marker_text.strip():
                    warnings.append(
                        "Düşük güvenli OCR sayfaları "
                        f"({', '.join(str(p) for p in low_pages)}) nedeniyle marker "
                        "motoruyla yeniden okundu."
                    )
                    warnings.extend(mwarn)
                    meta = f"PDF | {total} sayfa | motor: marker (düşük güven yükseltmesi)"
                    return marker_text.rstrip() + "\n", warnings, meta
                warnings.append(
                    "marker ile yeniden okuma başarısız; rapidocr sonucu korundu."
                )
                warnings.extend(mwarn)

        text = "\n\n".join(blocks)
        meta = f"PDF | seçilen {len(idxs)}/{total} sayfa | motor: {engine}"
        if pages_spec and pages_spec.strip():
            meta += f" | --pages {pages_spec}"
        if ocr_done:
            meta += " | OCR: " + ", ".join(str(p) for p in ocr_done) + ". sayfa"
        if not ocr_enabled:
            meta += " | OCR kapalı"
        return text.rstrip() + "\n", warnings, meta
    finally:
        doc.close()


# --------------------------------------------------------------------------- #
# DOCX (Faz 1)
# --------------------------------------------------------------------------- #
def read_docx(path: str):
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = Document(path)
    try:
        items = list(doc.iter_inner_content())
    except AttributeError:
        items = list(doc.paragraphs) + list(doc.tables)

    out = []
    for item in items:
        if isinstance(item, Paragraph):
            text = item.text.strip()
            if not text:
                continue
            style = (item.style.name if item.style is not None else "") or ""
            low = style.lower()
            m = re.match(r"^heading\s*(\d+)$", low)
            if low == "title":
                out.append("# " + text)
            elif m:
                level = min(max(int(m.group(1)), 1), 6)
                out.append("#" * level + " " + text)
            elif low.startswith("list bullet"):
                out.append("- " + text)
            elif low.startswith("list number"):
                out.append("1. " + text)
            else:
                out.append(text)
            out.append("")
        elif isinstance(item, Table):
            rows = [[c.text for c in row.cells] for row in item.rows]
            table = _table(rows)
            if table:
                out.append(table)
                out.append("")

    body = "\n".join(out).strip()
    return (body + "\n" if body else ""), [], "DOCX | başlıklar + tablolar"


# --------------------------------------------------------------------------- #
# XLSX (Faz 1)
# --------------------------------------------------------------------------- #
def _parse_sheets(spec: str | None, names: list[str]):
    if not spec or not spec.strip():
        return list(names), []
    picked, notes = [], []
    for token in spec.split(","):
        token = token.strip()
        if not token:
            continue
        if token.isdigit():
            i = int(token)
            if 1 <= i <= len(names):
                if names[i - 1] not in picked:
                    picked.append(names[i - 1])
            else:
                notes.append(f"{token!r} geçerli sayfa indeksi değil (1-{len(names)}).")
        elif token in names:
            if token not in picked:
                picked.append(token)
        else:
            notes.append(f"{token!r} adlı sayfa bulunamadı.")
    if not picked:
        raise ValueError("hiçbir sayfa seçilmedi.")
    return picked, notes


def _grid(ws, wsf):
    """Degerleri oku, birleşmiş hücreleri kapsadığı hücrelere kopyala."""
    max_row, max_col = ws.max_row, ws.max_column
    grid = [[None] * max_col for _ in range(max_row)]
    for r in range(1, max_row + 1):
        for c in range(1, max_col + 1):
            value = ws.cell(row=r, column=c).value
            if value is None and wsf is not None:
                f = wsf.cell(row=r, column=c).value
                if isinstance(f, str) and f.startswith("="):
                    value = f  # oncached formula: ham formulayi goster, uydurma yok
            grid[r - 1][c - 1] = value

    for rng in ws.merged_cells.ranges:
        anchor = grid[rng.min_row - 1][rng.min_col - 1]
        for r in range(rng.min_row, rng.max_row + 1):
            for c in range(rng.min_col, rng.max_col + 1):
                grid[r - 1][c - 1] = anchor

    # sondaki tamamen boş satır/sütunları kırp
    while grid and all(v in (None, "") for v in grid[-1]):
        grid.pop()
    while grid and all(row and row[-1] in (None, "") for row in grid):
        for row in grid:
            row.pop()
    return grid


def read_xlsx(path: str, sheets_spec: str | None):
    from openpyxl import load_workbook

    wb = load_workbook(path, data_only=True)
    try:
        wb_f = load_workbook(path, data_only=False)
    except Exception:
        wb_f = None
    selected, warnings = _parse_sheets(sheets_spec, wb.sheetnames)

    blocks = []
    for name in selected:
        ws = wb[name]
        wsf = wb_f[name] if wb_f is not None and name in wb_f.sheetnames else None
        grid = _grid(ws, wsf)
        table = _table(grid) if grid else "_ (boş sayfa)_"
        blocks.append(f"## {name}\n\n{table}")
    meta = f"XLSX | {len(selected)}/{len(wb.sheetnames)} sayfa"
    if sheets_spec and sheets_spec.strip():
        meta += f" | --sheets {sheets_spec}"
    return "\n\n".join(blocks).rstrip() + "\n", warnings, meta


# --------------------------------------------------------------------------- #
# PPTX (Faz 2) - zipfile + XML, <a:t> metinleri
# --------------------------------------------------------------------------- #
def _pptx_paragraphs(xml_bytes: bytes) -> list[str]:
    root = ET.fromstring(xml_bytes)
    paragraphs = []
    for p in root.iter():
        if _local(p.tag) != "p":
            continue
        runs = [(t.text or "") for t in p.iter() if _local(t.tag) == "t"]
        line = "".join(runs).strip()
        if line:
            paragraphs.append(line)
    return paragraphs


def read_pptx(path: str, slides_spec: str | None):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist()
                 if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        slides = []
        for n in names:
            m = re.search(r"slide(\d+)\.xml", n)
            if m:
                slides.append((int(m.group(1)), n))
        slides.sort()
        total = len(slides)
        idxs, notes = _parse_pages(slides_spec or "", total)
        warnings = list(notes)
        if not total:
            warnings.append("PPTX içinde slayt XML'i bulunamadı.")
        blocks = []
        for i in idxs:
            num, name = slides[i]
            paras = _pptx_paragraphs(z.read(name))
            body = "\n\n".join(paras) if paras else "_(boş slayt)_"
            blocks.append(f"## Slayt {num}\n\n{body}")
        meta = f"PPTX | seçilen {len(idxs)}/{total} slayt"
        if slides_spec and slides_spec.strip():
            meta += f" | --slides {slides_spec}"
        return "\n\n".join(blocks).rstrip() + "\n", warnings, meta


# --------------------------------------------------------------------------- #
# CSV (Faz 2) - stdlib csv
# --------------------------------------------------------------------------- #
def read_csv(path: str):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(8192)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample) if sample.strip() else csv.excel
        except csv.Error:
            dialect = csv.excel
        rows = list(csv.reader(f, dialect))
    while rows and all(not (c or "").strip() for c in rows[-1]):
        rows.pop()
    if not rows:
        return "", ["CSV dosyası boş; metin uydurulmaz."], "CSV | 0 satır"
    table = _table(rows)
    width = max(len(r) for r in rows)
    meta = f"CSV | {len(rows)} satır, {width} sütun"
    return table.rstrip() + "\n", [], meta


# --------------------------------------------------------------------------- #
# HTML (Faz 2) - stdlib html.parser
# --------------------------------------------------------------------------- #
class _HTMLToText(HTMLParser):
    _BREAK = {
        "br", "p", "div", "tr", "li", "ul", "ol", "table",
        "section", "article", "blockquote", "pre", "hr",
    }
    _SKIP = {"script", "style", "noscript", "svg"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self._SKIP:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if re.fullmatch(r"h[1-6]", tag):
            self.parts.append("\n\n" + "#" * int(tag[1]) + " ")
        elif tag == "li":
            self.parts.append("\n- ")
        elif tag in self._BREAK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self._SKIP:
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        if self.skip_depth:
            return
        if re.fullmatch(r"h[1-6]", tag) or tag in self._BREAK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.skip_depth:
            return
        self.parts.append(data)

    def text(self) -> str:
        s = "".join(self.parts)
        s = re.sub(r"[ \t]+\n", "\n", s)
        s = re.sub(r"\n{3,}", "\n\n", s)
        lines = [ln.strip() for ln in s.split("\n")]
        return "\n".join(lines).strip()


def read_html(path: str):
    with open(path, "rb") as f:
        text = _decode(f.read())
    parser = _HTMLToText()
    parser.feed(text)
    body = parser.text()
    return (body + "\n" if body else ""), [], "HTML | metin (html.parser)"


# --------------------------------------------------------------------------- #
# ODT (Faz 2) - zipfile + content.xml
# --------------------------------------------------------------------------- #
def read_odt(path: str):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("content.xml"))
    parent = {c: p for p in root.iter() for c in p}
    out = []
    for el in root.iter():
        local = _local(el.tag)
        if local == "h":
            lvl = el.get("{urn:oasis:names:tc:opendocument:xmlns:text:1.0}outline-level")
            if lvl is None:
                for k, v in el.attrib.items():
                    if _local(k) == "outline-level":
                        lvl = v
                        break
            try:
                level = min(max(int(lvl or 1), 1), 6)
            except ValueError:
                level = 1
            txt = "".join(el.itertext()).strip()
            if txt:
                out.append("#" * level + " " + txt)
        elif local == "p":
            # text:h icindeki text:p'yi tekrar sayma
            anc, inside_heading = el, False
            while anc in parent:
                anc = parent[anc]
                if _local(anc.tag) == "h":
                    inside_heading = True
                    break
            if inside_heading:
                continue
            txt = "".join(el.itertext()).strip()
            if txt:
                out.append(txt)
    body = "\n\n".join(out)
    if not body:
        return "", ["ODT içinde okunabilir metin bulunamadı; metin uydurulmaz."], "ODT | boş"
    return body.rstrip() + "\n", [], "ODT | başlıklar + paragraflar"


# --------------------------------------------------------------------------- #
# EPUB (Faz 2) - zipfile + OPF/spine + XHTML
# --------------------------------------------------------------------------- #
def _epub_spine(z: zipfile.ZipFile) -> list[str]:
    names = set(z.namelist())
    opf_path = None
    if "META-INF/container.xml" in names:
        root = ET.fromstring(z.read("META-INF/container.xml"))
        for el in root.iter():
            if _local(el.tag) == "rootfile":
                opf_path = el.get("full-path")
                break
    if not opf_path:
        cands = [n for n in names if n.lower().endswith(".opf")]
        opf_path = cands[0] if cands else None
    if not opf_path:
        return []

    root = ET.fromstring(z.read(opf_path))
    base = posixpath.dirname(opf_path)
    manifest = {}
    for el in root.iter():
        if _local(el.tag) == "item":
            iid, href = el.get("id"), el.get("href")
            if iid and href:
                manifest[iid] = href
    spine = []
    for el in root.iter():
        if _local(el.tag) == "itemref":
            href = manifest.get(el.get("idref"))
            if href:
                spine.append(posixpath.normpath(posixpath.join(base, href)))
    return spine


def read_epub(path: str):
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        files = [f for f in _epub_spine(z) if f in names]
        if not files:
            files = sorted(
                n for n in names
                if n.lower().endswith((".xhtml", ".html", ".htm"))
            )
        blocks = []
        for name in files:
            parser = _HTMLToText()
            parser.feed(_decode(z.read(name)))
            body = parser.text()
            if body:
                blocks.append(body)
    if not blocks:
        return "", ["EPUB içinde okunabilir bölüm bulunamadı; metin uydurulmaz."], "EPUB | boş"
    meta = f"EPUB | {len(blocks)} bölüm"
    return "\n\n---\n\n".join(blocks).rstrip() + "\n", [], meta


# --------------------------------------------------------------------------- #
# HWPX (Faz 2) - zipfile + Contents/section*.xml (en iyi çaba)
# --------------------------------------------------------------------------- #
def read_hwpx(path: str):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist()
                 if re.search(r"Contents/section\d+\.xml$", n)]
        if not names:
            names = [n for n in z.namelist()
                     if "Contents/" in n and n.lower().endswith(".xml")]
        out = []
        for name in sorted(names):
            root = ET.fromstring(z.read(name))
            for p in root.iter():
                if _local(p.tag) == "p":
                    line = "".join(
                        "".join(t.itertext())
                        for t in p.iter()
                        if _local(t.tag) == "t"
                    ).strip()
                    if line:
                        out.append(line)
            if not out:  # hp:p yoksa ham hp:t'leri topla
                out.extend(
                    "".join(t.itertext()).strip()
                    for t in root.iter()
                    if _local(t.tag) == "t" and "".join(t.itertext()).strip()
                )
    if not out:
        return "", ["HWPX içinde metin çıkarılamadı; metin uydurulmaz."], "HWPX | boş"
    return "\n\n".join(out).rstrip() + "\n", [], "HWPX | bölümlerden metin"


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
# Gerçekten ayrıştırılamayan (ikili/eski) biçimler: cökme yok, uydurma yok.
UNSUPPORTED_BINARY = {
    ".doc": "eski Word (.doc)",
    ".ppt": "eski PowerPoint (.ppt)",
    ".xls": "eski Excel (.xls)",
    ".xlsb": "ikili Excel (.xlsb)",
    ".hwp": "HWP ikili belge (.hwp)",
    ".dot": "Word şablonu (.dot)",
    ".rtf": "zengin metin (.rtf)",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="docread.py",
        description=(
            "PDF/DOCX/XLSX/PPTX/CSV/HTML/ODT/EPUB/HWPX dosyasını Markdown olarak "
            "stdout'a basar (v0.3.0 / Faz 2)."
        ),
        epilog=(
            "Örnekler:\n"
            "  python3 docread.py rapor.pdf --pages 1-3,5 --max-chars 20000\n"
            '  python3 docread.py tablo.xlsx --sheets "Sayfa1,2"\n'
            "  python3 docread.py sunum.pptx --slides 1-3,7\n"
            "  python3 docread.py veri.csv\n"
            "  python3 docread.py sayfa.html\n"
            "  python3 docread.py kitap.epub\n"
            "  python3 docread.py taranmis.pdf --engine rapidocr\n"
            "  python3 docread.py taranmis.pdf --engine marker\n"
            "\nMotorlar (yalnızca PDF): auto (varsayılan) = rapidocr; düşük güvenli "
            "sayfa varsa VE marker kuruluysa marker devreye girer. rapidocr = her "
            "zaman hafif ONNX OCR. marker = marker-pdf (opsiyonel, kurulu değilse "
            "uyarı + rapidocr'a düşüş).\n"
            "Metin katmanı olmayan PDF sayfaları 300 dpi'da OCR ile okunur. OCR "
            "yoksa/başarısızsa sayfa boş bırakılır, metin uydurulmaz."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "file",
        help="okunacak .pdf / .docx / .xlsx / .pptx / .csv / .html / .odt / .epub / .hwpx dosyası",
    )
    parser.add_argument(
        "--pages", metavar="ARALIK",
        help='yalnızca PDF: 1-tabanlı sayfalar, orn. "1-3,5,8-"',
    )
    parser.add_argument(
        "--sheets", metavar="ADLAR",
        help="yalnızca XLSX: virgulle ayrilmis sayfa adlari veya 1-tabanlı indeksler",
    )
    parser.add_argument(
        "--slides", metavar="ARALIK",
        help='yalnızca PPTX: 1-tabanlı slaytlar, orn. "1-3,5"',
    )
    parser.add_argument(
        "--max-chars", type=int, default=0, metavar="N",
        help="çıktıyi N karakterde kırp (0 = sınırsız, varsayılan)",
    )
    parser.add_argument(
        "--no-ocr", action="store_true",
        help="PDF'de metin katmanı olmayan sayfaların OCR'unu kapat (boş bırak)",
    )
    parser.add_argument(
        "--engine", choices=("auto", "rapidocr", "marker"), default="auto",
        help="PDF OCR motoru: auto (varsayılan), rapidocr, marker (opsiyonel)",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    path = args.file
    if not os.path.isfile(path):
        print(f"[docread] hata: dosya bulunamadı: {path}", file=sys.stderr)
        return 2

    ext = os.path.splitext(path)[1].lower()
    flag_warnings = []
    try:
        if ext == ".pdf":
            content, warnings, meta = read_pdf(
                path, args.pages, not args.no_ocr, args.engine
            )
        elif ext == ".docx":
            content, warnings, meta = read_docx(path)
        elif ext in (".xlsx", ".xlsm"):
            content, warnings, meta = read_xlsx(path, args.sheets)
        elif ext == ".pptx":
            content, warnings, meta = read_pptx(path, args.slides)
        elif ext == ".csv":
            content, warnings, meta = read_csv(path)
        elif ext in (".html", ".htm"):
            content, warnings, meta = read_html(path)
        elif ext == ".odt":
            content, warnings, meta = read_odt(path)
        elif ext == ".epub":
            content, warnings, meta = read_epub(path)
        elif ext == ".hwpx":
            content, warnings, meta = read_hwpx(path)
        elif ext in UNSUPPORTED_BINARY:
            content = ""
            warnings = [
                f"{UNSUPPORTED_BINARY[ext]} biçimi desteklenmiyor; metin "
                "çıkarılamıyor (metin uydurulmaz)."
            ]
            meta = f"{ext} | desteklenmiyor"
        else:
            print(
                f"[docread] hata: desteklenmeyen uzantı {ext!r} "
                "(desteklenen: .pdf .docx .xlsx .pptx .csv .html .odt .epub .hwpx)",
                file=sys.stderr,
            )
            return 2

        # Ilgisiz bayraklar icin uyarı (onceki davranis korundu: uyarı basılır).
        if args.pages and ext != ".pdf":
            flag_warnings.append("--pages yalnızca PDF için geçersiz; yok sayıldı.")
        if args.sheets and ext not in (".xlsx", ".xlsm"):
            flag_warnings.append("--sheets yalnızca XLSX için geçersiz; yok sayıldı.")
        if args.slides and ext != ".pptx":
            flag_warnings.append("--slides yalnızca PPTX için geçersiz; yok sayıldı.")
        if args.no_ocr and ext != ".pdf":
            flag_warnings.append("--no-ocr yalnızca PDF için geçersiz; yok sayıldı.")
        if args.engine != "auto" and ext != ".pdf":
            flag_warnings.append("--engine yalnızca PDF için geçersiz; yok sayıldı.")
        warnings = flag_warnings + list(warnings)
    except Exception as exc:
        print(f"[docread] hata: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    lines = [
        f"<!-- docread v{__version__} -->",
        "# " + os.path.basename(path),
        "",
        f"_Kaynak: `{path}` - Tür: {meta}_",
        "",
    ]
    for warning in warnings:
        lines.append(f"> ⚠ **[docread] UYARI:** {warning}")
    if warnings:
        lines.append("")
    lines += ["---", ""]
    output = "\n".join(lines) + content.rstrip("\n") + "\n"

    if args.max_chars > 0 and len(output) > args.max_chars:
        cut = output.rfind("\n", 0, args.max_chars)
        if cut < 1:
            cut = args.max_chars
        notice = (
            f"\n\n> … **[docread]** Çıktı `--max-chars={args.max_chars}` ile "
            f"kırpıldı (tam uzunluk: {len(output)} karakter).\n"
        )
        output = output[:cut].rstrip("\n") + notice

    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

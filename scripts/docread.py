#!/usr/bin/env python3
"""docread - yerel PDF/DOCX/XLSX okuyucu (Faz 1). Çıktı: Markdown -> stdout.

Kullanım:
    python3 docread.py DOSYA [--pages 1-3,5] [--sheets "Sayfa1,2"] [--max-chars 20000]
                        [--no-ocr]

    --pages   yalnızca PDF: 1-tabanlı sayfa listesi/aralığı (orn. "1-3,5,8-").
    --sheets  yalnızca XLSX: virgulle ayrilmis sayfa adlari veya 1-tabanlı indeksler.
    --max-chars N  N>0 ise çıktıyi güvenli bir satır sinirinda kirkar; 0 = sınırsız.
    --no-ocr  PDF'de metin katmanı olmayan sayfalarin OCR'unu kapatir.

Desteklenen uzantılar: .pdf, .docx, .xlsx (.xlsm).

OCR (Faz 1): metin katmanı olmayan ve görüntü içeren PDF sayfalari 300 dpi'da
render edilip rapidocr_onnxruntime ile okunur; çıktıda "OCR ile okundu" imzası
ve güven bilgisi basılır. OCR motoru yoksa/hatalıysa açık uyari basılır ve sayfa
BOŞ bırakılır - asla uydurma metin üretilmez. pymupdf4llm'in kendi gizli OCR'i
(use_ocr=False) kapatılır; böylece hangi metnin OCR'den geldiği bellidir.
XLSX'te birleşmiş hücrelerin degeri kapsadığı tüm satırlara tekrarlanır.
MCP veya yapılandırma değişmez.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import os
import re
import sys
from datetime import date, datetime

__version__ = "0.2.0"


# --------------------------------------------------------------------------- #
# yardımcılar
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
    """'1-3,5,8-' -> 0-tabanlı siralı indeks listesi + uyarilar."""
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
# PDF
# --------------------------------------------------------------------------- #
def read_pdf(path: str, pages_spec: str | None, ocr_enabled: bool = True):
    import pymupdf

    doc = pymupdf.open(path)
    try:
        total = doc.page_count
        idxs, notes = _parse_pages(pages_spec or "", total)
        warnings = list(notes)
        blocks, ocr_done = [], []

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
                engine = _get_ocr_engine()
                text, conf, nlines, low = _ocr_page(page, engine)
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
            blocks.append(block + text)
            ocr_done.append(i + 1)

        text = "\n\n".join(blocks)
        meta = f"PDF | seçilen {len(idxs)}/{total} sayfa"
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
# DOCX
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
# XLSX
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
# CLI
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="docread.py",
        description="PDF/DOCX/XLSX dosyasını Markdown olarak stdout'a basar (Faz 1).",
        epilog=(
            "Örnekler:\n"
            "  python3 docread.py rapor.pdf --pages 1-3,5 --max-chars 20000\n"
            '  python3 docread.py tablo.xlsx --sheets "Sayfa1,2"\n'
            "  python3 docread.py notlar.docx\n"
            "  python3 docread.py taranmis.pdf --pages 1 --no-ocr\n"
            "\nMetin katmanı olmayan PDF sayfaları 300 dpi'da OCR ile okunur "
            "('OCR ile okundu' imzası basılır). OCR yoksa/başarısızsa sayfa boş "
            "bırakılır, metin uydurulmaz."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("file", help="okunacak .pdf / .docx / .xlsx dosyası")
    parser.add_argument(
        "--pages", metavar="ARALIK",
        help='yalnızca PDF: 1-tabanlı sayfalar, orn. "1-3,5,8-"',
    )
    parser.add_argument(
        "--sheets", metavar="ADLAR",
        help="yalnızca XLSX: virgulle ayrilmis sayfa adlari veya 1-tabanlı indeksler",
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
    try:
        if ext == ".pdf":
            content, warnings, meta = read_pdf(path, args.pages, not args.no_ocr)
        elif ext == ".docx":
            content, warnings, meta = read_docx(path)
            if args.pages:
                warnings = ["--pages yalnızca PDF için geçersiz; yok sayıldı."]
        elif ext in (".xlsx", ".xlsm"):
            content, warnings, meta = read_xlsx(path, args.sheets)
            if args.pages:
                warnings.append("--pages yalnızca PDF için geçersiz; yok sayıldı.")
        else:
            print(
                f"[docread] hata: desteklenmeyen uzantı {ext!r} "
                "(desteklenen: .pdf .docx .xlsx)",
                file=sys.stderr,
            )
            return 2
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

"""CSB YFK Mekanik Birim Fiyat PDF -> JSON Cache Parser

PDF'deki hiyerarsik yapiyi (section header + poz + aciklama) parse eder
ve JSON cache dosyasi olusturur. Sorgular cache'den aninda yapilir.

Kullanim:
    python csb_birim_fiyat_parser.py <pdf_yolu> <json_cikti_yolu>
    python csb_birim_fiyat_parser.py --cleanup <klasor_yolu>

Ornek:
    python csb_birim_fiyat_parser.py "C:/Alfred_Projeler/Mekanik Birim Fiyat/2026-Ekim-...pdf" "C:/Alfred_Projeler/Mekanik Birim Fiyat/mekanik_birim_fiyat_2026_10.json"
    python csb_birim_fiyat_parser.py --cleanup "C:/Alfred_Projeler/Mekanik Birim Fiyat"
"""

import json
import os
import re
import sys

try:
    import pymupdf
except ImportError:
    pymupdf = None

MAX_CACHE_MONTHS = 3


def parse_pdf(pdf_path):
    """PDF'den poz numaralari, aciklamalar ve section basliklarini cikar."""
    if pymupdf is None:
        print("HATA: pymupdf (fitz) bulunamadi. Kurulum: pip install pymupdf")
        sys.exit(1)
    doc = pymupdf.open(pdf_path)
    full_text = ""
    for page in doc:
        full_text += page.get_text()
    doc.close()

    poz_re = re.compile(r"(\d{2}\.\d{3}\.\d{4})")
    price_re = re.compile(r"\d{1,3}(?:\.\d{3})*,\d{2}")

    results = {}
    current_section = ""

    lines = full_text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].strip()

        # Section header tespiti: buyuk harfli VEYA ':' ile biten VEYA '(Olcu' iceren
        is_section = False
        if len(line) > 5 and "POZ NO" not in line and "TANIM" not in line and \
           "BIRIM" not in line and "TUIK" not in line and "TL" not in line and \
           "END" not in line and not re.match(r"^\d", line):
            if line.isupper():
                is_section = True
            elif line.endswith(":") or "(Ölçü" in line or "(Olcul" in line or "(Ölçu" in line:
                is_section = True
            elif "Deposu" in line or "Üreteci" in line or "Kazan" in line or "LAVABO" in line.upper():
                is_section = True

        if is_section:
            # Cok satirli section header'larini birlestir (örn. "Cam Elyaf... (Ölçü:\nAd.:)")
            current_section = line
            # Bir sonraki satir da section header'in devami olabilir
            j = i + 1
            while j < len(lines):
                next_line = lines[j].strip()
                if not next_line or poz_re.match(next_line) or price_re.search(next_line):
                    break
                if next_line.isupper() or next_line.startswith("Ad.") or next_line.startswith("Ad:"):
                    current_section += " " + next_line
                    j += 1
                else:
                    break
            i = j
            continue

        # Poz numarasi tespiti
        m = poz_re.match(line)
        if m:
            poz = m.group(1)
            # Aciklama: poz numarasindan sonra ayni satirda gelen metin
            line_after_poz = line[len(poz):].strip()
            
            # Birim: bir sonraki satirlar
            j = i + 1
            unit = ""
            desc = line_after_poz

            if not desc and j < len(lines):
                # Poz numarasi tek basina satirda, aciklama sonraki satirda
                next_line = lines[j].strip()
                if not poz_re.match(next_line) and not price_re.search(next_line):
                    # Bu satir aciklama olabilir (birim degil)
                    # Birim genellikle kisa (Ad, m, m2, m3, kg)
                    if next_line in ["Ad", "m", "m²", "m³", "kg", "lt", "tk", "pr", "kW", "kVA", "kWh", "m2", "m3"]:
                        unit = next_line
                        j += 1
                    else:
                        desc = next_line
                        j += 1
                        # Birim sonraki satirda
                        if j < len(lines):
                            unit_line = lines[j].strip()
                            if not poz_re.match(unit_line) and not price_re.search(unit_line):
                                unit = unit_line
                                j += 1

            if desc and not unit:
                # Aciklama var ama birim bulunamadi, sonraki satiri kontrol et
                if j < len(lines):
                    next_line = lines[j].strip()
                    if not poz_re.match(next_line) and not price_re.search(next_line):
                        unit = next_line
                        j += 1

            # Fiyat tespiti
            search_start = full_text.find(poz)
            prices = price_re.findall(full_text[search_start:search_start + 200])
            birim_fiyat = prices[0] if len(prices) > 0 else ""
            montaj_bedeli = prices[1] if len(prices) > 1 else ""

            # Section baglamini ekle (kisa aciklamalar icin)
            full_desc = desc
            if current_section and len(desc) < 30 and desc:
                full_desc = f"{desc} ({current_section})"

            results[poz] = {
                "section": current_section,
                "description": desc,
                "full_description": full_desc,
                "unit": unit,
                "birim_fiyat": birim_fiyat,
                "montaj_bedeli": montaj_bedeli,
            }

            i = j
            continue

        i += 1

    return results


def save_cache(data, output_path):
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Cache kaydedildi: {output_path} ({len(data)} poz)")


def cleanup_old_files(folder_path, max_months=MAX_CACHE_MONTHS):
    pdf_files = sorted([f for f in os.listdir(folder_path) if f.endswith(".pdf")])
    json_files = sorted([f for f in os.listdir(folder_path) if f.endswith(".json")])

    for file_list in [pdf_files, json_files]:
        if len(file_list) > max_months:
            to_delete = file_list[:-max_months]
            for f in to_delete:
                path = os.path.join(folder_path, f)
                os.remove(path)
                print(f"Silindi (3 aydan eski): {f}")


def main():
    if len(sys.argv) < 2:
        print("Kullanim: python csb_birim_fiyat_parser.py <pdf_yolu> <json_cikti_yolu>")
        print("          python csb_birim_fiyat_parser.py --cleanup <klasor_yolu>")
        sys.exit(1)

    if sys.argv[1] == "--cleanup":
        folder = sys.argv[2]
        cleanup_old_files(folder)
        return

    if len(sys.argv) < 3:
        print("HATA: JSON cikti yolu gerekli")
        sys.exit(1)

    pdf_path = sys.argv[1]
    json_path = sys.argv[2]

    if not os.path.exists(pdf_path):
        print(f"HATA: PDF bulunamadi: {pdf_path}")
        sys.exit(1)

    print(f"Parsing: {pdf_path}")
    data = parse_pdf(pdf_path)
    save_cache(data, json_path)

    folder = os.path.dirname(json_path)
    cleanup_old_files(folder)


if __name__ == "__main__":
    main()

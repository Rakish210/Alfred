"""CSB YFK Aylik Mekanik Birim Fiyat Listesi Indirme Araci.

Kullanim:
    python csb_birim_fiyat_indir.py [ay] [yil]

Ornek:
    python csb_birim_fiyat_indir.py agustos 2026
    python csb_birim_fiyat_indir.py ekim 2026
"""
import sys
import time
import os
import subprocess
from playwright.sync_api import sync_playwright

AY_SLUGS = {
    "ocak": "ocak", "subat": "subat", "mart": "mart", "nisan": "nisan",
    "mayis": "mayis", "haziran": "haziran", "temmuz": "temmuz",
    "agustos": "agustos", "eylul": "eylul", "ekim": "ekim",
    "kasim": "kasim", "aralik": "aralik",
}

BASE_URL = "https://yfk.csb.gov.tr/aylik-guncel-rayic-ve-birim-fiyat-listeleri-i-113351"
OUTPUT_DIR = "/opt/data/Mekanik Birim Fiyat"


def find_month_url(page, ay_adi):
    """Ana sayfadan ay linkini bul."""
    links = page.query_selector_all('a')
    for link in links:
        text = link.inner_text().strip().lower()
        href = link.get_attribute('href') or ''
        if ay_adi.lower() in text and 'yilina-ait' in href:
            return href
    return None


def download_mekanik_birim_fiyat(ay, yil):
    """Belirtilen ay ve yil icin mekanik birim fiyat listesini indir."""
    ay_lower = ay.lower()
    if ay_lower not in AY_SLUGS:
        print(f"Hata: Bilinmeyen ay '{ay}'")
        return False

    print(f"[1/4] Tarayici baslatiliyor...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        print("[2/4] Ana sayfaya navigasyon...")
        page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30000)
        time.sleep(3)

        print("[3/4] Erisim Beyani kabul ediliyor...")
        btn = page.query_selector('button:has-text("Kabul Ediyorum ve Devam Et"), a:has-text("Kabul Ediyorum ve Devam Et")')
        if btn:
            btn.click()
            time.sleep(5)
            print("    Kabul edildi")
        else:
            print("    Kabul butonu bulunamadi")

        print(f"[4/4] {ay} ayi sayfasina navigasyon...")
        month_url = find_month_url(page, ay_lower)
        if not month_url:
            month_url = f"https://yfk.csb.gov.tr/2026-yilina-ait-guncellenmis-aylik-rayic-ve-birim-fiyat-listeleri-{ay_lower}-ayi"
            print(f"    Ay linki bulunamadi, dogrudan URL deneniyor")

        page.goto(month_url, wait_until="domcontentloaded", timeout=30000)
        time.sleep(3)

        btn = page.query_selector('button:has-text("Kabul Ediyorum ve Devam Et"), a:has-text("Kabul Ediyorum ve Devam Et")')
        if btn:
            btn.click()
            time.sleep(5)

        pdf_links = []
        for link in page.query_selector_all('a'):
            href = link.get_attribute('href') or ''
            text = link.inner_text().strip()
            if '.pdf' in href.lower() and ('mekanik' in href.lower() or 'Mekanik' in href or 'birim' in text.lower() or 'MEKAN' in text):
                pdf_links.append((text, href))
                print(f"    Bulundu: {text.replace(chr(10), ' ')} -> {href}")

        # Oncelik: "BIRIM FIYAT" iceren link (rayic degil)
        birim = [p for p in pdf_links if 'birim' in p[0].lower() or 'BİRİM' in p[0]]
        if birim:
            pdf_links = birim

        if not pdf_links:
            print("    HATA: Mekanik birim fiyat PDF linki bulunamadi!")
            browser.close()
            return False

        pdf_url = pdf_links[0][1]
        filename = f"{yil}-{ay.capitalize()}-Mekanik-Birim-Fiyat-Listesi.pdf"
        output_path = os.path.join(OUTPUT_DIR, filename)

        print(f"    Indiriliyor: {pdf_url}")
        browser.close()

    result = subprocess.run(
        ["curl", "-s", "-L", "-k", "-A", "Mozilla/5.0", "-o", output_path, pdf_url],
        capture_output=True, text=True
    )
    if os.path.exists(output_path) and os.path.getsize(output_path) > 1000:
        print(f"    Basarili! Dosya: {output_path} ({os.path.getsize(output_path)} bytes)")
        return True
    else:
        print(f"    HATA: Indirme basarisiz!")
        return False


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Kullanim: python csb_birim_fiyat_indir.py [ay] [yil]")
        print("Ornek: python csb_birim_fiyat_indir.py agustos 2026")
        sys.exit(1)

    ay = sys.argv[1]
    yil = sys.argv[2]
    success = download_mekanik_birim_fiyat(ay, yil)
    sys.exit(0 if success else 1)
PYEOF
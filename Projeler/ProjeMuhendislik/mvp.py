"""ProjeMuhendislik MVP — 5 modül zinciri, arayüz ve örnek senaryo.

Kullanım (varsayılan = arayüz):
    python3 mvp.py                       # arayüzü başlatır, tarayıcıyı açar
    python3 mvp.py --selftest            # ikincil: gerçek rapor üret
    python3 mvp.py --ornek               # ikincil: örnek senaryo
    python3 mvp.py --serve --port 8765   # arayüz (tarayıcı açmadan)
    python3 mvp.py --help                # tüm seçenekler

Hesap TEK KAYNAK olarak Modül 1-5 Python modüllerinde yapılır. Bu dosya
formül içermez; rapor modülünü ve arayüz sunucusunu yalnızca çağırır.
Ücretli model, sahte veri ve varsayılan P_kPa yoktur.
"""

from __future__ import annotations

import argparse
import html
import importlib.util
import json
from pathlib import Path

_KOK = Path(__file__).resolve().parent
_MODULLER = _KOK / "moduller"


def _dosyadan_modul(ad: str, yol: Path):
    spec = importlib.util.spec_from_file_location(ad, yol)
    if spec is None or spec.loader is None:
        raise ImportError(f"Modül yüklenemedi: {yol}")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


rp = _dosyadan_modul("mvp_rapor", _MODULLER / "05_rapor" / "rapor.py")
az = _dosyadan_modul("mvp_arayuz", _MODULLER / "06_arayuz" / "arayuz.py")


def _deger_yaz(deger) -> str:
    if deger is None:
        return "doğrulanamadı / null"
    if isinstance(deger, (dict, list)):
        return html.escape(json.dumps(deger, ensure_ascii=False, sort_keys=True))
    return html.escape(str(deger))


def html_rapor(rapor: dict) -> str:
    """Raporu statik HTML olarak sunar; hesap yapmaz, yalnızca gösterir."""
    e = html.escape
    t = rapor["yuk_sonucu"]
    psi_d = rapor["psikrometrik_durum"]
    p = rapor["irtifa_satiri"]["P_kPa"]
    satirlar = rapor["hesap_satirlari"]

    ozet = [
        ("Şema sürümü", rapor["sema_surumu"]),
        ("P_kPa (Modül 4)", p),
        ("W [kg/kg]", psi_d["W_kg_kg"]),
        ("RH", psi_d["RH"]),
        ("h [kJ/kg]", psi_d["h_kJ_kg"]),
        ("T_ciy [°C]", psi_d["T_ciy_C"]),
        ("Duyarlı yük [W]", t["q_sensible_W"]),
        ("Gizli yük [W]", t["q_latent_W"]),
        ("Toplam yük [W]", t["q_total_W"]),
        ("SHR", t["SHR"]),
    ]
    parcalar = [
        "<!doctype html><html lang=\"tr\"><head><meta charset=\"utf-8\">",
        "<title>ProjeMuhendislik — Birleşik Rapor</title>",
        "<style>body{font:15px/1.5 system-ui,sans-serif;margin:24px;color:#1b2733}",
        "h1{color:#1f4e78}table{border-collapse:collapse;width:100%}",
        "th,td{border:1px solid #ccd6e0;padding:6px 8px;text-align:left}",
        "th{background:#eef3f8}.uyari{background:#fff8e1;padding:10px;border-left:4px solid #f0ad4e}</style></head><body>",
        "<h1>ProjeMuhendislik — Birleşik Rapor</h1>",
        f"<p>Şema {e(rapor['sema_surumu'])} · {e(rapor['birim_sistemi'])} · ",
        f"oluşturma: {e(rapor['olusturma_zamani_utc'])}</p>",
        "<p class=\"uyari\">Hesap Python modüllerinde yapıldı (Modül 1–5). ",
        "Bu HTML yalnızca sunumdur; formül içermez. Bilinmeyen alanlar ",
        "<strong>doğrulanamadı / null</strong> olarak gösterilir.</p>",
        "<h2>Özet</h2><table><tr><th>Alan</th><th>Değer</th></tr>",
    ]
    for ad, deger in ozet:
        parcalar.append(f"<tr><td>{e(str(ad))}</td><td>{_deger_yaz(deger)}</td></tr>")
    parcalar.append("</table>")

    parcalar.extend([
        f"<h2>Hesap satırları ({len(satirlar)} satır)</h2>",
        "<table><tr><th>Modül</th><th>Ad</th><th>Alan</th><th>Değer</th><th>Birim</th>"
        "<th>Kaynak</th><th>Belirsizlik bandı</th><th>Durum</th></tr>",
    ])
    for s in satirlar:
        parcalar.append(
            "<tr>"
            f"<td>{e(s['modul'])}</td><td>{e(s['ad'])}</td><td>{e(s['alan'])}</td>"
            f"<td>{_deger_yaz(s['deger'])}</td><td>{e(s['birim'])}</td>"
            f"<td>{e(s['kaynak'])}</td><td>{_deger_yaz(s['belirsizlik_bandi'])}</td>"
            f"<td>{e(s['durum'])}</td></tr>"
        )
    parcalar.append("</table>")

    parcalar.append(f"<h2>Bilinmeyenler ({len(rapor['bilinmeyenler'])})</h2><ul>")
    for b in rapor["bilinmeyenler"]:
        parcalar.append(
            f"<li><strong>{e(b['alan'])}</strong> → {e(b['durum'])}: {e(b['sebep'])}</li>"
        )
    parcalar.append("</ul>")

    parcalar.append(f"<h2>Kaynaklar ({len(rapor['kaynaklar'])})</h2><ul>")
    for k in rapor["kaynaklar"]:
        parcalar.append(
            f"<li>{e(k['ad'])} ({e(k['surum'])}) — {e(k['kullanim'])}: "
            f"<a href=\"{e(k['url'])}\">{e(k['url'])}</a></li>"
        )
    parcalar.append("</ul></body></html>")
    return "\n".join(parcalar)


def _kontrol(sart: bool, mesaj: str) -> None:
    if not sart:
        raise RuntimeError(f"MVP selftest BAŞARISIZ: {mesaj}")


def selftest(cikti_dizini: Path = _KOK / "cikti") -> int:
    """5 modül zincirini gerçekten çalıştırır ve üç dosya üretip geri okur."""
    cikti_dizini = Path(cikti_dizini)
    cikti_dizini.mkdir(parents=True, exist_ok=True)
    rapor = rp.birlesik_rapor(rp.ornek_girdi())

    json_yol = rp.json_yaz(rapor, cikti_dizini / "rapor.json")
    xls_yol = rp.excel_yaz(rapor, cikti_dizini / "rapor.xlsx")
    html_yol = cikti_dizini / "rapor.html"
    html_yol.write_text(html_rapor(rapor), encoding="utf-8")

    # Geri okuma doğrulaması: "dosya yazıldı" tek başına kanıt değil.
    okunan = rp.json_oku(json_yol)
    _kontrol(okunan == rapor, "JSON roundtrip eşleşmedi")
    from openpyxl import load_workbook

    wb = load_workbook(xls_yol, read_only=True)
    sayfalar = list(wb.sheetnames)
    wb.close()
    _kontrol(sayfalar == ["Ozet", "HesapSatirlari", "Bilinmeyenler", "Kaynaklar"],
             f"Excel sayfaları beklenmedik: {sayfalar}")
    html_metin = html_yol.read_text(encoding="utf-8")
    _kontrol("doğrulanamadı" in html_metin, "HTML'de doğrulanamadı alanı yok")
    _kontrol(len(rapor["hesap_satirlari"]) >= 15, "hesap satırı sayısı eksik")

    t = rapor["yuk_sonucu"]
    p = rapor["irtifa_satiri"]
    print("MVP SELFTEST — 5 modül zinciri (Modül 1 → 2 → 3 → 4 → 5)")
    print(f"  JSON : {json_yol} ({json_yol.stat().st_size} B) — json_oku roundtrip OK")
    print(f"  XLSX : {xls_yol} ({xls_yol.stat().st_size} B) — sayfalar: {', '.join(sayfalar)}")
    print(f"  HTML : {html_yol} ({html_yol.stat().st_size} B) — statik rapor, formül yok")
    print(f"  P_kPa (Modül 4) : {p['P_kPa']} kPa")
    print(f"  W_kg_kg         : {rapor['psikrometrik_durum']['W_kg_kg']}")
    print(f"  q_sensible_W    : {t['q_sensible_W']}")
    print(f"  q_latent_W      : {t['q_latent_W']}")
    print(f"  q_total_W       : {t['q_total_W']}")
    print(f"  SHR             : {t['SHR']}")
    print(f"  hesap satırı    : {len(rapor['hesap_satirlari'])}")
    print(f"  bilinmeyen      : {len(rapor['bilinmeyenler'])} (tümü doğrulanamadı)")
    print("SELFTEST BAŞARILI")
    return 0


def ornek() -> int:
    """21 Kas senaryosu: gerçek hesap + band alanları + doğrulanamadılar."""
    rapor = rp.birlesik_rapor(rp.ornek_girdi())
    g = rapor["girdi_ozeti"]
    irt = rapor["irtifa_satiri"]
    band = irt["belirsizlik_bandi"]
    psi_d = rapor["psikrometrik_durum"]
    t = rapor["yuk_sonucu"]

    w_bandi = next(
        (s["belirsizlik_bandi"] for s in rapor["hesap_satirlari"]
         if s["modul"] == "01_psikrometri" and s["alan"] == "W_kg_kg"),
        None,
    )

    print("MVP ÖRNEK — 21 Kas senaryosu (T_db=35 °C, T_wb=19 °C, z=1000 m)")
    print("NOT: senaryo kaydı yok; T_db/T_wb Modül 1 test girdisidir, ölçüm değildir.")
    print(f"  P_kPa           : {irt['P_kPa']} kPa  ({g['P_kPa_kaynagi']})")
    print(f"  W_kg_kg         : {psi_d['W_kg_kg']}")
    print(f"  RH              : {psi_d['RH']}")
    print(f"  h_kJ_kg         : {psi_d['h_kJ_kg']}")
    print(f"  T_ciy_C         : {psi_d['T_ciy_C']}")
    print(f"  iletim_W        : {t['iletim_W']}")
    print(f"  gunes_W         : {t['gunes_W']}")
    print(f"  infiltrasyon_W  : {t['infiltrasyon_W']}")
    print(f"  ic_kazanc_W     : {t['ic_kazanc_W']}")
    print(f"  q_sensible_W    : {t['q_sensible_W']}")
    print(f"  q_latent_W      : {t['q_latent_W']}")
    print(f"  q_total_W       : {t['q_total_W']}")
    print(f"  SHR             : {t['SHR']}")
    print("  --- belirsizlik bandı (uydurma yok) ---")
    print(f"  dem_dogruluk_m  : {band['dem_dogruluk_m']} (test girdisi)")
    print(f"  z_bandi_m       : {band['z_bandi_m']}")
    print(f"  P_bandi_kPa     : {band['P_bandi_kPa']}")
    print(f"  durum           : {band['durum']}")
    print(f"  not             : {band['not']}")
    print(f"  psikrometrik W bandı : {w_bandi} (P bandı olmadığından yayılım yapılamadı)")
    print("  --- doğrulanamadı alanlar ---")
    for b in rapor["bilinmeyenler"]:
        print(f"  {b['alan']}: {b['durum']} — {b['sebep']}")
    print("Kural: bu alanlar için sayı üretilmez; null / doğrulanamadı taşınır.")
    return 0


def _arayuzu_baslat(port: int, host: str) -> int:
    """Varsayılan eylem: sunucuyu BAĞLA, tarayıcıyı aç, Ctrl+C'ye kadar hizmet et.

    Soket önce bağlanır; böylece tarayıcı isteği ``connection refused`` görmez.
    Başsız (headless) ortamda ``webbrowser.open`` başarısız olabilir veya False
    dönebilir — bu durum YUTULUR, sunucu yine de çalışmaya devam eder.
    """
    sunucu = az.sunucu_olustur(port, host)
    adres = f"http://{host}:{sunucu.server_port}"
    print(f"ARAYUZ: {adres} — kapatmak icin Ctrl+C", flush=True)
    try:
        import webbrowser
        webbrowser.open(adres)
    except Exception:
        pass  # başsız ortam: tarayıcı yok, sunucu yine ayakta kalır
    try:
        sunucu.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        sunucu.server_close()
    return 0


def main(argv=None) -> int:
    ayr = argparse.ArgumentParser(
        prog="mvp.py",
        description="ProjeMuhendislik MVP: 5 modül zinciri, HTML arayüzü ve örnek senaryo. "
                    "Argümansız çalıştırılınca arayüzü başlatır ve tarayıcıyı açar.",
    )
    ayr.add_argument("--selftest", action="store_true",
                     help="5 modül zincirini çalıştır, gerçek JSON+XLSX+HTML raporu üret")
    ayr.add_argument("--ornek", action="store_true",
                     help="21 Kas senaryosu: hesap + belirsizlik bandı + doğrulanamadılar")
    ayr.add_argument("--serve", action="store_true", help="Modül 6 arayüz sunucusunu başlat (tarayıcı açılmaz)")
    ayr.add_argument("--port", type=int, default=8765, help="arayüz portu (öntanımlı 8765)")
    ayr.add_argument("--host", default="127.0.0.1", help="arayüz adresi (öntanımlı 127.0.0.1)")
    args = ayr.parse_args(argv)

    secilen = [args.selftest, args.ornek, args.serve]
    if sum(secilen) == 0:
        # Varsayılan davranış: HELP DEĞİL, arayüz + otomatik tarayıcı.
        return _arayuzu_baslat(args.port, args.host)
    if sum(secilen) > 1:
        ayr.error("bir turda yalnızca bir eylem seçin: --selftest | --ornek | --serve")
    if args.selftest:
        return selftest()
    if args.ornek:
        return ornek()
    az.sunucu_calistir(args.port, args.host)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

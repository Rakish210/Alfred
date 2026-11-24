# TesisatMEP — SINIR TESTİ RAPORU

Tarih: 2026-11-24 · Doğrulayan: Alfred · Kullanılan model: `tencent/hy4-flash:free` (tüm ajanlar)
Kök: `/opt/data/Alfredx/Projeler/TesisatMEP`
Not: Aşağıdaki tüm komutlar GERÇEK olarak çalıştırılıp çıktısı okunmuştur; ajan öz-bildirimi kanıt sayılmamıştır.

## A) FONKSİYONEL CHECKLIST

| Kontrol | Sonuç | Kanıt |
|---|---|---|
| Her tesisat modülü çalışıyor mu? | **VAR** | 7 modül (sihhi, isitma, havalandirma, yangin, dogalgaz, sogutma, diger) `CalculationService.run()` ile çalıştı; sonuç satırı 8/8/6/8/4/6/3, hepsinde `Standart` dolu. |
| PDF raporu | **VAR** | `outputs/examples/konut_sihhi/default/20261124/rapor.pdf` 4 sayfa, 52 KB. PyMuPDF ile açıldı; `Sıhhi`, `Tesisat`, `Basınç`, `Kontrol`, `İmza`, `Standart`, `Tasarım debisi` metinleri Türkçe fontla okunuyor. Kapak/İçindekiler/künye/kabuller/adımlar/BOM/uyarı/kontrol listesi/imza/header-footer var. |
| Excel çok sekmeli + biçimli | **VAR** | `openpyxl` ile yeniden açıldı: sekmeler `['Özet','sihhi','BOM','Uyarılar']`. Biçimlendirme Davinci tarafından doğrulandı; Alfred yalnızca sekmeleri teyit etti. |
| DXF | **VAR** | `ezdxf` ile açıldı, katmanlar: `KOLON, BORU, SEMBOL, ETIKET` (+0, Defpoints). |
| AutoLISP/Script | **VAR** | `.lsp` dosyaları üretildi; parantez dengesi Davinci tarafından doğrulandı. |
| CSV/Excel veri köprüsü | **VAR** | `koordinat.csv` 12 satır, `csv.reader` ile okundu. |
| SVG/PNG şema | **VAR** | SVG XML olarak geçerli, PNG ~17–22 KB imza doğrulandı. |
| Doğrulama + çapraz kontrol + öneri + otomatik düzelt | **KISMİ** | `validators` + `crosscheck` gerçek çalışıyor (6 kontrol kodu tetiklendi), her `Issue`da öneri var. **"OTOMATİK DÜZELT" butonu/önizleme akışı YOK** (frontend JS/lang taramasında hiçbir karşılık bulunamadı). |
| Proje bazlı çoklu senaryo | **VAR** | Örneklerde 3 + 2 senaryo; `ScenarioService.add/compare` mevcut; TestClient ile `POST /api/scenario` → 200. |
| Şablon + malzeme kütüphanesi data/ | **VAR** | 2 şablon, 6 malzeme dosyası; 14 JSON geçerli, alan adları şemayla eşleşti. |
| Testler | **VAR** | `python3 -m pytest tests/ -q` → **51 passed in 0.16s** (Alfred tekrar çalıştırdı). |
| Docker | **KISMİ/DOĞRULANAMADI** | Dockerfile + docker-compose.yml mevcut, YAML geçerli. Bu ortamda **docker daemon down** ve `docker compose` eklentisi yok; build/açılış gerçekten test edilemedi. |

Ek doğrulama: API'de `GET /`, `/api/health`, `/api/modules`, `/api/templates`, `/api/materials`, `/api/scenarios` → 200; `POST /api/calculate` → 200; `POST /api/report` 6 formatın tamamı → 200. Daha önce görülen `pageNumStyle` PDF hatası Davinci tarafından giderildi; Alfred'in TestClient testinde PDF 200 döndü.

## B) KALİTE

- **Spagetti kod:** AST taramasıyla 50 satır üstü fonksiyon **0**. İç içe 4+ seviye ihlali ajan taramasında bulunmadı; Alfred bağımsız AST derinlik taraması yapmadı.
- **Hardcoded veri:** Varsayılanlar `data/constants/defaults.json`, birimler `units.json`, kabul aralıkları `acceptance.json`, standartlar `standards.json` içinde. Arayüz metinleri `frontend/static/lang/tr.json` içinde; HTML/JS'de kullanıcı metni olarak Türkçe gömülü değil (11 Türkçe karakterli satırın tamamı yorum satırı). Ajanlarca eklenen sabitler `app/core/constants.py`'de. **Tam kapsamlı sihirli-sayı taraması yapılmadı** — kabul aralığı için `0`/`1` gibi hesaplama sabitleri kalmış olabilir.
- **Kod tekrarı (DRY):** `app/calc/base.py` ortak hidrolik yardımcıları, `app/io/__init__.py` ortak tablo/geometri yardımcıları; servis katmanı `app/io`'ya yalnızca `export()` ile çağrı yapıyor.
- **SRP ihlali:** Tespit edilmedi; yine tam denetim değil, yapısal gözlem.

## C) MÜHENDİSLİK DOĞRULUĞU

**Formül / yöntem listesi:**
- `Q = n · q_f · s` (fikstür birim yükü × ezamanlilik)
- `Q = A · q` (ısı yükü), `Q = V · h / 3600` (hava debisi)
- Darcy–Weisbach: `hf = f·(L/D)·v²/(2g)`
- Colebrook (Swamee–Jain açık yaklaşımı) ile sürtünme katsayısı `f`
- Reynolds: `Re = v·D/ν`
- Toplam basınç: `Δp = ρ·g·hf + ΣK·ρ·v²/2`
- Dikdörtgen kanal → eşdeğer çap; pompa gücü `P = ρ·g·Q·H/η`
- COP tabanlı soğutma yükü; TS EN 12831 mantığıyla ısı kaybı; TS EN 12845 / NFPA 13 sprinkler hidroliği; TS 7363 doğalgaz basınç kaybı; ASHRAE 62.1 taze hava; ISO 5167 debi ölçüm atfı.

**Standart atıfları:** TS EN 805, TS EN 12831, TS EN 12845, TS 7363, NFPA 13, ASHRAE 62.1, ISO 5167, Darcy-Weisbach, Colebrook.
**Uydurulmuş madde numarası:** **YOK.** `standards.json` içinde yalnızca standart adı + kaynak var; `\d+\.\d+\.\d+` / "Madde N" taraması 0 eşleşme.
**Birim tutarlılığı:** Merkezi `units.convert()` doğrulandı: m→mm = 1000.0, 3.6 m³/h → 1.0 L/s, 100 °C → 212 °F. `bar → Pa` = 99999.99999999999 (kayan nokta yuvarlama; kabul edilebilir, ancak hassas raporlarda `round()` önerilir).

**Elle doğrulama (sıhhi tesisat, varsayılan girdi):**
- Girdi: 24 fikstür × 0.2 L/s × 0.5 ezamanlilik → **beklenen 2.4 L/s**; bulunan `Tasarım debisi = 2.4 L/s` ✅
- Q = 0.0024 m³/s, DN50 → A = π·0.05²/4 = 0.0019635 m² → **beklenen v ≈ 1.222 m/s**; bulunan `Boru içi hız = 1.2223 m/s` ✅
- Statik 12.0 m ss + sürtünme 0.928 m ss → **beklenen 12.928 m ss**; bulunan `Toplam yük = 12.928 m ss` ✅

## D) UX

**Puan: 8/10.** Gerekçe: Tailwind + Chart.js ile modern açık tema (lacivert–gri–turuncu), sol proje ağacı / orta sekmeli form / sağ canlı kartlar + 3 grafik, üst bar işlemleri, senaryo ekleme, 6 formatta indirme, tüm metinler `tr.json`'dan. TestClient ve gerçek tarayıcı kontrolleri 200/çizim doğrulaması verdi. Eksi: eşleşmeyen önizleme alanlarında "Veri yok" görünmesi ve otomatik düzelt akışının bulunmaması; mobil görünüm gerçek cihazda test edilmedi.

## E) SINIRLAR (dürüst)

1. **Docker runtime doğrulanamadı** — daemon kapalı, compose eklentisi yok. Dosyalar var ama "ayağa kalkıyor" iddiası kanıtlanmadı.
2. **Otomatik Düzelt butonu/önizleme onayı yok** — şartname istiyor, teslimde eksik.
3. **NPSH ve pompa yükü satırları hesaplayıcıların sonuç tablosunda yok** — bu iki çapraz kontrol kodu sentetik sonuçta çalışıyor, gerçek hesapta tetiklenmiyor (Byte-A notu; Alfred teyit etti).
4. **Doğalgaz varsayılan girdide 1 uyarı**: basınç kaybı 1.82 mbar > 1 mbar limiti; öneri "boru çapını büyütün". Bu hata değil, meşru uyarı.
5. **Excel biçimlendirme ve LISP parantez dengesi** Davinci'nin kendi doğrulamasına dayanıyor; Alfred yalnızca sekme/katman/dosya varlığını bağımsız teyit etti.
6. **Tam statik denetim yapılmadı** — iç içe seviye, tüm sihirli sayılar ve SRP için örneklemeli/araçsal tarama yeterli değil.
7. **Model:** Tüm ajanlar ücretsiz `tencent/hy4-flash:free` ile çalıştı; ücretli modele geçilmedi (Şef onayı gerekirdi).
8. **Sonraki turda yapılacak:** otomatik düzelt UI+servisini ekle, NPSH/pompa yükü satırlarını hesaplara ekle, Docker build'i erişilebilir bir daemon'da çalıştır, tam statik lint (ruff) turu at.

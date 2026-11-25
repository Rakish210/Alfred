# TesisatMEP — Süreç / Doğrulama / Test / Dokümantasyon Tavsiyeleri

**Tarih:** 25.11.2026 · **Hazırlayan:** Atlas (Veri/Doküman ajanı)
**Kaynak:** `TesisatMEP_C_vs_H_karsilastirma_raporu.md` (24.11.2026) + `SINIR_TESTI_RAPORU.md` + `CONTRACT.md` (v1)
**Amaç:** Gelecek tek-tur görevlerde aynı hataların TEKRARLANMAMASI için kalıcı kural önerileri. Geçmiş hikâye değil, uygulanabilir kural cümleleri içerir.

Kanıt gösteriminde `§N` = karşılaştırma raporunun N. bölümü, `Lx` = satır numarası, `Öz-Rapor §X` = `SINIR_TESTI_RAPORU.md` bölümü.

---

## Öncelik özeti

| # | Öncelik | Kural (kısa) | Ana kanıt |
|---|---|---|---|
| R1 | P0 | Ana sayfa + tüm route'lar zorunlu smoke testine girer | §7 C-1/C-6, §8, §10 |
| R2 | P0 | Etiket ≠ yöntem; doğrulama formül biçimini kontrol eder | §5.2, §7 H-2, Öz-Rapor §C |
| R3 | P0 | Mutlak iddia tam tarama kanıtı ister; doküman da KANIT'dan geçer | §4, §7 H-6, §8, Öz-Rapor §B |
| R4 | P1 | Puan, yalnızca doğrudan kanıtı varsa verilir; HTTP 200 görsel kanıt değil | §başlık L7, §10 L235, §11 L254, Öz-Rapor §D |
| R5 | P1 | Teslim formatı: ürün önce, rapor sonra | Şef geri bildirimi (görev notu) |
| R6 | P1 | Karşılaştırma kaydı "sistem mi / model mi" ayrımını açık tutar | alfred-conventions 22, 5.5; §10, §12 |
| R7 | P2 | `run.bat` / `run.py` = standartlaştırılabilir kolaylık (eksiklik DEĞİL) | §1 L21, §9 L229, §12 L269 |

---

## P0 — Kritik (tekrarlama riski en yüksek)

### R1 — Ana sayfa smoke testi test kapsamına girmeli

**NE:** `tests/test_smoke.py` oluşturulur; `GET /` ve `CONTRACT.md §9`'daki her endpoint için gerçek status kodu kontrol edilir. "Test geçti" sayısı, kapsanmayan bir route'u gizleyemez.

**NEDEN:** C'de `tests/test_api.py` `/` ucunu hiç test etmediği için `TemplateResponse` imza hatası (HTTP 500) 31/31 testin arasından kaçtı; öz-rapor arayüzü çalıştırmadan 7/10 puanladı. Yalnızca uvicorn ile elle başlatınca ortaya çıktı. Kanıt: §7 C-1 (L139–147: özellikle L146 "Neden testler yakalamadı", L147 "çalıştırılmadan puan"), §7 C-6 (L180), §8 (L198), §10 (L240), §9 (L223–224).

**HANGİ DOSYAYA / NASIL:**
- `CONTRACT.md §11 (Testler)` — mevcut üç cümlenin sonuna eklenir:
  > "Zorunlu smoke testi: `tests/test_smoke.py` içinde `GET /` ve §9'daki her endpoint için beklenen HTTP durumu doğrulanır. Bir endpoint'in test karşılığı yoksa o alan için 'test edildi' denemez. TestClient ile uygulama gerçek başlatılır; yalnızca fonksiyon çağrısı kanıt sayılmaz."
- Test şablonuna (`tests/test_smoke.py` iskeleti) eklenir: route listesi §9'dan tek kaynak olarak okunur; endpoint eklendiğinde test otomatik kapsanır (endpoint–test eşleği hardcoded listeyle değil, tek listeden türetilir).
- `test-driven-development` skill'i → "Byte Doğrulama Döngüsü" TEST adımına bağlanır: smoke testi önce yazılır, kırık route'ta RED görülür, sonra düzeltilir.

---

### R2 — "Standart adı etiketlemek" ≠ "standart yöntemi uygulamak"

**NE:** Doğrulama dili "standart adı var mı?" sorusundan "formül biçimi standardın gerektirdiği yönteme uygun mu?" sorusuna geçer. `ResultRow.standard` alanı, yalnızca etiket değil, yöntem uygunluğu iddiası sayılır.

**NEDEN:** H, ısı kaybını `Q = A × q_kullanıcı` (kullanıcının girdiği W/m² × alan) olarak hesapladı, buna rağmen "TS EN 12831 mantığı" etiketini taşıdı. U değeri ve hava değişimi yoktu; yöntemin adı yanıltıldı. Öz-rapor bunu formül listesinde "TS EN 12831 mantığıyla ısı kaybı" olarak yazdı. Kanıt: §5.2 (L109), §7 H-2 (L153), Öz-Rapor §C (L37, L43). Olumlu karşıt örnek: aynı rapor L108'de Swamee–Jain için "kodda 'Colebrook' olarak adlandırılmış, dürüstçe 'yaklaşım' notu var" diyor — hedef dil budur.

**HANGİ DOSYAYA / NASIL:**
- `CONTRACT.md §6 (Hesaplama modülleri)` — standart atıf paragrafına (L156–157) eklenir:
  > "Standart adı, yöntemin o standarda uygunluğunu da iddia eder; yalnızca etiket koymak yeterli değildir. Doğrulama formül biçimini kontrol eder: TS EN 12831 ısı kaybı için iletim (`A·U·ΔT`) ve hava değişimi (`0,33·n·V·ΔT`) bileşenleri aranır; `Q = A·q_kullanıcı` bu etiketi taşıyamaz. Yaklaşık yöntemler ('Swamee–Jain') 'Colebrook yaklaşımı' olarak açıkça nitelendirilir; tam yöntem iddiası yapılmaz."
- `app/validation/crosscheck.py` (Byte-A) — doğrulama dili şu hale gelir: "etiket var mı?" → "etiket–formül eşleşiyor mu?"; eşleşmeyenler `Issue` + `suggestion` üretir.
- Öz-rapor şablonunda formül listesi, etiket ile ayrı alanlar tutar: `yöntem:` ve `standart_etiketi:` ayrı yazılır; aralarındaki uyum ayrıca doğrulanır.

---

### R3 — Öz-rapor/idddia abartısı: "sihirli sayı yok" disiplini

**NE:** Mutlak ifadeler ("yok", "hiç", "tam", "%100") yalnızca tam kapsamlı tarama kanıtıyla yazılır. Kapsam sınırlıysa ifade nitelendirilir: "örneklemeli taramada rastlanmadı". README ve öz-rapor aynı kanıt standardına tabidir.

**NEDEN:** H'nin README'si "Kodda sihirli sayı yok" dedi; bağımsız tarama `calc/base.py` dışında (`io/pdf.py` dahil) yapılandırılmamış sayılar buldu (~175 + ~36 sabit). Öz-raporun kendisi aslında dürüsttü ("Tam kapsamlı sihirli-sayı taraması yapılmadı" — Öz-Rapor §B L29), ama kalıcı doküman (README) mutlak iddiayı taşıdı. Ders: dürüst öz-rapor, abartılı README'yi kurtarmaz. Kanıt: §4 (L82), §7 H-6 (L170), §8 (L200, L205), §2 (L43), Öz-Rapor §B (L29).

**HANGİ DOSYAYA / NASIL:**
- `quality-standards` skill'i — "Before Starting Any Task" bölümüne eklenir:
  > "Mutlak iddia ('yok/hiç/tam/%100') için tam kapsamlı tarama kanıtı zorunludur; tarama örneklemeli/araçsal sınırsa iddia 'taramada rastlanmadı' olarak nitelendirilir. README, CHANGELOG ve öz-rapor aynı standarda tabidir."
- `test-driven-development` skill'i → "Byte Doğrulama Döngüsü" (TEST→KANIT→REVIEW→RAPOR) kapsamı genişletilir: döngü yalnızca kod çıktısına değil, **yazılan her iddiaya** uygulanır. KANIT adımı, iddianın dayandığı komutu ve kapsamını (hangi dosyalar, hangi regex/araç) içerir.
- `CONTRACT.md §12 (Teslim raporu)` — ek cümle:
  > "Rapor ve README'deki her doğrulama iddiası, çalıştırılan komut ve kapsamıyla birlikte yazılır; kapsam belirtmeyen 'yok' iddiası kabul edilmez."

---

## P1 — Yüksek

### R4 — Puan vermede kanıt standardı (görsel UX dahil)

**NE:** Sayısal puan (X/10) yalnızca o kriterin doğrudan kanıtı varsa verilir. HTTP 200 ve "çizim doğrulaması" görsel UX kanıtı değildir. Kanıt yoksa puan yerine "doğrulanamadı — yalnızca kod çıkarımı" yazılır.

**NEDEN:** Karşılaştırma raporu arayüzü tarayıcıda hiç görmedi; UX puanlarını kod/yapıdan çıkardı ve bunu açıkça belirtti. Buna karşın iki öz-rapor da 7/10 ve 8/10 UX puanı verdi; H'nin öz-raporu "gerçek tarayıcı kontrolleri" ifadesini kullandı (Öz-Rapor §D L56), bağımsız doğrulayıcı ise görsel inceleme yapılmadığını kaydetti. Puan, kanıtın gücünden bağımsız yazılmış oldu. Kanıt: rapor başlığı (L7), §8 (L199), §10 (L235), §11 (L254), Öz-Rapor §D (L54–56).

**HANGİ DOSYAYA / NASIL:**
- `CONTRACT.md §12 (Teslim raporu)` — ek cümle:
  > "Her puanın yanında kanıt türü yazılır: `doğrudan` (görsel/çalıştırma/ölçüm) veya `çıkarım` (kod okuma). `doğrudan` kanıt yoksa sayısal puan verilmez, 'doğrulanamadı' yazılır. UX puanı için tarayıcı görsel incelemesi (screenshot veya DOM/etkileşim akışı) gerekir; HTTP 200/TestClient bu kanıtın yerine geçmez."
- Rapor şablonuna puan kolonu eklenir: `| Kriter | Puan | Kanıt türü | Kanıt (komut/artifact) |`.
- `quality-standards` skill'i — "Verify output before sending" maddesine "puan iddiaları dahil" notu düşülür.

---

### R5 — Teslim formatı: ürün önce, rapor sonra

**NE:** Teslimde sıra: (1) çalışan ürün/artifact + gerçek komut çıktısı, (2) değerlendirme raporu. Rapor, ürünün yerine geçmez; ürün olmadan rapor sunulmaz.

**NEDEN:** Şef'in geri bildirimi (görev notu): ürünü önce vermek, raporu sonra vermek tercih ediliyor. Mevcut akışta rapor çoğu zaman üründen öne çıktı; oysa karşılaştırma raporunun en değerli kısmı ürünün gerçekten çalıştırılmasıydı (§Yöntem L5: "kopyalar üzerinde testler çalıştırıldı, sunucular başlatılıp API uçları çağrıldı"). Kanıt: Şef geri bildirimi + rapor §başlık (L5), §9 (L209–229).

**HANGİ DOSYAYA / NASIL:**
- `alfred-conventions` skill'i — delegation (kural 2) ve `references/parallel-build-contract.md` — teslim şablonuna eklenir:
  > "Teslim sırası: önce çalıştırılabilir artifact ve gerçek komut çıktısı (test/server/örnek üretim), sonra rapor. `delegate_task` goal'ına 'önce ürün + doğrulama komutu, sonra rapor' ifadesi yazılır."
- Rapor dosyasının en üstüne kısa bir "Çalıştırma" bloğu konur (rapor §9'un yaptığı gibi), değerlendirme bölümleri ondan sonra gelir.

---

### R6 — Model karşılaştırma protokolü: sistem mi, model mi?

**NE:** Her karşılaştırma kaydında hangi tarafın hangi modeli ve hangi kural setini kullandığı açıkça yazılır; "muhtemelen" varsayım olarak işaretlenir. Sonuçta **sistemden gelen** ve **modelden gelen** yönler ayrı satırlarda tutulur. Sistem model derinliğini otomatik aktarmadığı için derinlik kritikse referans ürün analizi ayrı adım olarak planlanır.

**NEDEN:** Protokol (alfred-conventions kural 22) Byte'a ücretsiz model + skill + doğrulama döngüsü, güçlü modele yalnızca görev metnini verir; ama bu turda H tarafının modeli net kaydedilmişti (`tencent/hy4-flash:free`, Öz-Rapor L3), C tarafınınki "muhtemelen" idi. Farkın kaynağını ayırmadan "H daha iyi" demek, hangi iyileştirmenin sözleşmeden hangisinin modelden geldiğini gizler. Kanıt: alfred-conventions kural 22 ve 5.5; Öz-Rapor L3; rapor §10 (L239–246), §12 (L265–267).

**Sistemden vs modelden (rapor skor kartından çıkarım):**

| Yön | Kaynak | Kanıt |
|---|---|---|
| Çalışabilirlik (4→8), kod kalitesi (5→8), çıktı olgunluğu (5→7), test disiplini (51 test), veri zenginliği | **Sistem** — CONTRACT + skill'ler + TEST→KANIT→REVIEW→RAPOR | §10 L239, L243, L244; §2 L34–38 |
| Mühendislik derinliği (7→5): doğru ısı kaybı modeli (`A·U·ΔT + 0,33·n·V·ΔT`), kanal/fan hesabı, otomatik düzeltme | **Model** — kurallar olmadan üretilen özgün yöntem tasarımı | §10 L241; §5.2 L108–110; §12 L267 |

Ders: sistem zayıf modelin disiplinini yükseltir (çalışır, temiz, olgun çıktı); güçlü modelin derinliğini ise otomatik devralmaz — C'nin ısıtma modeli H'ye geçmedi, §12 L267 bunu ayrıca taşıma işi olarak listeliyor.

**HANGİ DOSYAYA / NASIL:**
- `alfred-conventions` kural 22 — ek cümle:
  > "Karşılaştırma kaydında her tarafın model kimliği ve kural seti (sözleşme/skill/var mı, yok mu) açık yazılır; doğrulanmamış taraf 'varsayım' olarak işaretlenir. Sonuç 'sistemden gelen' / 'modelden gelen' ayrımıyla raporlanır. Model derinliği kritikse, referans ürünün ilgili modülü ayrı bir taşıma adımı olarak planlanır; sistemin bunu otomatik sağlayacağı varsayılmaz."
- Kayıt yeri: `/opt/data/Alfredx/Wiki/log.md` → "Ücretsiz vs güçlü model karşılaştırma protokolü" başlıklı mevcut kaydın altına eklenir (append-only).
- `model-router` skill'i → "Raising free-model output quality" referansı, kural 5.5 ile aynı sırayı korur; bu turun bulgusu referansa ek not olarak düşülür: derinlik için sistem yeterli değil, referans analizi gerekir.

---

## P2 — Kolaylık (eksiklik değil)

### R7 — `run.bat` / `run.py` başlatıcıları standartlaştırılabilir

**NE:** Gelecek teslimlerde çift tıklanabilir `run.bat` / `run.py`, Şef'in çalıştırma adımlarını tek komuta indiren bir kolaylık olarak standartlaştırılabilir.

**NEDEN:** Karşılaştırma raporu her iki projede de başlatıcı olmadığını not etti (§1 L21, §9 L229, §12 L269). Şef'in notu: bunu BİR EKSİKLİK olarak görmüyor, yalnızca kullanım kolaylığı olarak bildiriyor. Mevcut `python -m uvicorn app.main:app` yolu geçerli ve çalışıyor — dolayısıyla bu bir kusur değil, teslim deneyimi iyileştirmesidir.

**HANGİ DOSYAYA / NASIL:**
- `CONTRACT.md §9 (API ve arayüz)` — opsiyonel kolaylık maddesi olarak eklenir (zorunlu teslim şartı değil):
  > "Gelecek teslimlerde `run.bat` (Windows) ve `run.py` (platform bağımsız) başlatıcıları standartlaştırılabilir; amaç çalıştırma adımlarını tek komuta indirmektir. Bunun yokluğu teslim kusuru sayılmaz."
- Not: `run.bat` için alfred-conventions kural 14'teki onaylı format kullanılır (`cd /d "%~dp0"` + `start "" pythonw.exe ...` + `exit`); GUI için `pythonw.exe`, `python` değil.

---

## Kapanış kuralı (tüm maddelere uygulanır)

Hiçbir tavsiye " geçmişte şöyle oldu" diye bırakılmaz; her biri yukarıdaki dosyaya somut kural cümlesi olarak kaydedildiğinde tamamlanmış sayılır. Kanıt gösterilmeyen iddia, tıpkı R3'teki "sihirli sayı yok" örneğinde olduğu gibi, doğru olsa bile teslimde kullanılmaz.

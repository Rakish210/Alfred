# Veri Modeli ve Şema Altyapısı

> **Durum:** Sprint 1 — Aşama 1 (veri modeli) tamamlandı.
> **Kapsam dışı:** `Page`, `PageIssue`, PDF render hattı, gerçek pilot içerik.
> Bu belge uygulanan kuralları kayda geçirir; README ve ADR'lerin yerine geçmez.

## 1. Katmanlar

| Dosya | Sorumluluk | Pydantic bilir mi? |
|-------|------------|--------------------|
| `schema/base.py` | Ortak taban, hash normalizasyonu, yol güvenliği | Evet (taban) |
| `schema/ids.py` | **Tüm** ID biçimleri (tek merkez) | Evet (tipler) |
| `schema/enums.py` | Kararlı enum değerleri | Hayır |
| `schema/source.py` | Kaynak künyesi, izinler, güven rubriği | Evet |
| `schema/citation.py` | Kaynak atfı | Evet |
| `schema/claim.py` | Teknik iddia, sürüm geçmişi, inceleme kuyruğu | Evet |
| `schema/figure.py` | Şema / illüstrasyon ayrımı, şema spesifikasyonu | Evet |
| `schema/module.py` | Modül üst verisi | Evet |
| `schema/book.py` | Kitap künyesi, onaylar, revizyonlar | Evet |
| `schema/yaml_io.py` | Dosya okuma, YAML/frontmatter çözme | **Hayır** (bilinçli) |
| `schema/loader.py` | Okuma + model doğrulama birleşimi | Evet |
| `schema/registry.py` | Kaynak kaydı, izlenebilirlik denetimi | Evet |
| `intake/source_files.py` | SHA-256 hesaplama, `sources/` kök kontrolü | Hayır (dosya sistemi) |

Okuma ile doğrulama ayrıdır: `yaml_io` yalnızca sözlük döndürür, şema bilmez.
`loader` bu sözlüğü modele doğrular ve hatayı dosya bağlamıyla raporlar.

Tüm yazılabilir modeller `extra="forbid"` kullanır: YAML'daki yazım hatası
sessizce yutulmaz. `TechnicalClaim`, `Citation`, `Tespit` ve `ClaimGecmisi`
**değişmezdir** (`frozen`): kanıt kaydı yerinde değiştirilemez.

## 2. Kimlik biçimleri (`schema/ids.py`)

| Kavram | Desen | Örnek |
|--------|-------|-------|
| Kitap | `^TB-[A-Z]{2,4}-\d{3}$` | `TB-MEK-001` |
| Modül | `^TB-[A-Z]{2,4}-\d{3}-M\d{2}$` | `TB-MEK-001-M03` |
| Kaynak | `^SRC-\d{3,4}$` | `SRC-012` |
| Teknik iddia | `^CLM-M\d{2}-\d{3}$` | `CLM-M03-007` |
| Görsel | `^FIG-M\d{2}-\d{3}$` | `FIG-M03-001` |
| İnceleme adayı | `^ADY-\d{4}$` | `ADY-0007` |
| Revizyon | `^R\d+$` | `R0`, `R12` |
| SHA-256 | `^[a-f0-9]{64}$` | küçük harfe normalize edilir |

ID biçimi değişecekse **yalnızca** `ids.py` değişir. `claim.id` modül kapsamlıdır;
kitap bağlamı `modul_id` alanından gelir.

## 3. Book (`schema/book.py`)

`books/_template/book.yaml` ile birebir uyumludur. Ek kurallar:

| Kural | Gerekçe |
|-------|---------|
| `dokuman_no == id` | Künyede iki farklı kimlik olamaz |
| Modül listesi tekil, `00-` ile başlar, artan sırada | Bölüm sırası belirsizleşmesin |
| Revizyonlar `R0`'dan başlar, boşluksuz artar | Sürüm atlaması denetim izini koparır |
| Son revizyon `== surum` | Künye ile geçmiş çelişemez |
| Revizyon tarihleri geriye gitmez | Kronoloji korunur |
| `degisen_moduller` yalnızca tanımlı modüller | Hayalet modül referansı yok |
| Onay sırası: ana hat → teknik → yayın | Kapı atlanamaz |
| `R0` dışı sürüm yayın onayı ister; `R0` yayın onayı taşıyamaz | Taslak ile yayın karışmaz |
| `gizlilik` yazımı normalize edilir (`Dahili` → `dahili`) | Şablon yazımı korunur |

Onayda `kisi` ve `tarih` birlikte dolu veya birlikte boştur; şablondaki
`{ kisi: "", tarih: "" }` kalıbı geçerlidir.

## 4. Module (`schema/module.py`)

Mevcut modül frontmatter'ı ile birebir uyumludur:
`id, baslik, seviye, sure_dk, on_kosullar, ogrenme_hedefleri, guvenlik,
kaynaklar, onay`.

* `sure_dk` ∈ [5, 480]
* `ogrenme_hedefleri` 1–8 adet, her biri en az 5 karakter
* Taslak dışındaki modüllerde en az bir kaynak zorunlu
* `teknik_onayli` / `yayin` → doğrulayan kişi + tarih zorunlu
* Kaynak ID'leri tekil

## 5. Source (`schema/source.py`)

### 5.1 Telif, erişim ve izin ayrımı

Üç kavram **ayrı** alanlardır ve birbirinin yerine geçmez:

| Alan | Anlamı |
|------|--------|
| `erisim_durumu` | Kaynağa nasıl erişildiği (`kamuya_acik`, `kurum_ici`, `satin_alindi`, `gizli`) |
| `telif_durumu` | Eserin hukuki statüsü (`kamu_mali`, `telifli`, `acik_lisans`, `bilinmiyor`) |
| `izinler` | `atif`, `alinti`, `cogaltma`, `gorsel_cogaltma` — **ayrı bayraklar** |

Kurallar:

* **Telifli olmak atfı yasaklamaz.** `atif=True` varsayılandır; kapatılamaz
  (kaynağı göstermeyen kullanım kabul edilmez). Çoğaltma izni ayrı ve kapalı başlar.
* **Kamuya açık ≠ kamu malı.** `kamu_mali` tespiti `lisans_dayanagi` olmadan
  kabul edilmez. `acik_lisans` da dayanak ister.
* `cogaltma` / `gorsel_cogaltma` için `lisans_dayanagi` zorunludur ve telif
  durumu `bilinmiyor` olamaz.

### 5.2 Standart ve URL kuralları

* `tur: standart` → `surum` zorunlu (ör. `TS EN 809:2010`)
* `url` var → `erisim_tarihi` zorunlu

### 5.3 SHA-256 ve dosya yolu

İki katmanlı savunma:

1. **Şema (sözdizimi):** `dosya_yolu` göreli olmalı; mutlak yol, sürücü harfi,
   UNC, `..`, `:` reddedilir.
2. **Intake (dosya sistemi):** `kaynak_yolunu_coz()` yolu `sources/` köküne
   göre çözer, `resolve()` sonrası kök içinde kaldığını doğrular.

SHA-256 **intake'te hesaplanır** (`sha256_ile_damgala`), kaynak kartına elle
yazılmaz; `sha256_dogrula()` sonradan bütünlüğü kontrol eder.

### 5.4 Güven düzeyi (sayı değil, sıra)

Sayısal güven yerine sıralı ölçek kullanılır: kalibre edilmemiş bir oran
(ör. 0,87) kesinlik izlenimi verir. Ölçütler `GUVEN_RUBRIGI` içinde tanımlıdır
ve kod tarafından zorlanır:

| Düzey | Ölçüt | Zorlama |
|-------|-------|---------|
| `cok_dusuk` | Doğrulanmamış / tek zayıf kaynak / AI özeti | Kısıt yok |
| `dusuk` | Tek ikincil veya inceleme sürüyor | `durum ∈ {dogrulandi, inceleniyor}` |
| `orta` | Doğrulanmış tek birincil | `durum=dogrulandi`, `yontem ∈ {birincil, capraz}` |
| `yuksek` | Doğrulanmış + çapraz kontrol | `durum=dogrulandi`, `yontem=capraz` |

AI özetleri: `yuksek` olamaz, `birincil` yöntemle işaretlenemez ve
`kanit_olarak_kullanilabilir_mi()` daima `False` döndürür.

## 6. Citation (`schema/citation.py`)

| Alan | Zorunlu | Kural |
|------|---------|-------|
| `kaynak_id` | Evet | `SRC-###` biçimi |
| `sayfa` | Biri | `45`, `"45"`, `"45-47"` kabul edilir |
| `bolum` | Biri | Sayfa yoksa bölüm yeterli |
| `alinti` | Evet | 10–500 karakter, **birebir** kaynak metni |
| `ilinti` | Hayır | `dogrudan`, `dolayli`, `cikarim` |

Registry bağlamı verildiğinde (`context={"kaynaklar": registry}`) kaynak ID'si
çözümlenemezse doğrulama durur. Bağlam verilmezse yalnızca biçim kontrol edilir
(ön doğrulama ve birim testleri için).

`alinti` alanı, sonraki aşamada "alıntı gerçekten kaynakta var mı?" (QA Q03)
kontrolünün girdisidir; bu kontrol için kaynak metninin metin kopyası gerekir
(bkz. §10).

## 7. TechnicalClaim (`schema/claim.py`)

### 7.1 Kimlik ve sürüm ayrımı

* `id` sabittir: metin değişse de iddia aynı iddiadır.
* `icerik_hash` = normalize metnin SHA-256'sı.
* `surum` 1'den başlar; her revizyonda artar.
* `gecmis` önceki sürümlerin `(surum, icerik_hash, tarih, aciklama)` kayıtlarını tutar.
* Sürüm > 1 ise geçmiş zorunludur ve son kayıt `surum - 1` olmalıdır.

Normalizasyon: NFKC + boşluk sadeleştirme. **Harf katlaması yapılmaz**
(Türkçe I/ı katlaması bağlama duyarlıdır).

`revize_metin(yeni_metin, aciklama=..., tarih=...)`:

1. kimliği korur,
2. sürümü artırır,
3. eski sürümü geçmişe yazar,
4. hash'i yeniden hesaplar,
5. **insan incelemesini sıfırlar** ve iddiayı `taslak` yapar.

Metin değişince önceki onay taşınamaz; bu yüzden sıfırlama bilinçlidir.

### 7.2 Kanıt kuralları

* En az bir `Citation` zorunlu (`atiflar` boş olamaz).
* Yalnızca AI özetlerine dayanan iddia reddedilir (registry bağlamında).
* Güvenlik iddiaları `cok_dusuk` güvenle kaydedilemez.
* `durum=dogrulandi` için:
  * `tespit.insan_inceledi == True` (insan incelemesi zorunlu),
  * `guven ∈ {orta, yuksek}`.

### 7.3 Otomatik tespit ve insan incelemesi

Cümle ayrıştırıcı tek karar mercii değildir. `AtifsizIfadeAdayi` kayıtları:

| Alan | Anlamı |
|------|--------|
| `neden` | `atif_yok`, `belirsiz`, `celiski`, `ai_ozet` |
| `durum` | `beklemede`, `iddia_oldu`, `yok_sayildi` |
| `inceleyen`, `tarih` | Karar verildiyse zorunlu |

Böylece "bu cümle teknik iddia mı?" sorusu insan kuyruğuna düşer.

## 8. Figure (`schema/figure.py`)

### 8.1 Tür / üretim matrisi

| Tür | İzinli üretim | Kanıt? |
|-----|---------------|--------|
| `sema` | `kod`, `cad` | Evet; `spec` zorunlu |
| `illustrasyon` | `ai` | **Hayır**; iddia ve ölçü taşıyamaz |
| `fotograf` | `saha` | İddia taşıyorsa kaynak ister |
| `grafik` | `veri`, `kod` | Veri/kod kaynaklı |
| `tablo` | `kod`, `veri` | Veri/kod kaynaklı |

Matris dışındaki her kombinasyon reddedilir (ör. `sema + ai`).

### 8.2 Şema spesifikasyonu

`FigureSpec` makine-okunur tek doğruluk kaynağıdır:

* `dugumler`: ISA-5.1 esinli etiket (`P-101`, `TI-305A`), tekil ID ve etiket
* `kenarlar`: uçlar tanımlı olmalı, kendine bağlantı yasak
* `olculer`: `deger` + `birim`; birim `OLCU_BIRIMLERI` içinde olmalı
* Akış yönü: ileri kenarlarda **döngü yasak**; meşru geri dönüşler
  `geri_donus: true` ile işaretlenir

İllüstrasyonlarda `ai_uretim` (model, prompt, seed, tarih) zorunludur; böylece
görsel yeniden üretilebilir ve kanıt zincirine karışmaz.

Baskı: raster görselde `dpi < 300` reddedilir.

> `OLCU_BIRIMLERI`, `glossary/units.yaml`'ın şema tarafındaki aynasıdır.
> İki listenin senkron denetimi sonraki aşamaya bırakılmıştır (bkz. §10).

## 9. İzlenebilirlik denetimi

`SourceRegistry` + `izlenebilirlik_sorunlari()` model doğrulamasının ötesinde
kanıt niteliğini denetler:

| Kod | Anlamı |
|-----|--------|
| `KAYNAK_YOK` | Atıftaki kaynak kayıtta yok |
| `KANIT_DISI` | Kaynak AI özeti veya reddedilmiş |
| `AI_TEK_KANIT` | Tüm atıflar AI özeti |
| `GUVENLIK_ZAYIF` | Güvenlik iddiası zayıf/doğrulanmamış kaynağa dayanıyor |

## 10. Bilinen sınırlar ve sonraki aşama bağımlılıkları

1. **CSV ↔ YAML kaynak envanteri.** README `references/kaynak-envanteri.csv`
   öngörüyor; bu aşamada kaynak kartı YAML olarak modellendi. CSV dışa aktarma
   ve iki kaynağın tek doğruluk kaynağına bağlanması Sprint 1 sonraki adımıdır.
   Bu aşamada CSV'ye dokunulmadı.
2. **Alıntı doğrulama.** `alinti` birebir olmalı kuralı şemada; kaynakta
   gerçekten geçtiğinin kontrolü için metin kopyası (ör. `sources/.../*.txt`)
   ve QA Q03 gerekir.
3. **Birim sözlüğü senkronu.** `OLCU_BIRIMLERI` ile `glossary/units.yaml`
   arasında otomatik karşılaştırma yok.
4. **Modül ↔ kitap çapraz doğrulaması.** `load_book_bundle` ID ön ekini ve
   dosya varlığını doğrular; modül içeriğinin kitap kaynaklarıyla kapsam
   denetimi (her `SRC-*` gerçekten yükleniyor mu?) sonraki aşamadadır.
5. **Page / PageIssue.** Bu aşamada bilinçli olarak geliştirilmedi; PDF render
   hattının ölçüm çıktısı olarak sonra oluşturulacak.
6. **Figure spec → SVG.** `FigureSpec` doğrulanıyor; çizim üreteci (kod/CAD)
   sonraki aşamadır.
7. **PDF/A.** Kapsam dışı; Sprint 2 kapısı.
8. **Fontlar.** `Source Serif 4` / `Inter` künyede metin olarak duruyor;
   `assets/fonts` altında lisanslarıyla tutulması ve gömülmesi render aşamasında.

## 11. Test yaklaşımı

* `tests/fixtures/` altındaki tüm veriler **TEST FIXTURE** olarak işaretlidir ve
  kurgusaldır; `test_fixture_politikasi.py` bunu otomatik denetler.
* Mevcut `books/_template/book.yaml` ve modül şablonu gerçek dosyalar üzerinden
  doğrulanır (`test_schema_loader.py`); şablonlar regresyon fixture'ıdır.
* Her model için geçerli/geçersiz örnekler ayrı test dosyalarındadır:
  `test_schema_book.py`, `test_schema_module.py`, `test_schema_source.py`,
  `test_schema_citation.py`, `test_schema_claim.py`, `test_schema_figure.py`,
  `test_schema_ids.py`, `test_schema_base.py`.
* Dosya sistemi davranışı: `test_intake_source_files.py`.
* Mevcut duman testleri (`tests/test_smoke.py`) değiştirilmedi.

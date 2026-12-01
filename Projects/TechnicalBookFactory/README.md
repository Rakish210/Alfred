# TechnicalBookFactory

**Teknik Eğitim Kitapçığı Üretim Hattı**

> Sürüm: 0.1.0 · Durum: İskelet (Sprint 0) · Sahip: Şef · Yürütücü ajanlar: Byte, Nota, Davinci, Atlas

---

## 1. Amaç

TechnicalBookFactory, **mühendis ve teknisyenlere** yönelik teknik eğitim kitapçıklarını
uçtan uca üreten bir içerik fabrikasıdır. Hattın girdisi internetten ve yapay zekâdan gelen
teknik bilgidir; çıktısı **A4, baskıya hazır, profesyonel kalitede PDF**'dir.

Sistem tek bir "yaz" komutu değildir. Hammaddeden basılı dokümana kadar her adımı
izlenebilir, tekrarlanabilir ve denetlenebilir bir üretim akışı sunar:

```
araştırma → kaynak doğrulama → ana hat → bölüm yazımı → teknik denetim
        → görsel üretimi → sayfa tasarımı → PDF derleme → kalite kapısı → arşiv
```

### Ne yapar

- Konu bazlı teknik araştırmayı yönetir, her bilgiyi **kaynağına bağlar**.
- Bölüm metinlerini standart bir şemaya göre üretir (öğrenme hedefi, adım, uyarı, kontrol listesi, sınav).
- Teknik görselleri (akış şeması, blok diyagram, kesit, tablo) üretir ve numaralandırır.
- A4 sayfa tasarımını uygular; içindekiler, şekil/tablo dizini, revizyon tablosu üretir.
- Baskı kalitesinde PDF ve arşiv kopyası (PDF/A) oluşturur.
- Kalite kapılarını otomatik çalıştırır; insan onayı gereken yerleri engeller.

### Ne yapmaz

- Teknik doğruluğu **tek başına** onaylamaz. Mühendis imzası zorunludur.
- Kaynaksız cümle üretmez. Kaynağı olmayan bilgi "doğrulanmamış" olarak işaretlenir.
- Müşteriye ait telifli malzemeyi izinsiz yeniden yayımlamaz.
- Tasarım dosyasını (DOCX/INDD) ana kaynak yapmaz; ana kaynak her zaman yapılandırılmış metindir.

---

## 2. Hedef Kitle ve Çıktı

| Alan | Karar |
|------|-------|
| **Birincil kitle** | Mühendis (tasarım, devreye alma, doğrulama) |
| **İkincil kitle** | Teknisyen (uygulama, bakım, arıza) |
| **Dil** | Türkçe (çok dilli altyapı: TR/EN/RU) |
| **Çıktı** | A4 dikey PDF — baskı ve ekran |
| **Kalite hedefi** | Teknik eğitim dokümanı standardı; 300 dpi görsel, gömülü font |
| **Arşiv** | PDF/A-2b kopyası + kaynak metin (git) |

Mühendis ve teknisyen aynı kitapçıkta farklı derinlikte okur. Bu nedenle her modülde
iki katman bulunur: **"Neden / Nasıl Çalışır"** (mühendis) ve **"Adım Adım Uygula"** (teknisyen).

---

## 3. Temel İlkeler

1. **Tek kaynak, çok çıktı.** İçerik Markdown + YAML olarak tutulur; PDF, HTML, DOCX
   aynı kaynaktan üretilir. Tasarım değişince içeriğe dokunulmaz.
2. **Kaynaksız cümle yok.** Her teknik iddia `references/` içindeki bir kayda bağlanır
   (URL, standart maddesi, datasheet, saha notu).
3. **İnsan onayı kapıdır.** Ana hat, teknik doğruluk ve yayın onayı olmadan hat ilerlemez.
4. **Deterministik derleme.** Aynı kaynak + aynı sürüm = aynı PDF. Rastgelelik yok.
5. **Değişmez kimlik.** Her modülün kalıcı bir ID'si vardır; revizyon kimliği değiştirmez.
6. **Yazar ≠ denetçi.** Metni üreten model ile denetleyen model/insan ayrıdır.
7. **Görünür belirsizlik.** Emin olunmayan bilgi gizlenmez; `confidence` alanıyla işaretlenir.

---

## 4. Mimari

Sistem beş katmandan oluşur. Katmanlar arası tek yönlü bağımlılık vardır: üst katman
alt katmanı bilir, alt katman üst katmanı bilmez.

```
┌──────────────────────────────────────────────────────────────┐
│  5. DENETİM (QA)     şema · terminoloji · atıf · görsel · PDF │
├──────────────────────────────────────────────────────────────┤
│  4. SUNUM            HTML/CSS şablonları · sayfa ustası       │
├──────────────────────────────────────────────────────────────┤
│  3. ÜRETİM           ana hat · yazım · şekil · derleme        │
├──────────────────────────────────────────────────────────────┤
│  2. BİLGİ            kaynak envanteri · doğrulanmış kartlar   │
├──────────────────────────────────────────────────────────────┤
│  1. İÇERİK           kitap tanımı · modüller (Markdown+YAML)  │
└──────────────────────────────────────────────────────────────┘
```

### Veri akışı

```
sources/ ──► library/ ──► books/<kitap>/modules/ ──► render ──► dist/
   │            │                  │                    │         │
   └─ atıf ─────┘                  └─ şema ─────────────┘         └─ PDF
```

- `sources/` **değiştirilmez** (salt okunur kanıt).
- `library/` doğrulanmış, yeniden kullanılabilir bilgi kartlarıdır (ikinci beyin).
- `books/` kitaba özgü, yayına hazır içeriktir.
- `dist/` yalnızca üretilmiş çıktıdır; git'e girmez, arşiv olarak saklanır.

### Üretim hattı — 7 istasyon

| # | İstasyon | Girdi | Çıktı | Kapı | Sorumlu |
|---|----------|-------|-------|------|---------|
| 0 | **Intake** | URL, manuel, standart | `references/kaynak-envanteri.csv` | — | Byte / Nota |
| 1 | **Araştırma** | Envanter | `library/kartlar/*.md` (atıflı) | Otomatik: atıf var mı | Nota |
| 2 | **Ana hat** | Kartlar + hedef kitle | `book.yaml` + modül listesi | **İnsan onayı** | Nota / Şef |
| 3 | **Yazım** | Ana hat | `modules/*.md` (şemaya uygun) | Otomatik: şema | Nota |
| 4 | **Teknik denetim** | Taslak | Düzeltilmiş metin + `qa/reports/` | **Mühendis onayı** | Şef |
| 5 | **Görsel + tasarım** | Metin | SVG/PNG + HTML | Otomatik: çözünürlük | Davinci / Byte |
| 6 | **Derleme + yayın** | Hepsi | `dist/*.pdf` (R n) | **Yayın onayı** | Byte |

---

## 5. Klasör Yapısı ve Görevleri

```
TechnicalBookFactory/
├─ README.md                     ← bu dosya: amaç, mimari, standartlar
├─ .gitignore
├─ pyproject.toml                ← Python paketi + bağımlılıklar
│
├─ books/                        ← KİTAPLAR (yayına hazır içerik)
│  └─ _template/                 ← yeni kitap iskeleti (kopyala → yeniden adlandır)
│     ├─ book.yaml               ← kitap künyesi, revizyon, hedef kitle
│     ├─ modules/                ← bölümler (01-..., 02-...)
│     ├─ figures/                ← kitaba özgü şekiller
│     └─ references/             ← kitabın kaynak envanteri
│
├─ sources/                      ← HAM KANIT (salt okunur)
│  └─ <kitap>/                   ← indirilen PDF, datasheet, saha notu, ekran görüntüsü
│
├─ library/                      ← DOĞRULANMIŞ BİLGİ KARTLARI (yeniden kullanılır)
│  ├─ kartlar/                   ← konu başına tek kart: özet + atıf + güven düzeyi
│  └─ arsiv/                     ← süresi geçmiş / geçersiz kartlar
│
├─ glossary/                     ← ORTAK DİL
│  ├─ terms.yaml                 ← TR/EN/RU terim sözlüğü (zorunlu kullanım)
│  └─ units.yaml                 ← birim, sembol, dönüşüm kuralları
│
├─ templates/                     ← SUNUM KATMANI
│  ├─ print/                     ← A4 baskı: kapak, iç kapak, gövde, arka
│  ├─ styles/                    ← CSS: tipografi, tablo, uyarı kutuları, kod
│  └─ partials/                  ← tekrar eden bloklar (revizyon tablosu, künye)
│
├─ assets/                       ← ORTAK VARLIK
│  ├─ fonts/                     ← Türkçe glif desteği doğrulanmış fontlar
│  ├─ logos/
│  └─ icons/
│
├─ src/technicalbookfactory/     ← MOTOR (Python)
│  ├─ cli.py                     ← komut satırı giriş noktası
│  ├─ schema/                    ← Pydantic modelleri (book, module, source)
│  ├─ intake/                    ← kaynak toplama, hash, envanter
│  ├─ research/                  ← AI araştırma + atıf zorunluluğu
│  ├─ outline/                   ← ana hat üretimi ve doğrulaması
│  ├─ drafting/                  ← bölüm yazımı (şema kontrollü)
│  ├─ figures/                   ← Mermaid/SVG → PNG (300 dpi)
│  ├─ render/                    ← Markdown → HTML → PDF
│  └─ qa/                        ← kalite kapıları
│
├─ scripts/                      ← Windows yardımcı scriptleri (kurulum, build)
├─ docs/                         ← mimari kararlar (ADR), kullanım kılavuzu
│  └─ adr/                       ← "neden bu seçim" kayıtları
├─ tests/                        ← birim + uçtan uca testler
├─ qa/reports/                   ← üretilen kalite raporları (tarih damgalı)
└─ dist/                         ← NİHAİ ÇIKTI: TB-XXX-001_R1_YYYY-MM-DD.pdf
```

### Klasör sorumluluk matrisi

| Klasör | Kim yazar | Kim okur | Git'e girer | Değişebilir mi |
|--------|-----------|----------|-------------|----------------|
| `books/` | Nota, Şef | Motor | Evet | Evet (rev ile) |
| `sources/` | Byte (indirir) | Nota, Motor | Evet (küçükse) | **Hayır** |
| `library/` | Nota | Nota, Motor | Evet | Evet (sürümlü) |
| `glossary/` | Nota + Şef | Motor, QA | Evet | Nadiren |
| `templates/` | Byte | Motor | Evet | Evet |
| `assets/` | Davinci, Byte | Motor | Evet | Evet |
| `src/` | Byte | — | Evet | Evet |
| `docs/` | Byte, Alfred | Herkes | Evet | Evet |
| `qa/reports/` | Motor | Şef | Hayır | Üretilir |
| `dist/` | Motor | Şef, müşteri | **Hayır** | Üretilir |

---

## 6. İçerik Modeli

İçerik iki seviyede tanımlanır: **kitap** ve **modül**. İkisi de YAML ön bilgi (frontmatter)
taşır; şema `src/technicalbookfactory/schema/` içinde zorunlu kılınır.

### Kitap künyesi — `book.yaml`

```yaml
id: TB-MEK-001
baslik: "Endüstriyel Pompa Sistemleri — Devreye Alma ve Bakım"
surum: R1
tarih: 2026-12-01
hedef_kitle: [muhendis, teknisyen]
dil: tr
sayfa_duzeni: A4-dikey
moduller:
  - 00-onsoz
  - 01-pompa-temelleri
  - 02-devreye-alma
onaylar:
  teknik: ""        # mühendis adı + tarih
  yayin: ""         # şef onayı + tarih
revizyonlar:
  - { rev: R0, tarih: 2026-11-15, aciklama: "İlk taslak" }
```

### Modül — `modules/03-pompa-devreye-alma.md`

```markdown
---
id: TB-MEK-001-M03
baslik: "Pompa Devreye Alma"
seviye: teknisyen          # muhendis | teknisyen | ikisi
sure_dk: 45
on_kosullar: ["Motor bağlantısı tamamlanmış olmalı"]
ogrenme_hedefleri:
  - "Emiş hattını hava yönünden kontrol edebilmek"
guvenlik: [tehlike, uyari]  # kullanılan uyarı seviyeleri
kaynaklar: [SRC-012, SRC-018]
onay: { durum: taslak, dogrulayan: "", tarih: "" }
---

## Neden / Nasıl Çalışır      ← mühendis katmanı
## Adım Adım Uygula          ← teknisyen katmanı (numaralı, tek eylem)
## Kontrol Listesi           ← işaretlenebilir
## Sık Yapılan Hatalar
## Sınav                      ← 5 soru, cevap anahtarı ayrı
```

Zorunlu alanlar: `id`, `baslik`, `seviye`, `sure_dk`, `ogrenme_hedefleri`, `kaynaklar`, `onay`.
Kaynağı olmayan modül derlemeye **girmez**.

---

## 7. PDF ve Sayfa Tasarımı Standardı

| Öğe | Standart |
|-----|----------|
| Sayfa | A4 210 × 297 mm, dikey |
| Kenar boşlukları | Üst 22 · Alt 22 · İç (cilt) 25 · Dış 20 mm |
| Gövde yazı | Serif 10,5 pt / satır aralığı 1,5 |
| Başlık | Sans-serif, 3 seviye, numaralı (3.2.1) |
| Kod / komut | Monospace 9 pt, gri zemin, satır numarasız |
| Üst bilgi | Sol: bölüm adı · Sağ: doküman no + rev |
| Alt bilgi | Sayfa x / y · Sol: kitap kodu · Sağ: tarih |
| Şekil / tablo | "Şekil 3.1 — Ad" · "Tablo 3.2 — Ad", dizinde listelenir |
| Uyarı kutuları | **Tehlike** kırmızı · **Uyarı** amber · **Not** mavi · **İpucu** yeşil |
| Prosedür | Numaralı adım bloğu, onay kutusu, tek eylem |
| Revizyon | İç kapakta revizyon tablosu, değişen bölüm işaretli |
| Görseller | ≥ 300 dpi, vektör tercih, Türkçe etiketli |
| Fontlar | Türkçe glif (ı, İ, ş, ğ, ç, ö, ü) test edilmiş, PDF'e gömülü |
| Arşiv | PDF/A-2b kopyası + üst veri (başlık, yazar, anahtar kelime) |

**Tipografi kuralı:** Mühendis metni ile teknisyen metni görsel olarak ayrılır
(farklı zemin tonu veya kenar çubuğu), böylece okuyucu kendi katmanını bulur.

---

## 8. Kalite Kapıları

### Otomatik (her derlemede)

| Kontrol | Kural | Başarısızlık |
|---------|-------|--------------|
| Şema | Zorunlu alanlar dolu | Derleme durur |
| Atıf | Her modülde ≥ 1 kaynak, her iddia etiketli | Uyarı / hata |
| Terim | `glossary/terms.yaml` dışı terim kullanımı | Hata |
| Birim | Sembol ve dönüşüm tutarlılığı | Hata |
| Referans | "Şekil 4.2" gerçekten var mı, çift ID var mı | Hata |
| Görsel | < 300 dpi veya dosya yok | Hata |
| Dil | Cümle uzunluğu, pasif oran, yazım | Uyarı |
| PDF | Font gömme, sayfa boyutu, üst veri | Hata |

### İnsan (atlanamaz)

1. **Ana hat onayı** — kapsam doğru mu?
2. **Teknik doğruluk** — mühendis imzası.
3. **Güvenlik** — uyarı seviyeleri yeterli mi?
4. **Telif** — kaynak kullanım hakkı var mı?
5. **Yayın onayı** — şef.

Raporlar `qa/reports/<tarih>-<kitap>.md` olarak saklanır.

---

## 9. Teknoloji Yığını

### Kurulu ortam (doğrulandı)

| Bileşen | Sürüm | Kullanım |
|---------|-------|----------|
| Windows | 11 | Ana platform |
| Python | 3.14.2 | Motor, şema, derleme |
| Node.js | 22.20.0 | Alternatif önizleme (Chromium), araç zinciri |
| npm | 10.9.3 | Node bağımlılıkları |
| Git | 2.52.0 | Sürüm kontrolü |

### Seçimler

| Katman | Seçim | Gerekçe |
|--------|-------|---------|
| İçerik | Markdown + YAML frontmatter | Git'te okunur, LLM'e uygun, kilitli değil |
| Şema | Pydantic v2 | Zorunlu alanları derleme öncesi yakalar |
| HTML | Jinja2 + markdown-it-py | Şablon kontrolü, hızlı |
| PDF (birincil) | **WeasyPrint** | CSS Paged Media: içindekiler sayfa numarası, üst/alt bilgi, hedef sayfa referansı |
| PDF (alternatif) | Playwright + Chromium | Ekran önizlemesi, CSS uyumluluğu yüksek |
| Şekil | Mermaid CLI + SVG | Metinle sürümlenebilir diyagram |
| Test | pytest | Şema ve derleme testleri |
| CLI | Typer / argparse | Tek komutla hat |

> **Karar kaydı:** PDF motoru seçimi `docs/adr/0001-pdf-motoru.md` içinde gerekçelendirilir.
> Windows'ta WeasyPrint, GTK3/Pango çalışma zamanı ister. Bu nedenle **Playwright + Chromium**
> (bu makinede kurulu) yedek motor olarak hazır tutulur. WeasyPrint, Python 3.14 için
> tekerlek (wheel) sorunu çıkarırsa geçici olarak 3.12/3.13 sanal ortamına düşülür;
> bu durum ADR'ye not edilir.

### Kurulum (hedef)

```powershell
cd C:\Alfredx\Projects\TechnicalBookFactory
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
tbk doctor      # ortamı kontrol eder
```

### Kullanım (hedef komutlar)

```powershell
tbk new   TB-MEK-001 --baslik "Endüstriyel Pompa Sistemleri"
tbk check TB-MEK-001                  # şema + atıf + terim
tbk build TB-MEK-001 --rev R1         # PDF üret
tbk build TB-MEK-001 --preview        # HTML önizleme
```

---

## 10. İsimlendirme ve Sürümleme

| Öğe | Biçim | Örnek |
|-----|-------|-------|
| Kitap kodu | `TB-<ALAN>-<NNN>` | `TB-MEK-001` |
| Modül dosyası | `<sıra>-<slug>.md` | `03-pompa-devreye-alma.md` |
| Modül ID | `<kitap>-M<NN>` | `TB-MEK-001-M03` |
| Kaynak ID | `SRC-<NNN>` | `SRC-012` |
| Şekil | `Şekil <bölüm>.<sıra>` | `Şekil 3.1` |
| Revizyon | `R0` (taslak) → `R1`, `R2`… | `R1` |
| Çıktı dosyası | `<kitap>_<rev>_<tarih>.pdf` | `TB-MEK-001_R1_2026-12-01.pdf` |

Kurallar:
- Modül ID ve dosya adı **asla** değişmez; başlık değişse bile.
- Her yayın `book.yaml` revizyon tablosuna bir satır ekler.
- Taslak (`R0`) dağıtılmaz; yalnızca onaylı revizyonlar `dist/` altına girer.

---

## 11. Yol Haritası

| Sprint | Kapsam | Çıktı |
|--------|--------|-------|
| **0 — İskelet** ✅ | Klasörler, README, şema taslağı, sözlük | Bu yapı |
| **1 — Tek modül** | Şema kodlaması, örnek modül, HTML→PDF hattı | 1 modüllük PDF |
| **2 — Kaynak + QA** | Envanter, atıf zorunluluğu, otomatik kapılar | Raporlu derleme |
| **3 — Tam kitap** | İçindekiler, dizinler, revizyon, kapak | Yayına hazır A4 PDF |
| **4 — Ölçek** | Çok kitap, TR/EN/RU, HTML çıktısı, panel | Fabrika |

---

## 12. Riskler ve Önlemler

| Risk | Etki | Önlem |
|------|------|-------|
| AI halüsinasyonu | Yanlış teknik bilgi | Atıf zorunluluğu + ayrı denetçi + mühendis imzası |
| Kaynak kalitesi (internet) | Güvenilmez içerik | Kaynak puanlama, `confidence` alanı, ikinci kaynak şartı |
| Terminoloji kayması | Tutarsız doküman | Merkezi sözlük + derlemede zorunlu kontrol |
| Python 3.14 uyumsuzluğu | Kurulum gecikmesi | 3.12/3.13 yedek sanal ortam |
| Layout kırılması | Profesyonel olmayan çıktı | Deterministik şablon + görsel QA + örnek sayfa testi |
| Revizyon kaosu | Eski sürümün dağıtılması | Değişmez ID + otomatik revizyon tablosu + arşiv |
| Telif ihlali | Hukuki risk | Kaynak envanteri + lisans alanı + yayın kapısı |

---

## 13. Roller

| Aktör | Sorumluluk |
|-------|------------|
| **Şef** | Kapsam, ana hat onayı, teknik doğruluk, yayın onayı |
| **Alfred** | Şefle mutabakat, görev dağıtımı, kapı takibi |
| **Byte** | Motor, şablon, derleme, testler |
| **Nota** | Araştırma, yazım, çeviri, terminoloji |
| **Davinci** | Teknik şekiller, diyagramlar, CAD→görsel |
| **Atlas** | Üretim takibi, modül durumu, haftalık rapor |

---

## 14. Bu Depo Hakkında

- Konum: `C:\Alfredx\Projects\TechnicalBookFactory`
- Üst depo: `C:\Alfredx` (Obsidian vault + git). Bu klasör ayrı bir git deposu **değildir**;
  üst depo ile senkronize edilir. Bağımsız yayına alınacaksa `git init` ile ayrılır (ADR gerekir).
- `dist/`, `qa/reports/`, `.venv/` sürüm kontrolüne girmez.

---

*Bu README, sistemin anayasasıdır. Mimari bir karar değiştiğinde önce burada güncellenir,
sonra `docs/adr/` altına gerekçe yazılır.*

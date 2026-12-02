# ADR 0001 — PDF Üretim Motoru Seçimi

- **Durum:** Öneri (Sprint 1'de spike ile kesinleşecek)
- **Tarih:** 2026-12-01
- **Karar veren:** Şef + Byte
- **Etkilenen:** `src/technicalbookfactory/render/`, `templates/print/`

## Bağlam

Çıktı, A4 baskıya hazır, profesyonel teknik doküman kalitesinde olmalı. Zorunlu yetenekler:

1. A4 sayfa geometrisi, cilt payı, üst/alt bilgi, sayfa x/y
2. **İçindekiler ve şekil/tablo dizininde gerçek sayfa numaraları** (`target-counter`)
3. Uzun tabloların sayfa arası bölünmesi, başlık tekrarı
4. Türkçe glif desteği ve font gömme
5. PDF üst verisi + PDF/A arşiv kopyası
6. Windows 11'de makul kurulum (GTK/LaTeX bağımlılığı istemiyoruz)

## Değerlendirilen seçenekler

| Seçenek | Artı | Eksi | Karar |
|---------|------|------|-------|
| **WeasyPrint** (HTML/CSS → PDF) | CSS Paged Media tam desteği: `target-counter`, running header, TOC sayfa no; saf Python | Windows'ta GTK3/Pango runtime gerekir; kurulum sürtünmesi | **Birincil (şartlı)** |
| **Playwright + Chromium** | Kurulumu kolay (`playwright install chromium`), CSS uyumu yüksek, Node hazır | `target-counter` yok → TOC için iki geçişli derleme gerekir | **Yedek** |
| **Paged.js + Chromium** | Paged Media polyfill; TOC sayfa no destekli | Ek JS katmanı, hata ayıklama zorluğu | Yedek altında |
| **Typst** | Mükemmel tipografi, tek binary, hızlı, TOC yerleşik | İçerik modeli Markdown değil; LLM/şema ekosistemiyle uyumsuz | Reddedildi |
| **LaTeX (Pandoc)** | En olgun baskı kalitesi | Kurulum ağır (MiKTeX), hata mesajları anlaşılmaz, yavaş | Reddedildi |
| **ReportLab** | Sistem bağımlılığı yok, deterministik | Sayfa düzenini elle kodlamak gerekir; şablon değil program | Reddedildi |

## Karar

**Birincil:** WeasyPrint. İçerik HTML'e dönüştürülür, `templates/styles/print.css`
CSS Paged Media kurallarını taşır. TOC ve dizin sayfa numaraları `target-counter` ile
otomatik üretilir.

**Yedek:** Playwright + Chromium. Aynı HTML, Chromium'un `page.pdf()` çağrısıyla basılır;
TOC sayfa numaraları iki geçişli derleme ile hesaplanır.

Her iki motor da `render/` içinde **tek arayüz** arkasında durur:

```python
class PdfRenderer(Protocol):
    def render(self, html: str, out: Path, meta: DocMeta) -> RenderResult: ...
```

Böylece motor değişimi içerik ve şablonları etkilemez.

## Sonuçlar / riskler

- WeasyPrint kurulumu Windows'ta başarısız olursa (GTK yok / Python 3.14 wheel yok):
  1. Önce `weasyprint --version` ile doğrula,
  2. Python 3.12/3.13 sanal ortamına düş,
  3. Hâlâ sorun varsa yedeğe geç ve bu ADR'yi güncelle.
- Yedek motorda TOC iki geçiş gerektirdiği için derleme süresi artar (~2×).

## Spike kabul kriteri (Sprint 1 sonu)

- 10 sayfalık örnek modül, doğru TOC sayfa numaralarıyla PDF üretir.
- Türkçe karakterler (ı, İ, ş, ğ, ç, ö, ü) bozulmadan görünür.
- Görseller 300 dpi basılır, fontlar gömülüdür.
- Derleme süresi < 30 sn (10 sayfa).

# Test Fixtures

> **UYARI:** Bu klasördeki tüm veriler **kurgusaldır**.
> Gerçek teknik kaynak, gerçek mühendislik verisi, gerçek standart maddesi
> veya gerçek üretici bilgisi **değildir**. Yalnızca şema doğrulama
> testlerinde kullanılır.

Kurallar:

1. Her fixture dosyası ilk satırlarında `TEST FIXTURE` ibaresini taşır.
2. Kimlikler `TB-TST-*`, `SRC-9xx`, `CLM-Mxx-*`, `FIG-Mxx-*` aralığındadır.
3. Sayısal değerler, ölçüler ve prosedür adımları temsilidir; hiçbir
   mühendislik hesabına veya saha uygulamasına kaynak yapılamaz.
4. Yeni fixture eklerken bu kurallara uyulur (`tests/test_fixture_politikasi.py`
   bunu otomatik denetler).

Klasörler:

| Yol | İçerik |
|-----|--------|
| `gecerli/` | Şemaya uyan örnekler |
| `gecerli/modules/` | Modül Markdown dosyaları (frontmatter + gövde) |
| `gecerli/sources/` | Kaynak kartları + temsilî kaynak dosyası |

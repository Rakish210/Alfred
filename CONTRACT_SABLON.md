# CONTRACT ŞABLONU — doldurulacak boş şablon

> Konudan bağımsızdır. `<...>` yer tutucularını doldur; somut proje adı yazma.
> "Yaşayan doküman" DEĞİL; her görevde baştan doldurulan boş şablondur.
> Görev başında Alfred `/opt/data/Alfredx/YONTEM_DEFTERI.md` dosyasını açar.

---

## 0. Proje kimliği ve ortam

- Görev kimliği: `<görev-kısa-adı>`
- MUTLAK kök dizin: `<mutlak-proje-kökü>` (örnek biçim: `/opt/data/Alfredx/Projeler/...`; göreve göre doldurulur)
- Ortam doğrulaması — TEK seferde çalıştır, çıktıyı buraya yapıştır:
  - Python sürümü: `<python --version çıktısı>`
  - Kurulu paketler (tek probe): `<importlib.util.find_spec kontrol çıktısı — paket: sürüm>` 
  - Test komutu: `<test-komutu>`

## 1. YÖNTEM ADIMI (üretimden önce)

- Alfred defteri açar; ilgili sayfa varsa yöntemi BURAYA kopyalar:
  - Konu: `<konu>` · Yöntem/formül: `<formül-veya-kural>` · Kaynak: `<kaynak>`
- Sayfa YOKSA: ajan kaynak/örnek araştırır, yöntemi Şef'e sunar. **Onay olmadan üretime geçilmez.** Onaylanırsa uygulanır ve deftere yeni sayfa yazılır (kaynak: `YONTEM_DEFTERI.md` bölüm 2).

## 2. DÖRT ORTAK KURAL (defterden birebir)

1. **Üretimden önce yöntemi yaz.** Ajan ne yapacağını, neden o yöntemi seçtiğini ve kaynağını yazar; sonra üretime başlar.
2. **Sonucu dış kaynakla doğrula.** Kendi kullandığı yöntemle kendi kendini doğrulamak yetmez; defterdeki yöntemle veya gerçek bir kaynakla karşılaştırır.
3. **Bağımsız değerlendirmeyi Alfred yapar.** İşi yapan ajan kendi işini puanlamaz; değerlendirmeyi Alfred yapar, başka ajan değil.
4. **Kanıtsız iddia yazılmaz.** "Hiç yok / tamam / %100" demek için tam tarama gerekir; yapılmayan kontrol "doğrulanamadı" diye açıkça yazılır. Kanıtsız puan yazılmaz.

## 3. Dosya sahipliği (her path TEK ajan; sahipsiz dosya YASAK)

| Path (mutlak veya köke göre) | Sahip (üreten) | Reviewer (üreten dışı göz) |
|---|---|---|
| `<dosya-yolu-1>` | `<ajan>` | `<ajan>` |
| `<dosya-yolu-2>` | `<ajan>` | `<ajan>` |

> Reviewer sadece ikinci gözdür; bağımsız değerlendirmede karar **Alfred**'dedir (kural 3).
> İki ajan aynı path'i yazamaz; boşluk bırakılmaz.

## 4. Arayüz sözleşmesi (kopya değil, net referans)

- Veri tipleri / alan adları: `<tip-ve-alan-adları>`
- Fonksiyon imzaları: `<imza-1>` · `<imza-2>`
- Endpoint listesi: `<metod + yol>` (giriş noktası `<giriş-endpoint>` dahil)
- Veri şemaları: `<şema-adı → alanlar>`
- Kural: modüller birbirine doğrudan değil **servis katmanı** üzerinden konuşur.

## 5. Veri ve sabitler

- Hardcoded veri **YASAK**; tüm sabitler/şablonlar/kabul aralıkları `<kök>/data/` altında: `<data-dosyaları>`.
- Standart atıflarında yalnızca ad yazılır: `<standart-adı>` — **MADDE NUMARASI YOK**.
- Yöntem etiketi varsa formülle uyumlu olmalı; uyumsuz etiket = hata.

## 6. Test ve kabul kriterleri

- Her üretilen şey için **gerçek komut çıktısı** (çalıştırılmamış sonuç yazılmaz).
- Tüm route/launch smoke testi: giriş noktası `<giriş>` dahil her endpoint.
- Görsel çıktı üreten işlerde dosya açılıp gözle incelenir; PDF sayfa görüntüsü PNG'ye çevrilerek kontrol edilir. Görmeden sunum/UX puanı verilmez.
- Elle/dış kaynakla doğrulama: `<karşılaştırma yöntemi>` (kural 2).
- Kapılar: ≤50 satır/fonksiyon · ≤4 iç içe · DRY · SRP · type hints · Türkçe docstring.
- Doğrulama döngüsü: TEST → KANIT → REVIEW → RAPOR (`test-driven-development`).

## 7. Teslim formatı

- **ÖNCE ürün:** çalışan dosya + gerçek komut çıktısı. **SONRA rapor.**
- Her raporda **"Sınırlar ve Yapılmayanlar"** zorunlu; yapılmayan kontrol "doğrulanamadı".
- Kanıtsız puan yazılmaz; X/10 için doğrudan kanıt gerekir.

## 8. Bağımsız doğrulama ve iz kaydı

- Alfred child çıktısını kendi komutlarıyla yeniden üretir; öz-rapor kanıt değildir.
- Karşılaştırma/ölçüm vault'a kaydedilir: `<vault-kayıt-yolu>`.

## 9. Model seçimi

- Zorluk seviyeleri TEK KAYNAK: `scripts/model_router.py::MODEL_TABLE`. ID'leri kopyalama/uydurma.
- Seçilen ajan: `<ajan>` · zorluk: `<Kolay|Orta|Zor|Çok Zor>` · model/fallback: `<MODEL_TABLE'dan okunur>`.
- Ücretli modele geçiş Şef onayı olmadan **YASAK**.
- "Zor" demek derinlik garantisi değildir; yöntem kartı (bölüm 1) gerekir.

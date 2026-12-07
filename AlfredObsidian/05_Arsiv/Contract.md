---
baslik: "Contract"
olusturma: 2026-12-06
tur: sistem
durum: aktif
etiketler: [sistem/sablon]
---

# SÖZLEŞME ŞABLONU

> Konudan bağımsızdır. `<...>` yer tutucularını doldur; her görevde baştan
> doldurulan boş şablondur, yaşayan doküman değildir.
> Görev başında Alfred `90_Sistem/Yontem-Defteri.md` dosyasını açar.

## 0. Görev kimliği ve ortam

- Görev kimliği: `<görev-kısa-adı>`
- Mutlak kök dizin: `<mutlak-kök>`
- Ortam doğrulaması (tek seferde çalıştır, çıktıyı buraya yapıştır):
  - Python sürümü: `<python --version çıktısı>`
  - Gerekli paketler: `<paket: sürüm>`
  - Test komutu: `<test-komutu>`

## 1. Yöntem adımı (üretimden önce)

- Defterdeki ilgili sayfa:
  - Konu: `<konu>` · Yöntem/formül: `<formül veya kural>` · Kaynak: `<kaynak>`
- Sayfa yoksa: ajan kaynak/örnek araştırır, yöntemi Şef'e sunar.
  **Onay olmadan üretime geçilmez.** Onaylanırsa deftere yeni sayfa yazılır.

## 2. Dört ortak kural (defterden birebir)

1. Üretimden önce yöntemi yaz.
2. Sonucu dış kaynakla doğrula.
3. Bağımsız değerlendirmeyi Alfred yapar.
4. Kanıtsız iddia yazılmaz.

## 3. Dosya sahipliği

| Yol | Sahip (üreten) | İkinci göz |
|---|---|---|
| `<dosya-yolu>` | `<ajan>` | `<ajan>` |

> İki ajan aynı dosyayı yazamaz; sahipsiz dosya bırakılmaz.

## 4. Arayüz sözleşmesi

- Veri tipleri / alan adları: `<tip ve alanlar>`
- Fonksiyon imzaları: `<imza>`
- Giriş noktası / komut: `<komut>`
- Kural: modüller birbirine doğrudan değil, tanımlı arayüz üzerinden bağlanır.

## 5. Veri ve sabitler

- Hardcoded veri yasak; sabitler `<kök>/veri/` veya yapılandırma dosyasında tutulur.
- Standart atıflarında yalnızca ad yazılır; madde numarası uydurulmaz.
- Yöntem etiketi formülle uyumlu olmalı; uyumsuz etiket hatadır.

## 6. Test ve kabul kriterleri

- Her üretim için **gerçek komut çıktısı** alınır; çalıştırılmamış sonuç yazılmaz.
- Görsel çıktı üreten işlerde dosya açılıp gözle incelenir.
- Dış kaynakla doğrulama: `<karşılaştırma yöntemi>`
- Kalite kapıları: ≤50 satır/fonksiyon · ≤4 iç içe · tekrar yok · type hints ·
  Türkçe docstring.
- Döngü: TEST → KANIT → İNCELEME → RAPOR.

## 7. Teslim biçimi

- **Önce ürün:** çalışan dosya + gerçek komut çıktısı. **Sonra rapor.**
- Her raporda "Sınırlar ve Yapılmayanlar" bölümü zorunlu.
- Kanıtsız puan yazılmaz; X/10 için doğrudan kanıt gerekir.

## 8. Bağımsız doğrulama ve kayıt

- Alfred alt ajanın çıktısını kendi komutlarıyla yeniden üretir; öz-rapor kanıt
  değildir.
- Karşılaştırma/ölçüm sonucu kasaya kaydedilir: `<kayıt yolu>`

## 9. Model seçimi

- Modeli OpenCode seçer; görev tanımında model kimliği yazılmaz.
- Ücretli modele geçiş Şef onayı olmadan yapılmaz.

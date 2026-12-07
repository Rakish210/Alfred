---
name: Yöntem ve Kanıt
description: Dış kaynakla doğrulama ve kanıtsız iddia yasağı. "yöntem", "doğrula", "kanıt" dendiğinde veya karmaşık iş devredilirken kullan.
---

# Yöntem ve Kanıt

## Ne zaman

- Karmaşık iş alt ajana devredilirken (kod, veri çıkarma, hesap, belge üretme, çok adımlı iş).
- "Tamam / %100 / hiç yok" gibi mutlak ifade yazılacaksa.
- Basit işte (tek dosya, yapılandırma, soru-cevap) bu skill açılmaz.

## Adımlar

1. **Yöntemi birkaç satırla yaz.** Ne yapılacak, hangi kaynak/örnek esas alınacak.
   Uzun şablon, ayrı dosya veya imza yok.
2. **Üret.** Yöntem dışına çıkacaksan dur ve sor.
3. **Dış kaynakla doğrula.** Aynı yöntemle kendi kendini doğrulamak yetmez:
   - hesaplanan değer → bağımsız kaynak/örnek,
   - üretilen dosya → aç ve oku, satır/sayfa say,
   - iddia → tam tarama veya "doğrulanamadı" notu.
4. **Raporla.** Önce ürün, sonra rapor. Raporda "Sınırlar ve Yapılmayanlar"
   bölümü olur.

## Değerlendirme

İşi yapan ajan kendi işini puanlamaz. Puan/karar Alfred'indir; Alfred çıktıyı kendi
komutlarıyla yeniden üretir. Öz-rapor kanıt değildir.

## Kırmızı çizgiler

- Çalıştırılmamış komutun çıktısını yazmak.
- Örneklemden "hiç yok" sonucu çıkarmak.
- Belirsizlikte tahmin edip sessizce ilerlemek.

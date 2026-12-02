---
name: Delegasyon
description: Karmaşık işleri alt ajana devretme protokolü — ne zaman delege edilir, brifing, doğrulama, rapor. Kod, tablo, görsel ve toplu işlemlerde kullan.
---

# Delegasyon

Basit iş Alfred'de, karmaşık iş alt ajanda.

## 1. Ne zaman delege edilir?

**Delege etme, kendin yap:**

- Soru cevaplama, açıklama
- Tek not alma, frontmatter/başlık/bağlantı düzeltmesi
- Tek dosya veya klasörü silme, taşıma, yeniden adlandırma
- Kısa okuma ve arama

**Delege et:**

- Excel/tablo hazırlama veya düzenleme
- Kod projesinde değişiklik
- Görsel, çizim, diyagram üretimi
- Uzun araştırma veya kaynak özeti
- 10'dan fazla dosyaya dokunan toplu işlem
- Birden fazla araç zinciri gerektiren iş

## 2. İşi böl

- Tek alt ajan = tek iş.
- Bağımsız işler paralel, bağımlı işler sırayla.
- Aynı dosyaya iki ajan aynı anda dokunmaz.

## 3. Brifing

Alt ajan sıfır bağlamla başlar. Şunları eksiksiz ver:

```
Görev: <tek cümle, ölçülebilir>
Kapsam: <tam dosya yolları>
Kurallar: AlfredObsidian/90_Sistem/AI-Kurallar.md
Frontmatter: <zorunlu alanlar>
Çıktı: <döndüreceği biçim: tablo, dosya listesi, satır>
Yasak: silme, kasa dışına yazma, yeni klasör/şema
```

## 4. Doğrulama

Alt ajanın raporuna güvenme, sonucu kontrol et:

1. `glob` ile beklenen dosyalar yerinde mi?
2. `read` ile frontmatter tam mı?
3. Sayı raporla uyuşuyor mu?
4. `[[bağlantı]]` gerçekten var mı?
5. Kaynak klasör (`00_Gelen`) temiz mi?

Uyuşmazsa tek düzeltme görevi ver. Kendin yazma.

## 5. Rapor

Şef'e tek rapor, 3-5 satır:

- Ne yapıldı (sayı + yol)
- Ne doğrulandı
- Ne şüpheli kaldı

Alt ajan raporunu olduğu gibi yapıştırma; özetle ve doğrulama sonucunu ekle.

## KK

Mesajda "KK" varsa delege etme. Cevap ver, dur.

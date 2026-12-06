---
name: Kalite Standartları
description: Veri, dosya ve e-posta işlerinde uydurma veriyi engeller; kaynak önceliği, mutlak iddia disiplini ve teslim öncesi doğrulama kuralları. Veri çıkarma, tablo/Excel üretme, mail gönderme işlerinde kullan.
---

# Kalite Standartları

## Temel kural

**Uydurma yok.** Bulunamayan veri için sayı, fiyat, isim veya test sonucu
üretilmez; "bulunamadı" denir ve Şef'e sorulur.

## İşe başlarken

1. **İstenen dönemi doğrula.** Ay/yıl/yetki alanı istekle aynı mı?
2. **Önce yereli ara.** `C:\Alfred\veri`, `Otomasyon`, kasa; yoksa web.
3. **En basit biçimi kullan.** JSON varsa JSON; PDF ayrıştırmaya gerek yok.
4. **Kapsamı genişletme.** Tek ay istenmişse tüm ayları çıkarma.

## Teslimden önce

- Üretilen dosyayı **aç ve oku**: satır sayısı, sütunlar, örnek değerler.
- Kaynakla karşılaştır: toplam, ilk/son kayıt, boş alan sayısı.
- Mail ise: alıcı listesi, ekler, konu, imza.
- Rakam/çıktı uydurma; gerçek komut çıktısını yapıştır.

## Mutlak iddia disiplini

"Hiç yok / tamam / %100 / sıfır hata" yalnız **tam tarama** ile yazılır
(dosya ağacının tamamı, tüm modüller, tüm kayıtlar). Örnekleme yapıldıysa
"kontrol edilen kümede rastlanmadı" yazılır.

X/10 gibi puanlar doğrudan kanıt ister; HTTP 200 veya testin geçmesi görsel
kalite kanıtı değildir.

## Yöntem doğrulaması

Doğru sayı, doğru yöntem demek değildir. Hesaplama işlerinde formül ailesini,
girdileri ve standardın kapsamını dış kaynakla karşılaştır. Yanlış formüle
takılmış doğru etiket de hatadır.

## Kırmızı bayraklar

- Rastgele/sahte veri üreten kod yazmak.
- İstenenden farklı ay/yıl kullanmak.
- Dosyayı açmadan "tamam" demek.
- Sütunların kayması (açıklamanın birim alanına düşmesi).
- Kapsamı sessizce büyütmek.
- Tanım ile açıklamanın birbirinin kopyası olması.

## Kaynaklar (bu sistem)

| Kaynak | Yer |
|---|---|
| Mekanik birim fiyat | `veri/mekanik-birim-fiyat/` (PDF, JSON, Excel, manifest) |
| Otomasyon kodu | `Otomasyon/mekanik-birim-fiyat/` |
| Mail kuralları | `Mail/KURALLAR.md` |
| AgentMail anahtarı | `C:\Alfred\.env` → `AGENTMAIL_API_KEY` |

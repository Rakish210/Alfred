---
name: Teknik Çeviri
description: Nota'nın TR/EN/RU resmi yazışma, teknik metin ve taranmış belge çevirisi işleri. "çeviri", "mektup", "RFQ", "NCR", "tutanak", "taranmış belge" dendiğinde kullan.
---

# Teknik Çeviri

## Ne zaman

- Nota'ya verilen TR/EN/RU resmi yazışma veya teknik çeviri işlerinde.
- Taranmış Rusça/Kazakça belgeden Word çıktısı istendiğinde.

Hazırlık, betik ve altyapı işleri **Byte**'a; çevirinin kendisi **Nota**'ya aittir.

## Değişmezler

- Her işten önce `AlfredObsidian/90_Sistem/terminoloji.yaml` okunur; terimler ve
  üslup kuralları aynen uygulanır.
- Okunamayan metin uydurulmaz; belirsizlik işaretlenir ve Şef'e sorulur.
- Aynı terimin iki varyantı varsa sessizce seçim yapılmaz.
- İngilizce çıktıda bağımsız Kazakça başlık tekrarlanmaz; Rusça cümle içindeki
  Kazakça özel adlar Latin harfli yazılır.
- Teslim dosyası, istenmişse önce taslak olarak gösterilir; onaysız gönderilmez.

## Akış

1. **Oku.** `Otomasyon/belge/belge_oku.py` ile kaynağı Markdown'a çevir
   (PDF/DOCX/XLSX; taranmışsa OCR). Çıktıyı gözden geçir; satır sayısı düşükse
   OCR'a güvenme, sayfayı görsel olarak incele.
2. **Terimleri uygula.** `terminoloji.yaml` içindeki karşılıkları kullan; yeni
   terim gerekiyorsa Şef'e sor.
3. **Word üret.** `Otomasyon/ceviri/build_translation_docx.py --single-page`
   (varsayılan: yalnız İngilizce tek sayfa). İki sayfa (orijinal + çeviri)
   yalnız Şef isterse, bayraksız çalıştır.
4. **Doğrula.**
   - Sayfa kırılması sayısı beklenenle aynı.
   - Tüm run'larda font `Times New Roman`, renk siyah, gömülü görsel/çerçeve yok.
   - İngilizce sayfada Kiril karakter yok.
   - Metni aç ve baştan sona oku.
5. **Teslim et.** Çıktıyı brifingde verilen **çalışma klasörüne** üret
   (`Ceviri - <ad> - YYYY-MM-DD.docx`). Kasanın içine Nota yazmaz; dosyayı
   gözden geçirdikten sonra Alfred `05_Arsiv`'e taşır.
6. **Öğren.** Şef onaylı her düzeltme için terim önerisi raporda bildirilir;
   `terminoloji.yaml` güncellemesini Alfred yapar. Genel bir kural öğrenildiyse
   bu skill güncellenir.

## Arşiv

- Çeviri çıktıları `05_Arsiv` içinde düz dosya olarak tutulur; alt klasör açılmaz.
- Silme yok. Şef "artık gerekmiyor" dediğinde temizlik **onun onayıyla** yapılır.
- Dosya silinse bile terimler ve kurallar `terminoloji.yaml` içinde kalır.

## Tuzaklar

- OCR Kiril metinde zayıf olabilir; satır sayısı beklenenden azsa görsel
  transkripsiyon yap.
- Sayfa sayısını yalnız XML'deki page-break ile doğrulama; mümkünse PDF'e çevirip
  gerçek sayfa sayısını gör (sunucuda LibreOffice var).
- Renk kontrolünü `document.xml` üzerinde yap; tema renkleri yanıltır.
- Ödül/atif cümlesinde dilbilgisi kalıbını bozma: "is awarded to <name>, a
  student in Grade N \"A\"".

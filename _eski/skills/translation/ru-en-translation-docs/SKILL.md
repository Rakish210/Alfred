---
name: ru-en-translation-docs
description: "Use when translating scanned RU documents into Word."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [translation, docx, russian, ocr]
    related_skills: [docx, quality-standards]
---

# RU→EN translation documents from scans

## When to Use
- Şef, taranmış Rusça/Kazakça belgelerden Word çeviri dosyaları istediğinde.
- Özellikle Грамота/Мадактама takdir belgeleri ve çok sayfalı çeviri teslimleri.

## Standing requirements (Şef)
- İstenirse yürütmeden önce analiz/hazırlık yapıp onay bekle; onaysız teslim dosyası üretme.
- Çıktı adı Translate_RU-EN_<orijinal dosya adı>.docx, klasör /opt/data/Alfredx/Belgeler/.
- Orijinal sayfa istenirse metin Kazakça kelimelerle birebir yazılır; İngilizce sayfa yalnızca Rusça kaynaktan çevrilir, Kazakça metin çeviride tekrar edilmez.
- Tek font Times New Roman, tek renk (siyah); çerçeve/kaşe/logo/kartal/arka plan görseli yok; yalnızca konum ve punto yaklaşık taklit edilir; el yazısı imza → literal <Signature>.
- Varsayılan teslim, yalnızca İngilizce çeviriden oluşan TEK sayfadır; builder'ı `--single-page` ile çalıştır. Orijinal Rusça+Kazakça sayfayı da isteyene kadar ekleme; istenirse varsayılan iki sayfalı mod kullanılır.

## Procedure
1. Arşivi Python `zipfile` ile `/opt/data/cache/scratch` altına çıkar — stdlib yeterli, harici arşiv aracına bağımlı olma.
2. Metin çıkarma: rapidocr kullanma (Kiril'de 0 satır okuyor); vision_analyze ile görsel başına birebir transkripsiyon al, okunamayan kaşe/imzayı yazma, uydurma.
3. /opt/data/Alfredx/scripts/build_translation_docx.py kullan: tek sayfalık teslim için `--single-page` ve spec'in `page2` (İngilizce) blokları; TNR'yı 4 rFonts alanına bağlar. Doğrulama: docx_read --text/--structure, docx_validate, Gotenberg→PDF + PyMuPDF `page_count == 1`, XML page-break 0.
4. Özel isim/initials çapraz kontrolü yap; orijinal sayfada varyantları koru, İngilizcede Şef onaylı normalizasyonu uygula.
5. Terimler: КГУ → Communal State Institution; КГКП → Communal State Treasury Enterprise; ГРАМОТА → Certificate of Merit; НАГРАЖДАЕТСЯ → is awarded to ...; ученик/ученица → student in Grade N "A".
6. Kontroller: İngilizce sayfada Kiril karakter 0, beklenen page_count, tek font, document.xml'de 0 w:color, 0 drawing/pict.
7. Vault değişikliklerini commit + push et; dosyaları MEDIA:/opt/data/Alfredx/Belgeler/... ile teslim et.

## Agent ownership and learning loop
- Hazırlık, betik ve altyapı işlerini **Byte** yapar; çevirinin kendisini her zaman **Nota** yapar (`technical-translation` skill'i, TR/EN/RU teknik çeviri ajanı).
- Nota her işe başlamadan önce `/opt/data/Alfredx/ceviri/terminoloji.yaml` dosyasını okur ve onaylı terim/üşlup kurallarını değiştirmeden uygular.
- Şef bir düzeltmeyi onayladığında Nota iş sonunda yeni terimi/kuralı bu dosyaya ekler, gerekirse `technical-translation` skill'ini günceller; bir sonraki çeviri sıfırdan başlamaz.
- Aynı terimin birden fazla varyantı varsa sessizce seçim yapılmaz, Şef'e sorulur.

## Pitfalls
- İngilizce sayfada bağımsız Kazakça başlıklar tekrar edilmez; Rusça cümlenin içinde geçen Kazakça özel isimler Latin harfli transliterasyonla yazılır, çevrilmez.
- docx_create.py skill script'i hizalama ve eastAsia/cs font bağlama desteklemez; bu iş için özel builder gerekir.
- Sayfa sayısını XML page-break sayısıyla değil, Gotenberg ile PDF'e çevirip PyMuPDF `page_count` üzerinden doğrula; renderer sonucu kesin kanıttır.
- styles.xml'deki tema renkleri önemsiz; renk kontrolünü document.xml üzerinde yap.
- Dilbilgisi kalıbı: is awarded to <name>, a student in Grade N "A"; ödül gerekçesini tek doğal cümlede topla.

# AboutMe / Profil Belgesi

Konum: `/opt/data/Alfredx/aboutme.md` (vault kökü; `Belgeler/` altına taşınmadı — isim ve konum kullanıcı tarafından verildi).

Amaç (kullanıcı beyanı): bu belge "hem kendim için hem de bana mentorluk yapabilcek kişi ya da AI lerin kullanabileceği bir kılavuz" olmalı. Kullanıcı henüz belgenin nasıl kullanılacağına karar vermedi (v1 tasarı; kullanım biçimi sonraki oturumlarda netleşecek).

## Yapı

- Meta satırları: tarih, sürüm (v1), kullanım amacı.
- **Hızlı Özet:** kanıtlı çıkarımlar (soru numarasıyla, örn. S3=15+ yıl deneyim).
- **10 bölüm / 50 soru-cevap:** her soru kalın, cevap altında blockquote içinde, birebir.
- **Alfred'in Tavsiyeleri:** eyleme dönük, her madde kanıt etiketi taşır.
- **Notlar:** eksikler ve mükerrer cevaplar.

## Güncelleme kuralları (kullanıcı tercihleri)

- Cevaplar her zaman birebir korunur (yazım hataları, "YOK", "?" gibi kısa cevaplar dahil); asla normalleştirilmez veya uydurulmaz.
- Bu tür belgelerde kullanıcı öneri/tavsiye ister ("Bana tavsiyelerini yaz") — tavsiye bölümü eklenir, cevaplar buna göre yorumlanmaz.
- Biçim: metin/Markdown (Obsidian'da okunur). Kullanıcı tablo/CSV istemedi ("metin dosyası şimdilik yeterli").
- Yeni bilgi gelince sürüm artar (v1 → v2); eski cevaplar silinmez, yanına eklenir veya "(eski)" işaretlenir. Değişiklik `Wiki/log.md`'ye işlenir ve commit + push yapılır.

## İlgili

- Soru havuzu genişletilebilir; yeni sorular mevcut 10 bölümden birine eklenir, numaralama sürer.
- Mentör/AI kılavuzu niteliği gereği ikinci şahıs kaynaklarından kaçınılır; ya kullanıcının kendi sözleri ya da şeffaf analiz kullanılır.

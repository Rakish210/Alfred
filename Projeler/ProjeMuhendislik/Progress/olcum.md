# Ölçüm Çerçevesi — ProjeMuhendislik

Amaç: model/zorluk/sınır ölçümünü subjektif izlenime değil gerçek komut çıktısına dayandırmak.

**Doldurma kuralı:** her modül bittiğinde bir satır eklenir. Ölçülemeyen alan "ölçülmedi" veya "bilinmiyor" yazılır; tahmin edilmez. `test sayısı/geçen` gerçek pytest çıktısından, `revizyon sayısı` gerçek dosya düzenleme kaydından gelir.

| modül | tarih | model(ler) | zorluk | süre/dakika | api çağrısı | revizyon sayısı | test sayısı/geçen | gözlenen sınır | insan müdahalesi |
|---|---|---|---|---|---|---|---|---|---|
| 1 — Çekirdek psikrometri | 2026-11-24 | tencent/hy4-flash:free (ücretsiz; çalışma ortamı bildirimi) | orta (öznel) | 3,75 (09:17:52 → 09:21:37 UTC, ölçüldü) | bilinmiyor (sayı tutulmadı) | 1 (üretim kodu) / 7 (olcum satırı dahil toplam dosya yazımı) | 22/22 geçti + 13 subtest (oracle var); 20/20 + 2 skip (oracle yok) | RED aşaması FAILED değil collection ERROR verdi (exit 2); ASHRAE katsayıları ezberden üretilemedi, psychrolib kaynak kodu şarttı; 21 Kas senaryosu kayıtlı olmadığı için tam sayısal eşleşme kanıtlanamadı | yok (Şef'in ilk yönlendirmesi dışında) |

## Sınır gözlemleri

**Modül 1 (2026-11-24)**

1. **Test-first biçim farkı:** Uygulama yokken pytest `FAILED` değil `ERROR ... ModuleNotFoundError` üretti (exit 2, `1 error in 0.11s`). Kabul kriterindeki "FAILED" ifadesi gerçek çıktıyla birebir örtüşmedi; eksik özellik kanıtı yine geçerli. Gelecek modüllerde RED çıktısı "error/failed" olarak genelleştirilmeli.
2. **Katsayı hafızası güvenilmez:** Ücretsiz model ASHRAE katsayılarını ezberden yazamadı; PsychroLib 2.5.0 kaynak kodu okunup ağ doğrulaması yapıldı. Oracle olmasaydı yanlış katsayı testleri kendi kendine "geçebilirdi" (referanslar da modelden gelirse döngü kapanmaz). Dış oracle + gerçek komut çıktısı bu turun kritik kaldıracıydı.
3. **Referans hassasiyeti sınırı:** Sabit referanslar 9 ondalık basamakla kaydedildi; bu yüzden toleranslar 1e-8/1e-6. Daha yüksek hassasiyet iddia edilemez; canlı oracle karşılaştırması (13 subtest) bunu tamamladı.
4. **21 Kas bulgusu kısmi doğrulandı:** Senaryo kaydı olmadığı için T_db=35/T_wb=19 seçildi; gerçek fark W = 1.779 g/kg, h = 4.566 kJ/kg. "~1.75 / ~4.46" ile aynı büyüklükte; birebir eşleşme kanıtı yok, iddia edilmiyor.
5. **Yan etki / temizlik:** İlk test çalıştırması `.pytest_cache`, `py_compile` ise `__pycache__` oluşturdu; ikisi de REVIEW sırasında silindi. Teslim ağacında yalnızca 5 hedef dosya kaldı.
6. **Tarama yanlış pozitifleri:** `secret` taraması `gorev_tanimi.md` içindeki "secret sızıntısı" ifadesini, yasaklı veri taraması yine aynı dosyadaki YASAKLAR maddesindeki "İlçe DH/KT/YT" ifadesini yakaladı. İkisi de gerçek sızıntı/üretim değil, kural metnidir; üretim kodunda eşleşme yok.
7. **Bağlam/senaryo riski:** 5 dosya + 2 kaynak akışı tek turda yönetildi. Modül 2-7 aynı turda yapılsaydı referans tabloları ve diff bağlamı sığmayabilir; modüler sınır bu yüzden korunmalı.

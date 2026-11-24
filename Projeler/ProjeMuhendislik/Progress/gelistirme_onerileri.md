# Geliştirme Önerileri — ProjeMuhendislik Stres Testi

Kaynak: bu turun gerçek komut çıktıları ve `Progress/olcum.md` kayıtları.
Her öneri **sorun | kanıt | öneri | öncelik** biçimindedir. Kanıt olarak yalnızca
görülen çıktı/kayıt yazıldı; tahmin yok. Git işlemleri Alfred'indir, bu dosya
commit içermez.

| # | Sorun | Kanıt (gerçek çıktı / kayıt) | Öneri | Öncelik |
|---|---|---|---|---|
| 1 | Dış oracle olmadan katsayılar doğrulanamaz; testler kendi kendine "geçebilir" | `01_psikrometri/KAYNAKLAR.md`: "Ücretsiz model ASHRAE katsayılarını ezberden yazamadı; PsychroLib 2.5.0 kaynak kodu okunup ağ doğrulaması yapıldı. Oracle olmasaydı yanlış katsayı testleri kendi kendine 'geçebilirdi'." Aynı turda düz komut `111 passed, 8 skipped, 20 subtests passed in 0.61s`, oracle'lı `119 passed, 39 subtests passed in 0.59s`. | Her fiziksel formül modülü için en az bir bağımsız oracle testi zorunlu olsun; oracle kurulu değilse `skip` sayısı raporda görünür kalsın, "hepsi geçti" denmesin. Oracle'ı üretim bağımlılığı yapma (yalnızca test). | **Yüksek** |
| 2 | Model ezberi sayısal referans üretmeye güvenilmez | `olcum.md` Modül 4, madde 4: 21 Kas W farkı için "ilk yazılan `1.779291267949862` değeri yanlıştı; gerçek `psikrometri` çağrısı **1.7792906404571736 g/kg** verdi… Yalnızca doğrulanan sayı teste konuldu." | Referans değerler ezberden yazılmasın; gerçek fonksiyon çağrısıyla üretilip komut çıktısından kopyalanmış olduğu test yorumunda belirtilsin. Yuvarlanmış/hatırlanan sayı teste girerse RED yakalanmaz. | **Yüksek** |
| 3 | Child self-report'u tek başına kanıt değil; Alfred düz komutla doğrulamalı | `olcum.md` son satır: "Doğrulama açığı (2026-11-24, Alfred düz komutla yakaladı): Modül 4 import error; sebep PYTHONPATH; conftest.py ile giderildi." Child'ın kendi dizinindeki test çalıştırması kökten düz komutta import hatası veriyordu. | Her child raporundan sonra Alfred, kökten `python3 -m pytest -q moduller/*/test_*.py` ve oracle'lı varyantı **kendisi** çalıştırsın; import/conftest açığı self-report ile kapanmış sayılmasın. | **Yüksek** |
| 4 | Süre ve API çağrısı modül bazında tutulamadı | `olcum.md` M2/M3/M4/M5 satırlarında süre "`ölçülmedi (tur başlangıç zamanı kaydedilmedi)`", API "`bilinmiyor (sayı tutulmadı)`". Yalnızca toplu kayıt var: "Modül 2 + 3 + skill düzeltmesi … toplam süre 10,4 dakika (625 s), API çağrısı 41 (child çalışma kaydı); modül bazında ayrı süre/çağrı tutulmadı." | Her turun başında `date -u` ile başlangıç damgası alınsın, API sayacı tur başında sıfırlanıp tur sonunda kaydedilsin; ölçülemeyen alan "ölçülmedi" yazılsın (bugün olduğu gibi), tahmin edilmesin. | **Orta** |
| 5 | RED aşamasında FAILED değil collection ERROR çıkıyor; kabul kriteri yanıltıcı | `olcum.md` M1/M2/M3/M4: "`irtifa.py` yokken pytest `FAILED` değil `ERROR ... ModuleNotFoundError: No module named 'irtifa'` verdi (exit 2, `1 error during collection`)." Aynı bukan M6/M7 taslağında da tekrar etti. | Kabul kriterlerinde "FAILED" yerine "FAILED veya ERROR (collection)" yazılsın; test-first kanıtı olarak exit kodu ve hata sınıfı birlikte kaydedilsin. (M6'da ayrı RED alınmadı; M7'de iki gerçek RED alındı: `2 failed, 12 passed`.) | **Orta** |
| 6 | EGM grid'i, IAC/güneş açısı ve kişi/ekipman katsayıları eksik; band sayısal üretilemiyor | `rapor.py::BILINMEYENLER` 6 alan, hepsi `"durum": "doğrulanamadı"`; `ornek_girdi()` EGM alanları `None`; `irtifa_satiri` `datum_duzeltmesi_m=null`, `z_bandi_m=null`, `P_bandi_kPa=null`, `durum="veri_yok"`. `--ornek` çıktısında band null olarak görünüyor. | Bu veriler gelmeden sayı üretilmesin (mevcut davranış korunsun); kullanıcıya kaynaklı grid/dosya yükleme yolu ve IAC açı tablosu sürümü ayrı bir modülde tanımlansın. Band `null` iken "geniş band" gibi yanıltıcı etiket kullanılmasın. | **Yüksek** |
| 7 | Arayüzde hesabı kopyalamak drift yaratır; taslak kural tersini diyordu | `gorev_tanimi.md` Modül 6 taslağı: "Tüm hesaplama istemci tarafında Modül 1 mantığıyla aynı sonucu verir." Bu tur direktifi bunu geçersiz kıldı. Yeni `test_arayuz.py::test_istemcide_formul_portu_yok` gerçek dosyada `0.621945`, `5.25577`, `101.325`, `2501.0` vb. sabitlerin bulunmadığını doğruluyor; `11 passed in 0.75s`. | Formül portu yasak kuralını README ve kabul kriterlerine işle; her yeni arayüz/test için "JS'de fiziksel sabit var mı?" taraması otomatik test olsun. Grafiğin ölçeklemesi bile sunum amaçlı ve formülden ayrı tutulsun. | **Yüksek** |
| 8 | Bir sonraki büyük görev tek turda yapılamaz; modüler sınır korunmalı | `olcum.md` Modül 1, madde 7: "5 dosya + 2 kaynak akışı tek turda yönetildi. Modül 2-7 aynı turda yapılsaydı referans tabloları ve diff bağlamı sığmayabilir; modüler sınır bu yüzden korunmalı." Tur ölçümü (M2+3): 625 s / 41 API çağrısı. | Sonraki büyük görevi modül modül böl: her modülün sonunda (a) düz + oracle'lı regresyon, (b) `olcum.md` satırı, (c) `py_compile` ve cache temizliği, (d) Şef onayı. Bir turda en fazla bir modül + entegrasyon; referans tabloları ayrı dosyada tutulsun. | **Orta** |

## Ek gözlemler (öneri değil, sınır kaydı)

- Bu turda M6 testleri kodla birlikte yazıldı; ayrı RED çıktısı alınmadı. M7'de
  ise iki gerçek RED görüldü (`2 failed, 12 passed`): kırık README bağlantısı
  ve eksik "kişi" kelimesi. 5. maddedeki boşluk M6 için geçerli, M7 için
  kısmen kapatıldı.
- `mvp.py --ornek` band alanlarını `null` + `durum=veri_yok` olarak gösterir;
  bu bir hesaplama hatası değil, 6. maddedeki veri eksikliğinin açık ifadesidir.

## Sources

- [`Progress/olcum.md`](./olcum.md)
- [`Progress/gorev_tanimi.md`](./gorev_tanimi.md)
- [Modül 6 — KAYNAKLAR.md](../moduller/06_arayuz/KAYNAKLAR.md)
- [Modül 7 — bilinmeyenler.md](../moduller/07_dokumantasyon/bilinmeyenler.md)

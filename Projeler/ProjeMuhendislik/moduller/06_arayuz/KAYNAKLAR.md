# Modül 6 — Kaynaklar, tek kaynak ilkesi ve doğrulama kanıtı

## 1. Ne yapıldı

- `arayuz.py`: yalnızca **standart kütüphane** (`http.server.ThreadingHTTPServer`,
  `urllib.parse`, `json`, `importlib`) ile küçük bir HTTP sunucusu.
  `GET /` → `index.html`; `POST /api/hesap` → JSON; diğer yollar `404`.
- `index.html`: bağımlılıksız form + sonuç tablosu + **SVG** çubuk grafiği.
  Chart.js/CDN **kullanılmadı**; bu yüzden çevrimdışı çalışır, ağ isteği yok.
- Form alanları: `T_db_C`, `T_wb_C` (zorunlu), `P_kPa` (zorunlu), `z_m`
  (isteğe bağlı). JS, `z_m` doluyken `P_kPa` alanının `required` işaretini
  kaldırır; sunucu yine de en az birini zorunlu kılar.

## 2. Tek kaynak ilkesi (çift kod = drift)

Hesap **yalnızca Python modüllerinde** yapılır:

| İstek | Sunucu çağrısı | Modül |
|---|---|---|
| `P_kPa` verildi | `psi.psikrometrik_durum(T_db, T_wb, P_kPa)` | 01 — `psikrometri.py` |
| `z_m` verildi | `ir.P_ISA_modul1_kPa(z_m)` → `psi.psikrometrik_durum(...)` | 04 → 01 |

`index.html` içinde `0.621945`, `5.25577`, `2.25577`, `101.325`, `2501.0`,
`1.3914993`, `4.1635019`, `9.80665`, `287.05287` sabitlerinden **hiçbiri**
yoktur; `test_arayuz.py::test_istemcide_formul_portu_yok` bunu gerçek dosya
üzerinde tarar. JS yalnızca `fetch` + sunum yapar. Grafik ölçeği, gelen
değerlerin birbirine oranından üretilir; fiziksel formül değildir.

> Not: `Progress/gorev_tanimi.md` içindeki Modül 6 taslağı "tüm hesaplama
> istemci tarafında" diyordu. Bu turdaki Şef direktifi bunu geçersiz kıldı:
> istemcide formül portu yasak. Taslak belge değiştirilmedi; geçerli kural
> bu dosya ve testlerdir.

## 3. P_kPa sözleşmesi

- Varsayılan `P_kPa` **yok**. Ne `P_kPa` ne `z_m` gönderilirse sunucu `400`
  döner: `P_kPa zorunludur (z_m verilmediyse); varsayılan yok`.
- `z_m` gönderilirse basınç Modül 4'ün `P_ISA_modul1_kPa` fonksiyonuyla
  üretilir; yanıtta `P_kPa_uretilen: true` ve `P_kPa_kaynagi: "Modül 4 —
  P_ISA_modul1_kPa(1000 m), ICAO/ISA"` alanları kullanıcıya gösterilir.
- Gerçek ölçüm basıncı varsa doğrudan `P_kPa` girilir; ISA yerine ölçüm kullanılır.

## 4. Bilinmeyenler

`POST /api/hesap` yanıtı Modül 5'in `BILINMEYENLER` listesini aynen taşır
(EGM grid'i, jeopotansiyel↔ortometrik dönüşüm, IAC/güneş açısı, kişi/ekipman
katsayıları, Modül 2/3 band yayılımı, 21 Kas kaydı). Hepsi
`"durum": "doğrulanamadı"`; hiçbiri için sayı üretilmez. Arayüz bunları
açıkça listeler.

## 5. Gerçek doğrulama çıktısı

Komut (proje kökünden):

```
python3 -m pytest -q moduller/06_arayuz/test_arayuz.py
...........                                                              [100%]
11 passed in 0.75s
```

Test yöntemi: `az.sunucu_olustur(port=0)` ile **gerçek** bir soket açılır,
`serve_forever` bir thread'de çalışır, `urllib.request` ile `GET /`,
`POST /api/hesap`, hatalı yol ve bozuk JSON istekleri atılır; fixture sonunda
`shutdown()` + `server_close()` + `join()` yapılır. "Dosya yazıldı" çıktısı
kanıt sayılmadı.

Doğrulanan somut eşitlikler:

- `P_kPa` girdiğinde dönen durum, `psi.psikrometrik_durum(35, 19, P)` ile
  `rel_tol=1e-12` içinde aynı.
- `z_m=1000` girdiğinde dönen `P_kPa`, `ir.P_ISA_modul1_kPa(1000)` ile aynı
  ve kaynak alanı `Modül 4` içeriyor.
- `P_kPa` ve `z_m` yoksa HTTP `400`, gövde `ok: false` ve mesaj `P_kPa zorunludur`.

## 6. Sınırlar

- Arayüz tek oda / tek durum gösterir; Modül 5'in tam rapor zinciri
  `mvp.py --selftest` içinde üretilir. Arayüzden tam rapor isteği yapılmaz.
- Belirsizlik bandı bu uçta gösterilmez (Modül 4 bandı EGM verisi olmadığında
  `null`'dur); bilinmeyenler listesi üzerinden "doğrulanamadı" olarak görünür.
- Sunucu `127.0.0.1` bağlar; üretim dağıtımı (TLS, auth) kapsam dışı.

## Sources

- [stdlib — http.server](https://docs.python.org/3/library/http.server.html)
- [stdlib — urllib.request](https://docs.python.org/3/library/urllib.request.html)
- [Modül 1 — KAYNAKLAR.md](../01_psikrometri/KAYNAKLAR.md)
- [Modül 4 — KAYNAKLAR.md](../04_irtifa_datum/KAYNAKLAR.md)
- [Modül 5 — KAYNAKLAR.md](../05_rapor/KAYNAKLAR.md)

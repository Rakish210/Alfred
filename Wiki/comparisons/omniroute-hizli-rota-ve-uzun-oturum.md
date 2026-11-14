---
title: OmniRoute Hızlı Rota ve Uzun Oturum Benchmark'i
type: comparison
tags: [api, gateway, benchmark, inference, hermes]
updated: 2026-11-14
source: yerel deneme altyapısı (/opt/omniroute-trial, Docker Compose)
release: v3.8.53 (yanıt header'ındaki çalışan sürüm)
---

# OmniRoute Hızlı Rota ve Uzun Oturum Benchmark'i

> 14 Kas 2026 tarihli iki testin sonuçları: **(A)** özel hızlı rota tanımı, **(B)** uzun oturumda direkt sağlayıcı vs OmniRoute. Önceki genel değerlendirme: [[omniroute-degerlendirmesi]].

## A) Hızlı rota tanımı

**Sorun:** Önceki testte `auto`, tek seferde 119 sn'lik yavaş bir Gemini reasoning modeli seçmişti. Çözüm: özel combo (kalıcı rota).

**Tanım:** `hermes-fast` — combo id `6ace6645-fa11-4c13-8a6b-c17d124d8014`, strateji `priority`, 6 hedef:

| # | Hedef model | Sağlayıcı | Kısa çağrı gecikmesi (ölçülen) |
|---|---|---|---|
| 1 | `nvidia/nemotron-3.5-lightning:free` | OpenRouter | ~0.7 sn |
| 2 | `recursive/flint-v1.0:free` | OpenRouter | ~0.9–1.2 sn |
| 3 | `gemini-3-flash-preview` | Gemini | ~1.0–1.3 sn |
| 4 | `baidu/ernie-5.5-flash-preview:free` | OpenRouter | ~1.2 sn |
| 5 | `gemini-3.1-flash-lite` | Gemini | ~1.3 sn |
| 6 | `inclusionai/ling-3.2-flash:free` | OpenRouter | ~2.4 sn |

`gemini-3.8-flash` test edildi ama >25 sn takıldığı için rote **alınmadı**.

**Doğrulama:**
- 3 çağrı ("17*23?") → hepsi doğru `391`; ilk hedef (nemotron lightning) sunmuş, 2.7–3.7 sn.
- **Fallback:** geçici bir combo'da ilk hedefe bozuk model kondu → istek ikinci hedefle (flint) sunuldu. Probe combo'lar silindi, kalıcı combo temiz.
- **Canlı kaçınma:** OpenRouter günlük kotası tükenmesinin ardından `hermes-fast` çağrıları otomatik olarak `gemini-3.1-flash-lite`'a düştü ve yine doğru cevap verdi (`96`, ~2.2–2.8 sn). Bir çağrı 90 sn timeout aldı — fallback gecikme garantisi vermiyor.

**Kullanım:** model alanına `hermes-fast` veya `combo/hermes-fast`. `hermes` anahtarında `allowedCombos: ["combo/*"]` tanılı.

## B) Uzun oturum benchmark'i

**Metod:** Aynı sistem prompt'uyla başlayan iki paralel oturum (direkt / OmniRoute). Her turda ~2,2k token benzeri tekrarlayıcı servis logu + yapılandırma bloğu eklenir; modelden "sadece sayıyı yaz" istenir (`max_tokens=150`). Ölçülen: tur başına istek süresi, prompt/completion token'ları, hata oranı. İki hat da aynı upstream modeli kullanır.

### B1) OpenRouter (`recursive/flint-v1.0:free`) — 12 turdan 7'si tamam

| Hat | n | avg | p50 | p95 | min–max | toplam prompt token |
|---|---|---|---|---|---|---|
| Direkt OpenRouter | 7 | 1404 ms | 825 ms | 2545 ms | 627–3301 | 46.158 |
| OmniRoute | 7 | 1775 ms | 976 ms | 3291 ms | 620–3505 | 46.155 |

- Prompt token'ları tur başına **birebir aynı** (1.664 → 11.510): gateway tokenları değiştirmedi.
- **Kota duvarı:** 8. turda OpenRouter ücretsiz günlük kota tükendi (55/50 istek). Direkt hat anında 429 döndü (47–78 ms); OmniRoute içeriden yeniden dener, **23–33 sn** harcadıktan sonra 429 döndü (model cooldown, `reset_seconds=24`). Kota bitince gateway ek çökmüş gecikme üretiyor.

### B2) Gemini (`gemini-3-flash-preview`) — kotanın yarıya indirdiği oturum

- Direkt: 14 turdan 8'i başarılı; 429 "You exceeded your current quota".
- OmniRoute: 14 turdan 9'u başarılı — direkt ölüyorken 2 tur daha sunabildi, sonra kendi cooldown'una takıldı (`reset_seconds=1800`).
- `gemini-3.7-flash` / `3.8-flash` 10–18 sn civarı yanıt verdi: "flash" adı hızlı demek değilmiş.

### B3) Gemini `3.1-flash-lite` — tam oturum (16 tur, 35,4k token)

| Hat | n | avg | p50 | p95 | min–max | toplam prompt token | toplam completion token |
|---|---|---|---|---|---|---|---|
| Direkt Google AI Studio | 16 | 1410 ms | 663 ms | 3121 ms | 535–8656 | 301.336 | 23 |
| OmniRoute | 16 | 1691 ms | 1690 ms | 2546 ms | 876–2926 | 301.336 | 756 |

- Prompt token'ları her tur birebir aynı → **sıkıştırma uygulanmadı** (bkz. deney).
- OmniRoute ortalama ~280 ms ek gecikme (medyan ~+1,0 sn / ~%155 daha yavaş), ancak p95 daha iyi: daha tutarlı. Direktin 3 büyük SPIKE'i var (max 8,7 sn).
- OmniRoute yanıtları daha fazla reasoning token üretti (756 vs 23) ve bazı çağrılarda `cached_tokens=32.625` raporladı (context cache avantajı).

### Sıkıştırma denemesi (kontrollü)

- `GET /api/settings/compression` → `enabled:false, defaultMode:"off"` (varsayılan kapalı). Önceki testte "tasarruf uzun oturumlarda beklenmeli" denmesinin nedeni buydu: **anahtar kapalıydı**.
- Geçici olarak `enabled:true, defaultMode:"standard"` yapılıp 24,7k karakterlik tekrarlayıcı JSON yüküyle deneme: yanıt header'ı `stacked; source=default` oldu ama `x-omniroute-tokens-in` 9.569'da kaldı (rtk motoru kapalı, yalnızca lite+caveman açık). Bir çağrı 33,5 sn sürdü (sıkıştırma overhead'ı). Ayarlar önceki haline döndürüldü.

## Bulgular

1. **Hızlı rota işe yarıyor** ve quota ölümünde otomatik fallback ile ayakta kalıyor; ancak fallback hedefi de yük altında timeout'a girebiliyor.
2. **Gateway ek gecikmesi:** temiz oturumda avg ~+%20, medyan ~+1 sn; karşılığında daha düzgün p95 ve kaos durumunda otomatik rotasyon.
3. **Token sıkıştırma bu denemede hiç çalışmadı:** global anahtar kapalıydı; açıldığında da token sayısı değişmedi (motorlar bu içerik tipinde tasarruf sağlamadı).
4. **Ücretsiz katman kota duvarı asıl darboğaz:** OpenRouter tek anahtarda 50 istek/gün; 12 turluk oturum bunu tüketiyor. OmniRoute tek anahtarla bunu aşamaz; birden fazla bağlantı/anahtar havuzu gerekir.
5. Gateway sürümü header'da **3.8.53** görünüyor (README 3.8.54 diyor); deneme imajı bir sürüm geride.

## Sonuç ve öneri

- Kısa/orta isteklerde OmniRoute kullanılabilir; ek gecikme ~1 sn civarında, tutarlılık faydası mevcut.
- Uzun oturumlarda somut token tasarrufu **yok**: sıkıştırma kapalıydı ve mevcut motorlar bu içerikte etkisizdi. Fayda iddiası için rtk/caveman agresif açılıp yeniden ölçülmeli.
- Hızlı rota `hermes-fast` olarak alias'a taşınabilir; şu an `omni` alias'i tek modele (`openrouter/recursive/flint-v1.0:free`) bağlı.
- Ücretsiz katmanla uzun oturum stratejisi: çoklu sağlayıcı/anahtar havuzu şart; tek anahtarla kotalar birkaç oturumda tükenir.

## Bağlantılar

- [[omniroute-degerlendirmesi]]
- [[index|Wiki Indexi]]
- [[log|Günlük]]

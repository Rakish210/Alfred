---
title: LiteLLM vs OmniRoute vs Direkt Sağlayıcı Karşılaştırması
type: comparison
tags: [api, gateway, benchmark, inference, litellm, omniroute, hermes]
updated: 2026-11-14
source: VPS deneme altyapısı (/home/deploy/litellm-trial + /opt/omniroute-trial, Docker Compose)
release: LiteLLM 1.109.1 (main-stable) / OmniRoute 3.8.53
---

# LiteLLM vs OmniRoute vs Direkt Sağlayıcı

> 14 Kas 2026 tarihli üç hatlı ölçüm: **LiteLLM** (deneme olarak kuruldu), **OmniRoute** (yedek rota, bkz. [[omniroute-degerlendirmesi]]) ve **direkt sağlayıcı** (Google AI Studio). Aynı yükler, aynı upstream model (Gemini 3.1 flash-lite) üzerinden koşturuldu. Önceki OmniRoute ölçümleri: [[omniroute-hizli-rota-ve-uzun-oturum]].

## Kurulum (kök üretim dokunulmadan)

- Konum: VPS `/home/deploy/litellm-trial` (compose project `litellm-trial`), imaj `ghcr.io/berriai/litellm:main-stable`.
- Ağ: compose `networks.default` → `external: true, name: omniroute-trial_default`; Hermes konteyneri `http://litellm:4000` ile erişiyor. Host portu yalnız loopback (`127.0.0.1:20130`).
- Bellek: `mem_limit: 800m`; ölçülen RSS ~604 MB. Yük altında VPS'te müsait bellek ~367 MB kalıyor — izlemeli.
- Veritabanı/Redis **yok** (konteynerde tek süreç; Router durumu bellekte). Bunun etkileri aşağıda.
- Config (özeti): `gemini-fast` (gemini/gemini-3.1-flash-lite), `openrouter-gemini`, `quota-primary`; `litellm_settings.fallbacks: [{quota-primary: [gemini-fast]}]`; `router_settings: {routing_strategy: simple-shuffle, num_retries: 1, timeout: 60}`.

## Metodoloji

Üç yük, her hatta 5'er tekrar (sıralı: direkt → OpenRouter → OmniRoute → LiteLLM):

| Yük | Prompt token | max_tokens | İçerik |
|---|---|---|---|
| W1 kısa | 14 | 20 | tek soru ("17*23?") |
| W2 orta | 235 | 200 | ~180 kelimelik Türkçe paragraf özetleme |
| W3 uzun | 8.817 | 20 | 120 satırlık tekrarlayıcı servis logu + sayma sorusu |

Doğrulama için ikinci koşu: W2 ×4 ve W3 ×3, hatlar **round-robin** (kota pencerelerinin yol sırasına etkisini azaltmak için).

## Ana matris sonuçları (başarılı çağrılar)

| Yük | Hat | n | avg | p50 | p95 | min–max |
|---|---|---|---|---|---|---|
| W1 | Direkt Gemini | 5 | 4704 ms | 2528 ms | 11096 ms | 646–11981 |
| W1 | OmniRoute | 5 | 1513 ms | 1092 ms | 2671 ms | 587–2779 |
| W1 | LiteLLM | 5 | 945 ms | 765 ms | 1606 ms | 653–1794 |
| W1 | Direkt OpenRouter | 0/5 | — | — | — | 403 (37–327 ms) |
| W2 | Direkt Gemini | 5 | 2421 ms | 1552 ms | 4544 ms | 1200–4946 |
| W2 | OmniRoute | 5 | 2111 ms | 1970 ms | 2413 ms | 1919–2455 |
| W2 | LiteLLM | 5 | 16116 ms | 5453 ms | 54147 ms | 946–65835 |
| W3 | Direkt Gemini | 5 | 6362 ms | 6768 ms | 9771 ms | 931–10141 |
| W3 | OmniRoute | 5 | 2120 ms | 2083 ms | 2386 ms | 1886–2437 |
| W3 | LiteLLM | 5 | 1613 ms | 1468 ms | 2576 ms | 1040–2804 |

## Round-robin doğrulama koşusu

| Yük | Hat | n | Başarılı | Gecikmeler (ms) | Not |
|---|---|---|---|---|---|
| W2 | Direkt | 4 | 4 | 935 / 5736 / 11561 / 72568 | 72,6 sn'lik sıçrama |
| W2 | OmniRoute | 4 | 2 | 3184 / 3725 | **2 çağrı 120 sn istemci timeout'u** |
| W2 | LiteLLM | 4 | 4 | 901 / 3142 / 3878 / 12326 | |
| W3 | Direkt | 3 | 2 | 2868 / 3402 | 1 × HTTP 503 "high demand" |
| W3 | OmniRoute | 3 | 3 | 2541 / 2734 / 5325 | |
| W3 | LiteLLM | 3 | 3 | 4494 / 20393 / 25062 | kendi RPM sınırı kuyruğu |

## Token karşılaştırması

- **Prompt token'ları birebir aynı**: W1 14, W2 235, W3 8.817 — iki ağ geçidimi de tokenleştirmeyi değiştirmedi. OmniRoute header'ı `x-omniroute-compression: off; source=off` diyor (sıkıştırma kapalı, önceki bulguyla uyumlu).
- **Completion farklı**: W2'de direkt 101–111, LiteLLM 95–110, OmniRoute ise **196** (reasoning token baskısı).
- **Küçük max_tokens tuzağı**: W1'de (max_tokens=20) direkt ve LiteLLM `391` döndü; OmniRoute rotası `gemini-3-flash-preview`'a düştü, `finish_reason=length` ile **boş içerik** verdi (reasoning token'ları bütçeyi yuttu). W3'te OmniRoute yine boş döndü (17 token, length).
- **Maliyet header'ları**: OmniRoute `response-cost: 0.0000000000`; LiteLLM `response-cost: 8e-06 USD` + giriş/çıkış ayrıntısı.

## Hata / kota davranışı

| Durum | Direkt | OmniRoute | LiteLLM |
|---|---|---|---|
| OpenRouter haftalık kota bitimi (403, reset 2026-11-16) | anında 403 (37–327 ms) | fallback_attempts 2–4, hata sızmaz; ama ilk iki çağrıda **>120 sn** takılma → timeout | fallback'siz: 403 passthrough (~2,7 sn); fallback'li: ~3,2–3,6 sn'de başarı |
| Sağlayıcı yoğunluk (503) | HTTP 503 döner, retry yok | rotasyonla yutuldu | kendi RPM kuyruğunda yutuldu |
| Yanlış API anahtarı | 401 | — | HTTP 400 "No connected db." (DB'siz kurulum) |

- **LiteLLM'nin kendi RPM sınırı:** `GET /v1/model/info` → `rpm=15, tpm=250000`. Bu değer bizim config'imizde yok; LiteLLM model maliyet haritasındaki varsayılanı otomatik uygular ve istekleri **bellek içi kuyruğa alır** (20–65 sn ek bekleme, hata dönmez). Redis olmadan bu sayaç tek süreçlidir.
- **OmniRoute'un ölü hedef maliyeti:** OpenRouter hedefleri ölüyken her çağrı 2–4 hedefi dener; bunun birikimi istemci timeout'unu (120 sn) aşabiliyor. Round-robin koşuda 4 çağrıdan 2'si timeout, sonraki iki çağrı 3,2–3,7 sn'ye düştü (durum/cooldown etkisi).

## Fallback deneyleri

- `quota-primary` (OpenRouter kotalı) → fallback `gemini-fast`: **2/2 başarılı**, 3558,9 / 3199,7 ms; `x-litellm-attempted-fallbacks: 1`.
- `openrouter-gemini` (fallback tanımsız): 403 passthrough; log'da "no fallback model group was found" uyarısı.
- OmniRoute `combo/hermes-fast`: ana matriste 15/15 başarılı; header'lar `strategy=priority; provider=gemini`, `x-omniroute-model` ilk çağrılarda `gemini-3-flash-preview`, sonra `gemini-3.1-flash-lite`.

## Gözlemcilik (header) karşılaştırması

- **OmniRoute:** `route-class`, `cache`, `compression`, `decision` (strateji/sağlayıcı/gecikme), `fallback-attempts`, `latency-ms`, `model`, `provider`, `response-cost`, `tokens-in/out`, `version`.
- **LiteLLM:** `call-id`, `model-name`, `api-base`, `version`, `response-cost` (+ayrıntı), `key-spend`, `response-duration-ms`, `overhead-duration-ms`, `model-group`, `ratelimit-remaining/limit-*`, `attempted-retries`, `attempted-fallbacks`.
- Her ikisi de routing kararını ve maliyet bilgisini header'larında açığa çıkarıyor; OmniRoute daha operasyonel telemetri, LiteLLM daha ayrıntılı maliyet/overhead ölçümü sunuyor.

## Bulgular

1. **Temiz koşullarda LiteLLM en düşük medyan** (W1 p50 765 ms; direkt 2528, OmniRoute 1092), ancak kendi RPM sınırı uzun kuyruk yaratabiliyor (p95 54 sn).
2. **OmniRoute en tutarlı medyan** (1,1–2,1 sn) ve zengin telemetri, ama ölü birincil hedeflerde iç retry'ler 120 sn'yi aşabiliyor; reasoning model küçük token bütçesini yutunca **boş yanıt** riski var.
3. **Direkt hat** yalnızca çalışırken hızlı; 503/403 gibi ham hataları açıkça döndürüyor, fallback yok; tek başına en büyük sıçrama (72,6 sn).
4. **Token bütünlüğü:** geçitler prompt token'larını değiştirmiyor; ancak OmniRoute model seçimini değiştirebiliyor ve reasoning token üretiyor — çıktı kalitesini ve maliyeti etkiliyor.
5. **Fallback semantiği:** LiteLLM config ile tanımlı, hızlı (~3 sn) ve gözlenebilir; OmniRoute otomatik ama opak ve yavaş; direkt yok.
6. **DB'siz LiteLLM sınırlaması:** spend takibi/sanal anahtar kapalı; hatalı anahtar 400 "No connected db." dönüyor. Düz proxy olarak sorunsuz.
7. **Bellek:** LiteLLM ~604 MB RSS; yük altında konak müsait RAM ~367 MB'a düştü. Yeni hizmet eklemek güvenli değil.

## Öneri

- LiteLLM deneme kurulumu çalışır durumda kalabilir; kök üretim hattı (nous/OpenRouter direkt) değişmedi.
- Gateway kullanılacaksa LiteLLM konfigürasyonu basit ve fallback'leri kanıtlanmış; ancak üretim için Redis + Postgres gerekli (kota/spend takibi, paylaşımlı limits).
- OmniRoute önceki karar gereği **yedek rota** olarak bekletiliyor; bu ölçümler onu birincil yapmıyor.

## Bağlantılar

- [[omniroute-degerlendirmesi]]
- [[omniroute-hizli-rota-ve-uzun-oturum]]
- [[index|Wiki Indexi]]
- [[log|Günlük]]

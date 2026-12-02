---
title: OmniRoute Değerlendirmesi
type: comparison
tags: [api, gateway, open-source, inference, hermes]
updated: 2026-11-14
source: https://github.com/cheaper-inference/OmniRoute
release: v3.8.54
license: MIT
---

# OmniRoute Değerlendirmesi

> Tek OpenAI-uyumlu uç noktada binlerce modele, ücretsiz katmanlara ve otomatik yedeklemeye sahip **AI ağ geçidi (gateway)**. Bu rapor: ne olduğunu, bizim ortamımıza getireceği faydaları ve taşıdığı riskleri ölçekler.
> Kaynak: `cheaper-inference/OmniRoute` (README + docs), 14 Kas 2026.

## Neydi / ne değildi

- **Kökeni:** [[9router]] isimli projenin fork'u + Go projesi `CLIProxyAPI`'nin TypeScript portu. Daha sonra Next.js/React dashboard, Electron masaüstü ve kendi CLI'si eklendi.
- **Konum:** 393 kayıtlı sağlayıcı, 153'ü katalogda ücretsiz katmanlı; 239 chat sağlayıcısı / 1.475 ham model ID'si. Ücretsiz bütçe kataloğunda 465 satır, 34 tekrarlanan havuz.
- **Boyut:** 12.943 commit, 1.073 katkıda bulunan, 87.3k yıldız; %94.8 TypeScript; MIT lisans.
- **Çalışma şekli:** Yerel/kendi sunucunuzda çalışan bir servis (Node 22/24 + Next.js 16 + SQLite). İstemciler `http://localhost:20128/v1` adresine OpenAI formatında istek yollar. Dashboard aynı portta.
- **Konumu benzetmesi:** `hermes proxy` gibi OpenAI uyumlu bir vekil sunucu ancak **yönlendirme + sıkıştırma + ücretsiz katman kataloğu + dashboard** eklenmiş hali.

## Öne çıkan yetenekler

| Yetenek | Detay |
|---|---|
| Sağlayıcı birleşimi | 393 sağlayıcı; önemli lab'lar + CLI/OAuth tabanlı sağlayıcılar (Claude Code, Codex, Copilot, Gemini CLI, Kiro, Antigravity vb.) |
| Yönlendirme | 21 strateji (priority, fill-first, round-robin, p2c, least-used, cost-optimized, LKGP, quota-weighted, expiry-first...). Varsayılan `auto`; `auto/coding`, `auto/cheap`, `auto/subscription` gibi varyantlar |
| Combo zincirleri | Model zincirleri arasında otomatik geçiş; kota dolarsa/fiyat artarsa sonraki sağlıklı hedefe geçer |
| Dayanıklılık | 3 bağımsız katman: sağlayıcı devre kesici (circuit breaker) → anahtar soğuma (cooldown) → model kilidi (lockout) |
| Token sıkıştırma | 12 motor: RTK, Caveman, LLMLingua-2, Headroom, OmniGlyph... İddia: %15–95 tasarruf (RTK+Caveman birleşimi ~%89). Kod/blok/URL/JSON korunur |
| Ücretsiz katman kataloğu | 465 ücretsiz model satırı, kota izleme, "kaçın" işaretli sağlayıcılar. Rakam iki yılda bir denetleniyor, iki yönde değişebilir |
| Görünürlük | Dashboard: usage, kota, maliyet, tasarruf, p95 gecikme; analitik + log |
| Araçlar | CLI (80+ komut), MCP sunucusu (110 araç, stdio/HTTP/SSE), A2A, REST `/v1/*`, webhook, uzaktan CLI |
| Gizlilik | Yerel-first; anahtarlar AES-256-GCM ile saklanıyor, telemetri kapalı, SQLite denetim kaydı |
| İstemci desteği | Claude Code, Codex, Cursor, Cline, **Hermes Agent**, Goose, OpenCode ve 30+ araç |

## Bizim ortamımıza faydası

1. **Sağlayıcı çeşitliliği:** Şu an tek sağlayıcı (`nous/meituan/longcat-2.5:free`) ve `hermes fallback` **boş**. OmniRoute 393 sağlayıcıyı tek uçta toplar — özellikle ücretsiz katmanlar (OpenCode Zen, Z.AI GLM, Qoder, Kilo, Requesty vb.).
2. **Dayanıklılık:** Circuit breaker + key cooldown + model lockout, ücretsiz havuzlarda sık görülen 429'ların etkisini kırar.
3. **Token sıkıştırma:** Hermes tarafında **böyle bir motor yok.** Uzun oturumlarda ve sık tool-çıktısında ciddi maliyet/yanıt süresi tasarrufu vaat ediyor.
4. **Maliyet ve kota görünürlüğü:** Mevcut `cost_tracker.py` state.db'den kaba hesaplıyor; OmniRoute model bazlı gerçek analitik + tahmini maliyet + tasarruf sunar.
5. **Tek noktadan yönetim:** Tüm kodlayıcı araçlar (ve Hermes) tek base URL + tek API anahtarıyla konuşar → config ve anahtar dörlüğü azalır.
6. **Ücretsiz katman keşfi:** "Hangi ücretsiz modele bugün ne kadar kotası var?" sorusunu katalog + dashboard cevaplar; elle takip etmek kalkar.

## Riskler ve eksikler

| Risk | Açıklama |
|---|---|
| Tek bakıcı | Proje büyük ölçüde tek geliştiriciye (Diego Souza) bağlı; 299 branch / 318 tag / haftalık sürüm → governance ve süreklilik riski |
| Ek operasyon yükü | Node 22/24 + Next.js + SQLite; ayrı bir servis, güncelleme/izleme/zorunluluk. VPS'te ek kaynak tüketimi |
| Merkezi kimlik deposu | Sağlayıcı anahtarları tek veritabanında (şifreli). Sızıntıda etki alanı büyür |
| Ücretsiz katman kırılganlığı | Koşullar değişiyor; README'nin kendisi 12 sağlayıcıyı "tos: avoid" diye işaretli. ~1.62B token iddiası "üst sınır", garanti değil |
| Tedarik zinciri | npm postinstall scriptleri `allow-scripts` gerektiriyor; geçmişte CA sabitleme sorunu yaşandı |
| Pazarlama söylemi | "1.62B token/ay" başlığı havuz-tarafsız matematikle oturtulmuş ama ortak/affiliate bağlantıları yoğun |
| Örtüşme | Provider/alias/yedekleme konusunda kısmen mevcut Hermes yetenekleriyle çakışıyor; tek kullanıcılık kurulum için fazla kapasite olabilir |

## Karşılaştırma: OmniRoute vs mevcut Hermes ortamı

| Kapı | OmniRoute | Hermes (bizde) |
|---|---|---|
| Sağlayıcı sayısı | 393 (153 ücretsiz kataloglu) | Nous + OpenRouter aliasları (tek etkin sağlayıcı) |
| Yedeklence | 21 strateji + 3 katmanlı resilience | `fallback` (şu an boş) |
| Token sıkıştırma | 12 motorlu pipeline | Yok |
| Ücretsiz katman katalojağı | Var (kota farkında) | Yok |
| Analitik | Detaylı dashboard | `cost_tracker.py` (kaba) |
| Ek yük | Ayrı servis (Node/Next.js) | Zaten çalışıyor |
| Lisans | MIT, self-host | MIT, self-host |

## Entegrasyon seçenekleri

1. **Deneme (düşük risk, önerilen):** OmniRoute'u Docker ile VPS'te kur (`127.0.0.1:20128`), mevcut Hermes'i buna bağlamadan önce dashboard'ı ve kataloğu incele.
2. **Kademeli:** Hermes'e bir model alias ekle (`base_url` → OmniRoute, API key → OmniRoute anahtarı) ve yalnızca bazı görevler için dene; ana hatların Nous'a kalsın.
3. **Üretim tek başına:** Mevcut `hermes proxy` yeteneklerinin yeterli olduğu kanıtlanırsa OmniRoute'u kurma.

## Sonuç ve öneri

- **İzlemeye/kurulu tutma adayı:** Evet — lisans, mimari ve yerel-first duruş uyumlu; özellikle *token sıkıştırma* ve *ücretsiz katman kataloğu* bizde boşluk bırakıyor.
- **Şimdi tam kurulum:** Önerilmez — ek operasyon yükü ve tek-bakıcı riski var; önce deneme ortamı ve sınırlı kullanım.
- **İzlenecek:** `v3.9.0 LTS` çıkışı, ücretsiz katman kataloğundaki değişimler, güvenlik açığı geçmişi, bakıcı/finansman sürekliliği.
- **Karar ölçütü:** Eğer ücretsiz katmanlarla (her ay 429 sınırına takılmadan) uzun oturumlar konusunda sorun sürerse, OmniRoute bu yükü üstlenebilir.

## Test Sonuclari (14 Kas 2026)

**Kurulum:** `/opt/omniroute-trial` (Docker Compose, yalnizca loopback 20128). Sağlayıcılar: **Gemini** (Google AI Studio) ve **OpenRouter** — ikisi de `active`. HuggingFace anahtarı yerel `.env`'de yok; GitHub Copilot OAuth türünde (dashboard akışı gerekir) için atlandı.

**Ağ:** Hermes konteyneri `omniroute-trial_default` agına bağlandı; `http://omniroute:20128/v1` konteyner icinden **9 ms** health yanıtı veriyor. Hermes alias'i: `model_aliases.omni` (base_url + api_key + model `openrouter/recursive/flint-v1.0:free`).

**Ölçümler** — aynı prompt ("Explain in one sentence why the sky is blue."):

| Hat | Ölçüm biçimi | Sonuçlar | Token |
|---|---|---|---|
| A) Direkt OpenRouter (`recursive/flint-v1.0:free`) | 3 çağrı, uçtan uca | 1173 / 1671 / 1200 ms | 12 / 80 |
| C) OmniRoute üstünden (aynı model) | 3 çağrı, uçtan uca | 793 / 956 / 836 ms | 12 / 80 |
| B) Hermes → OmniRoute (alias) | 3 oturum | Süre 9 / 5 / 6 sn | 3/3 basarılı |
| Referans: Nous/longcat (mevcut hat) | 3 oturum | Süre 9 / 5 / 8 sn | 3/3 basarılı |

**Yorumlar:**
- Kısa isteklerde OmniRoute **ek gecikme yaratmadı** (ölçümlerde direktine göre daha hızlı; kuyruk/yanıt süresi dalgalanması payı var).
- Sıkıştırma tasarrufu kısa prompt'ta **görünmedi** (token'lar birebir aynı); fayda uzun/tool-yoğun oturumlarda beklenmeli.
- Önceki "çalıştı" izlenimi **yanlıştı**: geçersiz model ID'si (`openrouter/meituan/longcat-2.5:free`) hata yanıtını gizlemiş; doğrulama her zaman mesaj içeriğiyle yapılmalı.
- `auto` tek seferde 119 sn'lik yavaş bir Gemini reasoning modeli seçmişti; hızlı rota için açık model veya combo kullanmak gerekiyor.

**Karar:** Altyapı ve bağlantı kanıtlandı. Öneri: alias aktif kalsın; performans kararı uzun oturum ölçümüne bağlı.

**Güncel (14 Kas 2026):** Hızlı rota (`hermes-fast` combo) tanımlandı ve uzun oturum benchmark'i yapıldı — bkz. [[omniroute-hizli-rota-ve-uzun-oturum]]. Özet: gateway ek gecikmesi ~1 sn (medyan), sıkıştırma varsayılan kapalı olduğu için token tasarrufu yok; OpenRouter ücretsiz kota duvarı (50/gün) asıl darboğaz.

## Bağlantılar

- [[index|Wiki Indexi]]
- [[log|Günlük]] — temizlik ve altyapı kararlarının kaydı

---
title: Awesome DeepSeek Integration Analizi
type: comparison
tags: [comparison, deepseek, open-source, api]
updated: 2026-11-14
source: https://github.com/deepseek-ai/awesome-deepseek-integration
license: CC0-1.0
---

# Awesome DeepSeek Integration Analizi

> `deepseek-ai/awesome-deepseek-integration` için salt-okunur derin analiz (14 Kas 2026). Liste; DeepSeek API'sini popüler yazılımlara entegre eden **218 kaydın** küratörlü haritası. Bir proje değil, kaynak haritası olarak okunmalı.

## TL;DR

- **Ölçek:** 39.849 yıldız, 4.332 fork, 626 commit, 234 katılımcı; 20 başlık altında 218 kayıt (97'si uygulamalar). Lisans **CC0-1.0** → liste içeriği serbestçe kullanılabilir.
- **Kalite:** Kayıtların 51'i depo içi `docs/` tanıtım sayfalarına, 95'i harici GitHub'a, 72'si yalnızca web/mağaza/video sayfasına bağlantılı (doğrulanması güç olan %33'lük dilim).
- **Yapısal hatalar:** İki adet aynı "RAG frameworks" başlığı, 3 yinelenen satır (16x Prompt, RuZhi AI Notes, Chatgpt-on-Wechat), 1 kayıtta GitHub *organizasyon* sayfasına bağlantı (ATTPs → `github.com/APRO-com`).
- **Bakım:** 157 açık PR (bekleyen birikinti), 201 açık konu; son 12 ayda commit aktivitesi çok seyrek (Şubat 2026 format düzeltmeleri + 13 Kas 2026'da 2 commit). `CONTRIBUTING`, `CODE_OF_CONDUCT`, `.github/` yok → süreç tamamen manuel.
- **Çeviri gecikmesi:** İngilizce 218 satır; Çince 169 (%78), İspanyolca 153 (%70), Japonca 149 (%68), Geleneksel Çince 184 (%84).
- **Sağlık örneklemi:** 33 dış GitHub reposunun bireysel taramasında 1 arşivlenmiş (CodeGate), 6+ uzun süredir güncellenmeyen ve 2'sinde lisans belirsiz olan proje bulundu.

## 1. Depo profili

| Alan | Değer |
|---|---|
| Açıklama | Integrate the DeepSeek API into popular software |
| Oluşturulma | 2024-01-11 |
| Son push | 2026-11-13 |
| Yıldız / Fork / Watch | 39.849 / 4.332 / 387 (subscribers) |
| Açık konu (PR dahil) | 201 (157'si açik PR) |
| Commit / Katılımcı / PR | 626 / 234 / 566 (toplam) |
| Boyut | ~78 MB (çoğu `docs/` görselleri, 471 dosya) |
| Lisans | CC0-1.0 |
| Topic | `awesome`, `deepseek` |
| Wiki / Pages / Release / Arşiv | kapalı / kapalı / yok / aktif |

## 2. İçerik yapısı

| Bölüm | Kayıt |
|---|---|
| Applications | 97 |
| Browser Extensions | 22 |
| Others | 31 |
| RAG frameworks (iki ayrı başlık, toplam) | 11 |
| AI Agent frameworks | 11 |
| VS Code Extensions | 9 |
| JetBrains Extensions | 6 |
| IM Application Plugins | 6 |
| neovim Extensions | 4 |
| Synthetic data curation / Office Addin / Visual Studio / Native AI Code Editor | 3 each |
| Emacs / Security | 2 each |
| Data AI / FHE / Solana / Discord Bots / Providers | 1 each |

Bağlantı dağılımı: 51 depo-içi `docs/` (48 benzersiz dosya, hepsi geçerli), 95 harici GitHub (93 benzersiz repo), 72 web/mağaza/video.

## 3. Kalite ve bakım bulgaları

- **Yinelenen içerik:** Applications bölümünde `16x Prompt`, `RuZhi AI Notes`, `Chatgpt-on-Wechat` iki kez listelenmiş.
- **Çift başlık:** `### RAG frameworks` iki kez geçiyor (satır 625 ve 678); ilki agent/RAG karışık (agentUniverse, BotSharp, Eino…), ikincisi gerçek RAG (DeepSearcher, KAG, Youtu-GraphRAG). Muhtemelen bölüm adı hatası.
- **Bağlantı hijyeni:** 3 kayıt göreli link (`./docs/...`) kullanıyor; ATTPs organizasyon sayfasına bağlanıyor. ID/ankraj tutarlılığı var ama HTML tablo biçimi otomatik doğrulamayı zorlaştırıyor.
- **Süreç:** PR şablonu, CI, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md` yok. İstekler "add X" tarzı açık PR'lar; 157'si bekliyor. Etiketler standart GitHub seti.
- **Commit ritmi:** Participation verisine göre son ~8 ay neredeyse sıfır commit; 13 Kas 2026'da marka varlık/format düzeltmeleriyle hareketlendi. PR akışı (son #803, 13 Kas) kesilmiyor, yani liste yine de güncelleniyor.

## 4. Örneklem sağlık taraması (33 proje)

Doğrulanan bayraklar (tarih: 14 Kas 2026):

| Proje | Durum | Kanıt |
|---|---|---|
| `stacklok/codegate` | **ARŞİVLENMİŞ** | son push 2025-06-05; "Security" bölümünde yer alıyor |
| `Jeff2Ma/AlfredWorkflow-DeepSeek` | ~21 ay güncelleme yok | 2025-02-16, 19★, MIT |
| `sharmt1411/askanywhere` | ~20 ay + **lisans yok** | 2025-03-26, 33★, license null |
| `guyoung/AIMatrices` | ~20 ay + çok küçük | 2025-03-16, 6★ |
| `OJZen/1chat` | ~17 ay | 2025-06-15, 55★ |
| `bob-robert-ai/bob` | ~15 ay + **lisans yok** | 2025-08-05, 75★, license null |
| `UnknownEnergy/chatgpt-api` ("Chatworm") | ~9 ay | 2026-02-11, 105★ |
| `Portkey-AI/gateway` | ~6 ay + üretim kritikliği | 2026-05-25, 13.377★, MIT |
| `zhayujie/chatgpt-on-wechat` | **yeniden adlandı** | artık `zhayujie/CowAgent` (47.926★, MIT, aktif 13 Kas) |
| `suqicloud/wp-ai-chat` | **taşındı/yeniden adlandı** | artık `wujiit/wp-ai-chat` (139★, GPL-3.0) |
| `Lucassssss/eechat`, `KroMiose/nekro-agent` | NOASSERTION | özel/lisanssız metin, ticari kullanımda dikkat |

Aktif ve popüler (örneklemden): Dify 161k★, Cline 71,6k★, Mem0 68,9k★, LiteLLM 63,2k★, CowAgent 47,9k★, AstrBot 46,9k★, PDFMathTranslate 38,4k★, Continue 36,5k★, smolagents 30,4k★, MaxKB 23,2k★, Operit 9,6k★, DeepSearcher 8,4k★, Eino 13,6k★, BotSharp 3,1k★. Hepsi son 1-3 ayda push almış.

## 5. Zayıf kanıtlı kayıtlar

- **Web/mağaza-only (72 kayıt):** Kod depolamayan ticari ürünler (Cursor, Windsurf, Bob, Nice Prompt, HIX.AI, PopAi, PeterCat, FastGPT web, Relingo, Typral, Trancy vb.). Güncellik ve hesaplanabilir bakım yok; yalnızca ürün iddiası.
- **Video/blog bağlantıları:** GPTLocalost (YouTube), SerpApi (blog yazısı) — kurulum kanıtı değil, tanıtım.
- **Çok küçük repos:** AIMatrices 6★, nlsh 39★, LangBot 62★, askanywhere 33★ — tek kişi/yerel ekip bakımı riski.
- **Arşivlenmiş:** CodeGate (aşağı yukarı bilinen tek arşiv, ancak örneklem dışındakiler için tarama yapılmadı).

## 6. Ortalama "awesome" listeye kıyasla notlar

Standart awesome listelerde bulunan `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, PR şablonu ve otomatik lint burada yok; bunun yerine site içi tanıtım dosyaları (`docs/<Proje>/README.md`) ile her projenin kendi öyküsünü anlattığı hibrit bir yapı var. Bu, içeriği zenginleştiriyor ama bakım yükünü artırıyor.

## 7. Bizim ortam için değerlendirme

- **Gateway/routing:** Listede OpenRouter, LiteLLM, Portkey Gateway, n8n-deepseek node var. OmniRoute denememiz bu listedeki aynı kırışık; test sonuçlarına göre üretimde birincil hat korunur, OmniRoute yedekte bekletilir → ayrıntı: [[omniroute-degerlendirmesi]] ve [[omniroute-hizli-rota-ve-uzun-oturum]].
- **Kod asistanı:** Continue (Apache-2.0, aktif) ve Cline listede; ancak bizim ajans stack'imiz (Claude Code/Codex delegation) farklı katmanda. Eval amaçlı ilgi çekici.
- **Müşteri/gateway dostu istemciler:** Cherry Studio, Chatbox, LobeChat, LibreChat, Coco AI — DeepSeek endpoint'i doğrudan yapılandırılabilir.
- **Gözlem/eval:** Langfuse, Opik, promptfoo, MLflow — model maliyeti/rotta kararlarını ölçmek için uygun adaylar.
- **Mesajlaşma botları:** CowAgent, LangBot, AstrBot, NekroAgent — Telegram/WhatsApp/WeChat rotaları.
- **RAG platformları:** Dify, FastGPT, MaxKB, RAGFlow, DB-GPT, DeepSearcher, KAG.
- **Seçim kuralı:** Önce güncel push (son 6 ay), sonra lisans netliği, en son yıldız/çatallanma; arşivlenmiş ve lisanssız kayıtları (CodeGate, askanywhere, bob) tercih etme.

## 8. Metodoloji ve sınırlar

- Salt okunur analiz: klon/kurulum/indirme yapılmadı.
- Veri: GitHub REST API (depo meta, tree, commit/PR/katılımcı sayıları, 33 dış repo bireysel sorgu) + ham README/çeviri dosyalarının parse edilmesi.
- Sınır: 93 dış repoya 33'ü bireysel tarandı; kalan ~60 repo yalnızca bağlantı tipiyle sınıflandırıldı. Yıldız/aktivite 14 Kas 2026 anlık görüntüsüdür.

## Kaynaklar

- https://github.com/deepseek-ai/awesome-deepseek-integration
- https://raw.githubusercontent.com/deepseek-ai/awesome-deepseek-integration/main/README.md
- Karşılaştırmalar: [[omniroute-degerlendirmesi]], [[omniroute-hizli-rota-ve-uzun-oturum]]

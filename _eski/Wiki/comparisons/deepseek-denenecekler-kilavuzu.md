---
title: DeepSeek Denenecekler Kılavuzu
type: comparison
tags: [deepseek, deneme, gateway, agent, rag, open-source]
updated: 2026-11-14
source: https://github.com/deepseek-ai/awesome-deepseek-integration
license: CC0-1.0
---

# DeepSeek Denenecekler Kılavuzu

> [[awesome-deepseek-integration-analizi]] listesinin eyleme dönük alt kümesi (14 Kas 2026). 218 kayıt arasından yalnızca **canlı ve bizim stack'imize yakın 14 proje**; her biri GitHub REST API ile tek tek doğrulandı (yıldız, son push, arşiv durumu, lisans). Amaç: deneme sırasına konulan dar bir kılavuz, eksiksiz katalog değil.

## Seçim kuralı

- **Canlılık:** son push genel kural olarak son 6 ay içinde; altında kalanlar (Portkey, One API, tokenizer) açıkça işaretlendi.
- **Lisans netliği:** arşivlenmiş ve lisanssız kayıtlar tercih edilmedi; lisansu bulunan istisnalar risk notuyla tabloya alındı.
- **Kategori odağı:** (1) gateway/proxy/yönlendirme, (2) agent framework/CLI istemcileri, (3) bağlam/bellek/RAG ve token aracları.
- **Kapsam dışı:** tarayıcı eklentileri ve UI istemcileri (Cherry Studio, Chatbox, LobeChat, LibreChat, Coco AI, Operit vb.) — çok güçlü gerekçe olmadıkça dahil edilmedi; saha istemcisi denemesi ayrı tutulur.

## 1) Gateway / proxy / yönlendirme

| # | Proje | Yıldız | Son push | Lisans | Neden denemeli? |
|---|---|---|---|---|---|
| 1 | [LiteLLM](https://github.com/BerriAI/litellm) | 63,2k★ | 14 Kas 2026 | MIT (`enterprise/` dizini ayrı) | OpenAI formatında 100+ sağlayıcıda proxy + maliyet/rota takibi. Mevcut OmniRoute denemesine en yakın açık kaynak alternatifi; [[omniroute-degerlendirmesi]] ölçümleriyle aynı metode karşılaştırılabilir. |
| 2 | [Portkey AI Gateway](https://github.com/Portkey-AI/gateway) | 13,4k★ | 25 May 2026 | MIT | Rust çekirdekli hızlı gateway, 50+ guardrail, görünürlük panosu. Son push ~6 ay önce: kurulum öncesi sürüm/bakım durumu teyit edilmeli. |
| 3 | [One API](https://github.com/songquanpeng/one-api) | 37,4k★ | 9 Oca 2026 | MIT | Çok kanallı rota, kota ve yönetim panosu; token harcama görünürlüğü iyi. Son push ~10 ay önce, issue akışı yavaş: yedek gateway adayı olabilir. |

## 2) Agent framework / CLI istemcileri

| # | Proje | Yıldız | Son push | Lisans | Neden denemeli? |
|---|---|---|---|---|---|
| 4 | [smolagents](https://github.com/huggingface/smolagents) | 30,4k★ | 10 Kas 2026 | Apache-2.0 | Kod yazarak araç çağıran minimal agent kütüphanesi; DeepSeek-R1 öncelikli destek. Ajans delegasyon stack'imize (Claude Code/Codex) en uygun Python tarafı. |
| 5 | [Cline](https://github.com/cline/cline) | 71,6k★ | 13 Kas 2026 | Apache-2.0 | Autonomous coding agent: SDK + IDE + CLI. En büyük topluluğa sahip; eval/karşılaştırma adayı. |
| 6 | [Continue](https://github.com/continuedev/continue) | 36,5k★ | 13 Kas 2026 | Apache-2.0 | IDE içi otomatik kod agent'ı; yapılandırılabilir model/otorite desteği. Cline ile ikinci opinion. |
| 7 | [DB-GPT](https://github.com/eosphoros-ai/DB-GPT) | 20,3k★ | 13 Kas 2026 | MIT | AWEL agentic workflow + RAG veri uygulamaları; Text2SQL/veri botu senaryoları için. |
| 8 | [BotSharp](https://github.com/SciSharp/BotSharp) | 3,1k★ | 13 Kas 2026 | Apache-2.0 | .NET multi-agent framework; yerleşik bilgi tabanı + oturum yönetimi. Stack'imiz Python ağırlıklı olduğundan referans niteliği; ancak kendi kendine yeten KB özelliği not edilmeye değer. |

## 3) Bağlam / bellek / RAG ve token aracları

| # | Proje | Yıldız | Son push | Lisans | Neden denemeli? |
|---|---|---|---|---|---|
| 9 | [Mem0](https://github.com/mem0ai/mem0) | 68,9k★ | 6 Kas 2026 | Apache-2.0 | Agent'lar için kalıcı bellek katmanı ("context that persists"). Hermes oturum/kişiselleştirme ve uzun oturum sıkışması sorununa doğrudan denenebilir. |
| 10 | [RAGFlow](https://github.com/infiniflow/ragflow) | 94,1k★ | 13 Kas 2026 | Apache-2.0 | Derin doküman anlayışlı RAG motoru; vault/doküman QA pilotu için en güçlü aday. |
| 11 | [MaxKB](https://github.com/1Panel-dev/MaxKB) | 23,2k★ | 14 Kas 2026 | GPL-3.0 | Hazır RAG chatbot/platform; hızlı demo kurulumu. GPL copyleft koşulu kurumsal kullanımda dikkat. |
| 12 | [DeepSearcher](https://github.com/zilliztech/deep-searcher) | 8,4k★ | 22 Eyl 2026 | Apache-2.0 | Özel veri üzerinde derin araştırma ve rapor üretimi; Zilliz destekli. |
| 13 | [Dify](https://github.com/langgenius/dify) | 161,1k★ | 14 Kas 2026 | Özel (Apache 2.0 türevi; çok-kiracı kullanım kısıtlı) | Agentic workflow + RAG platformu; lisans koşulları (multi-tenant/LOGO) kurumsal kullanımda mutlaka okunmalı. |
| 14 | [deepseek-tokenizer](https://github.com/AndersonBY/deepseek-tokenizer) | 57★ | 28 Haz 2026 | **YOK** | Hafif, bağımlılıksız token sayımı. Küçük ve lisanssız: yalnızca referans/ticari dışı kullanım; tiktoken/tokenizer kütüphanelerine göre bakım riski yüksek. |

## Önerilen deney sırası

1. **LiteLLM** — gateway ihtiyacı en acil; OmniRoute trial'daki ölçüm metodolojisiyle (gecikme, token birebirliği, fallback) aynı prompt setini koş.
2. **Mem0** — Hermes bellek/kişiselleştirme prototipi; uzun oturum maliyetini [[omniroute-hizli-rota-ve-uzun-oturum]] verisiyle karşılaştır.
3. **smolagents** — Python agent prototipi; küçük bir görevde Claude Code/Codex delegasyonuyla görev tamamlama karşılaştırması.
4. **RAGFlow veya MaxKB** — vault/doküman QA pilotu; ikisi alternatif, Apache vs GPL farkına göre seçim.
5. **Cline + Continue** — IDE tarafında ikinci opinion eval'i.
6. **Portkey / One API** — yedek gateway adayı; önce son sürüm ve bakım hızı teyidi.

## Elde çıkarılanlar (kısa not)

- Liste kaynağı CC0 ve bakım yükü yüksek (157 açık PR); bu yüzden seçim, depo-seviye canlılık doğrulamasıyla yapıldı — detay: [[awesome-deepseek-integration-analizi]].
- **Elde çıkarılan eski kayıtlar:** n8n-nodes-deepseek (son push Mar 2025, ~20 ay), KAG (Oca 2026, ~9,5 ay), Youtu-GraphRAG (Şub 2026, ~9 ay), HuixiangDou (Kas 2025, ~12 ay).
- **Kapsam dışı bırakılan ama aktif:** Autoflow (GraphRAG alternatifi; 3k★ ve TiDB bağımlılığı), FastGPT (Dify/MaxKB ile örtüşür, lisans NOASSERTION), Operit (mobil UI projesi).
- OpenRouter listede ancak ticari web servis; self-host gateway denemesi sayılmaz (birincil hattımız zaten oradan geçiyor).

## Kaynaklar

- https://github.com/deepseek-ai/awesome-deepseek-integration
- İlgili: [[awesome-deepseek-integration-analizi]], [[omniroute-degerlendirmesi]], [[omniroute-hizli-rota-ve-uzun-oturum]]

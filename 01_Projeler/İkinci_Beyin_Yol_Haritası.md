# İkinci Beyin & Asistan Sistemi — Yol Haritası

## Vizyon
Alfred, bilgisayar kapalıyken bile çalışan, Telegram üzerinden erişilebilen, teknik görevleri uzman ajanlara delege eden, görev zorluğuna göre model seçimi yapan otonom bir asistan olacak. İkinci beyin (Obsidian vault) git ile senkronize kalacak.

## Mevcut Durum (Tamamlanan)
- ✅ Obsidian vault `C:\Alfredx` → GitHub `Rakish210/Alfredx` (private, main branch)
- ✅ AgentMail: `alfred81300@agentmail.to` (verified)
- ✅ Hermes zoom 1.0
- ✅ User profile kaydedildi (Makina Müh. / EEM, Office/AutoCAD/VS)
- ✅ mekanik-hesap revizyonları (type hints, CI/CD, pre-commit, vb.)

## Fazlar

### Faz 1 — Telegram İletişimi (ŞİMDİ)
**Hedef:** Telegram üzerinden Alfred ile haberleşme.
**Senin yapacağın:**
1. Telegram'da @BotFather ile yeni bot oluştur → token al
2. Token'ı bana ver (chat üzerinden değil, .env'e yazacağım)
**Benim yapacağım:**
- `hermes config set` ile Telegram gateway yapılandırması
- Bot token'ı `.env`'e yazma
- Gateway başlatma ve test

### Faz 2 — Sunucu Kurulumu (SERVER ALINDIĞINDA)
**Hedef:** Hermes'i 7/24 çalışan bir sunucuda çalıştırmak.
**Senin yapacağın:**
1. Sunucu kirala (VPS: DigitalOcean/Hetzner/Contabo, ~5$/ay)
2. SSH erişimi sağla (IP + kullanıcı adı)
**Benim yapacağım:**
- SSH ile bağlanıp Hermes kurulumu
- systemd service olarak sürekli çalıştırma
- Git sync cron job
- Telegram gateway'i sunucuda başlatma
- Vault sync otomasyonu

### Faz 3 — Uzman Ajan Sistemi
**Hedef:** Teknik görevleri uzman ajanlara delege etme.
**Benim yapacağım:**
- Claude Code, Codex, OpenCode ajan profilleri yapılandırma
- Her ajan için skill dosyaları (rol tanımı, uzmanlık alanı)
- Delegasyon kuralları (hangi görev hangi ajana)
- Ajanlar arası koordinasyon (multi-agent)

### Faz 4 — Otomatik Model Seçimi
**Hedef:** Görev zorluğuna göre model seçimi.
**Benim yapacağım:**
- config.yaml'da model routing kuralları
- Hafif görevler → ucuz model (Haiku, DeepSeek)
- Orta görevler → orta model (Sonnet, GPT-4o)
- Zor görevler → güçlü model (Opus, o3)
- Maliyet takibi

### Faz 5 — İkinci Beyin Entegrasyonu
**Hedef:** Obsidian vault ile tam entegrasyon.
**Benim yapacağım:**
- Vault note-taking skill'i
- Otomatik not oluşturma/düzenleme
- PARA yapısına uygun dosya yönetimi
- Git sync otomasyonu (cron)

## Ek Öneriler (Senin Listenden Dışında)

### A. Sesli İletişim
- Telegram'da sesli mesaj gönderme/alma
- STT (Whisper) + TTS (Edge/ElevenLabs)
- "Alfred, şu notu kaydet" şeklinde sesli komutlar

### B. Zamanlanmış Görevler (Cron)
- Her sabah günlük özet (mail + takvim + görevler)
- Haftalık review (weekly-review-planning skill)
- Periyodik vault sağlık kontrolü

### C. Webhook Tetikleyiciler
- AgentMail gelen mail → Alfred'e bildirim
- GitHub push → vault sync tetikleme
- Cron job'lar ile periyodik kontroller

### D. Maliyet Takibi
- Model kullanım maliyeti dashboard'u
- Günlük/haftalık/aylık harcama raporu
- Bütçe alarmı

### E. Yedekleme & Kurtarma
- Vault otomatik yedekleme (cron)
- Hermes config yedekleme
- Disaster recovery planı

### F. Güvenlik
- Secret redaction (zaten var)
- Onay modları (tehlikeli işlemler için)
- API key rotation
- Firewall (sunucuda)

### G. Çoklu Platform
- Telegram (birincil)
- Discord/Slack (ekip için)
- Email (zaten var, AgentMail)

### H. RAG / Bilgi Tabanı
- Obsidian vault'tan semantic search
- "Şu konuda ne biliyorum?" soruları
- LLM Wiki skill'i ile interlinked KB

## Şimdi Ne Yapmalıyız?

Öncelik sırası:
1. **Telegram bot token** al (sen yapacaksın) → bana ver
2. Telegram gateway yapılandırması (ben yapacağım)
3. Sunucu alındığında Faz 2'ye geç

Hazırsan Telegram bot token'ı oluştur ve bana ver.
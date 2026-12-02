# VPS_CONFIG.md — Hermes Agent VPS Kurulum Detayları

> Bu dosya, VPS üzerinde çalışan Hermes Agent'ın tam konfigürasyonunu belgelemek için oluşturulmuştur. Masaüstü ve VPS tarafında **aynı Alfred kimliği** ile devam etmek amacıyla git ile senkronize edilir.

---

## 📋 Özet

| Bileşen | Durum | Detay |
|---------|-------|-------|
| VPS Sağlayıcı | ✅ Aktif | Hostinger, Frankfurt |
| Docker Container | ✅ Çalışıyor | `hermes-agent-qnsg-hermes-agent-1` |
| Reverse Proxy | ✅ Çalışıyor | Traefik |
| Hermes Agent | ✅ Kuruldu | ghcr.io/hostinger/hvps-hermes-agent:latest |
| Model | ✅ Ayarlı | `reflection/beam-1.0-501b-a23b:free` |
| Provider | ✅ Ayarlı | `nous` (Nous Portal OAuth) |
| Auth | ✅ Tamamlandı | `/opt/data/auth.json` |
| AgentMail | ✅ Entegre | `email.api_key` kaydedildi |
| Gateway | ✅ Running | Port 4860 |

---

## 🔧 Kurulum Adımları (Tekrar Kurulum İçin)

### 1. VPS Temel Kurulum
```bash
# SSH ile bağlan
ssh -i C:\Users\karac\.ssh\hermes_vps root@187.126.116.113

# Docker container'ları kontrol et
docker ps
```

### 2. Hermes Agent Container İçine Giriş
```bash
docker exec -it hermes-agent-qnsg-hermes-agent-1 bash
```

### 3. Model Ayarla (Free Tier)
```bash
hermes config set model.default reflection/beam-1.0-501b-a23b:free
```

### 4. Nous Portal OAuth Girişi
```bash
hermes setup
# Seçenek: Quick Setup (Nous Portal) → Free tier seç
# Browser açılmazsa: https://portal.nousresearch.com/manage-subscription?user_code=XXXX-XXXX
# Kod gir, Free tier seç, onayla
```

### 5. AgentMail API Key Ekle
```bash
hermes config set email.api_key am_us_inbox_773c...cd901
```

### 6. Gateway Yeniden Başlat
```bash
hermes gateway restart
```

---

## 📁 Konfigürasyon Dosyaları (Container İçinde)

| Dosya | Yol | Açıklama |
|-------|-----|----------|
| Config | `/opt/data/config.yaml` | Model, provider, terminal backend ayarları |
| Auth | `/opt/data/auth.json` | Nous Portal OAuth tokenları |
| Environment | `/opt/data/.env` | API key'ler (email.api_key vb.) |

### config.yaml Örnek İçerik
```yaml
model:
  default: "reflection/beam-1.0-501b-a23b:free"
  provider: "nous"
terminal:
  backend: "docker"
email:
  api_key: "am_us_inbox_773c...cd901"
```

---

## 🔑 Kimlik Doğrulama & Erişim

### SSH Key (Masaüstü)
- **Private Key**: `C:\Users\karac\.ssh\hermes_vps`
- **Public Key**: Sunucuda `~/.ssh/authorized_keys` eklendi

### Nous Portal
- **Hesap**: Free tier (OAuth ile giriş)
- **Model Erişimi**: 300+ model, free tier sınırları içinde
- **Tool Gateway**: Web search, image gen, TTS, browser automation

### AgentMail
- **Inbox**: `krc_info@agentmail.to`
- **API Key**: `am_us_inbox_773c...cd901` (`.env` içinde)
- **Kullanım**: E-posta gönderimi/alma, bildirimler

---

## 🔄 Senkronizasyon Protokolü

### Masaüstü → VPS (Push)
```bash
cd /c/Alfredx
git add .
git commit -m "VPS config update: <açıklama>"
git push origin main
```

### VPS → Masaüstü (Pull)
```bash
# VPS'te (container içinde veya host'ta vault klonluysa)
cd /path/to/Alfredx
git pull origin main
```

### Otomatik Sync (Önerilen)
- Masaüstünde: Her değişiklikte `git commit + push`
- VPS'te: Cron job ile her 15 dk'da bir `git pull` (opsiyonel)

---

## 🆘 Sorun Giderme

### SSH Bağlanmıyorsa
```bash
# Key izinleri
chmod 600 ~/.ssh/hermes_vps
chmod 700 ~/.ssh

# Sunucuda authorized_keys kontrolü
cat ~/.ssh/authorized_keys
# Key yoksa ekle:
echo "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIE/MIJe5t+a1fZ0PenkFkRW2J1eZeiKsefJEIXWs66cC hermes-agent" >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
service ssh restart
```

### Hermes Agent Yanıt Vermiyorsa
```bash
# Container logları
docker logs hermes-agent-qnsg-hermes-agent-1

# Gateway durumu
docker exec -it hermes-agent-qnsg-hermes-agent-1 hermes gateway status

# Config kontrol
docker exec -it hermes-agent-qnsg-hermes-agent-1 hermes config check
```

### Model/Provider Hatası
```bash
# Config'te model/provider doğru mu?
hermes config get model.default
hermes config get model.provider

# Auth durumu
cat /opt/data/auth.json
```

---

## 📌 Notlar

- **Free Tier Sınırları**: Rate limitli, $0 kredi, sadece free modeller
- **Upgrade**: Hostinger panelinden KVM 2'ye (8GB RAM, 100GB NVMe) geçiş ~10 dk
- **Yedek**: `C:\Alfredx-Backup` klasöründe tarihli yedekler var
- **Identity**: Alfred kimliği masaüstü ve VPS'te **aynı** — bu vault kaynağıdır

---

Son Güncelleme: 2026-10-26  
Hazırlayan: Alfred (şef onayıyla)
---

## SSH & Güvenlik (VPS) — özet (kaynak: Belgeler/vps_baglanti_bilgileri.txt, 2026-10-28)

- **VPS IP:** 187.126.16.113 | **Hostname:** srv2097541 | **OS:** Ubuntu 24.04
- **SSH port:** 22 (2222 Hostinger cloud firewall engelledi, port 22'ye geri dönüldü)
- **Kullanıcı:** deploy | **Auth:** key-based | **Key:** /opt/data/.ssh/id_ed25519 (konteyner)
- **Bağlantı:** `ssh -p 22 -i /opt/data/.ssh/id_ed25519 deploy@187.126.16.113`
- **Sudo:** passwordless (NOPASSWD)
- **Root SSH:** kapalı (PermitRootLogin no) | **Password auth:** kapalı
- **Firewall (ufw):** aktif — açık: 80, 443, 22; kapalı: 2222
- **Fail2ban:** aktif (SSH jail, port 22, maxretry=5, bantime=3600s)
- **Otomatik güncellemeler:** unattended-upgrades aktif
- **Yedek erişim:** Hostinger web konsolu (root)
- **Yedek dosyalar:** /etc/ssh/sshd_config.bak, /etc/ssh/sshd_config.portbackup
- **Public key:** `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAILZdnztQxUaFI6Mk8IAee3eorJtUDrcD8fiSLw7glI24 hermes@container`
- **Not:** SSH 2222 denendi ama Hostinger cloud firewall engelledi; root şifresi Hostinger panelinden sıfırlandı; root SSH kapalı.

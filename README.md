# 📨 İkinci Beyin — C:\Alfredx (AgentMail)

Bu klasör, **şefin (Alfred) ikinci beyni** ve **Obsidian vault**'udur.
Notlar, ayarlar ve kurallar burada saklanır; **AgentMail** ile dış dünyayla
iletişim kurar.

---

## 📫 E-posta (AgentMail) — Yapı

| Alan | Değer |
|------|-------|
| Poşanın adresi | `krc_info@agentmail.to` |
| Organizasyon ID | `57fe86e1-5dd5-49da-8aa3-9eeeaedab07f` |
| İstek türü | API tabanlı (dış dünyayla iletişim/denetim) |
| Gönderim kapasitesi | Ücretli kategorye geçilmeden (varsayılan) sınırlandırılmış |

### Nasıl çalışır?
- Bu klasör (`C:\Alfredx`) **Obsidian vault**'udur.
- `Wiki/` klasörü LLM Wiki yapısını (raw/, entities/, concepts/, comparisons/, queries/, _archive/) içerir.
- `agents_list.md` aktif ajanların listesidir.
- `scripts/` klasörü Python script'leri içerir (git sync ile yedeklenir).
- `Avatar/` klasörü resim/avatar dosyalarını içerir.
- AgentMail, bu sv'den gelen e-posta taleplerini kabul eder; istenirse veri
  akışlarını dış paylaşıma yoneltebilir.

---

## 🖥️ VPS — Hermes Agent (Hostinger, Frankfurt)

| Alan | Değer |
|------|-------|
| Sağlayıcı | Hostinger VPS (KVM 1 → KVM 2 upgrade edilebilir) |
| Bölge | Frankfurt, Almanya |
| İşletim Sistemi | Ubuntu 24.04.5 LTS |
| IP | `187.126.116.113` |
| SSH Key | `C:\Users\karac\.ssh\hermes_vps` (ed25519) |
| Docker Container | `hermes-agent-qnsg-hermes-agent-1` (ghcr.io/hostinger/hvps-hermes-agent:latest) |
| Reverse Proxy | Traefik (`traefik-traefik-1`) |
| Port | 4860 (host: 32768) |

### Hermes Agent Konfigürasyonu

| Ayar | Değer |
|------|-------|
| Model | `reflection/beam-1.0-501b-a23b:free` (Nous Portal Free tier) |
| Provider | `nous` (Nous Portal OAuth) |
| Auth State | `/opt/data/auth.json` (container içinde) |
| Config | `/opt/data/config.yaml` |
| Gateway | Running |
| AgentMail API Key | `email.api_key` → `am_us_inbox_773c...cd901` |

### SSH Bağlantısı (Masaüstünden)
```bash
ssh -i C:\Users\karac\.ssh\hermes_vps root@187.126.116.113
```

### Docker Container İçine Giriş
```bash
docker exec -it hermes-agent-qnsg-hermes-agent-1 bash
# veya hPanel → VPS → Manage → Ajan sekmesi → Terminal
```

---

## 📂 Klasör Yapısı

| Klasör/Dosya | Amacı |
|--------------|-------|
| `Wiki/` | LLM Wiki (Karpathy konsepti) — raw/, entities/, concepts/, comparisons/, queries/, _archive/ |
| `scripts/` | Python script'leri (CSB birim fiyat indirme, parser) |
| `Avatar/` | Resim/avatar dosyaları |
| `Kişisel Ajanda/` | Kişisel notlar, görevler, ajanda |
| `agents_list.md` | Aktif ajanların listesi |
| `.obsidian/` | Obsidian yapılandırması (tema, eklentiler, çalışma alanı) |
| `VPS_CONFIG.md` | VPS & Hermes Agent kurulum detayları |

---

## 🚀 Kullanım

1. **Yeni not**: Kök dizine veya `Wiki/raw/` klasörüne bırak.
2. **Bağlantı**: `[[bağlantı]]` biçimini kullan (gesemede çalışır).
3. **Gönderim**: Gönderiler AgentMail üzerinden yapılır; `C:\Alfredx` klasörü
   yedeği alınca senkronize olur.
4. **VPS Sync**: Bu vault `git push` ile GitHub'a yollanır; VPS'de `git pull` ile alınır.

---

## 🔄 Senkronizasyon

- `C:\Alfredx` klasörü Obsidian'da **kasas (vault)** olarak açılmalıdır.
- `.obsidian/` klasörü kök dizinde olduğu için Obsidian ayarlarını burada tutar.
- Tüm `.md` notlar kök dizin veya `Wiki/` altında düzenlenir.
- **GitHub Remote**: `https://github.com/Rakish210/Alfredx.git` (private)
- **Branch**: `main`

---

Yapılandırıldı: Alfred  
Hitap: Şef  
Obsidian: Etkin (Kök Vault)  
VPS: Aktif (Hermes Agent + Free Model + Nous Portal)
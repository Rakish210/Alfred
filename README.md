# 📨 İkinci Beyin — C:\Alfredx (AgentMail)

Bu klasör, **şefin (Alfred) ikinci beyni** ve **Obsidian vault**'udur.
Notlar, ayarlar ve kurallar burada saklanır; **AgentMail** ile dış dünyayla
iletişim kurar.

---

## 📫 E-posta (AgentMail) — Yapı

| Alan | Değer |
|------|-------|
| Poşanın adresi | `alfred81300@agentmail.to` |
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

## 📂 Klasör Yapısı

| Klasör/Dosya | Amacı |
|--------------|-------|
| `Wiki/` | LLM Wiki (Karpathy konsepti) — raw/, entities/, concepts/, comparisons/, queries/, _archive/ |
| `scripts/` | Python script'leri (CSB birim fiyat indirme, parser) |
| `Avatar/` | Resim/avatar dosyaları |
| `Kişisel Ajanda/` | Kişisel notlar, görevler, ajanda |
| `agents_list.md` | Aktif ajanların listesi |
| `.obsidian/` | Obsidian yapılandırması (tema, eklentiler, çalışma alanı) |

---

## 🚀 Kullanım

1. **Yeni not**: Kök dizine veya `Wiki/raw/` klasörüne bırak.
2. **Bağlantı**: `[[bağlantı]]` biçimini kullan (gesemede çalışır).
3. **Gönderim**: Gönderiler AgentMail üzerinden yapılır; `C:\Alfredx` klasörü
   yedeği alınca senkronize olur.

---

## 🔄 Senkronizasyon

- `C:\Alfredx` klasörü Obsidian'da **kasas (vault)** olarak açılmalıdır.
- `.obsidian/` klasörü kök dizinde olduğu için Obsidian ayarlarını burada tutar.
- Tüm `.md` notlar kök dizin veya `Wiki/` altında düzenlenir.

---

Yapılandırıldı: Alfred  
Hitap: Şef  
Obsidian: Etkin (Kök Vault)

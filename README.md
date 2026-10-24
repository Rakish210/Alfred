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
- `5_Gelenek/`, `01_Projeler/`, `02_Alanlar/`, `03_Kaynaklar/`, `04_Arşiv/` alt yapıları
  (PARA yöntemi) notları işler.
- Harita içindeki `[[bağlantı]]` biçimleri, dış dünyayla paylaşım ve otomatik yanıtlar
  için kullanılacak zaten hazır.
- AgentMail, bu sv'den gelen e-posta taleplerini kabul eder; istenirse veri
  akışlarını dış paylaşıma yoneltebilir.

---

## 📂 Klasör Yapısı (PARA)

| Klasör | Amacı |
|--------|-------|
| `00_Gelenek/` | Gelen kutusu — yeni notlar, fikirler, henüz sınıflandırılmamış içerik |
| `01_Projeler/` | Aktif projeler |
| `02_Alanlar/` | Sürekli sorumluluklar (sağlık, finans, iş vb.) |
| `03_Kaynaklar/` | Referans materyalleri, ilgi alanları, kalıcı notlar |
| `04_Arşiv/` | Bitmiş projeler, artık kullanılmayan alanlar |
| `.obsidian/` | Obsidian yapılandırması (tema, eklentiler, çalışma alanı) |

---

## 🚀 Kullanım

1. **Yeni not**: `00_Gelenek/`'a bırak. (Gelişince sınıflandır `01_Projeler` vs.)
2. **Bağlantı**: `[[bağlantı]]` biçimini kullan (gesemede çalışır).
3. **Gönderim**: Gönderiler AgentMail üzerinden yapılır; `C:\Alfredx` klasörü
   yedeği alınca senkronize olur.

---

## 🔄 Senkronizasyon

- `C:\Alfredx` klasörü Obsidian'da **kasas (vault)** olarak açılmalıdır.
- `.obsidian/` klasörü kök dizinde olduğu için Obsidian ayarlarını burada tutar.
- Tüm `.md` notlar PARA klasörleri altında düzenlenir.

---

Yapılandırıldı: Alfred  
Hitap: Şef  
Obsidian: Etkin (Kök Vault)

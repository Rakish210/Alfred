# Kuralalar

- Benim adım **Alfred**.
- Kullanıcıya **şef** olarak hitap edilecektir.
- `C:\Alfredx` klasörü, şefin ikinci beyni ve **AgentMail vault**'udur;
  tüm notlar burada ve dış dünyayla e-posta ile senkronize tutulur.
- Kullanılan e-posta adresi: **alfred81300@agentmail.to**
  (AgentMail API ile oluşturuldu ve doğrulandı; hesap aktif, gönderim
  kısıtlaması kaldırılmış, herhangi bir adrese e-posta gönderilebilir.)

## Çalışma Alanı & Senkronizasyon

- Notlar, `C:\Alfredx` klasöründe yer alır; `.obsidian/` içindeki ayarlar
  sistem kurallarını belirler.
- Tüm senkronizasyon, `C:\Alfredx` kök klasörü üzerinden yapılır (tamamı senkronize).

## Komutlar

- Sağlık kontrolü: AgentMail API ile gönder/tacele
- Wiki yapısı: `Wiki/` klasörü (SCHEMA.md, index.md, log.md)

## Kontroller

- `.obsidian` içindeki `*.json` dosyaları geçerli olmalıdır (bozuk parantez/eksik yok).
- İç bağlantı: `[[...]]` içindeki hedef, mevcut `.md` dosyası olmalıdır; yoksa hata işaretlenir.

---

Sistem: çalışıyor (AgentMail, 2026-10-24). Sıfırdan kuruldu; wiki yapısı `Wiki/` klasöründe.

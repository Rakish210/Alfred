---
baslik: "Yöntem Defteri"
olusturma: 2026-12-06
tur: sistem
durum: aktif
etiketler: [sistem/yontem]
---

# Yöntem Defteri

Ajanların iş kalitesini artırmak için tutulur. **Programdan bağımsızdır**; araçlar
değişse de yöntem burada kalır.

## 1. Dört ortak kural

1. **Üretimden önce yöntemi yaz.** Ajan ne yapacağını, neden o yöntemi seçtiğini
   ve kaynağını yazar; sonra üretime başlar.
2. **Sonucu dış kaynakla doğrula.** Kendi yöntemiyle kendi kendini doğrulamak
   yetmez; bağımsız bir kaynak, gerçek çıktı veya ikinci bir yöntemle karşılaştırır.
3. **Bağımsız değerlendirmeyi Alfred yapar.** İşi yapan ajan kendi işini
   puanlamaz; değerlendirmeyi Alfred yapar.
4. **Kanıtsız iddia yazılmaz.** "Hiç yok / tamam / %100" demek için tam tarama
   gerekir; yapılmayan kontrol "doğrulanamadı" diye açıkça yazılır.

## 2. İşleyiş

- Alfred her işin başında bu defteri açar. İlgili sayfa varsa yöntemi görevin
  sözleşmesine (`90_Sistem/Sablonlar/Contract.md`) kopyalar; ajan yöntemi oradan alır.
- Sayfa yoksa: ajan önce kaynak/örnek araştırır, yöntemi çıkarır ve Şef'e sunar.
  Şef onay verirse yöntem uygulanır **ve** yeni sayfa deftere yazılır.
  Onay olmadan üretime geçilmez.
- Sayfayı ajan yazar, Şef onaylar. Onaylanan sayfa kalıcıdır.
- Bağımsız değerlendirmeyi Alfred yapar (kural 3).

## 3. Sayfa biçimi

Kısa tutulur; bir ekranı geçmez.

| Alan | İçerik |
|---|---|
| Konu | Hangi iş türü (ör. stok sayımı, sipariş eşiği) |
| Yöntem | Ne yapılacağı, temel formül/kural |
| Kaynak | Nereden geldiği (Şef verdi / referans belge / örnek) |
| Kaçınılan hata | Bu yöntemle önlenen somut hata |
| Onay | Şef onayı ve tarih |

## 4. Sayfalar

1. **AgentMail kutusu Telegram bildirim servisi**

| Alan | İçerik |
|---|---|
| Konu | AgentMail kutusundan gelen yeni mesajların Telegram bildirimi |
| Yöntem | WebSocket push; `wss://ws.agentmail.to/v0?api_key=...`; `message.received` + `inbox_ids:[krc_info@agentmail.to]`; her yeni mesajda (metadata only: from, subject) `hermes send --to telegram:5439359554 "📬 Yeni mail: <from> — <subject>"` |
| Kaynak | `_eski/scripts/agentmail_forwarder.py`, `_eski/skills/email/agentmail/references/forwarder.md`, canlı WS testi |
| Kaçınılan hata | Polling (reddedildi); duplicate bildirim (seen-set + fcntl lock + handled label); mail body okunması |
| Onay | 2026-12-07, Şef onayı (hedef `telegram:5439359554`, mesaj formatı onaylı) |

> Not: Bu defter bir tarif kitabı değildir. Baştan doldurulmaz; yapılan işlerden,
> Şef onayıyla büyür. Dört ortak kural sabittir.

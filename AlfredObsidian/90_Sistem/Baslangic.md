---
baslik: "Başlangıç"
olusturma: 2026-12-02
tur: sistem
durum: aktif
etiketler: [sistem/kullanim]
---

# Başlangıç

Kasa kuruldu. Kullanmak için üç şey yeterli.

## 1. Yakala

Aklına bir şey geldiğinde düşünme: `00_Gelen`'e at.

- Obsidian'da yeni not: `Ctrl+N` (doğrudan `00_Gelen` içine düşer)
- Ya da günlük nota yaz: `Ctrl+P` → **Günlük not: Bugünün notunu aç**

## 2. İşle (haftada bir)

`00_Gelen` içindekileri gözden geçir:

1. Bu not kalıcı mı, çöp mü?
2. Kalıcıysa `tur` ve `etiketler` alanlarını doldur.
3. `02_Notlar`'a taşı.
4. İlgili bir nota `[[bağlantı]]` ver.

## 3. Kullan

- Bir şey ararken önce `Ctrl+O` (hızlı aç), sonra `Ctrl+Shift+F` (tüm kasada ara).
- Etiket paneline bak: `alan/`, `proje/`, `kisi/`.
- Grafik görünümü bağlantı sağlığını gösterir; kopuk not = işlenmemiş not.

## Şablonlar

`90_Sistem/Sablonlar` içinde üç şablon var:

| Şablon | Ne zaman |
|---|---|
| `Gunluk` | Her gün (otomatik) |
| `Not` | Kalıcı bilgi notu |
| `Proje` | Başlangıcı ve bitişi olan iş |

Şablon eklemek: `Ctrl+P` → **Şablon: Şablon ekle**.

## Klasörler

- `00_Gelen` — yakalama
- `01_Gunluk` — günlük notlar
- `02_Notlar` — kalıcı notlar (düz havuz)
- `05_Arsiv` — bitenler
- `90_Sistem` — kurallar, şablonlar, ekler

Kural: yeni klasör yok. Ayrım etiketle yapılır.

## Sonraki adım

Git deposu kurulunca söyle; `.gitignore` ve otomatik commit ayarını ekleyelim.

Ayrıntılı davranış kuralları: [[AI-Kurallar]]

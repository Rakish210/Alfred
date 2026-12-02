---
name: Kalıcı Not Yazma
description: Yeni kalıcı not üretirken kullanılacak yapı ve kurallar. "not oluştur", "bunu not et", "kalıcı not" dendiğinde.
---

# Kalıcı Not Yazma

## İlkeler

- Bir not = bir fikir. İki fikir varsa iki not, aralarında bağlantı.
- Başlık bir iddia olsun: "X, Y yüzünden Z'ye yol açar" > "X notları".
- Kendi cümlen. Kaynaktan kopyalama; alıntıysa `>` bloğu ve kaynak.
- Bağlantısız not yazma: en az 2 bağlantı hedefle.

## Yapı

```markdown
---
baslik: "..."
olusturma: YYYY-MM-DD
tur: kisisel | is | ogrenme
durum: taslak
etiketler: []
kaynak:
---

# Başlık

## Özet
1-2 cümle.

## Detay

## Bağlantılar
- [[...]]
```

## Kayıt yeri

`AlfredObsidian/02_Notlar/Konu - Alt konu.md`

## Bitince

- `00_Gelen` içinde kopya bırakma.
- İlgili notlara geri bağlantı ekle.
- `durum` alanını gerçek duruma göre ayarla.

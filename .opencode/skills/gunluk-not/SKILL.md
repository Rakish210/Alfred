---
name: Günlük Not
description: Bugünün günlük notunu şablondan açar, dünkü yarım işleri devralır ve günün odağını yazdırır. "günlük not", "bugünün notu", "günü aç" dendiğinde.
---

# Günlük Not

## Adımlar

1. Bugünün tarihini `YYYY-MM-DD` olarak al. Dosya: `AlfredObsidian/01_Gunluk/YYYY-MM-DD.md`.
2. Dosya varsa aç; yoksa `90_Sistem/Sablonlar/Gunluk.md` yapısıyla oluştur. Şablon değişkenlerini (`{{date}}`, `{{title}}`) gerçek değerlerle doldur.
3. Dünün notunu oku. Tamamlanmamış `- [ ]` maddelerinden en fazla 3 tanesini "Bugünün odağı"na taşı.
4. `00_Gelen` boş değilse tek satır hatırlat: "Gelen kutusunda N not var."
5. Kullanıcıya tek soru sor: "Bugünün odağı ne?" — cevabı nota yaz.

## Kurallar

- Günlük nota kendiliğinden 5 satırdan fazla yazma.
- Dünkü notu değiştirme.
- Günlük notta `tur: gunluk`, `durum: aktif` korunur.

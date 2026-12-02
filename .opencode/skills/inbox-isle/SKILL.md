---
name: Gelen Kutusu İşleme
description: 00_Gelen içindeki ham notları okur, frontmatter ekler, 02_Notlar'a taşır ve bağlar. "gelen kutusunu işle", "inbox temizle", "yakalananları düzenle" dendiğinde veya haftalık gözden geçirmede kullan.
---

# Gelen Kutusu İşleme

## Ön koşul

`AlfredObsidian/00_Gelen` içindeki dosyaları listele. Boşsa "Gelen kutusu boş." de ve bitir.

## Her dosya için

1. **Oku.** Başlık, içerik, varsa mevcut frontmatter.
2. **Karar ver:**
   - Kalıcı bilgi → `02_Notlar`
   - Bitişi olan iş → `02_Notlar`, `tur: proje`
   - Tek satırlık geçici fikir → günlük nota taşı (`01_Gunluk/YYYY-MM-DD.md` → `## Yakalama`)
   - Değersiz / tekrar → `05_Arsiv` (silme yok)
3. **Frontmatter tamamla** (bkz. AI-Kurallar §4). `tur` alanını içerikten çıkar; emin değilsen kullanıcıya sor.
4. **Adlandır:** `Konu - Alt konu.md`; Türkçe karakter serbest, önek ASCII.
5. **Taşı**; gerekirse içeriği `not-yaz` yapısına göre düzenle.
6. **Bağla:** en az bir mevcut nota `[[bağlantı]]`. `02_Notlar` içinde arama yap; uygun not yoksa günlük nota bağla.
7. **Kaydet.**

## Kurallar

- 10'dan fazla dosya varsa önce özet liste göster, onay al.
- Aynı içerik iki kez varsa birleştirme **öner**; kendin birleştirme.
- Hiçbir dosyayı silme.
- İşlem sonunda `00_Gelen` boş kalmalı.

## Çıktı

| Dosya | Yeni yer | tur | Bağlandığı not |
|---|---|---|---|
| ... | ... | ... | ... |

Son satır: "N taşındı, M arşivlendi, K bağlantı kuruldu."

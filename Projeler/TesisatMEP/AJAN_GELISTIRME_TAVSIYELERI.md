# Ajan Geliştirme Tavsiyeleri — H/C deneyiminden çıkarılan dersler

Tarih: 25.11.2026 · Kaynak: bağımsız `TesisatMEP_C_vs_H_karsilastirma_raporu.md` + C.zip + ajan/skill/router incelemesi.
**Kapsam: yalnızca ajanlarımızın ve orkestrasyonumuzun gelişimi. Uygulama kodu hakkında öneri yok.**

## Teşhis

Sorun "kural yokluğu" değil, **"kuralın CONTRACT'a inmemesi ve bağımsız denetimin zayıflığı"**.
`test-driven-development/SKILL.md:337` zaten GET / smoke testini, `:338` elle hesabı diyor; `quality-standards/SKILL.md` kanıtsız puanı yasaklıyor. Buna rağmen C'de ana sayfa hiç test edilmedi (rapor §7 C-1), H'de yöntem etiketi yanlış kaldı (§7 H-2), iki öz-rapor da arayüzü çalıştırmadan puanladı (§8).

İkinci ve daha önemli teşhis: **sistem disiplini aktardı, alan derinliğini aktaramadı.**
Skor kartı (§10): çalışabilirlik 4→8, kod kalitesi 5→8, PDF 5→7 (sistem kazanımı); mühendislik derinliği 7→5 (model kazanımı, bizim sistemden gelmedi).
Kök neden doğrulandı: `standards.json` içindeki 9 kayıt yalnızca `{name, source}` içeriyor — **yöntem formülü hiçbir yerde referans olarak tutulmuyor.** C'nin derinliği (`A·U·ΔT + 0,33·n·V·ΔT`) kaydedilmediği için bir sonraki görevde tekrar üretilemiyor.

---

## P0 — Hemen (en yüksek kaldıraç)

**1. Model router: tek kaynak ilkesi + yol drift'i** *(doğrulandı)*
- `/opt/data/model_router.py` **yok**; gerçek dosya `/opt/data/Alfredx/scripts/model_router.py`. `agents_list.md:20` Byte-Zor = `reflection/beam-1.0-501b`, router `:40` = `reflection/beam-1.0-501b-a23b`. Skill "mirrored" diyor ama değil.
- Kural: model tablosunun TEK kaynağı `model_router.py::MODEL_TABLE` olsun; `agents_list.md` ve skill'ler kopya tablo tutmasın, referans versin; routing skill'indeki yol her kullanımda varlık kontrolüyle doğrulansın. Self-test zaten çalışıyor (`self-test OK: ...`), ama yanlış ID'ler 404/401 ve sessiz fallback riski taşıyor.

**2. Yöntem referans paketi — "standart adı" değil "standart yönteminin formülü"**
- Yeni hafif referans kartı: `{method_id, formül, girdi parametreleri, katsayılar, kabul aralığı, kaynak, etiket_iddiası}`; ana skill kısa kalır, detay `references/` altına linklenir.
- Kart örnekleri: Byte → ısıtma `Q=A·U·ΔT+0,33·n·V·ΔT`; havalandırma `Q=max(ACH·V, kişi·10 L/s)`, `P=Q·Δp/η`; sıhhi `Q=n·q_f·s`, Swamee–Jain ≠ Colebrook ayrımı. Davinci → DXF katman/ölçek/sembol geometri referansı. Nota → `terminoloji.yaml` zaten bu modeli doğru uyguluyor, örnek alınmalı.
- Etki: "etiket var, yöntem yok" sınıfı üretim imkânsızlaşır; C'nin modelden gelen derinliği sisteme taşınır.

**3. Derinlik kapısı (depth gate)**
- Görev başında "derin hesap istenen modüller" listesi zorunlu. CONTRACT'a: *"Bu modüllerin `steps[].formula` alanı `methods.json` içindeki `method_id` ile eşleşmek zorundadır; eşleşmeyen standart etiketi hata üretir."*
- `crosscheck.py` bugün yalnızca alias/range kontrolü yapıyor (`STANDARD_MISSING`); "etiket var mı?" diyor, "formül uygun mu?" demiyor. Yöntem-şekil kontrolü eklenmeli.

**4. Referans analizi adımı (ücretli onay gerektirmez)**
- CONTRACT dondurulmadan ÖNCE adım 0: ilgili modülün referans kaynağını oku (C.zip gibi diskteki mevcut çözüm) → yöntemi kartlaştır → sonra sözleşmeyi yaz. CONTRACT'a "referans kaynaklar / taşınacak yöntem / korunacak yöntem" alanı.
- Derinlik şansa değil, diskteki referansın sistematik okunmasına bağlanır; kural 5 (ücretli onay) devreye girmez.

**5. Mevcut kuralların CONTRACT'a indirilmesi + bağımsız doğrulama**
- TDD checklist ve quality-standards maddeleri CONTRACT kabul kriteri olsun; child bunların gerçek çıktısını göstermeden "bitti" raporu veremesin; Alfred kendi komutuyla yeniden üretmeden teslimi kabul etmesin.
- Bağımsız okuma: her teslim onu üretmeyen ajan (veya Alfred) tarafından okunur; öz-rapor kanıt değil, okuyucunun kanıtlı bulgu listesi kabul şartı.

**6. Mutlak iddia ve kanıtsız puan disiplini**
- "yok / hiç / %100" ancak tam taramayla; aynı baraj README için de geçerli. X/10 puan dayandığı komut/görsel çıktısını yanında taşır, yoksa "doğrulanamadı" yazılır. *(Bu turda quality-standards ve TDD'ye işlendi.)*

---

## P1 — Yakında

**7. Ajanlar arası çapraz inceleme** — CONTRACT ownership tablosuna `reviewer` kolonu: Byte-A→Byte-B (formül/etiket), Byte-B→Davinci (Excel/PDF gerçeği), Davinci→Byte-C (smoke test). Review çıktısı puan değil, kanıtlı bulgu listesi. Maliyet: ajan başına ~1 kısa okuma turu; liste 5 maddeyle sınırlı tutulmalı.
**8. Görsel/UX QA yeteneği** — PDF/PNG/SVG/arayüz üreten görevlerde üretilen dosya görsel olarak açılıp incelenir; yapılmadan UX puanı yazılmaz. Arayüz tarayıcıda hiç incelenmediği için H'nin 8/10'u kanıtsız kaldı (§11).
**9. Alan glossary'si** — formüller ve standart kapsamları, Nota'nın `terminoloji.yaml` modeli gibi sürüm kontrollü bir sözlükte tutulur; her hesap görevinde okunur, her doğrulamadan sonra güncellenir. ISO 5167 yanlış atfı ve 12831 etiketi aynı bilgi eksikliğinden doğdu.
**10. Model seçim karar tablosu** — mekanik/kütüphane/format → ücretsiz Kolay-Orta (SOP var); hesap modülü → ücretsiz Zor + `methods.json` kartı + depth gate; yeni yöntem/referans yok → önce referans analizi, olmazsa Şef onayı; mimari-kritik karar → Şef onayı. "Zor" difficulty tek başına derinlik garantisi değil.
**11. Karşılaştırma protokolü** — her tarafın provider dahil tam model ID'si, skill/CONTRACT sürümü, "muhtemelen" varsayımları açık yazılır; her skor farkı "sistem" / "model" / "karışık" etiketlenir. Süre ve API maliyeti raporlanmaz; ölçüm gerçek komut çıktısı, elle hesap, görsel kanıt.
**12. Nesnel derinlik ölçümü** — sonraki karşılaştırmada "7 vs 5" yerine 5 kriter: ① yöntem kartı eşleşmesi (0/1), ② girdi parametre sayısı, ③ doğrulama kademesi (etiket=0 / aralık=1 / formül-şekil=2 / elle bağımsız=3), ④ oracle doğrulaması (0/1), ⑤ formül bileşen sayısı. Ölçülmeyen `unknown` yazılır.
**13. Bilgi birikimi** — her karşılaştırma `Wiki/comparisons/` altına modül tablosu + model/sistem ayrımıyla kaydedilir, `Wiki/index.md`'e işlenir. Rapor şu an `attachments/`'ta, sonraki görevde bulunamaz.

## P2 — Kolaylık / disiplin

14. Rol bazlı "derinlik adımı" sorumluluğu: hesap/standart yorumu içeren modüller ayrı adım olarak planlanır, çıktısı kaynaklı formül olarak CONTRACT'a yazılır; kod yazma adımı ona göre uygular.
15. Her raporda zorunlu "Sınırlar ve Yapılmayanlar" bölümü; "doğrulanamadı" başarısızlık değil, doğruluk işaretidir.
16. Teslim formatı: önce çalışan ürün + gerçek komut çıktısı, sonra rapor *(alfred-conventions 5.6'ya işlendi)*.
17. `run.bat`/`run.py` — Şef'in notu: **eksiklik değil**, gelecek teslimlerde standartlaştırılabilecek kullanım kolaylığı.

---

## Uygulama durumu

**Bu turda zaten işlenen:** quality-standards → mutlak iddia + puan-kanıt; TDD → GET / dahil route smoke testi; alfred-conventions 5.6 → ürün önce + sistem/model ayrımı; parallel-build-contract → bağımsız doğrulama reçetesi.
**Onay bekleyen kalıcı değişiklikler:** 1 (router tek kaynak), 2 (`methods.json` + referans kartı), 3 (depth gate), 4 (reference sweep), 7 (reviewer kolonu), 8 (görsel QA), 9 (glossary), 10 (karar tablosu), 11-13 (karşılaştırma protokolü/ölçüm/vault kaydı).
Kod tarafında hiçbir değişiklik yapılmadı; tüm maddeler ajan/skill/süreç katmanındadır.

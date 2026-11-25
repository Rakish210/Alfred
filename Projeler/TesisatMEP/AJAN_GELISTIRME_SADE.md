# Ajanlarımızı geliştirmek için sade tavsiye listesi

Bu belge H ve C uygulamalarını incelemekten çıkarıldı. Amaç uygulamayı düzeltmek değil; **bir sonraki görevde ajanlarımızın daha iyi iş çıkarması**.

---

## 1. "Derinlik kaybı" ne demek? (düz anlatım)

"Derinlik" = bir hesabın arkasındaki **gerçek yöntemi** bilmek; sadece bir sayı üretmek değil.

Somut örnek — ısı kaybı:

- **C (diğer ajan):** "Alan × yalıtım katsayısı × sıcaklık farkı + odadaki hava değişiminden gelen yük" demiş. Bu, işin gerçek yöntemi.
- **Bizim H:** "Alan × kullanıcının verdiği W/m²" demiş. Sonra da üstüne "TS EN 12831 hesabı" diye etiket koymuş.

İkisi de bir sayı üretti. Bizim sayımız kendi içinde tutarlıydı, elle kontrol ettiğimizde doğru çıktı. **Ama yöntem yanlıştı.** Yani ajanımız "doğru görünen bir sayı" üretti, "doğru bir hesap" yapmadı.

"Bunun kökü" derken şunu demek istedim:
> Bizim ajanımızın elinde **standartların adı** var, **içindeki formül** yok. Veri dosyasında sadece "TS EN 12831 → TSE" yazıyor. Formül orada durmuyor. Ajandan bunu hafızasından bilmesini bekliyoruz. Ücretsiz model hatırlayamayınca ya basit bir yola düşüyor ya da yanlış etiket koyuyor. C'nin şansı (veya avantajı) şuydu: güçlü model kendi bilgisinden doğru yöntemi getirdi.

Kısacası: **bilgiyi sisteme koymadık, modele bıraktık. Model değişince bilgi de kayboldu.**

---

## 2. H neden eksik kaldı? (beş sade sebep)

1. **Elimizde yöntem yoktu, ad vardı.** Standart isimleri duruyordu, formüller durmuyordu.
2. **Kontrol "etiket var mı?" diye sordu.** "Bu formül o standardın formülü mü?" diye sormadı. Etiket doğru görününce geçti.
3. **Doğrulama kendi içindeydi.** Ajanın ürettiği sayıyı, yine ajanın kullandığı formülle karşılaştırdık. Kendi kendisiyle tutarlıydı; dış bir kaynakla karşılaştırmadık.
4. **Ajan kendi işini kendi puanladı.** "Arayüz 8/10"dedi ama arayüzü açıp bakmadı. İkinci bir göz yoktu.
5. **Direkt üretime başladık.** Önce "elimizde benzer bir çözüm var mı, ne yapmış?" diye bakmadık.

## 3. C'nin H'den üstün olduğu yerler

- Isı kaybında **gerçek yöntem** (yalıtım + hava değişimi), radyatör düzeltmesi.
- Havalandırmada **kişi sayısıyla debi kontrolü**, menfez adedi, fan basınç payı.
- **Otomatik düzeltme:** önce önizleme gösteriyor, kullanıcı onaylayınca uyguluyor.
- **Kalıcı kayıt:** kapanınca veriler silinmiyor.

Buna karşılık C'nin ana sayfası çalışmıyordu (500 hatası) ve arayüz kodu okunamayacak kadar sıkıştırılmıştı. Yani C derinlikte güçlü, güvenilirlikte zayıftı; H tam tersi.

---

## 4. Tavsiye listesi (basit ve uygulanabilir)

### A — Bilgiyi ajanın kafasına değil sisteme koy

**A1. Yöntem kartları oluştur.** Her hesap için küçük bir kart: hangi formül, hangi girdiler, hangi katsayılar, hangi kaynak. Standart adı değil, **içindeki yöntem** yazılacak. Nota'nın çeviri sözlüğü gibi, sürüm kontrollü bir dosya.
*Neden:* Derinlik kaybının sebebi bu. Kart olunca ücretsiz model de doğru yöntemi kullanır.

**A2. "Derin hesap" modüllerini işaretle.** Görev başında hangi modüllerin derin hesap istediği yazılacak. Derin modülde kart zorunlu; kart yoksa iş durur.
*Neden:* Ajan hangi kısmın önemli olduğunu tahmin etmesin.

**A3. Üretimden önce referans oku.** Başlamadan önce "benzer bir iş var mı?" diye bak; varsa ne yaptığını oku, kartına geç, sonra koda başla.
*Neden:* C'nin derinliği bedava elimizdeydi; okumadık. Bu adım ücretli model onayı gerektirmez.

### B — Doğrulamayı gerçek anlamda yap

**B1. Etikete değil formüle bak.** Doğrulama şunu sormayacak: "Standart adı var mı?" Şunu soracak: "Kullanılan formül, o standardın formülü mü?"
*Neden:* H'nin ısı kaybı tam bu yüzden geçti.

**B2. Sayıyı dışarıdan doğrula.** Ajanın sayısını yine kendi formülüyle değil, karttaki formülle karşılaştır. Sayı doğru olsa bile yöntem yanlışsa kabul etme.
*Neden:* Kendi kendine tutarlı yanlış hesap, en tehlikeli hata tipi.

**B3. Giriş noktasını gerçekten çalıştır.** Ana sayfa dahil her ucu gerçek bir istekle aç; "testler geçti" yetmez.
*Neden:* C'de 31 test geçti, ana sayfa 500 veriyordu; hiçbir test onu açmamıştı.

**B4. Çıktıyı gözle gör.** PDF, grafik, arayüz üretiliyorsa dosyayı aç ve bak. Görmeden "güzel" deme.
*Neden:* Her iki ajan da arayüzü görmeden puan verdi; görsel hatalar dış incelemede ortaya çıktı.

### C — İkinci göz ve iş bölümü

**C1. Üreten ajan kendi notunu vermesin.** İşi yapan ajanın raporu kanıt değildir; başka bir ajan (veya sen) okusun, bulguları yazsın.
*Neden:* İki öz-rapor da kendi hatasını göremedi.

**C2. Her dosyanın sahibi ve kontrolçüsü belli olsun.** Paralel çalışırken kimin ne yazdığı ve kimi kontrol edeceği önceden yazılsın.
*Neden:* Bu düzen kod kalitesini yükseltti; aynı düzen denetim için de kullanılmalı.

**C3. "Zor" demek "derin" demek değil.** Zorluk seviyesi yükseltmek yöntem bilgisi getirmez. Derinlik için kart gerekir; kart yoksa referans oku veya Şef'ten onay iste.
*Neden:* En güçlü model tablosunu seçmek derinliği çözmedi.

### D — Ölç, kaydet, tekrar kullan

**D1. "Hiç / yok / %100" demek için her yeri taramış olmak gerekir.** Tarama değilse "kontrol ettiğim yerde bulamadım" de.
*Neden:* H'nin README'si "kodda sihirli sayı yok" demiş, doğru değildi.

**D2. Puanın yanında kanıt olsun.** "8/10" yazacaksan dayanağını da yaz. Yapılmayan kontrolü "doğrulanamadı" diye açıkça söyle.
*Neden:* Kanıtsız puan, yanlış güven veriyor.

**D3. Her karşılaştırmayı kalıcı kaydet.** Sonraki görevde "geçen sefer ne öğrendik?" diye okunabilecek bir yerde durmalı.
*Neden:* Bu rapor şu an sadece ek dosyasında; yarın bulunamaz.

---

## 5. Ne yapıldı, ne onay bekliyor

**Zaten işlendi:** B3 (giriş noktası smoke testi), D1-D2 (iddia ve puan disiplini), ürünü önce verip raporu sonra sunma, "sistem mi model mi" ayrımı.

**Onay bekliyor:** A1, A2, A3, B1, B2, B4, C1, C2, C3, D3.

**Önerilen ilk üç adım:** **A1 (yöntem kartları) → B1 (formüle bak) → C1 (ikinci göz).**
Bu üçü, derinlik kaybının kökünü doğrudan kapatıyor; gerisi onlardan sonra daha kolay gelir.

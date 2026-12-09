# Mekanik Birim Fiyat

CSB Yapı İşleri Genel Müdürlüğü'nün aylık **makine tesisat birim fiyat listesi** PDF'ini
indirir, koordinat tabanlı olarak JSON'a çevirir, doğrular ve AgentMail üzerinden
alıcılara e-posta ile gönderir.

Tarayıcı, Playwright veya LLM kullanılmaz; akış tamamen HTTP ve PyMuPDF tabanlıdır.

## Gereksinimler

- Python 3.11+
- `pymupdf`, `requests`, `openpyxl`

```powershell
pip install -r requirements.txt
```

## Yapılandırma

- `ayarlar.json` — kaynak URL'ler, alıcılar, eşikler, veri yolları.
- `AGENTMAIL_API_KEY` — e-posta gönderimi için ortam değişkeni. Kodda tutulmaz.
- `ALFRED_VERI` — isteğe bağlı; veri dizinini geçersiz kılar.

Veri dizini varsayılanları:

| Platform | Yol |
|---|---|
| Windows | `C:\Alfred\veri\mekanik-birim-fiyat` |
| Linux | `/srv/alfred/veri/mekanik-birim-fiyat` |

## Kullanım

```powershell
# İçinde bulunulan ay, e-posta göndererek
python calistir.py

# Belirli ay, e-posta göndermeden
python calistir.py --ay 2026-12 --kuru

# Daha önce tamamlanmış ayı yeniden işle
python calistir.py --ay 2026-12 --zorla

# Mevcut doğrulanmış dosyalarla tüm alıcılara tam ek setini yeniden gönder
python calistir.py --ay 2026-12 --herkese
```

`--herkese` teslim durumunu yok sayar: geçerli PDF/JSON varsa manifestteki
posta kaydını sıfırlar ve **tüm alıcılara tam ek setini yeniden gönderir**;
yeniden indirme yapmaz. Excel geçerli değilse yalnızca hazır JSON'dan yeniden
üretilir. Geçerli PDF/JSON yoksa indirmeye kalkmaz, çıkış kodu 1 döner.
`--kuru` veya `--zorla` ile birlikte kullanılamaz (çıkış kodu 2).

### Çıkış kodları

| Kod | Anlam |
|---|---|
| 0 | Başarılı veya ay zaten tamamlanmış |
| 1 | İndirme, ayrıştırma veya doğrulama hatası |
| 2 | Yapılandırma hatası (ayarlar, `--ay`, API anahtarı) |
| 3 | Liste henüz yayınlanmamış (ayın 5'inden önce) |
| 4 | Ayın 5'i geçti, liste hâlâ yok — `ALFRED_TEYIT_GEREKLI` loglanır |
| 5 | E-posta kısmen veya tamamen gönderilemedi |

## Telegram bildirimi

Çalışma sonunda ortak `Otomasyon/bildirim/tg_bildirim.py` modülüyle **tek satır**
Telegram mesajı gider. Anahtarlar `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID`
ortam değişkenlerinden (yoksa `.env`) okunur; koda gömülmez. Konteynerde modül
`/bildirim` altına salt okunur bağlanır.

| Durum | Davranış |
|---|---|
| Başarı (indirme/ayrıştırma/Excel/posta) | `✅ Mekanik birim fiyat tamamlandı: Aralık 2026 — 5692 poz, 6 alıcı.` |
| `--herkese` başarısı | `✅ Mekanik birim fiyat yeniden gönderildi: ...` |
| Zaten tamamlanmış ay | Sessiz — her gün aynı mesaj gitmez. |
| `--kuru` | Sessiz — test çalışması bildirim üretmez. |
| Çıkış kodu 1–4, ayın 5'inden önce | Sessiz — yarın yeniden denenecek. |
| Çıkış kodu 1–5, ayın 5'i ve sonrası | `❌ Mekanik birim fiyat tamamlanamadı: ... — <neden>` |

Neden metinleri: 1 `indirme/ayrıştırma hatası`, 2 `yapılandırma hatası`,
3 `liste henüz yayınlanmamış`, 4 `ayın 5'i geçti, liste bulunamadı`,
5 `e-posta gönderilemedi`. Bildirimler `ALFRED_BILDIRIM_KAPALI=1` ile kapatılır;
modül bulunamazsa görev bildirimsiz çalışmaya devam eder.

## Üretilen dosyalar

Veri dizininde, ay başına:

- `YYYY-MM-mekanik-birim-fiyat.pdf` — indirilen ve bütünlüğü doğrulanmış PDF
- `YYYY-MM-mekanik-birim-fiyat.json` — ayrıştırılmış kayıtlar
- `YYYY-MM-mekanik-birim-fiyat.xlsx` — JSON'dan üretilmiş, biçimlendirilmiş Excel;
  tek sayfa, adı `Birim Fiyat MM-YYYY` (ör. `Birim Fiyat 12-2026`)
- `manifest/YYYY-MM-manifest.json` — kaynak URL, indirme zamanı, PDF/Excel SHA-256,
  poz sayısı, `eksik_pozlar`, `ham_fark`, uyarılar ve alıcı bazında `posta` durumu;
  manifestler ay dosyalarına karışmaması için `manifest/` alt klasöründe tutulur
- `log/mekanik-YYYY-MM.log` — ISO 8601 zaman damgalı çalışma günlüğü

Normal çalışmada yalnızca en yeni 3 ayın dosyaları tutulur; **3 PDF + 3 JSON +
3 Excel** ve manifestleri saklanır, daha eskiler otomatik silinir. `--kuru`
çalışması eski ayları silmez.

## Akış

1. **Keşif:** Index sayfasındaki erişim beyanı (`csb_csrf_token`) kabul edilir,
   ay sayfası ve mekanik birim fiyat PDF bağlantısı bulunur. PDF seçimi sırayla
   link metni, href ve tek PDF kuralıyla yapılır; seçim kuralı loga yazılır.
2. **İndirme:** PDF, TLS doğrulaması kapalı ve tarayıcı UA'sı ile indirilir.
   `Content-Length`, `%PDF-` imzası, `%%EOF`, PyMuPDF sayfa sayısı ve minimum
   boyut doğrulanır; 3 deneme yapılır.
3. **Ayrıştırma:** Sütun sınırları belgedeki kelime izdüşümünden türetilir;
   satırlar y toleransıyla gruplanır. Poz, tanım, birim, birim fiyat ve montaj
   bedeli çıkarılır. Dipnot kurallarından türetilen pozlar (`turetilmis: true`)
   ayrıca eklenir.
4. **Doğrulama:** Tablo satırı farkı (`eksik_pozlar`) ve ham metin farkı
   (`ham_fark`) ayrı raporlanır. Dipnotlardaki `BFT ...` referansları eksik poz
   sayılmaz. Boş fiyat, fiyatı okunamayan kayıt ve bölüm sayısı denetlenir.
5. **Posta:** Alıcılar istedikleri ek setine göre gruplanır. Aynı seti isteyen
   alıcılar **tek e-postada**, hepsi `To` alanında gönderilir; örneğin 6 alıcı
   PDF+Excel isterse tek e-posta çıkar. Birden çok ek, `posta.paket` ayarı
   `"zip"` ise **tek ZIP** olarak paketlenir (kayıpsız); böylece PDF+Excel tek
   e-postada rahatça sığar. JSON her ay üretilir ama e-posta ile gönderilmez.
   İstek gövdesi (base64 dahil) 6 MiB sınırını aşarsa ek türü başına bir toplu
   e-posta gider ve her e-postada grubun tüm alıcıları `To` alanında yer alır;
   hiçbir tür sessizce düşürülmez.

## Posta boyut sınırı

AgentMail sınırı **gönderilen HTTP istek gövdesinin tamamına** (base64 ekler +
gövde) uygulanır: 6 MiB = 6.291.456 bayt (`ayarlar.json` →
`posta.maks_toplam_bayt`). Ham ek kapasitesi bunun 3/4'ü kadardır (~4,7 MB).
Gönderim öncesi `_istek_boyutu` ile tam istek gövdesi hesaplanır:

- İstek sınır içindeyse tek e-posta gider; grubun tüm alıcıları `To`
  alanındadır, konu `(PDF + Excel)` olur.
- `posta.paket = "zip"` ise birden çok ek önce tek ZIP'e paketlenir. Aralık
  2026 ölçümü: PDF (4.685.521 B) + Excel (226.715 B) ayrı ayrı 6,55 MB istek
  yapıp `413` ile reddedilirken, ZIP tek ek 5,00 MB istek ile sınıra ~1,29 MB
  boşlukla sığar.
- ZIP de sığmazsa (veya `paket = "yok"` ise) her ek türü ayrı toplu e-posta
  olur; konular `(PDF)` ve `(Excel)` olur, her iki e-postada da grubun tüm
  alıcıları `To` alanındadır. Örnek: 6 alıcı PDF+Excel → 1 e-posta (ZIP);
  sığmazsa 2 e-posta.
- Tek bir ek kendi başına sınırı aşıyorsa yalnız o tür için net hata üretilir
  (`PDF tek başına istek sınırını aşıyor`); diğer tür yine gönderilir ve çalışma
  çıkış kodu 5 döner.

## JSON ve Excel üretimi

JSON her ay üretilir ve `veri/` altında `YYYY-MM-mekanik-birim-fiyat.json`
olarak saklanır. E-posta ile gönderimi **kapalıdır**: hiçbir alıcının `ekler`
listesinde `"json"` yoktur. Tekrar açmak için ilgili alıcının (ör. Şef)
`ayarlar.json` içindeki `ekler` listesine `"json"` eklemek yeterlidir; kod
değişikliği gerekmez.

Excel, PDF'ten değil **JSON'dan** üretilir; JSON zaten koordinat tabanlı ayrıştırma
ile doğrulanmış kayıtları taşır. Dosya tek sayfadan oluşur; sayfa adı ay ve yılı
taşır: `Birim Fiyat MM-YYYY` (ör. `Birim Fiyat 12-2026`). Sütunlar
`Bölüm | Kategori | Alt kategori | Poz | Tanım | Birim | Birim Fiyat | Montaj Bedeli`;
ayrı `Toplam` ve `Uyarı` sütunu ile ayrı bir `Bilgi` sayfası **yoktur**.

`Bölüm` poz numarasının yüzler basamağından türetilir ve yedi ana bloktan biridir:
25.1xx Sıhhi Tesisat, 25.2xx Isıtma, 25.3xx Boru ve Armatürler, 25.4xx Havalandırma
ve Yalıtım, 25.5xx Isı Pompaları ve Ekipmanları, 25.6xx Diğer Ekipmanlar, 25.7xx
Yangın. Blok adları `ayarlar.json` → `bolumler` eşlemesinde bir kez tanımlıdır;
`Kategori` ve `Alt kategori` ise PDF'teki başlık hiyerarşisinden gelir.

Montaj bedeli birim fiyatın içindedir; bu yüzden ayrı Toplam sütunu üretilmez.

Üretim sonunda dosya openpyxl ile yeniden açılıp tek sayfa, sayfa adı, başlık
satırı ve satır sayısı doğrulanır, ardından `excel_sha256` ve `excel_boyut`
manifeste yazılır.
Mevcut ayın dosyaları geçerli ama Excel yoksa (veya manifestteki `excel_sha256` ile
eşleşmiyorsa) **yeniden indirme ve ayrıştırma yapılmaz**; Excel yalnızca hazır
JSON'dan yeniden üretilir.

## Alıcılar

`ayarlar.json` → `alici` listesi. Altı alıcının tümü `["pdf", "excel"]` ile
tanımlıdır; hiçbir alıcıda `"json"` yoktur. Aynı ek setini istedikleri için
gönderim **tek e-postada**, hepsi `To` alanında yapılır.

Tüm alıcılar `To` alanında olduğu için adresler birbirine görünür (Şef'in
tercihi). Alıcı bazında farklı kombinasyon gerekirse `alici` listesindeki
`ekler` alanı değiştirilir; farklı set isteyen alıcı kendi grubunda ayrı
e-posta alır, kod değişikliği gerekmez.

## Posta durumu ve tekrar çalıştırma

Manifest, her alıcı için `basarili`, `ekler` (teslim edilen türler),
`message_ids` ve `hata` alanlarını taşır. Davranış:

- Dosyalar geçerliyse bekleyen alıcılar mevcut `alici` listesine göre yeniden
  hesaplanır; `posta.gonderildi` bayrağına körü körüne güvenilmez. Bekleyen
  yoksa çalışma iş yapmadan çıkış kodu 0 döner. `ayarlar.json`'a yeni alıcı
  eklendiğinde bayrak eski olsa bile yalnız yeni alıcıya gönderilir.
- Dosyalar geçerli ama posta eksikse **yeniden indirme ve ayrıştırma yapılmaz**;
  yalnızca eksik ek türleri olan alıcılara, yalnız eksik türler gönderilir.
  Örneğin Şef'e PDF gitmiş JSON gitmemişse ikinci çalışma yalnız Şef'e JSON
  yollar; PDF tekrar gönderilmez.
- `--kuru` gönderim yapmaz ve **mevcut posta kaydını silmez**. Manifestte
  `kuru: true` yazar, varsa önceki `posta` bloğunu (alıcı durumları,
  `message_ids`, `gonderildi`) olduğu gibi korur. `--kuru --zorla` yeniden
  indirip ayrıştırır ama posta kaydını yine korur; sonraki normal çalıştırma
  tamamlanmış ayı yeniden göndermez.
- `--zorla` (kuru değil) bilinçli tam yeniden gönderimdir: yeniden indirir,
  yeniden ayrıştırır, posta kaydını sıfırlar ve tüm alıcılara yeniden gönderir.

## Testler

```powershell
python dogrula_testleri.py
```

Ağ ve gerçek e-posta kullanmaz; indirme ve posta taşıyıcısı taklit edilir.
39 kabul testi çalışır, tümü PASS ise çıkış kodu 0 olur. Testler gerçek
Telegram'a mesaj göndermez: `ALFRED_BILDIRIM_KAPALI=1` açıktır, bildirim
senaryoları sahte modülle yakalanır.

Testler `ALFRED_VERI` ile geçici bir dizin kullanır; gerçek veri dizinini
kirletmemek için ayrıca `ALFRED_TEST_TMP` ve `ALFRED_TEST_PDF` ile yollar
değiştirilebilir.

## VPS'te zamanlanmış çalışma

Görev üretimde **LLM'siz** çalışır: systemd timer, her ayın 1–5. günü 09:00
(Istanbul) tek seferlik bir konteyner açar. OpenCode/Alfred kapalı olsa da iş
yürür.

| Bileşen | Yol |
|---|---|
| Çalıştırıcı | `/usr/local/bin/alfred-mekanik-fiyat` |
| Servis | `/etc/systemd/system/alfred-mekanik-fiyat.service` |
| Zamanlayıcı | `/etc/systemd/system/alfred-mekanik-fiyat.timer` |
| Sırlar | `/srv/alfred-stack/.env` (`root:root`, `600`) |
| Veri | `/srv/alfred/veri/mekanik-birim-fiyat/` |

Depodaki `systemd/` klasörü bu dosyaların kaynağıdır; sunucuya kopyalanır:

```bash
sudo install -m 755 systemd/alfred-mekanik-fiyat.sh /usr/local/bin/alfred-mekanik-fiyat
sudo install -m 644 systemd/alfred-mekanik-fiyat.service /etc/systemd/system/
sudo install -m 644 systemd/alfred-mekanik-fiyat.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now alfred-mekanik-fiyat.timer
```

Konteyner ayarları: kod `/app` altına **salt-okunur**, veri `/veri` altına
yazılabilir bağlanır; `--env-file` ile yalnızca `AGENTMAIL_API_KEY` geçer.
Bellek 2 GB, CPU 1.0 ile sınırlıdır (aynı VPS'te nginx/traefik var).

Denetim:

```bash
systemctl list-timers alfred-mekanik-fiyat.timer
journalctl -u alfred-mekanik-fiyat.service -n 50 --no-pager
tail -f /srv/alfred/veri/mekanik-birim-fiyat/log/mekanik-YYYY-MM.log
```

`Persistent=true` sayesinde sunucu pencerede kapalı kaldıysa açılışta
kaçırılan çalışma telafi edilir. Elle deneme: `sudo alfred-mekanik-fiyat --kuru`.

## Notlar

- PDF sunucusu TLS sertifikasını doğrulamadığı için indirme `verify=False` ile
  yapılır; bütünlük ayrıca hash ve imza kontrolleriyle sağlanır.
- `eksik_pozlar` tablo satırı farkıdır; `ham_fark` ham metindeki fazla
  referansları bilgi amaçlı taşır ve uyarı üretmez.

# CAD

| Araç | Ne yapar |
|---|---|
| `dwg_dxf.py` | DWG → DXF dönüşümü. Yerel AutoCAD `accoreconsole` kullanır. |

## Neden accoreconsole

08.12.2026'da aynı DWG (`xr_botkr_a_mb_261120.dwg`, AC1024, 1,05 MB) üç yolla denendi:

| Yöntem | Süre | Çıktı | Sonuç |
|---|---|---|---|
| AutoCAD 2021 `accoreconsole` | 2 sn | 6,37 MB, AC1032 | Birebir. 74 katman, 228 blok, 24.998 kayıt, `$INSUNITS=4`, audit 0 hata |
| `ezdwg` (saf Python) | 14,6 sn | 4,80 MB, AC1024 | Kullanılamaz. Birimi 6 (metre) yazdı, blokları model uzayına dağıttı, 17 nesne atladı (8 ATTRIB, 9 HATCH), çizim kaydı |
| CloudConvert | — | — | Ücretsiz günlük kota (10 kredi) dolduğu için dönüştürmedi |

İkinci ölçüm, 08.12.2026: `DOĞALGAZ TESİSATI … -26.01.2023.dwg` (3,4 MB) →
27,5 MB DXF, AC1032, 9,78 sn, audit 0 hata.

Karar: yerel `accoreconsole`. İnternet gerekmez, kaynak DWG'ye dokunmaz, çıktıyı
AutoCAD'in kendi denetimi doğrular.

## Kullanım

```powershell
python Otomasyon\cad\dwg_dxf.py "C:\yol\dosya.dwg"
python Otomasyon\cad\dwg_dxf.py "C:\yol\klasor" -o "C:\cikti" --surum R2018
python Otomasyon\cad\dwg_dxf.py a.dwg b.dwg --json
```

Çıktı, `-o` verilmezse DWG'nin yanına `<ad>.dxf` olarak yazılır.

Elle, ajan olmadan çalıştırma. Betik ile DWG aynı klasörde olmak zorunda değil;
dosyanın tam yolu verilir:

```
cd C:\Alfred\Otomasyon\cad
py dwg_dxf.py "C:\Users\karac\Downloads\herhangi.dwg"

# veya başka bir klasörden:
py C:\Alfred\Otomasyon\cad\dwg_dxf.py "D:\Projeler\herhangi.dwg"
```

Yalnızca dosya adı verilirse (`py dwg_dxf.py herhangi.dwg`) dosya, komutun
çalıştırıldığı klasörde aranır. Bu yüzden tam yol vermek en güvenlisidir.

| Seçenek | Anlamı |
|---|---|
| `-o, --cikti` | Çıktı klasörü |
| `-s, --surum` | DXF sürümü: R12, 2000, 2004, 2007, 2010, 2013, 2018 (varsayılan 2018) |
| `-p, --hassasiyet` | Ondalık hassasiyet 0-16 (varsayılan 16) |
| `--uzerine-yaz` | Var olan DXF'in üzerine yaz |
| `--alt-klasor` | Klasör girdisinde alt klasörleri de tara |
| `--denetleme` | ezdxf denetimini atla (daha hızlı) |
| `--json` | Sonucu JSON yaz |

Çıkış kodu: 0 hepsi başarılı, 1 en az bir dosya başarısız, 2 kullanım hatası.

## Güvenlik kuralları

- Kaynak DWG **değiştirilmez**: dosya geçici klasöre kopyalanır, çıkışta
  `QUIT`/`Y` ile değişiklikler atılır ve dosyanın SHA-256 özeti iş öncesi/sonrası
  karşılaştırılır. Değişmişse dönüşüm başarısız sayılır.
- **Türkçe karakterli dosya adları**: `accoreconsole` betiği ASCII okuduğu için
  dönüşüm geçici klasörde `girdi.dwg`/`cikti.dxf` adlarıyla yapılır; DXF sonra
  asıl hedefe taşınır. Kaynak ve hedef adlarında Türkçe karakter serbesttir.
- Çıktı doğrulanmadan "başarılı" denmez: dosya var mı, boş mu, `$ACADVER`
  beklenen sürüm mü, `AUDIT` kaç hata buldu.
- Var olan DXF sessizce ezilmez; `--uzerine-yaz` gerekir.
- `accoreconsole.exe` otomatik bulunur (`C:\Program Files\Autodesk\AutoCAD *`).
  Yolu zorlamak için `ALFRED_ACCORECONSOLE` ortam değişkeni veya
  `--accoreconsole` kullanılır.

## Test

```powershell
python -m unittest discover -s C:\Alfred\Otomasyon\cad -p "test_*.py"
```

Testler AutoCAD gerektirmez; sahte bir `accoreconsole` çalıştırıcısı ile uçtan
uca dönüşümü, sürüm/birim okumayı, üzerine yazma korumasını ve çıkış kodlarını
doğrular.

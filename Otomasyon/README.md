# Otomasyon

Alfred'in LLM'e bağlı olmayan, doğrudan çalıştırılabilen araçları. Her araç kendi
klasöründe, kendi testleriyle durur; kasa (`AlfredObsidian`) bu araçlar için
salt okunurdur.

| Klasör | Araç | Ne yapar |
|---|---|---|
| `mekanik-birim-fiyat/` | `csb.py` | CSB aylık mekanik birim fiyat PDF'ini indirir, ayrıştırır, Excel + JSON üretir, e-posta ile gönderir. VPS'te systemd timer ile çalışır. |
| `belge/` | `belge_oku.py` | PDF/DOCX/XLSX → Markdown. Taranmış PDF'te OCR (tesseract). |
| `ceviri/` | `build_translation_docx.py` | JSON spec → tek/iki sayfalı Word çeviri belgesi. |
| `kasa/` | `saglik_kontrol.py` | Kasa sağlık raporu: frontmatter, bağlantı, adlandırma. Salt okunur. |
| `cad/` | `dwg_dxf.py` | DWG → DXF dönüşümü; yerel AutoCAD `accoreconsole` ile. |
| `mail/` | `agentmail_telegram.py` | AgentMail kutusunu WebSocket ile dinler; yeni mailde Telegram bildirimi (`@AlfredOpenCodeBot`). Mail gövdesi okunmaz. |
| `bildirim/` | `tg_bildirim.py` | Ortak Telegram bildirim modülü: tek satır mesajı Bot API ile yollar, günlük tutar. CLI: `python tg_bildirim.py "mesaj"`. |
| `telegram/` | `telegram_bridge.py` | VPS'te Şef'in Telegram mesajlarını OpenCode ajanına iletir, cevabı geri yollar. Yalnız izinli sohbeti işler. Yerel bilgisayar kapalıyken çalışır. |

## Kullanım

Yerelde:

```powershell
python C:\Alfred\Otomasyon\belge\belge_oku.py <dosya> --json
python C:\Alfred\Otomasyon\ceviri\build_translation_docx.py C:\Alfred\Otomasyon\ceviri\ornek_spec.json --single-page
python C:\Alfred\Otomasyon\kasa\saglik_kontrol.py
```

Sunucuda (konteyner içinde, `/app` salt okunur, veri `/veri`):

```bash
docker exec alfred python /app/Otomasyon/kasa/saglik_kontrol.py --kasa /app/AlfredObsidian
```

## Test

```powershell
python -m unittest discover -s C:\Alfred\Otomasyon\belge  -p "test_*.py"
python -m unittest discover -s C:\Alfred\Otomasyon\ceviri -p "test_*.py"
python -m unittest discover -s C:\Alfred\Otomasyon\kasa   -p "test_*.py"
python -m unittest discover -s C:\Alfred\Otomasyon\mail   -p "test_*.py"
python -m unittest discover -s C:\Alfred\Otomasyon\bildirim -p "test_*.py"
python -m unittest discover -s C:\Alfred\Otomasyon\cad    -p "test_*.py"
python C:\Alfred\Otomasyon\mekanik-birim-fiyat\dogrula_testleri.py
```

## Kurallar

- Araçlar kasa notlarını **değiştirmez**; rapor üretir, Alfred uygular.
- Anahtar ve adres koda gömülmez: ortam değişkeni veya `ayarlar.json`.
- Ağ erişimi yalnız `mekanik-birim-fiyat`, `mail` ve posta gönderiminde vardır.
- Testi zayıflatmak yasak: testi geçirmek için assert kaldırılmaz, `skip` eklenmez.

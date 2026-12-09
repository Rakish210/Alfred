# Alfred — ikinci beyin

Bu depo, Şef'in kişisel ikinci beynidir. Obsidian kasası + Alfred ajanının
çalışma alanı tek ağaçta durur.

## Yapı

| Yol | İçerik |
|---|---|
| `AlfredObsidian/` | Obsidian kasası (notlar) |
| `AlfredObsidian/00_Gelen` | Yakalama kutusu — ham notlar |
| `AlfredObsidian/01_Gunluk` | `YYYY-MM-DD.md` günlük notlar |
| `AlfredObsidian/02_Notlar` | Kalıcı notlar, düz havuz |
| `AlfredObsidian/05_Arsiv` | Biten / geçersiz notlar |
| `AlfredObsidian/90_Sistem` | Kurallar, şablonlar |
| `.opencode/` | Alfred'in personası, skill'leri, komutları |
| `AGENTS.md` | Çalışma alanı talimatları |
| `opencode.jsonc` | OpenCode yapılandırması |
| `_eski/` | Eski Alfred kurulumu — **dokunulmaz arşiv** |

## Kurallar

Tek kaynak: `AlfredObsidian/90_Sistem/AI-Kurallar.md`. Bu dosya OpenCode
tarafından otomatik yüklenir.

## Senkron

İki uç aynı defteri kullanır:

```
yerel Obsidian  --push-->  GitHub  --pull-->  VPS /srv/alfred
yerel Obsidian  <--pull---  GitHub  <--push---  Alfred (VPS)
```

VPS'te Alfred bir Docker container'ı içinde çalışır; zamanlanmış işler
systemd timer ile yürür. Kasa VPS'te `/srv/alfred` altında bir klondur.

VPS klonu her gün 06:30'da `alfred-repo-sync.timer` ile fast-forward edilir
(`git pull --ff-only`); aynı iş `alfred-mekanik-fiyat` sarmalayıcısını repodan
yeniler. VPS'te izlenen dosyada yerel değişiklik varsa senkron durur, hiçbir
şey ezilmez. Birimler: `Otomasyon/systemd/`.

## `_eski` hakkında

Eski kurulum (Hermes Agent, AgentMail, Wiki, 77 skill, 16 Python betiği)
silinmedi; tek klasörde toplandı. İçinden yeni yapıya taşınacak parçalar
zamanla seçilerek alınacak. Silmeden önce sorulur.

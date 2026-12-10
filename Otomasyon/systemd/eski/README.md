# Kaldırılan birimler (arşiv)

Bu klasördeki dört systemd birimi 10.12.2026'da VPS'ten kaldırıldı. Silinmedi,
birebir buraya alındı (SHA-256 eşleşmesi doğrulandı).

## Neden kaldırıldı

- `alfred-daily.service` ve `alfred-weekly.service` `static` idi; timer'ları
  `disabled` durumdaydı, journal'da hiç çalışma kaydı yoktu.
- `ExecStart` hedefleri `/srv/alfred/bin/daily-note.sh` ve
  `/srv/alfred/bin/weekly-review.sh` hiç var olmadı: diskte yok, depo git
  geçmişinde de yok (`git log --all -- bin` boş).
- Ritüeller kaybolmadı; `.opencode/skills/gunluk-not`,
  `.opencode/skills/haftalik-gozden-gecirme` ve `/gunluk`, `/haftalik`
  komutları üzerinden yürüyor.

## Geri getirmek istenirse

1. Dört dosyayı `/etc/systemd/system/` altına kopyala.
2. `daily-note.sh` ve `weekly-review.sh` scriptlerini yaz; LLM çağrısı
   gerektiği için `docker exec alfred opencode run ...` kullanılmalı, saf shell
   yetmez.
3. `systemctl daemon-reload` ve `systemctl enable --now alfred-daily.timer
   alfred-weekly.timer`.

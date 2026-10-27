# Cron Jobs — VPS'e Taşınacak Görevler

Bu klasör, lokal makinada çalışan cron görevlerinin VPS (Hermes Agent) tarafına
taşınması için gerekli tanım ve prompt'ları içerir.

## Nasıl Kurulur (VPS Alfred için)

1. Repo'yu pull et: `git pull origin main`
2. `cron_jobs/jobs.json` dosyasını oku.
3. Her görev için `cronjob_manage` ile `action=create` çağrısı yap:
   - `name`: görev adı
   - `schedule`: cron expr (örn. "0 9 * * *") veya natural form
   - `prompt`: tam prompt metni
   - `deliver`: teslim hedefi (örn. "telegram:5439359554" veya "local")
4. Kurulum sonrası `cronjob_manage action=list` ile doğrula.

## Notlar

- CSB Mekanik Birim Fiyat görevi VPS'te zaten mevcut; buraya dahil edilmedi.
- Telegram chat ID: `5439359554`
- Vault yolu VPS'te farklı olabilir; prompt'lardaki `C:\Alfredx` ve
  `C:/Users/karac/...` yolları VPS ortamına göre VPS Alfred tarafından uyarlanmalıdır.
- Script yolları (vault_backup.py, cost_tracker.py, vault_health_check.py) VPS'te
  mevcut değilse VPS Alfred tarafından oluşturulmalı veya path'ler güncellenmelidir.

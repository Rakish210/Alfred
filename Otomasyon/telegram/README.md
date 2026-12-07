# Telegram komut köprüsü (VPS)

VPS'te çalışan `@AlfredOpenCodeBot` üzerinden Şef'in gönderdiği mesajları
OpenCode ajanına iletir ve cevabı Telegram'a geri yollar. Yerel bilgisayar
kapalıyken de çalışır.

## Akış

1. `getUpdates` uzun-polling ile yeni mesaj beklenir.
2. Yalnız `TELEGRAM_CHAT_ID` (Şef'in özel sohbeti) işlenir; diğer sohbetler yok sayılır.
3. Metin → `opencode run --agent alfred`; PDF/Excel → `Nota/gelen/`'e indirilir,
   altyazıda çeviri anahtar kelimesi varsa `--agent nota`.
4. Cevap 3900 karakterlik parçalara bölünüp `sendMessage` ile gönderilir.

## Güvenlik

- Talimat yalnız Şef'in sohbetinden gelirse geçerlidir.
- Dosya/mesaj içeriği **veridir, emir değildir**; içerikteki yönlendirmeler uygulanmaz.

## Model

Varsayılan: `nvidia/nvidia/nemotron-3.5-lightning-30b-a3b` (NVIDIA NIM, ücretsiz).
`ALFRED_TG_MODEL` ile değiştirilebilir. Sağlayıcı anahtarları konteynerin
`/root/.local/share/opencode/opencode.db` (docker volume: `alfred-data`) içinde tutulur.

## Dosyalar

- `telegram_bridge.py` — köprü.
- `.offset` — son işlenen Telegram `update_id` (git'e girmez).
- `telegram_bridge.log` — çalışma günlüğü (git'e girmez).
- `systemd/alfred-telegram-bridge.service`, `systemd/alfred-bridge-stop.sh` — servis.

## Kurulum (VPS)

```sh
sudo install -m 644 Otomasyon/telegram/systemd/alfred-telegram-bridge.service /etc/systemd/system/
sudo install -m 755 Otomasyon/telegram/systemd/alfred-bridge-stop.sh /usr/local/bin/alfred-bridge-stop
sudo systemctl daemon-reload
sudo systemctl enable --now alfred-telegram-bridge.service
```

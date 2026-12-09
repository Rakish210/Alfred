#!/bin/sh
# CSB Mekanik Birim Fiyat — tek seferlik konteyner çalıştırıcısı.
#
# Görev LLM'den bağımsızdır: her çalıştırmada imajdan geçici bir konteyner açar,
# işi bitince siler (--rm). Kod salt-okunur, veri yazılabilir bağlanır; sırlar
# yalnızca --env-file ile verilir, imaja gömülmez.
#
# Kullanım:
#   /usr/local/bin/alfred-mekanik-fiyat                  # içinde bulunulan ay
#   /usr/local/bin/alfred-mekanik-fiyat --ay 2027-01    # belirli ay
#   /usr/local/bin/alfred-mekanik-fiyat --kuru          # e-posta göndermeden
#
# Bildirim: ortak Telegram modülü (`Otomasyon/bildirim/tg_bildirim.py`) salt
# okunur olarak /bildirim altına bağlanır; görev `calistir.py` üzerinden
# `/bildirim` yolunu sys.path'e ekleyip aynı bildirim yolunu kullanır.
# Telegram anahtarları --env-file ile gelir.
#
# Çıkış kodları calistir.py ile aynıdır (0–5).
set -eu

KOD_DIZIN=/srv/alfred/Otomasyon/mekanik-birim-fiyat
BILDIRIM_DIZIN=/srv/alfred/Otomasyon/bildirim
VERI_DIZIN=/srv/alfred/veri
ENV_DOSYA=/srv/alfred-stack/.env
IMAJ=alfred:latest

if [ ! -f "$ENV_DOSYA" ]; then
    echo "HATA: $ENV_DOSYA yok (AGENTMAIL_API_KEY gerekli)" >&2
    exit 2
fi

exec docker run --rm \
    --name alfred-mekanik-fiyat \
    --env-file "$ENV_DOSYA" \
    -e ALFRED_VERI=/veri/mekanik-birim-fiyat \
    -e TZ=Europe/Istanbul \
    -e HOME=/tmp \
    --user 1001:1001 \
    --memory 2g \
    --memory-swap 3g \
    --cpus 1.0 \
    -v "$KOD_DIZIN":/app:ro \
    -v "$BILDIRIM_DIZIN":/bildirim:ro \
    -v "$VERI_DIZIN":/veri \
    -w /app \
    "$IMAJ" \
    /opt/venv/bin/python calistir.py "$@"

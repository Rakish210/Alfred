#!/bin/sh
# Konteyner icindeki Telegram kopru surecini /proc uzerinden bulup sonlandirir.
# Konteynerde pkill/pgrep yok. Desen python yoluna sabitlenir; aksi halde bu
# tarama kabugunun kendi cmdline'i de desene uyup kendini oldurebilir.
exec /usr/bin/docker exec alfred sh -c 'for p in /proc/[0-9]*; do c=$(tr "\000" " " < "$p/cmdline" 2>/dev/null); case "$c" in "/opt/venv/bin/python /workspace/Otomasyon/telegram/telegram_bridge.py"*) kill "${p#/proc/}" 2>/dev/null || true;; esac; done'

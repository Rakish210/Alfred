#!/bin/sh
# Konteyner icindeki Telegram kopru surecini /proc uzerinden bulup sonlandirir.
# Konteynerde pkill/pgrep yok; cmdline'i eslesen python surecini hedefler.
exec /usr/bin/docker exec alfred sh -c 'for p in /proc/[0-9]*; do c=$(tr "\000" " " < "$p/cmdline" 2>/dev/null); case "$c" in *telegram_bridge.py*) kill "${p#/proc/}" 2>/dev/null || true;; esac; done'

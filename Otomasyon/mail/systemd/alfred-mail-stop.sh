#!/bin/sh
# Konteyner icindeki AgentMail dinleyicisini /proc uzerinden bulup sonlandirir.
# Konteynerde pkill/pgrep yok; cmdline'i tam eslesen python surecini hedefler.
exec /usr/bin/docker exec alfred sh -c 'for p in /proc/[0-9]*; do c=$(tr "\0" " " < "$p/cmdline" 2>/dev/null); case "$c" in "/opt/venv/bin/python /workspace/Otomasyon/mail/agentmail_telegram.py"*) kill "${p#/proc/}" 2>/dev/null || true;; esac; done'

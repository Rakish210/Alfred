#!/bin/sh
# Alfred repo senkronu — VPS'teki /srv/alfred klonunu ileri sarar.
#
# Amaç: masaüstünden push edilen kod, VPS'te zamanlanmış işler başlamadan
# önce hazır olsun. Yalnızca fast-forward yapılır; VPS'te izlenen dosyada
# yerel değişiklik varsa hiçbir şey ezilmez, servis hata verip durur.
#
# Sarmalayıcı (/usr/local/bin/alfred-mekanik-fiyat) repoda tutulur ama
# kurulu kopyası git ile güncellenmez; bu yüzden her senkronda yenilenir.
set -eu

REPO=/srv/alfred
SARMAYICI_KAYNAK="$REPO/Otomasyon/mekanik-birim-fiyat/systemd/alfred-mekanik-fiyat.sh"
SARMAYICI_HEDEF=/usr/local/bin/alfred-mekanik-fiyat

cd "$REPO"

if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "alfred-repo-sync: izlenen dosyada yerel degisiklik var, pull atlandi" >&2
    git status --short >&2
    exit 1
fi

git fetch --quiet origin main
git merge --ff-only --quiet origin/main

sudo -n install -m 755 "$SARMAYICI_KAYNAK" "$SARMAYICI_HEDEF"

echo "alfred-repo-sync: $(git rev-parse --short HEAD) $(git log -1 --pretty=%s)"

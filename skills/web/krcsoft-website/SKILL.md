---
name: krcsoft-website
description: "Use when managing krcsoft.tech site content and pages."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [website, nginx, traefik, vps, krcsoft]
    related_skills: [vps-docker-stacks]
---

# krcsoft.tech — Website Management

## When to Use

Use when the user asks about the krcsoft.tech website: content edits, new pages, navigation, design changes, deployment, or Traefik/nginx routing.

## Overview

Static HTML site (Turkish) for "krcsoft" — yazılım ve teknoloji çözümleri (web dev, consulting, automation). Hosted on VPS (srv2097541) via nginx:alpine behind Traefik with Let's Encrypt TLS.

## Infrastructure

- **Domain:** krcsoft.tech (+ www.krcsoft.tech)
- **VPS:** 187.126.16.113, Ubuntu 24.04, SSH port 22, user deploy, key /opt/data/.ssh/id_ed25519
- **Container:** `krcsoft-site-web-1` (nginx:alpine), compose project `krcsoft-site`
- **Compose file:** `/docker/krcsoft-site/docker-compose.yml` on VPS
- **Web root (host):** `/docker/krcsoft-site/html/` (bind-mounted ro into container at /usr/share/nginx/html)
- **Traefik router:** `krcsoft` — rule `Host(krcsoft.tech) || Host(www.krcsoft.tech)`, entrypoint websecure, certresolver letsencrypt, backend port 80

## Files

- `index.html` — Ana sayfa (hero + 3 özellik kartı: Hızlı/Güvenli/Ölçeklenebilir)
- `hakkimizda.html` — Hakkımızda (açıklama, istatistikler: 10+ proje, 5+ yıl, %100 memnuniyet)
- `hizmetler.html` — Hizmetler (Web Geliştirme, Yazılım Danışmanlığı, Otomasyon)
- `muhendislik-hesaplamalari.html` — Mühendislik hesaplamaları (client-side JS). Categories: Mekanik / Elektrik / Yardımcı / Tümü (client-side filter). Modules: Birim Çevirici, Isı Kaybı, Boru Basınç Kaybı, Pompa, Alan/Hacim, Kablo Kesit, Aktif Güç, Aktif Güce Göre Akım/Sigorta, Trafo Şalter, Maliyet Tahmini, Yapısal Hesap. Each module is a card with inputs + calculate button + result display.

No 404 page, no sitemap, no robots.txt currently.

## Design conventions (current palette — byte-sphere.net inspired)

- Dark theme: bg #050510, card rgba(15,23,42,0.6), text #f8fafc, muted #94a3b8, accent #00f0ff (cyan), accent2 #7000ff (purple), border rgba(0,240,255,0.2)
- Fonts: body 'Inter', sans-serif; headings 'Orbitron', sans-serif (loaded via Google Fonts)
- Layout: sticky header (logo + nav), max-width 1100px containers, responsive (768px breakpoint)
- Language: Turkish (lang="tr"), UTF-8
- Images: picsum.photos placeholders (seeded) — replace with real assets when available
- Footer: © 2026 krcsoft.tech — Tüm hakları saklıdır.
- Nav (header), consistent across all pages: Ana Sayfa, Hizmetler, Hakkımızda, Hesaplamalar. Each page marks its own link with `class="active"`.

## Pitfalls

- Nav consistency: every page's header must include the SAME set of nav links (Ana Sayfa, Hizmetler, Hakkımızda, Hesaplamalar). A new page added without updating nav on all existing pages leaves 'Ana Sayfa' (or the new page) missing on some pages.
- Active page: mark the current page's nav link with `class="active"` and style `.nav a.active` bright (match hover brightness) plus a subtle bottom border, so the active tab is visible even without hover.
- Color changes must be applied to `:root` variables AND any inline color references (header rgba, SVG stroke, button text) — updating only `:root` leaves stale colors.
- When writing HTML over SSH (heredoc/python), never emit backslash-escaped quotes (`\"`) inside attribute values — they land literally in the file and break HTML parsing, so `getElementById` returns null and calc buttons silently fail. Write raw quotes; if a tool escapes them, sed `s/\\"/"/g` to clean up.
- After edits, scan for stray quote characters (`"`) left outside tags/comments (e.g., a lone `"` after an HTML comment) — they render as visible text on the page. Grep the file for `\"` and remove any that are not inside a quoted attribute.
- For grid card layouts, use `display: flex; flex-direction: column` on `.card` and `margin-top: auto` on the button so cards in the same row have equal height and buttons align at the bottom.
- Every JS calc function must reference input/result element IDs that actually exist in its card's HTML. A mismatch (e.g. function expects `ts-u` but card has `ts-u` typo) silently fails with 'Cannot read properties of null'. After adding a module, call the function once in-browser and check the result div is populated.
- Bind mount is read-only (`ro`); content edits are live without container restart, but nginx config changes require a container restart.

## Update workflow

1. Edit HTML files in `/docker/krcsoft-site/html/` on VPS (via SSH or scp).
2. nginx reads from bind mount (ro) — changes are live on next request; no container restart needed for content edits. Restart only if nginx config changes.
3. Verify with `curl -s https://krcsoft.tech/` or browser.
4. Keep design consistency: reuse CSS variables, header/footer structure, responsive breakpoints.
5. For new pages: create `<page>.html`, add nav link in all pages' header.

## SSH access

```bash
ssh -p 22 -i /opt/data/.ssh/id_ed25519 deploy@187.126.16.113
```

## Notes

- Site is static (no backend, no DB). All content is plain HTML.
- User manages content changes via instructions to Alfred; Alfred edits files over SSH.
- Do not change Traefik/nginx routing without explicit request.

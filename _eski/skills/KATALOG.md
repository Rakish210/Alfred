# Skill Kataloğu

Bu dosya katalogdur; skill dosyaları yerinde kalır. 77 skill, 8 ana başlık (2026-11-24: `agentmail-integration` `agentmail` içine birleştirilerek silindi). Katalog yalnızca rehber amaçlıdır; bir SKILL.md dosyası olmadığı için Hermes bunu skill olarak tanımaz.

## 1. Şef'e özel kurallar ve ajanlar

- **alfred-conventions** — Use as Alfred: delegation, KK rule, model selection, safety. — yolu: autonomous-ai-agents/alfred-conventions/SKILL.md
- **hermes-agent** — Use, configure, theme, extend, and orchestrate Hermes Agent. — yolu: autonomous-ai-agents/hermes-agent/SKILL.md
- **claude-code** — Delegate coding to Claude Code CLI (features, PRs). — yolu: autonomous-ai-agents/claude-code/SKILL.md
- **codex** — Delegate coding to OpenAI Codex CLI (features, PRs). — yolu: autonomous-ai-agents/codex/SKILL.md
- **opencode** — Delegate coding to OpenCode CLI (features, PR review). — yolu: autonomous-ai-agents/opencode/SKILL.md
- **computer-use** — Drive the desktop background-first; escalate on signal. — yolu: autonomous-ai-agents/computer-use/SKILL.md
- **model-router** — Use when selecting an AI model by difficulty with fallback. — yolu: autonomous-ai-agents/model-router/SKILL.md
- **csb-mekanik-birim-fiyat** — Use when running the monthly CSB birim fiyat task. — yolu: productivity/csb-mekanik-birim-fiyat/SKILL.md
- **krcsoft-website** — Use when managing krcsoft.tech site content and pages. — yolu: web/krcsoft-website/SKILL.md
- **vault-rag** — Use when searching Alfredx vault with TF-IDF RAG. — yolu: research/vault-rag/SKILL.md
- **command-shortcuts** — Use when user adds or invokes command shortcuts (e.g. csa). — yolu: productivity/command-shortcuts/SKILL.md
- **quality-standards** — Use for data/file/email tasks. Prevents fabricated data. — yolu: productivity/quality-standards/SKILL.md

## 2. Kod ve yazılım

- **github** — GitHub via gh CLI: PRs, issues, reviews, repos, auth. — yolu: software-development/github/SKILL.md
- **simplify-code** — Parallel 4-agent cleanup of recent code changes. — yolu: software-development/simplify-code/SKILL.md
- **script-inventory-audit** — Audit scripts and system artifacts: status, deps, disposal. — yolu: software-development/script-inventory-audit/SKILL.md
- **codebase-inspection** — Inspect codebases w/ pygount: LOC, languages, ratios. — yolu: software-development/codebase-inspection/SKILL.md
- **node-inspect-debugger** — Debug Node.js via --inspect + Chrome DevTools Protocol CLI. — yolu: software-development/node-inspect-debugger/SKILL.md
- **test-driven-development** — TDD: enforce RED-GREEN-REFACTOR, tests before code. — yolu: software-development/test-driven-development/SKILL.md
- **spike** — Throwaway experiments to validate an idea before build. — yolu: software-development/spike/SKILL.md
- **systematic-debugging** — 4-phase root cause debugging: understand bugs before fixing. — yolu: software-development/systematic-debugging/SKILL.md
- **dogfood** — Exploratory QA of web apps: find bugs, evidence, reports. — yolu: software-development/dogfood/SKILL.md
- **inspecting-hermes-desktop-dom** — Read the live Hermes desktop DOM/CSS over CDP. — yolu: software-development/inspecting-hermes-desktop-dom/SKILL.md
- **hermes-agent-skill-authoring** — Author in-repo SKILL.md files: frontmatter and structure. — yolu: software-development/hermes-agent-skill-authoring/SKILL.md
- **requesting-code-review** — Pre-commit review: security scan, quality gates, auto-fix. — yolu: software-development/requesting-code-review/SKILL.md
- **python-debugpy** — Debug Python: pdb REPL + debugpy remote (DAP). — yolu: software-development/python-debugpy/SKILL.md

## 3. Doküman ve ofis

- **airtable** — Airtable REST API via curl. Records CRUD, filters, upserts. — yolu: productivity/airtable/SKILL.md
- **docx** — Create, read, edit, template, and review Word .docx files. — yolu: productivity/docx/SKILL.md
- **powerpoint** — Create, read, edit .pptx decks with python-pptx. — yolu: productivity/powerpoint/SKILL.md
- **notion** — Notion API + ntn CLI: pages, databases, markdown, Workers. — yolu: productivity/notion/SKILL.md
- **box** — Box manages cloud files, sharing, search, and metadata. — yolu: productivity/box/SKILL.md
- **pdf** — PDF files: create, read, merge, fill, OCR, edit text. — yolu: productivity/pdf/SKILL.md
- **document-to-action-items** — Extract cited obligations, deadlines, tasks from documents. — yolu: productivity/document-to-action-items/SKILL.md
- **google-workspace** — Gmail, Calendar, Drive, Docs, Sheets via gws CLI or Python. — yolu: productivity/google-workspace/SKILL.md
- **xlsx** — Create, read, edit Excel .xlsx workbooks and CSVs. — yolu: productivity/xlsx/SKILL.md
- **spreadsheet-template-authoring** — Use when creating Excel templates with openpyxl. — yolu: productivity/spreadsheet-template-authoring/SKILL.md
- **technical-translation** — Use when Nota translates TR/EN/RU technical texts. — yolu: translation/technical-translation/SKILL.md
- **ru-en-translation-docs** — Use when translating scanned RU documents into Word. — yolu: translation/ru-en-translation-docs/SKILL.md
- **obsidian** — Read, search, create, and edit notes in the Obsidian vault. — yolu: note-taking/obsidian/SKILL.md

## 4. Araştırma ve bilgi

- **arxiv** — Search arXiv papers by keyword, author, category, or ID. — yolu: research/arxiv/SKILL.md
- **competitor-news-monitor** — Watch named companies for material news; cited digests. — yolu: research/competitor-news-monitor/SKILL.md
- **grounded-citations** — Ground answers and documents in cited, verifiable sources. — yolu: research/grounded-citations/SKILL.md
- **llm-wiki** — Karpathy's LLM Wiki: build/query interlinked markdown KB. — yolu: research/llm-wiki/SKILL.md
- **maps** — Geocode, POIs, routes, timezones via OpenStreetMap/OSRM. — yolu: productivity/maps/SKILL.md
- **product-price-monitor** — Watch product, flight, or listing prices; alert on target. — yolu: productivity/product-price-monitor/SKILL.md

## 5. İletişim, notlar ve planlama

- **agentmail** — AgentMail inbox: REST/CLI referansı, gönderim, forward, temizlik + Alfred kuralları. — yolu: email/agentmail/SKILL.md
- **email-inbox-triage** — Triage an inbox: prioritize threads, draft replies safely. — yolu: email/email-inbox-triage/SKILL.md
- **himalaya** — Himalaya CLI: IMAP/SMTP email from terminal. — yolu: email/himalaya/SKILL.md
- **apple-notes** — Manage Apple Notes via memo CLI: create, search, edit. — yolu: apple/apple-notes/SKILL.md
- **apple-reminders** — Apple Reminders via remindctl: add, list, complete. — yolu: apple/apple-reminders/SKILL.md
- **findmy** — Track Apple devices/AirTags via FindMy.app on macOS. — yolu: apple/findmy/SKILL.md
- **imessage** — Send and receive iMessages/SMS via the imsg CLI on macOS. — yolu: apple/imessage/SKILL.md
- **teams-meeting-pipeline** — Teams meeting summaries, job replay, Graph subscriptions. — yolu: productivity/teams-meeting-pipeline/SKILL.md
- **desktop-app-roadmap** — Use when planning a complex desktop app roadmap. — yolu: productivity/desktop-app-roadmap/SKILL.md
- **weekly-review-planning** — Weekly reset: commitments, stalled work, next-week plan. — yolu: productivity/weekly-review-planning/SKILL.md
- **meeting-action-items** — Turn meeting notes into cited decisions, owners, tickets. — yolu: productivity/meeting-action-items/SKILL.md

## 6. Altyapı ve VPS

- **vps-docker-stacks** — Use when inspecting or managing VPS Docker Compose stacks. — yolu: devops/vps-docker-stacks/SKILL.md
- **vps-ssh-hardening** — Use when hardening VPS SSH: user, keys, sudo, disable root, firewall, fail2ban, port change. — yolu: devops/vps-ssh-hardening/SKILL.md
- **sdlc-review** — Review Kanban handoffs and route verified outcomes. — yolu: devops/sdlc-review/SKILL.md
- **storage-cleanup** — Use when auditing or freeing disk space on container/VPS. — yolu: software-development/storage-cleanup/SKILL.md
- **vps-cad-dwg-processing** — Use when processing CAD/DWG files on VPS: DWG→DXF, BOM. — yolu: software-development/vps-cad-dwg-processing/SKILL.md

## 7. Yaratıcı ve görsel

- **canva** — Use when working with the user Canva account. — yolu: creative/canva/SKILL.md
- **architecture-diagram** — Dark-themed SVG architecture/cloud/infra diagrams as HTML. — yolu: creative/architecture-diagram/SKILL.md
- **ascii-video** — ASCII video: convert video/audio to colored ASCII MP4/GIF. — yolu: creative/ascii-video/SKILL.md
- **baoyu-infographic** — Infographics: 21 layouts x 21 styles (信息图, 可视化). — yolu: creative/baoyu-infographic/SKILL.md
- **claude-design** — Design one-off HTML artifacts (landing, deck, prototype). — yolu: creative/claude-design/SKILL.md
- **design-md** — Author/validate/export Google's DESIGN.md token spec files. — yolu: creative/design-md/SKILL.md
- **humanizer** — Humanize text: strip AI-isms and add real voice. — yolu: creative/humanizer/SKILL.md
- **manim-video** — Manim CE animations: 3Blue1Brown math/algo videos. — yolu: creative/manim-video/SKILL.md
- **p5js** — p5.js sketches: gen art, shaders, interactive, 3D. — yolu: creative/p5js/SKILL.md
- **popular-web-designs** — 54 real design systems (Stripe, Linear, Vercel) as HTML/CSS. — yolu: creative/popular-web-designs/SKILL.md
- **songwriting-and-ai-music** — Songwriting craft and Suno AI music prompts. — yolu: creative/songwriting-and-ai-music/SKILL.md

## 8. Web ve medya

- **xurl** — X/Twitter via xurl CLI: raw post search, posting, DM, media. — yolu: social-media/xurl/SKILL.md
- **gif-search** — Search/download GIFs from Tenor via curl + jq. — yolu: media/gif-search/SKILL.md
- **songsee** — Audio spectrograms/features (mel, chroma, MFCC) via CLI. — yolu: media/songsee/SKILL.md
- **youtube-content** — YouTube transcripts to summaries, threads, blogs. — yolu: media/youtube-content/SKILL.md
- **blocked-page-recovery** — Use when a fetch fails: 403/429, paywall, WAF, bot wall. — yolu: web/blocked-page-recovery/SKILL.md
- **web-file-conversion** — Use when converting files via browser-based converters. — yolu: web/web-file-conversion/SKILL.md

---

Not: 5 skill `skills_list` tarafından gösterilmiyor (macOS-only 4 + sdlc-review); bu dosyada yine listelenir.

## Kurulum — yeni Hermes instance için

Skill'ler vault'ta tek kaynak tutuluyor. Yeni bir instance açıldığında şu iki ayarı çalıştır:

```bash
hermes config set skills.create_dir /opt/data/Alfredx/skills
hermes config set skills.external_dirs '[/opt/data/Alfredx/skills]'
hermes config get skills
```

Sonra `skills_list` ile kategori alanlarının dolu olduğunu kontrol et. Eski `/opt/data/skills` dizininde skill kopyası BIRAKMA — vault kopyasını gölgeler. Ayrıntı: `alfred-conventions` → `references/skill-storage.md`.

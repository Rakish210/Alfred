---
name: desktop-app-roadmap
description: "Use when planning a complex desktop app roadmap."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [roadmap, desktop-app, mvp, modular, architecture, planning]
---

# Desktop App Roadmap Planning

## When to Use

Use when the user wants a roadmap for a complex desktop application (especially Electron + Python backend, CAD/engineering tools, BOM/BOQ, AutoCAD integration). This skill encodes the MVP-first, modular approach that prevents scope creep and rework.

## Standing rules

1. **MVP-first:** Define one end-to-end workflow first (input → calculate → export → report). Do not start with all modules.
2. **Modular architecture:** Design modules as independent packages (A: standalone folders with dynamic menu) so new modules can be added without changing the core. Migrate to a registry (B) when module count grows.
3. **Data model before UI:** Define the core data model (e.g., BOM: materials, blocks, bom_items) before building UI. Changing the data model later forces rework.
4. **UI layout first:** Decide layout (sidebar, form panel, result/preview, top bar) before coding. Layout changes are expensive.
5. **AutoCAD integration last:** DXF export (ezdxf) first, COM/ActiveX (live drawing) later. AutoCAD integration is the riskiest, most platform-dependent part.
6. **AI support user-controlled:** Provide levels (manual / AI suggestion / AI auto-calculate / AI automation) that the user can toggle per step.
7. **Performance from day one:** SQLite optimization (index, WAL), async IPC, lazy loading for large datasets.
8. **User-managed assets:** Block/image libraries must be user-editable (add, remove, replace, categorize) with automatic thumbnails.
9. **i18n from the start:** UI 100% in user's language (Turkish), but code variables 100% English, code comments 100% Turkish. Prepare infrastructure for additional languages (English, Russian).
10. **Coding standards:** No hardcoded data, no spaghetti code, no code duplication. Modular clean structure. Variable names English only (e.g., `size` not `olcu`). Code comments in the user's language (Turkish); UI 100% in the user's language.
11. **Offline-first:** Core functionality must work without internet. No CSS/JS CDN dependencies; bundle assets locally. Internet only for optional AI support and cloud sync. CSS dependency is forbidden; bundle all styles locally.
12. **Excel single sheet:** BOM and BOQ in one sheet with columns: Poz No, Malzeme Kodu, Malzeme Adı, Blok Kodu, Ölçü, Ölçü Birim, Miktar, Miktar Birim, Birim Fiyat, Toplam. Toplam = Miktar × Birim Fiyat (auto).
13. **Visual management:** Images in `images/` with category subfolders. Auto-thumbnail (128×128) + original on upload. UI shows thumbnail only; large view optional. User can add/replace images.
14. **Data migration:** Preserve data on schema changes. No legacy demo data import needed.
15. **Logging:** Debug in dev, info/warning in prod.
16. **Security:** Basic password auth sufficient (no encryption needed for non-sensitive data). Licensing/security hardening only in final phase.
17. **Documentation:** README + user guide (TR) in Faz 0; API docs + developer guide in Faz 2.
18. **CI/CD:** GitHub Actions (lint + test + build) in Faz 0; auto-release (installer + portable) + auto-update in Faz 2.
19. **UI theme:** Dark mode default + light mode toggle; blue/gray professional palette.

20. **Project management view:** Support both top-bar dropdown and separate project list screen; toggle active mode in settings.
21. **Configuration:** `config.yaml` for app settings (language, theme, ai_mode, project_view, log_level, DB path/backup); `.env` for secrets (never committed). Settings menu writes to config.yaml.
22. **Folder structure:** `src/main/` (Electron), `src/renderer/` (HTML/JS), `backend/` (Python), `modules/` (independent module packages), `data/` (SQLite + backups), `images/` (visual library), `blocks/` (AutoCAD library), `config/`, `tests/`, `docs/`, `package.json`.
23. **Faz 0 Definition of Done:** working Electron app + BOM/BOQ entry + single DXF export + PDF report + basic UI. All five must hold before Faz 0 is complete.
24. **Phased delivery:** each phase (Faz 0 → Faz 1 → Faz 2 → Faz 3) must produce a working, usable product before moving to the next. Do not start Faz N+1 until Faz N's Definition of Done is met.
25. **Iterative Q&A (user preference):** When the user asks for a roadmap/plan/design discussion, ask ONE focused question at a time and wait for the answer. Do not dump all questions at once. The user explicitly said "Sen sor ben söyleyeyim" — one question, one answer, then next.
26. **Vibecoding (AI-assisted coding):** The user will code via vibecoding (AI-assisted). The roadmap must be structured so a professional model can build the scaffold from it. Provide clear, modular, self-contained module specs. No spaghetti code, no hardcoded data.
27. **Dynamic structures over static:** User preferences and data relationships must be dynamic (DB-driven, user-editable), not hardcoded. Product-discipline relationships are many-to-many (product_disciplines table). Static code is forbidden for relationships.
28. **Standards database:** DIN, ISO, ASME, TSE standards for pipe diameters, valve standards, material standards. User-editable. Infrastructure for future countries (Russia, Kazakhstan) — add later, not now.
29. **CSB positions + unit prices:** All CSB positions and unit prices are in the program. Monthly updates. Birim fiyat hesaplama (CSB tarzı) is a core module.
30. **AutoCAD block library:** User-editable (add, remove, replace, categorize). NO/NC versions, custom symbols. AutoCAD open → live block insertion with direction + label (COM/ActiveX, Windows only). Blocked library is NOT static.
31. **Dynamic report templates:** Report templates (PDF/DOCX) are dynamic, not static. Starter templates provided, user can modify. BOM + BOQ + project info + total.
32. **First customers:** First customers are engineer friends — unlimited access + updates. Feedback loop drives revisions. Licensing/sales is Faz 4 (deferred). Git version/revision control throughout.
33. **Product categories:** Discipline-based (sıhhi, yangın, havalandırma, etc.) + general mechanical (common products: valve, pipe, pump). Products have a many-to-many relationship with disciplines.
34. **MechPro module list:** Heating+HVAC, Ventilation, Fire Protection, Medical Gas+Clean Room, Natural Gas, Solar Energy, Pool, Compressed Air, Sanitary, Insulation (TS 825), MT Helper Tools. (Elevator excluded.)

## Procedure

1. **Define scope and core problem.** One sentence: what problem does the app solve?
2. **Choose platform.** For HTML + Python with AutoCAD integration, prefer Electron (richer UI, COM/ActiveX). PyWebView is lighter but limited.
3. **Define MVP workflow.** One end-to-end flow (e.g., BOM input → calculation → DXF export → PDF report).
4. **Design data model.** Core entities and relationships. Example BOM model: `materials` (id, code, name, category, subcategory, unit, unit_price), `blocks` (id, block_code, block_name, image_path, dwg_path, description), `bom_items` (id, project_id, poz_no, material_id FK, block_id FK, size, size_unit, quantity, qty_unit, notes). BOQ = quantity × unit_price (auto-calculated). Use foreign keys.
5. **Design UI layout.** Sidebar (modules), form panel, result/preview, top bar (project selection). Project selection supports both dropdown and list view, toggleable in settings.
6. **Define module structure.** Independent packages (A) → registry (B) when scale grows.
7. **Plan integrations.** Excel import/export, AutoCAD DXF/COM, AI support.
8. **Plan testing.** Unit (pytest) → integration (IPC) → E2E (Playwright).
9. **Plan distribution.** Portable zip + installer (NSIS), auto-update (electron-updater).
10. **Plan backup/licensing.** Daily SQLite backup, manual export, MIT first, subscription later.

## Pitfalls

- **Scope creep kills demos.** Broad scope leads to half-finished demos. Lock MVP first, expand later.
- **Weak foundation.** Building features before the data model/UI layout is settled forces rework. Decide architecture first.
- **AutoCAD too early.** COM/ActiveX integration is complex; start with DXF export (ezdxf) and add live drawing later.
- **No test strategy.** Without tests, refactoring breaks silently. Add pytest from Faz 0.
- **No backup.** Data loss on first crash. Add daily SQLite backup from Faz 0.
- **User cannot manage assets.** Hardcoded block/image lists frustrate users. Make libraries user-editable.
- **AI forced, not optional.** AI should be toggleable per step, not mandatory.
- **Internet dependency creep.** Do not require internet for core features; bundle CSS/JS locally. Remote assets break offline use.
- **Data model changes late.** Changing SQLite schema after UI is built forces rework. Finalize entities and foreign keys before coding.
- **AutoCAD live drawing too early.** Start with DXF export; COM/ActiveX only after the core workflow is stable.
- **Static structures.** Do not hardcode product-discipline, block-discipline, or any relationship. Use many-to-many DB tables so users can add/remove/change at runtime. Static code breaks when the user's needs change.
- **Do not dictate implementation details.** The roadmap proposes stack/UI/framework; the professional model decides. Write 'öneri, karar uzman modelde' and never force a static mold.
- **Remove stale notes on request.** When the user says remove an out-of-scope note, remove it immediately; do not leave stale statements in the document.
- **No duplicate sections.** Consolidate repeated blocks (e.g., dynamic-structure principle stated multiple times) into one canonical section; repetition erodes trust in the document.
- **Missing module list.** Do not start with a vague "all mechanical engineering" scope. Lock the module list (heating+HVAC, ventilation, fire, medical gas+clean room, natural gas, solar, pool, compressed air, sanitary, insulation, MT helper tools) before coding. New modules are added via the plugin system, not by changing the core.

35. **Faz 0 includes one working module:** Beyond the BOM/BOQ + DXF + PDF + basic UI, Faz 0 must ship **one working calculation module** so both UI and module integration can be tested. Do not stop at an empty shell.
36. **Project location and version control:** Keep the project on the VPS (e.g. `/opt/data/Alfred_Projeler/<Project>`) and manage it with git (version + revision control) from day one.
37. **Stack and UI framework are recommendations, not mandates:** Propose the roadmap's stack and UI framework, but the professional model may adopt them verbatim or revise them. Do not force a static mold on the professional model.
38. **Delivery model:** The professional model/agent produces the first solid scaffold; Alfred saves it. Small revisions go to Byte; large revisions get external professional model support. Record this split in the roadmap.
39. **Module menu shows all modules:** In Faz 0, the sidebar lists every planned module (heating, ventilation, fire, etc.) dynamically — working ones enabled, not-yet-built ones shown disabled/placeholder. Do not hide unimplemented modules; the menu is the roadmap made visible. Static module lists are forbidden.
40. **First working module choice:** Pick one simple, BOM-aligned module as the Faz 0 proof-of-work module (e.g., Sanitary/Sıhhi Tesisat). It validates both UI and module integration without dragging in heavy physics.

## Example (MechPro)

- First working module (Faz 0): Sanitary (Sıhhi Tesisat) — validates UI + module integration.
- MVP: BOM input → calculation → DXF export → PDF report
- Data model: materials, blocks, bom_items, product_disciplines (many-to-many)
- UI: sidebar (modules), form, result/preview, top bar (project)
- Modules: A (independent packages) → B (registry)
- AutoCAD: A (DXF) → B (COM/ActiveX)
- AI: manual / suggestion / auto / automation (user toggle, user-controlled)
- MechPro modules: heating+HVAC, ventilation, fire protection, medical gas+clean room, natural gas, solar energy, pool, compressed air, sanitary, insulation (TS 825), MT helper tools. (Elevator excluded.)
- Standards: DIN, ISO, ASME, TSE + future (Russia, Kazakhstan)
- CSB: positions + unit prices in program, monthly update
- AutoCAD block library: user-editable, NO/NC versions, custom symbols, live insertion (COM/ActiveX)
- Report templates: dynamic (starter templates, user-modifiable)
- Product categories: discipline-based + general mechanical (common products: valve, pipe, pump)
- Product-discipline: many-to-many, dynamic (user can add/remove/change)
- First customers: engineer friends (unlimited access + updates), feedback-driven revisions
- Faz 4: licensing + sales (deferred)
- Git: version/revision control throughout
- Coding: vibecoding (AI-assisted), Electron + Python backend, modular packages

---
name: technical-translation
description: "Use when Nota translates TR/EN/RU technical texts."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [translation, nota, russian, technical, glossary]
    related_skills: [ru-en-translation-docs, alfred-conventions, docx]
---

# Nota — Technical Translation

## When to Use
- Any TR/EN/RU official correspondence or technical translation job delegated to **Nota**.
- Scanned Russian/Kazakh documents to Word: also load `ru-en-translation-docs` for the OCR + DOCX workflow.
- Preparation/code work for such jobs is **Byte**'s role, not Nota's.

## Standing rules
- Role definition lives in `/opt/data/Alfredx/agents_list.md` (Nota: Resmi Yazışma ve Teknik Çeviri Ajanı).
- Read `/opt/data/Alfredx/ceviri/terminoloji.yaml` FIRST on every job; apply its terms and style rules verbatim unless Şef overrides.
- Never fabricate unreadable text; mark uncertainty and ask Şef about conflicting variants.
- Standalone Kazakh headings are omitted from English output. Kazakh proper nouns embedded in a Russian sentence are rendered as Latin transliteration, not translated; translate from the Russian source only.
- Generate deliverables under `/opt/data/Alfredx/Belgeler/`; Alfred commits and pushes vault changes.

## Learning loop (the reason this skill exists)
1. Before the job: read the glossary and note the terms that apply.
2. During the job: use only approved terminology; if a new term or ambiguity appears, ask Şef rather than improvising.
3. After Şef approves a correction: append the term/rule to the glossary with date and source job; patch this skill if the lesson is general (not document-specific).
4. Next job starts from the accumulated glossary — no repeated learning from scratch.

## Pitfalls
- Do not equate a persona with a Hermes profile: unless a real profile named `nota` exists, Nota is a role loaded by this skill in a delegated subagent. State that honestly if asked.
- Free-model first; never switch to a paid model without explicit approval.
- Default deliverable is a single English-only page: run `build_translation_docx.py --single-page` and verify `page_count == 1`. Use the default two-page mode only when Şef explicitly asks for the original page.

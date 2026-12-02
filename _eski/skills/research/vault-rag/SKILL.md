---
name: vault-rag
description: "Use when searching Alfredx vault with TF-IDF RAG."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [rag, obsidian, vault, tfidf, search]
    related_skills: [obsidian]
---

# Vault RAG (TF-IDF)

## When to Use

- Need to find relevant notes in /opt/data/Alfredx before answering.
- User asks about past decisions, projects, or personal tasks.

## Procedure

1. Ensure index exists: `python3 /opt/data/Alfredx/scripts/rag_query.py build`
2. Query: `python3 /opt/data/Alfredx/scripts/rag_query.py "<query>"`
3. Read top chunks and use them as context.
4. Rebuild index after significant vault changes.

## Pitfalls

- Index is TF-IDF, not semantic; best for keywords/terms.
- Chunking is paragraph-based; very short notes may be skipped.
- Index auto-rebuilds via `.git/hooks/post-commit` and `post-merge` in the vault.
- After adding/removing notes outside git, run `rag_query.py build` manually.

#!/usr/bin/env python3
"""Lightweight TF-IDF RAG over the Alfredx Obsidian vault."""
import os, re, pickle, math
from pathlib import Path

VAULT = Path("/opt/data/Alfredx")
INDEX = VAULT / "rag_index.pkl"
STOP = set("ve veya ile için bir bu şu o da de mi mı mu mü ki ama ya veya".split())

def tokenize(text):
    text = text.lower()
    text = re.sub(r"[^a-z0-9çğıöşü\s]", " ", text)
    return [t for t in text.split() if len(t) > 2 and t not in STOP]

def chunk_file(path):
    text = path.read_text(encoding="utf-8", errors="ignore")
    # split into paragraphs
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks = []
    for p in paras:
        if len(p) < 40:
            continue
        chunks.append({"path": str(path.relative_to(VAULT)), "text": p})
    return chunks

def build():
    chunks = []
    for p in VAULT.rglob("*.md"):
        if ".git" in p.parts or ".obsidian" in p.parts:
            continue
        chunks.extend(chunk_file(p))
    # vocabulary
    df = {}
    tokenized = []
    for c in chunks:
        toks = tokenize(c["text"])
        tokenized.append(toks)
        for t in set(toks):
            df[t] = df.get(t, 0) + 1
    N = len(chunks)
    idf = {t: math.log((N + 1) / (df[t] + 1)) + 1 for t in df}
    vectors = []
    for toks in tokenized:
        tf = {}
        for t in toks:
            tf[t] = tf.get(t, 0) + 1
        vec = {t: (tf[t] / len(toks)) * idf.get(t, 0) for t in tf}
        vectors.append(vec)
    with open(INDEX, "wb") as f:
        pickle.dump({"chunks": chunks, "idf": idf, "vectors": vectors}, f)
    print(f"Indexed {len(chunks)} chunks from {len(set(c['path'] for c in chunks))} files -> {INDEX}")

def cosine(a, b):
    dot = sum(a.get(t, 0) * b.get(t, 0) for t in a)
    na = math.sqrt(sum(v*v for v in a.values()))
    nb = math.sqrt(sum(v*v for v in b.values()))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)

def search(query, k=5):
    if not INDEX.exists():
        build()
    data = pickle.load(open(INDEX, "rb"))
    chunks, idf, vectors = data["chunks"], data["idf"], data["vectors"]
    qtoks = tokenize(query)
    qtf = {}
    for t in qtoks:
        qtf[t] = qtf.get(t, 0) + 1
    qvec = {t: (qtf[t] / len(qtoks)) * idf.get(t, 0) for t in qtf} if qtoks else {}
    scored = sorted(enumerate(vectors), key=lambda x: cosine(qvec, x[1]), reverse=True)
    for idx, _ in scored[:k]:
        c = chunks[idx]
        print(f"\n--- {c['path']} (score {cosine(qvec, vectors[idx]):.3f}) ---")
        print(c["text"][:500])

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "build":
        build()
    else:
        q = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "vault yedekleme"
        search(q)
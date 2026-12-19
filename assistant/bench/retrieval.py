"""Does the search find the right section? Runs the real SQL function with the questions in queries.json.
python bench/retrieval.py   (DATABASE_URL and KB_DIR choose the index)"""
import json, os, statistics as st, sys, time
from pathlib import Path
import httpx
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
from hp import db, kb, rag
Q = json.loads((HERE / "queries.json").read_text())
H = httpx.Client(timeout=60)
E = [e for n in range(0, len(Q), 100) for e in rag.embed([q["q"] for q in Q[n:n + 100]], H)]
print(len(kb.ROWS), "sections,", len(Q), "questions")
for name, words, vec in (("words (BM25)", 1, 0), ("vectors", 0, 1), ("hybrid", 1, 1)):
    ranks, ms = [], []
    for q, e in zip(Q, E):
        t = time.monotonic(); ids = db.search_kb(list(set(kb.tokens(q["q"]))) if words else [], e if vec else None, 12); ms.append((time.monotonic() - t) * 1000)
        ranks.append(ids.index(q["id"]) + 1 if q["id"] in ids else 99)
    print(f"{name:14s}", " ".join(f"top{k} {100 * sum(r <= k for r in ranks) / len(Q):5.1f}%" for k in (1, 3, 5, 8, 12)), f"  SQL p50 {st.median(ms):.1f} ms, p95 {sorted(ms)[int(.95 * len(ms))]:.1f} ms")

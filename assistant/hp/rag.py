"""Hybrid retrieval: the model sees only the sections that matter for this message.

KB_MODE: "hybrid" (default) searches for every message; "full" puts the whole knowledge base in the cached prompt, which works
only while it is small; "auto" starts searching once the base is longer than KB_FULL_MAX characters.
"""
import os, re
import httpx
from . import charges, clock, db, kb, llm

MODE, FULL_MAX = os.getenv("KB_MODE", "hybrid"), int(os.getenv("KB_FULL_MAX", "60000"))
ON = MODE == "hybrid" or (MODE == "auto" and sum(len(r["text"]) for r in kb.ROWS.values()) > FULL_MAX)
EMBED_MODEL, DIMS, K = "text-embedding-3-large", 1024, int(os.getenv("KB_TOP_K", "30"))
EMBED_S = float(os.getenv("KB_EMBED_S", "0.7"))  # a slow vector is not waited for: the word search alone finds 97.8% in the first three

# Needed for nearly every turn, so they live in the cached prompt: policy, the buyable packs, the support channel.
ALWAYS = [i for i, r in kb.ROWS.items() if r["scope"] == "policy" or i in ("NET-01", "NET-02", "NET-09", "SUP-01")]
SYSTEM = (llm.RULES.replace("from the knowledge base below.", "from the knowledge base: the fixed sections at the end of this prompt and the sections found for this message, given before CONTEXT.")
          + " A search picks the sections shown for each message, so read all of them before answering: when several products fit the question, name each one, and when a section states that the information is missing, cite that section. Cite only sections you were shown.\n"
          + kb.render(ids=ALWAYS))
_ID = re.compile(r"\b[A-Z]{2,5}\d{0,3}-\d\d\b")
_http = httpx.Client(timeout=httpx.Timeout(EMBED_S, connect=1), limits=httpx.Limits(max_keepalive_connections=20, keepalive_expiry=240))

def warm():
    try: embed("Salam")
    except Exception: pass

def text(r): return f"{r['topic']}. {r['title']}. {r['text']}"  # the topic gives a short section its context
def indexed(r): return f"{text(r)} {kb.asked(r['source_id'])}"

def embed(texts, http=_http):
    one = isinstance(texts, str)
    r = http.post("https://api.openai.com/v1/embeddings", headers={"Authorization": "Bearer " + os.environ.get("OPENAI_API_KEY", "")},
                  json={"model": EMBED_MODEL, "input": texts, "dimensions": DIMS})
    r.raise_for_status()
    out = ["[" + ",".join(f"{x:.6f}" for x in d["embedding"]) + "]" for d in r.json()["data"]]
    return out[0] if one else out

def by_state(a):
    """Sections that matter because of the account, whatever words the subscriber used."""
    return [a["tariff"], *(("LINE-03", "LINE-04") if a["line_status"] != "active" else ()), *(("ROAM-01",) if not a.get("roaming_active") else ())] if a else []

def siblings(found, topics=2):
    """The rest of the topics the best hits belong to: a section often needs its neighbour (price here, exception there)."""
    score = {}
    for n, i in enumerate(found):
        if i in kb.ROWS and kb.ROWS[i]["scope"] != "policy": score[kb.ROWS[i]["topic"]] = score.get(kb.ROWS[i]["topic"], 0) + 1 / (n + 5)
    best = sorted(score, key=score.get, reverse=True)[:topics]
    return [i for t in best for i in [i for i, r in kb.ROWS.items() if r["topic"] == t][:10]]

def by_price(message):
    """'the 30 manat tariff': sections that state exactly this price."""
    out = []
    for q in charges.amounts(message)[:2]:
        price = re.compile(rf"(?<![\d,.]){q // 100}{f',{q % 100:02d}' if q % 100 else ''} AZN")
        out += [i for i, r in kb.ROWS.items() if price.search(r["text"])][:8]
    return out

ORDER = {i: n for n, i in enumerate(kb.ROWS)}

def sections(message, history, vector, cited, also, meta):
    """(text for the model, ids it may cite). Loses the vector half, then the database, before it loses the answer."""
    emb = None
    try: emb = vector.result(timeout=EMBED_S) if vector else None
    except Exception as e: meta["embed_error"] = type(e).__name__
    try: found = llm._pool.submit(db.search_kb, list(set(kb.tokens(message))), emb, K).result(timeout=clock.left(2)); meta["search"] = "hybrid" if emb else "words"
    except Exception as e: found, meta["search_error"], meta["search"] = [], type(e).__name__, "memory"
    if not found: found = [r["source_id"] for _, r in kb.search(message, K)]
    if history:  # "and for 28 days?", "how do I stop all of them?": the previous question and the neighbours of the sections just cited
        found += [r["source_id"] for _, r in kb.search(history[-1]["u"] + " " + message, 3)]
        topics = {kb.ROWS[i]["topic"] for i in cited[:3] if i in kb.ROWS and kb.ROWS[i]["scope"] != "policy"}
        near = [i for i, r in kb.ROWS.items() if r["topic"] in topics]
        near.sort(key=lambda i: min(abs(ORDER[i] - ORDER[c]) for c in cited[:3] if c in ORDER and kb.ROWS[c]["topic"] == kb.ROWS[i]["topic"]))
        found += near[:10] + list(cited)
    found += [i for t in also for i in _ID.findall(t)]                                                # sections the code refers to
    parts = [p for p in re.split(r"[;?\n:]|, | və | ve ", message) if len(kb.tokens(p)) > 1]
    if len(parts) > 1: found += [r["source_id"] for p in parts[:6] for _, r in kb.search(p, 3)]  # several questions in one message
    found += siblings(found[:K]) + by_price(message)
    if any(i.startswith("DM-") for i in found): found.append("DM-07")  # where a DigiMax keyword is sent
    ids = [i for i in dict.fromkeys(found) if i in kb.ROWS and i not in ALWAYS]
    meta["sections"] = len(ids)
    return "KNOWLEDGE BASE sections found for this message" + kb.render(ids=ids), {*ids, *ALWAYS}

"""Hybrid retrieval: the model sees only the sections that matter for this message.

KB_MODE: "hybrid" (default) searches for every message; "full" puts the whole knowledge base in the cached prompt, which works
only while it is small; "auto" starts searching once the base is longer than KB_FULL_MAX characters.
"""
import os, re
import httpx
from . import db, kb, llm

MODE, FULL_MAX = os.getenv("KB_MODE", "hybrid"), int(os.getenv("KB_FULL_MAX", "60000"))
ON = MODE == "hybrid" or (MODE == "auto" and sum(len(r["text"]) for r in kb.ROWS.values()) > FULL_MAX)
EMBED_MODEL, DIMS, K = "text-embedding-3-large", 1024, int(os.getenv("KB_TOP_K", "20"))
EMBED_S = float(os.getenv("KB_EMBED_S", "1.2"))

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

ORDER = {i: n for n, i in enumerate(kb.ROWS)}

def sections(message, history, vector, cited, also, meta):
    """(text for the model, ids it may cite). Loses the vector half, then the database, before it loses the answer."""
    emb = None
    try: emb = vector.result(timeout=EMBED_S) if vector else None
    except Exception as e: meta["embed_error"] = type(e).__name__
    try: found = db.search_kb(list(set(kb.tokens(message))), emb, K); meta["search"] = "hybrid" if emb else "words"
    except Exception as e: found, meta["search_error"], meta["search"] = [], type(e).__name__, "memory"
    if not found: found = [r["source_id"] for _, r in kb.search(message, K)]
    if history:  # "and for 28 days?", "how do I stop all of them?": the previous question and the neighbours of the sections just cited
        found += [r["source_id"] for _, r in kb.search(history[-1]["u"] + " " + message, 3)]
        topics = {kb.ROWS[i]["topic"] for i in cited[:3] if i in kb.ROWS and kb.ROWS[i]["scope"] != "policy"}
        near = [i for i, r in kb.ROWS.items() if r["topic"] in topics]
        near.sort(key=lambda i: min(abs(ORDER[i] - ORDER[c]) for c in cited[:3] if c in ORDER and kb.ROWS[c]["topic"] == kb.ROWS[i]["topic"]))
        found += near[:10] + list(cited)
    found += [i for t in also for i in _ID.findall(t)]                                                # sections the code refers to
    ids = [i for i in dict.fromkeys(found) if i in kb.ROWS and i not in ALWAYS]
    meta["sections"] = len(ids)
    return "KNOWLEDGE BASE sections found for this message" + kb.render(ids=ids), {*ids, *ALWAYS}

"""Brings the search index in the database in line with kb/*.jsonl. Only new and changed sections are processed again.

1. A model writes six messages a subscriber could send about the section (kept in kb/questions.json, so they can be read and edited).
   They bridge the gap between everyday words and official terms: "Almaniyada zəng" finds the roaming section.
2. Section + messages are embedded and split into words, then stored in one transaction.

python -m hp.index
"""
import hashlib, json, os, time
from concurrent.futures import ThreadPoolExecutor
import httpx, psycopg
from . import kb, llm, rag

ASK = """You prepare a search index for an Azerbaijani mobile operator's help desk. You get one knowledge-base section. Write 6 short messages, in Azerbaijani, that subscribers could send when this section is what the consultant needs. Subscribers do not know the official terms: describe situations, symptoms and concrete examples (a country instead of "roaming", "zəng edə bilmirəm" instead of "line status"), use everyday synonyms, vary the wording. If the section says that something is unknown or impossible, include messages that ask for exactly that. Each message under 12 words."""
SHAPE = {"type": "object", "additionalProperties": False, "required": ["questions"], "properties": {"questions": {"type": "array", "items": {"type": "string"}}}}
short = lambda s: hashlib.sha256(s.encode()).hexdigest()[:20]

def questions():
    """Write the missing messages. A section whose text changed gets new ones."""
    def one(r):
        for attempt in range(4):
            try: return r["source_id"], {"of": short(rag.text(r)), "q": json.loads(llm._openai(ASK, [], rag.text(r), None, "gpt-6-luna", SHAPE, 500)[0])["questions"]}
            except (llm.ProviderError, ValueError, KeyError): time.sleep(attempt)
        raise SystemExit(f"no questions for {r['source_id']}, nothing was changed")
    need = [r for i, r in kb.ROWS.items() if kb.ASKED.get(i, {}).get("of") != short(rag.text(r))]
    with ThreadPoolExecutor(12) as ex: new = dict(ex.map(one, need))
    if new or set(kb.ASKED) - set(kb.ROWS):
        kept = {i: new.get(i) or kb.ASKED[i] for i in kb.ROWS}
        kb.ASKED.clear(); kb.ASKED.update(kept)
        (kb.DIR / "questions.json").write_text(json.dumps(kept, ensure_ascii=False, indent=0), encoding="utf-8")
    return len(new)

def main():
    t, http, written = time.monotonic(), httpx.Client(timeout=60), questions()
    digest = {i: short(f"{rag.EMBED_MODEL}/{rag.DIMS}/{r['scope']}/{rag.indexed(r)}") for i, r in kb.ROWS.items()}
    with psycopg.connect(os.environ["DATABASE_URL"], prepare_threshold=None) as c:  # one transaction: searches never see half an index
        old = dict(c.execute("select source_id, hash from hp.kb_sections").fetchall())
        gone, new = [i for i in old if i not in digest], [i for i in digest if old.get(i) != digest[i]]
        if gone: c.execute("delete from hp.kb_sections where source_id = any(%s)", (gone,))
        for n in range(0, len(new), 100):
            part = new[n:n + 100]
            for i, e in zip(part, rag.embed([rag.indexed(kb.ROWS[i]) for i in part], http)):
                r, w = kb.ROWS[i], kb.words(kb.ROWS[i])
                c.execute("""insert into hp.kb_sections(source_id, scope, topic, title, body, hash, len, embedding) values (%s,%s,%s,%s,%s,%s,%s,%s)
                    on conflict (source_id) do update set scope=excluded.scope, topic=excluded.topic, title=excluded.title, body=excluded.body,
                    hash=excluded.hash, len=excluded.len, embedding=excluded.embedding, updated_at=now()""",
                    (i, r["scope"], r["topic"], r["title"], r["text"], digest[i], sum(w.values()), e))
                c.execute("delete from hp.kb_terms where source_id = %s", (i,))
                c.execute("insert into hp.kb_terms(term, source_id, tf) select * from unnest(%s::text[], %s::text[], %s::int[])", (list(w), [i] * len(w), list(w.values())))
    print(f"{len(digest)} sections: {written} with new questions, {len(new)} embedded, {len(gone)} removed, {len(digest) - len(new)} unchanged, {time.monotonic() - t:.1f} s")

if __name__ == "__main__": main()

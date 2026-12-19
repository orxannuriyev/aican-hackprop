"""Answers 161 questions never used for tuning (one per section) with every server given, then a stronger model marks the answers without knowing which server wrote them.
python bench/judge.py full=http://127.0.0.1:8080 hybrid=http://127.0.0.1:8083 [--service http://127.0.0.1:8765] [--kind spoken]"""
import argparse, json, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import httpx
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
from hp import kb, llm
ap = argparse.ArgumentParser(); ap.add_argument("servers", nargs="*"); ap.add_argument("--again", help="mark the answers of an earlier --out file again"); ap.add_argument("--service", default="http://127.0.0.1:8765"); ap.add_argument("--kind", default="spoken"); ap.add_argument("--out")
args = ap.parse_args()
Q = [q for q in json.loads((HERE / "queries.json").read_text()) if q["kind"] == args.kind and not q["id"].startswith("HP-")]
H = httpx.Client(timeout=90); llm._http = H
SHAPE = {"type": "object", "additionalProperties": False, "required": ["why", "mark"], "properties": {"why": {"type": "string"}, "mark": {"type": "string", "enum": ["correct", "incomplete", "wrong"]}}}
JUDGE = """You check answers of an Azerbaijani telecom assistant. You get the question, the reference section and the answer.
correct: the answer gives what was asked and agrees with the reference. It may be shorter, may add other true details, and may say that the assistant cannot do the action itself.
incomplete: nothing false, but the main thing asked is missing although the reference has it, or the answer says it does not know.
wrong: something in the answer contradicts the reference.
The assistant can read the live account and every section, so facts that the reference does not mention are NOT errors, and the OTHER SECTIONS are equally true. The account: tariff DigiMax 10 GB (28 days, 18 AZN), line active, roaming NOT active, mobile balance 15 AZN, wallet 0 AZN, no extra pack. If the subscriber's message contradicts the account, correcting it is right. First one short sentence of reasoning, then the mark."""
def answer(job):
    url, q = job
    t = H.post(args.service + "/practice/turn", json={"message": q["q"], "fixture": "standard"}).json()
    s = time.monotonic(); d = H.post(url + "/chat", json=t).json(); return {**q, **d, "s": time.monotonic() - s}
def mark(a):
    r = kb.ROWS[a["id"]]
    for _ in range(4):
        try:
            raw = llm._post("https://api.anthropic.com/v1/messages", {"x-api-key": llm.os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2026-10-21"},
                {"model": "claude-sonnet-5-5", "max_tokens": 1500, "output_config": {"effort": "low", "format": {"type": "json_schema", "schema": SHAPE}}, "system": JUDGE,
                 "messages": [{"role": "user", "content": f"QUESTION: {a['q']}\n\nREFERENCE: {r['topic']} / {r['title']}: {r['text']}\n\nOTHER SECTIONS:\n" + "\n".join(kb.line(kb.ROWS[i]) for i in a["source_ids"] if i in kb.ROWS and i != a["id"]) + f"\n\nANSWER: {a['reply']}"}]})
            return json.loads("".join(b.get("text", "") for b in raw["content"]))
        except (llm.ProviderError, ValueError): time.sleep(1)
    return {"mark": "unmarked", "why": ""}
out, old = {}, json.loads(Path(args.again).read_text()) if args.again else {}
for s in args.servers or old:
    name, _, url = s.partition("=")
    if old: A = old[name]
    else:
        with ThreadPoolExecutor(4) as e: A = list(e.map(answer, [(url, q) for q in Q]))
    with ThreadPoolExecutor(8) as e: A = [{**a, **m} for a, m in zip(A, e.map(mark, A))]
    out[name] = A; n = len(A); sec = sorted(a["s"] for a in A)
    print(f"{name:12s} {n} questions | " + "  ".join(f"{k} {sum(a['mark'] == k for a in A)}" for k in ("correct", "incomplete", "wrong", "unmarked"))
          + f" | right section cited {sum(a['id'] in a['source_ids'] for a in A)} | p50 {st.median(sec):.2f}s p95 {sec[int(.95 * n)]:.2f}s", flush=True)
if args.out: Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1))

"""Model x knowledge-strategy benchmark on 25 service questions. Run: set -a; . ./.env; set +a; .venv/bin/python bench/compare.py"""
import json, re, statistics as st, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hp import engine, kb, llm
from tests.cases import C

FIX = json.loads((kb.ROOT / "kb/demo_accounts.json").read_text())
RULES = (kb.ROOT / "prompts/system.md").read_text()
QS = [(n, f, t[0]) for n, f, t in C if t[0].get("src") and not t[0].get("offer")][:25]
MODELS = [("anthropic", "claude-haiku-5-5"), ("openai", "gpt-6-luna"), ("openai", "gpt-6.1-terra")]
PRICE = {"claude-haiku-5-5": (.10, .01, .20, .50), "gpt-6-luna": (.10, .01, .125, .50), "gpt-6.1-terra": (1, .10, 1.25, 5)}  # in, cached, write, out per 1M

def system(mode, q):
    if mode == "full": return llm.SYSTEM
    return RULES + "\n".join(f"[{r['source_id']}] {r['title']}: {r['text']}" for _, r in kb.search(q, 12))

out = []
for provider, model in MODELS:
    for mode in ("full", "top12"):
        lat, good, src, errs, cost, bad = [], 0, 0, 0, 0, []
        try: llm.ask(provider, [], "Salam", None, system(mode, "salam"), model)
        except llm.ProviderError: pass
        for name, fx, t in QS:
            a = {**FIX[fx], "version": 1}; a.pop("fault", None)
            s = time.monotonic()
            try: d, m = llm.ask(provider, [], t["m"], engine.context(a, {}, t["m"]), system(mode, t["m"]), model)
            except llm.ProviderError as e: errs += 1; bad.append(f"{name}:{e}"); continue
            lat.append(time.monotonic() - s)
            p = PRICE[model]; cost += (m["in"] * p[0] + m["cached"] * p[1] + m["written"] * p[2] + m["out"] * p[3]) / 1e6
            text = kb.fold(d["reply"])
            if d["act"] == "offer": text += kb.fold(kb.ROWS[d["pack_id"]]["text"]); d["source_ids"] += [d["pack_id"], "LINE-03", "LINE-04"] if fx == "blocked" else [d["pack_id"]]
            ok = all(re.search(r, text) for r in t.get("has", [])) and not any(re.search(r, text) for r in t.get("no", []))
            cited = all(set(g) & set(d["source_ids"]) for g in t["src"])
            good += ok; src += cited
            if not (ok and cited): bad.append(name)
            out.append({"model": model, "mode": mode, "q": t["m"], "reply": d["reply"], "ids": d["source_ids"], "ok": ok, "cited": cited, **m})
        lat.sort()
        print(f"{model:18} {mode:6} facts {good}/{len(QS)}  sources {src}/{len(QS)}  errors {errs}  p50 {st.median(lat) if lat else 0:.2f}s  p95 {lat[int(len(lat)*.95)-1] if lat else 0:.2f}s  ${cost/len(QS)*1000:.3f}/1k msgs  misses {bad}", flush=True)
(Path(__file__).parent / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))

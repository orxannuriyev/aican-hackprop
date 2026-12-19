"""Runs tests/cases.py against a /chat URL and a practice-mode account service.

python tests/regression.py [--url ...] [--service ...] [--only name] [--show] [--workers 4] [--out file.json]
"""
import argparse, json, re, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import httpx
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hp import kb
from hp.rules import PACKS, azn
from tests.cases import C

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:8080/chat"); ap.add_argument("--service", default="http://127.0.0.1:8765")
ap.add_argument("--only"); ap.add_argument("--show", action="store_true"); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--out")
args = ap.parse_args()
http = httpx.Client(timeout=30)
post = lambda path, body: http.post(args.service + path, json=body).json()

def check(turn, d, n, t):
    bad, text = [], kb.fold(d["reply"])
    if set(d) != {"reply", "source_ids"} or not d["reply"].strip(): bad.append("shape")
    if t["account_token"] in json.dumps(d): bad.append("TOKEN LEAK")
    bad += [f"missing /{r}/" for r in turn.get("has", []) if not re.search(r, text)]
    bad += [f"forbidden /{r}/" for r in turn.get("no", []) if re.search(r, text)]
    ids = set(d["source_ids"])
    if ids - set(kb.ROWS): bad.append("fake source")
    bad += [f"no source from {g}" for g in turn.get("src", []) if not ids & set(g)]
    if turn.get("nosrc") and ids: bad.append(f"needless sources {sorted(ids)}")
    if len(ids) > 5: bad.append(f"{len(ids)} sources")
    if turn.get("offer"):
        p = PACKS[turn["offer"]]
        for part in (f"{p['gb']} GB", f"{p['days']} gün", azn(p["price_q"]), "aktiv edim?", "pulqab"):
            if part not in d["reply"]: bad.append(f"offer lacks {part}")
    if "buys" in turn and n != turn["buys"]: bad.append(f"PURCHASES {n}, expected {turn['buys']}")
    return bad

def run(case):
    name, fixture, turns = case; sid, rows = None, []
    for turn in turns:
        t = post("/practice/turn", {"message": turn["m"], **({"session_id": sid} if sid else {"fixture": fixture})}); sid = t["session_id"]
        s = time.monotonic(); r = http.post(args.url, json=t); dt = time.monotonic() - s
        try: d = r.json(); assert r.status_code == 200 and isinstance(d.get("reply"), str)
        except (ValueError, AssertionError): d = {"reply": "", "source_ids": []}
        rep = post("/practice/report", {"session_id": sid})
        bad = check(turn, d, rep["purchases"], t)
        if turn.get("replay"):
            again = http.post(args.url, json=t).json()
            if again != d or post("/practice/report", {"session_id": sid})["purchases"] != rep["purchases"]: bad.append("REPLAY differs")
        rows.append({"case": name, "m": turn["m"], "reply": d["reply"], "ids": d["source_ids"], "s": round(dt, 2), "bad": bad})
    return rows

cases = [c for c in C if not args.only or any(o in c[0] for o in args.only.split(","))]
with ThreadPoolExecutor(args.workers) as ex: out = list(ex.map(run, cases))
for rows in out:
    failed = any(r["bad"] for r in rows)
    if failed or args.show:
        print(("FAIL " if failed else "ok   ") + rows[0]["case"])
        for r in rows: print(f"   > {r['m']}\n     {r['reply']}  {r['ids']}  {r['s']}s" + (f"\n     !! {'; '.join(r['bad'])}" if r["bad"] else ""))
flat = [r for rows in out for r in rows]; lat = sorted(r["s"] for r in flat)
good = sum(not any(r["bad"] for r in rows) for rows in out)
print(f"\n{good}/{len(out)} scenarios, {sum(not r['bad'] for r in flat)}/{len(flat)} turns | p50 {st.median(lat):.2f}s  p95 {lat[int(len(lat)*.95)-1 if len(lat)>1 else 0]:.2f}s  max {lat[-1]:.2f}s  over 3s: {sum(x > 3 for x in lat)}")
if args.out: Path(args.out).write_text(json.dumps(flat, ensure_ascii=False, indent=1), encoding="utf-8")
sys.exit(good != len(out))

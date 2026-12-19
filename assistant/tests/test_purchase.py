"""End-to-end purchase safety against a running server and practice service. Needs no model.

python tests/test_purchase.py [--url http://127.0.0.1:8080/chat] [--service http://127.0.0.1:8765]
"""
import argparse, sys
from concurrent.futures import ThreadPoolExecutor
import httpx

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:8080/chat"); ap.add_argument("--service", default="http://127.0.0.1:8765")
args = ap.parse_args()
http = httpx.Client(timeout=25)
bad = 0

def turn(msg, sid=None, fixture="split"):
    r = http.post(args.service + "/practice/turn", json={"message": msg, **({"session_id": sid} if sid else {"fixture": fixture})})
    r.raise_for_status(); return r.json()
def chat(t):
    r = http.post(args.url, json=t); r.raise_for_status(); d = r.json()
    assert set(d) == {"reply", "source_ids"} and t["account_token"] not in r.text, "bad shape or token leak"
    return d
def report(sid): return http.post(args.service + "/practice/report", json={"session_id": sid}).json()
def expect(name, cond, detail=""):
    global bad; bad += not cond
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"   {detail}"))
def state(sid):
    r = report(sid); s = r["state"]
    return r["purchases"], s["mobile_q"], s["wallet_q"]

BUY, YES = "28 günlük 3 GB əlavə internet al.", "Bəli, təsdiq edirəm."

t = turn(BUY); chat(t); sid = t["session_id"]
y = turn(YES, sid)
with ThreadPoolExecutor(6) as ex: answers = list(ex.map(lambda _: chat(y), range(6)))
expect("6 parallel copies of one confirmation charge once", state(sid) == (1, 0, 200), state(sid))
expect("all copies get the same answer", len({a["reply"] for a in answers}) == 1, answers)
chat(turn("Bəli", sid))
expect("a second yes later does not buy again", state(sid) == (1, 0, 200), state(sid))

t = turn(BUY, fixture="lost_once"); chat(t); sid = t["session_id"]; d = chat(turn(YES, sid))
expect("lost reply: one charge, reported as success", state(sid) == (1, 0, 200) and "aktivləşdirildi" in d["reply"], d)
expect("lost reply: activate was sent once", [e["event"] for e in report(sid)["events"]].count("activated") == 1)

t = turn(BUY, fixture="reject_once"); chat(t); sid = t["session_id"]; d = chat(turn(YES, sid))
expect("rejected: nothing charged, not reported as success", state(sid) == (0, 600, 500) and "rədd edildi" in d["reply"], d)
d = chat(turn("Bəli", sid)); expect("rejected: yes leads to a new offer, not a charge", state(sid)[0] == 0 and "aktiv edim" in d["reply"], d)
d = chat(turn("Bəli", sid)); expect("the new offer can be bought", state(sid) == (1, 0, 200), (state(sid), d))

t = turn(BUY); chat(t); sid = t["session_id"]; chat(turn("Yox, istəmirəm.", sid)); d = chat(turn("Bəli", sid))
expect("yes after a refusal does not revive the offer", state(sid) == (0, 600, 500) and "aktivləşdirildi" not in d["reply"], d)

t = turn("Bəli"); d = chat(t); expect("yes with no offer buys nothing", state(t["session_id"])[0] == 0, d)
for fx, word in (("blocked", "bağlı"), ("used94", "95%"), ("low", "çatmır")):
    t = turn(BUY, fixture=fx); before = state(t["session_id"]); d = chat(t); chat(turn(YES, t["session_id"])); ev = {e["event"] for e in report(t["session_id"])["events"]}
    expect(f"{fx}: explained, unchanged, no activation attempt", word in d["reply"] and state(t["session_id"]) == before and ev <= {"start", "turn"}, (d, ev))
for fx, left in (("used95", (1, 300, 100)), ("wallet", (1, 0, 300)), ("standard", (1, 600, 0))):
    t = turn(BUY, fixture=fx); chat(t); chat(turn(YES, t["session_id"])); expect(f"{fx}: bought with the right split", state(t["session_id"]) == left, state(t["session_id"]))

a, b = turn(BUY), turn(BUY); chat(a); chat(turn("Salam", b["session_id"])); chat(turn("Bəli", b["session_id"]))
expect("sessions do not share offers", state(b["session_id"])[0] == 0)
d = chat({**turn(BUY), "account_token": "wrong-token"}); expect("invalid token: graceful answer, no purchase", bool(d["reply"]), d)
for body in (b"{", b"[]", b'{"session_id":"a"}', b"\xff\xfe"):
    r = http.post(args.url, content=body, headers={"Content-Type": "application/json"}); expect(f"malformed body {body!r}: 200 with a reply", r.status_code == 200 and r.json()["reply"])
print("\nall passed" if not bad else f"\n{bad} failed"); sys.exit(bool(bad))

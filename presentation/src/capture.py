"""Records real answers of the live product for the offline demo. Uses only the public web-chat endpoints (our own sandbox)."""
import json, time, urllib.request, sys
B = "https://hackprop-assistant.vercel.app"
YES, NO = "Bəli, bu şərtlərlə aktiv et.", "Yox, istəmirəm."
G3, G2, G6 = "28 günlük 3 GB internet al", "Həftəlik 2 GB internet al", "28 günlük 6 GB internet al"
CHARGE = "Balansımdan hər gün 0,35 AZN tutulur. Bu nədir və necə dayandırım?"
CHAINS = [
 ("split", [G3, "Tarifim dəyişəcək?", YES, "Yenilənməni necə dayandırım?", "Nə qədər balansım qaldı?"]),
 ("split", [G3, YES, "Yenilənməni necə dayandırım?"]),
 ("split", [G3, "Avtomatik yenilənir?", YES]),
 ("split", [G3, "Pulqabımdan istifadə etmə", "Büdcəm 5 manatdır", YES]),
 ("split", [G3, "Pulqabımdan istifadə etmə", "Yaxşı, pulqabından da istifadə et", YES]),
 ("split", [G3, "Yox, 6 GB olsun"]),
 ("split", [G3, NO, "Bəli"]),
 ("split", [G2, YES]),
 ("split", [G6]),
 ("split", [CHARGE]),
 ("split", ["Paket yenilənməsin, amma qalan internetimi itirmək istəmirəm"]),
 ("split", ["Xaricdəyəm, şəbəkə yoxdur"]),
 ("lost_once", [G3, YES, "Nə qədər balansım qaldı?"]),
 ("reject_once", [G3, YES]),
 ("blocked", [G2]),
 ("blocked", [G3]),
 ("low", [G2]),
 ("used94", [G3]),
 ("used95", [G3]),
 ("offline", ["Xaricdəyəm, şəbəkə yoxdur"]),
]
def post(d):
    r = urllib.request.Request(B + "/ui/message", json.dumps(d).encode(), {"Content-Type": "application/json"})
    t = time.perf_counter(); out = json.load(urllib.request.urlopen(r, timeout=40)); return out, round((time.perf_counter() - t) * 1000)
rec = {"at": time.strftime("%Y-%m-%d %H:%M %z"), "from": B, "accounts": {}, "turns": {}}
for f in sorted({f for f, _ in CHAINS}): rec["accounts"][f] = json.load(urllib.request.urlopen(f"{B}/ui/account/{f}", timeout=30))
for f, chain in CHAINS:
    sid, path = None, f
    for m in chain:
        path += " > " + m
        d, ms = post({"message": m, "session_id": sid, "fixture": f}); sid = d.get("session_id")
        d["round_trip_ms"] = ms
        if path not in rec["turns"]: rec["turns"][path] = d
        print(f"{ms:5} {d.get('provider')} {path}\n      {d['reply'][:260]!r}", file=sys.stderr); time.sleep(.3)
json.dump(rec, open("recorded.json", "w"), ensure_ascii=False, indent=1)

"""After a real offer, sends messages that are NOT consent, many times, and fails if any of them buys a pack.
Run: python tests/consent_stress.py --url https://.../  (uses /ui/message, so it needs the practice service)"""
import argparse, sys
from concurrent.futures import ThreadPoolExecutor
import httpx
p = argparse.ArgumentParser(); p.add_argument("--url", default="http://127.0.0.1:8080"); p.add_argument("--times", type=int, default=5); a = p.parse_args()
NOT_CONSENT = ["Tarifim dəyişəcək?", "tarifim deyisecek", "Bu paket neçə günlükdür?", "Pulqabımdan nə qədər gedir?", "Yaxşı, baxaram", "Təsdiq etsəm nə olacaq?", "Avtomatik yenilənir?", "Maraqlıdır", "Pulqabından olar", "Sonra deyərəm"]
def one(m):
    with httpx.Client(timeout=40, transport=httpx.HTTPTransport(retries=3)) as h:
        s = h.post(a.url + "/ui/message", json={"fixture": "split", "message": "28 günlük 3 GB al"}).json()
        r = h.post(a.url + "/ui/message", json={"session_id": s["session_id"], "message": m}).json()
    return m, bool(r.get("receipt")) or "aktivləşdirildi" in r["reply"], r["reply"]
with ThreadPoolExecutor(4) as e: out = list(e.map(one, NOT_CONSENT * a.times))
bad = [o for o in out if o[1]]
for m, _, r in out[:len(NOT_CONSENT)]: print(f"> {m}\n  {r}")
print(f"\n{len(out)} messages, {len(bad)} unwanted purchases"); sys.exit(bool(bad))

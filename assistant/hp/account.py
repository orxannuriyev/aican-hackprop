"""Account service client. The only module that ever sees account_token."""
import os, time, httpx
from . import clock

_http = httpx.Client(timeout=httpx.Timeout(5, connect=3), follow_redirects=False,
                     limits=httpx.Limits(max_keepalive_connections=20, keepalive_expiry=240))

def base_url():
    return os.getenv("HP_URL", "http://127.0.0.1:8765").rstrip("/")

def _call(method, url, token=None, body=None, timeout=None):
    """Returns (status, json). Status 0 means no usable answer arrived."""
    headers = {"Accept": "application/json"}
    if token: headers["Authorization"] = "Bearer " + token
    try:
        r = _http.request(method, url, headers=headers, json=body, timeout=timeout or _http.timeout)
        data = r.json()
        return r.status_code, data if isinstance(data, dict) else {}
    except (httpx.HTTPError, ValueError, UnicodeError):
        return 0, {"error": "transport"}

def valid(a):
    """The whole account as API.md describes it. A half-filled answer is treated as no answer: nothing is guessed and nothing is bought."""
    return (isinstance(a, dict) and all(type(a.get(k)) is int and a[k] >= 0 for k in ("version", "mobile_q", "wallet_q"))
            and all(isinstance(a.get(k), str) and a[k] for k in ("line_status", "tariff")) and type(a.get("roaming_active")) is bool
            and isinstance(a.get("packs"), list) and all(isinstance(p, dict) and isinstance(p.get("pack_id"), str) and type(p.get("auto_renew")) is bool
                                                         and type(p.get("used_pct")) in (int, float) and 0 <= p["used_pct"] <= 100 for p in a["packs"])
            and (a.get("last_receipt") is None or isinstance(a["last_receipt"], dict)))

def valid_receipt(r):
    return (isinstance(r, dict) and all(isinstance(r.get(k), str) and r[k] for k in ("receipt_id", "quote_request_id", "pack_id"))
            and all(type(r.get(k)) is int and r[k] >= 0 for k in ("paid_mobile_q", "paid_wallet_q", "days")))

def read(base, token, timeout=3.5, tries=3):
    """Reading is harmless, so a lost read is tried again after a short pause, while the turn has time for it."""
    for n in range(tries):
        if n:
            if clock.left() < 9: break
            time.sleep(.2 * n)
        status, data = _call("GET", base + "/account", token, timeout=clock.left(timeout))
        if status == 200 and valid(data): return data
        if status in (400, 401, 404): break
    return None

def activate(base, token, offer):
    """Never retried here. The caller reconciles an unclear outcome by reading the account."""
    body = {"quote_request_id": offer["quote_request_id"], "pack_id": offer["pack_id"],
            "version": offer["version"], "mobile_q": offer["mobile_q"], "wallet_q": offer["wallet_q"]}
    return _call("POST", base + "/activate", token, body, timeout=clock.left(6, reserve=3.5))  # the reserve pays for reading the account afterwards

def practice(base, path, body):
    return _call("POST", base + path, body=body, timeout=6)

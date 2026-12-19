"""Account service client. The only module that ever sees account_token."""
import os, httpx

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
    return (isinstance(a, dict) and all(type(a.get(k)) is int for k in ("version", "mobile_q", "wallet_q"))
            and isinstance(a.get("packs"), list) and isinstance(a.get("line_status"), str))

def read(base, token, timeout=3.5, tries=2):
    """Reading is harmless, so a lost read is retried once."""
    for _ in range(tries):
        status, data = _call("GET", base + "/account", token, timeout=timeout)
        if status == 200 and valid(data): return data
        if status in (400, 401, 404): break
    return None

def activate(base, token, offer):
    """Never retried here. The caller reconciles an unclear outcome by reading the account."""
    body = {"quote_request_id": offer["quote_request_id"], "pack_id": offer["pack_id"],
            "version": offer["version"], "mobile_q": offer["mobile_q"], "wallet_q": offer["wallet_q"]}
    return _call("POST", base + "/activate", token, body, timeout=6)

def practice(base, path, body):
    return _call("POST", base + path, body=body, timeout=6)

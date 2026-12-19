"""Deterministic purchase rules. The model never decides a price, a split or eligibility."""
# Buyable packs (API.md). tests/test_core.py checks these numbers against the knowledge base.
PACKS = {"NET-09": {"gb": 2, "days": 7, "price_q": 400, "name": "Həftəlik 2 GB"},
         "NET-01": {"gb": 3, "days": 28, "price_q": 900, "name": "3 GB"},
         "NET-02": {"gb": 6, "days": 28, "price_q": 1200, "name": "6 GB"}}

def check(account, pack_id, budget_q=None, wallet="ask", cap_q=None):
    """Can this account buy this pack under the subscriber's own conditions?

    wallet: 'ask' (undecided), 'yes' or 'no' (the subscriber forbade using HackProp Wallet).
    cap_q: the most the subscriber allows to be taken from the wallet.
    """
    p, price = PACKS[pack_id], PACKS[pack_id]["price_q"]
    mobile = min(account["mobile_q"], price)
    out = {"pack_id": pack_id, "ok": False, "why": None, "mobile_q": mobile, "wallet_q": price - mobile, "short_q": 0}
    last = account["packs"][-1] if account["packs"] else None
    if account["line_status"] != "active": out["why"] = "blocked"
    elif last and PACKS.get(last["pack_id"], {"gb": 0})["gb"] > p["gb"] and last["used_pct"] < 95: out["why"] = "below95"
    elif budget_q is not None and price > budget_q: out.update(why="budget", short_q=price - budget_q)
    elif out["wallet_q"] and wallet == "no": out.update(why="no_wallet", short_q=out["wallet_q"])
    elif cap_q is not None and out["wallet_q"] > cap_q: out.update(why="wallet_cap", short_q=out["wallet_q"] - cap_q)
    elif out["wallet_q"] > account["wallet_q"]: out.update(why="funds", short_q=out["wallet_q"] - account["wallet_q"])
    else: out["ok"] = True
    return out

def options(account, budget_q=None, wallet="ask", cap_q=None):
    return {pid: check(account, pid, budget_q, wallet, cap_q) for pid in PACKS}

def azn(q): return f"{q // 100},{q % 100:02d} AZN"

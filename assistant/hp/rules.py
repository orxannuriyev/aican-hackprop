"""Deterministic purchase rules. The model never decides a price, a split or eligibility."""
# Buyable packs (API.md). tests/test_core.py checks these numbers against the knowledge base.
PACKS = {"NET-09": {"gb": 2, "days": 7, "price_q": 400, "name": "Həftəlik 2 GB"},
         "NET-01": {"gb": 3, "days": 28, "price_q": 900, "name": "3 GB"},
         "NET-02": {"gb": 6, "days": 28, "price_q": 1200, "name": "6 GB"}}

def check(account, pack_id, budget_q=None, wallet="ask", cap_q=None, need=None):
    """Can this account buy this pack under the subscriber's own conditions?

    wallet: 'ask' (undecided), 'yes' or 'no' (the subscriber forbade using HackProp Wallet).
    cap_q: the most the subscriber allows to be taken from the wallet.
    need: hard limits on the pack itself: min_gb, min_days, max_days, exact_gb, exact_days; and on what must stay
    after the purchase: wallet_floor_q, mobile_floor_q, total_floor_q. The split is fixed by the service (mobile balance first),
    so a floor can only allow or forbid the purchase, never move money between the two.
    """
    p, price = PACKS[pack_id], PACKS[pack_id]["price_q"]
    mobile = min(account["mobile_q"], price)
    out = {"pack_id": pack_id, "ok": False, "why": None, "mobile_q": mobile, "wallet_q": price - mobile, "short_q": 0}
    last = account["packs"][-1] if account["packs"] else None
    need = need or {}
    if account["line_status"] != "active": out["why"] = "blocked"
    elif p["days"] < need.get("min_days", 0) or p["days"] > need.get("max_days", 10**6) or p["days"] != need.get("exact_days", p["days"]): out["why"] = "days"
    elif p["gb"] < need.get("min_gb", 0) or p["gb"] != need.get("exact_gb", p["gb"]): out["why"] = "volume"
    elif last and PACKS.get(last["pack_id"], {"gb": 0})["gb"] > p["gb"] and last["used_pct"] < 95: out["why"] = "below95"
    elif budget_q is not None and price > budget_q: out.update(why="budget", short_q=price - budget_q)
    elif out["wallet_q"] and wallet == "no": out.update(why="no_wallet", short_q=out["wallet_q"])
    elif cap_q is not None and out["wallet_q"] > cap_q: out.update(why="wallet_cap", short_q=out["wallet_q"] - cap_q)
    elif need.get("wallet_floor_q") and out["wallet_q"] > max(account["wallet_q"] - need["wallet_floor_q"], 0): out.update(why="wallet_floor", short_q=out["wallet_q"] - max(account["wallet_q"] - need["wallet_floor_q"], 0))
    elif out["wallet_q"] > account["wallet_q"]: out.update(why="funds", short_q=out["wallet_q"] - account["wallet_q"])
    elif account["mobile_q"] - mobile < need.get("mobile_floor_q", 0): out.update(why="mobile_floor", short_q=need["mobile_floor_q"] - (account["mobile_q"] - mobile))
    elif account["mobile_q"] + account["wallet_q"] - price < need.get("total_floor_q", 0): out.update(why="total_floor", short_q=need["total_floor_q"] - (account["mobile_q"] + account["wallet_q"] - price))
    else: out["ok"] = True
    return out

def options(account, budget_q=None, wallet="ask", cap_q=None):
    return {pid: check(account, pid, budget_q, wallet, cap_q) for pid in PACKS}

def judge(account, pack_id, prefs):
    """check() under everything the subscriber has asked for so far. Every offer, reminder and payment uses this."""
    return check(account, pack_id, prefs.get("budget_q"), prefs.get("wallet", "ask"), prefs.get("wallet_cap_q"), prefs)

def fits(account, prefs):
    """Packs that can be bought right now without breaking a single condition, cheapest first."""
    return sorted((i for i in PACKS if judge(account, i, prefs)["ok"]), key=lambda i: PACKS[i]["price_q"])

def azn(q): return f"{q // 100},{q % 100:02d} AZN"

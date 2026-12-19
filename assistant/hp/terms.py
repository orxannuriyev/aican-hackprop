"""The subscriber's conditions, read from their own words by code: budget, minimum volume, period, use of the wallet.

The model reads them too, but a condition that protects money must not depend on the model noticing or remembering it.
A condition stays until the subscriber changes it. Values: budget_q, min_gb, min_days, max_days (hard), days (a wish), wallet, wallet_cap_q.
"""
import re
from .charges import amounts
from .kb import fold

_WORDS = {"sifir": 0, "bir": 1, "iki": 2, "uc": 3, "dord": 4, "bes": 5, "alti": 6, "yeddi": 7, "sekkiz": 8, "doqquz": 9, "on": 10, "iyirmi": 20, "otuz": 30, "qirx": 40, "elli": 50}
_UNIT = r"(?:manat|azn|gb|qb|giq|gun|hefte|ay\b|ayliq)"
_SPELLED = re.compile(rf"\b(?:(on|iyirmi|otuz|qirx|elli) )?(sifir|bir|iki|uc|dord|bes|alti|yeddi|sekkiz|doqquz|on|iyirmi|otuz|qirx|elli)\b(?=\W+{_UNIT})")

def plain(m):
    """Folded text with spelled numbers as digits: 'on beş manat' -> '15 manat'."""
    t = re.sub(r"\W*\b(?:zehmet olmasa|xahis (?:edirem|olunur))\b[^\w?]*", " ", fold(m))  # politeness is neither a condition nor a clause
    return _SPELLED.sub(lambda x: str(_WORDS.get(x[1], 0) + _WORDS[x[2]]), t).strip()

_MIN = r"(?:minimum|minimal|min|en az\w*|azi|hec olmasa|не менее|минимум|at least)"
_MAX = r"(?:maksimum|maximum|maksimal|maks|max|en coxu?|en yuxari|не больше|не более|максимум|at most|up to)"
_GB = r"(?:gb|qb|гб|giq\w*)"
_DAY = r"(gun|hefte|ay(?=\b|liq|a\b|dan\b)|дн|day|week|month)"
_DAYS = {"gun": 1, "дн": 1, "day": 1, "hefte": 7, "week": 7, "ay": 28, "month": 28}
_LESS, _NOT = r"\W+(?:daha )?(?:az|qisa|asagi|kicik)\b", r"[^.,;!?]{0,25}?\b(?:\w*(?:masin|mesin|meyin|mayin)|istemir\w*|yox|olmaz|lazim deyil)\b"

def _first(t, *patterns):
    for p in patterns:
        if m := re.search(p, t): return m
    return None

def minimums(m):
    """Hard limits named in this message: min_gb, min_days, max_days."""
    t, out = plain(m), {}
    if g := _first(t, rf"\b{_MIN}\W+(?:[^\W\d]+\W+){{0,3}}?(\d+)\s*{_GB}", rf"(\d+)\s*{_GB}\W*\w*{_LESS}{_NOT}", rf"(\d+)\s*{_GB}\W+ve (?:daha )?(?:cox|artiq|yuxari)"): out["min_gb"] = int(g[1])
    if d := _first(t, rf"\b{_MIN}\W+(?:[^\W\d]+\W+){{0,3}}?(\d+)\W*{_DAY}", rf"(\d+)\W*{_DAY}\w*{_LESS}{_NOT}", rf"(\d+)\W*{_DAY}\w*\W+ve (?:daha )?(?:cox|artiq|uzun|yuxari)"): out["min_days"] = int(d[1]) * _DAYS[d[2]]
    elif d := re.search(rf"\b{_MIN}\W+(ay|hefte)(?:liq|lik)\b", t): out["min_days"] = _DAYS[d[1]]
    if d := _first(t, rf"\b{_MAX}\W+(\d+)\W*{_DAY}", rf"(\d+)\W*{_DAY}\w*\W+(?:daha )?(?:cox|artiq|uzun)\b{_NOT}"): out["max_days"] = int(d[1]) * _DAYS[d[2]]
    return out

def stated(m):
    """The one period and the one volume this message names, as (days, gb). None when absent or ambiguous."""
    t = plain(m)
    days = {int(n) * _DAYS[u] for n, u in re.findall(rf"(\d+)\W*{_DAY}", t)} | ({7} if re.search(r"(?<!\d )(?<!\d)\bheftelik", t) else set()) | ({28} if re.search(r"(?<!\d )\bayliq", t) else set())
    gb = {int(n) for n in re.findall(rf"(\d+)\s*{_GB}", t)}
    return days.pop() if len(days) == 1 else None, gb.pop() if len(gb) == 1 else None

_AMOUNT = r"(\d+(?:[.,]\d{1,2})?)[\s-]*(?:azn|manat|man\b|₼|ман)\w*"
_OTHER_MONEY = re.compile(r"\b(?:yukle|artir|kocur|cixil|cixir|cixib|tutul|tutur|balansim\w*|hesabim\w*)")
_CLAUSE = re.compile(r"[,;.!?\n](?!\d)|\b(?:amma|ancaq|lakin|ve|hem)\b")
_q = lambda s: round(float(s.replace(",", ".")) * 100)

def _without_wallet(t): return ", ".join(c for c in _CLAUSE.split(t) if not re.search(r"pulqab|wallet|кошел", c))

def budget(m):
    """('set', qəpik), ('clear', None) or None when the message says nothing certain about the maximum price."""
    t = _without_wallet(plain(m))
    for c in (t, *_CLAUSE.split(t)):
        if _OTHER_MONEY.search(c): continue
        hit = _first(c, rf"\b(?:{_MAX}|budce\w*|limit\w*)\W+(?:[^\W\d]+\W+){{0,4}}?{_AMOUNT}", rf"{_AMOUNT}\W+(?:budce|limit)", rf"{_AMOUNT}\W+(?:daha )?(?:cox|artiq|baha|yuxari)\b[^.,;!?]{{0,30}}?\b\w*(?:masin|mesin|marem|merem|maram|mayim|meyim|mayin|bilmer\w*|istemir\w*|olmaz|yox)\b",
                     rf"{_AMOUNT}\W+(?:qeder|kimi)\b", r"(\d+)\s*(?:manat|azn)\w*dek\b", rf"\b(?:yalniz|ancaq|cemi)\W+{_AMOUNT}\W+(?:xercle|vere|ayir)")
        if hit: return "set", _q(hit[1])
    if re.search(r"(?:budce|limit|qiymet|mebleg)\w*\W+(?:[^\W\d]+\W+){0,3}?(?:vacib dey|onemli dey|ferq etm|ferqi yox|legv|sil\b|unut|gotur|yoxdur|qaldir)|ne qeder olsa|istenilen qiymet", t): return "clear", None
    return None

def counter_price(m, price_q):
    """'Yes, but for 5 manat': a lower price named as an answer to an offer."""
    t = _without_wallet(plain(m))
    if re.search(r"mobil|balans|qal(?:ir|sin|acaq)", t): return None
    low = [_q(x) for x in re.findall(_AMOUNT, t) if _q(x) < price_q]
    return low[0] if len(low) == 1 and re.search(r"\b(?:amma|ancaq|lakin|yalniz|ols[ae]|sertile|verer\w*)\b|(?:manata|azn[- ]?[ae])\b", t) else None

NO_WALLET = re.compile(r"(?:pulqab\w*|wallet\w*|кошел\w*)(?:(?!cox|artiq)[^.,;!?]){0,40}?(?:istifade etme(?:yin|yek|z\w*)?\b|islet?me(?:yin)?\b|toxunma|deyme|qarisma|goturme(?:yin)?\b|cixma(?:yin)?\b|tutma(?:yin)?\b|xercleme|istemirem|olmaz|olmasin|lazim deyil|не )|"
                       r"(?:pulqab\w*|кошел\w*)\W+(?:yox|нет)\b|\bpulqabsiz|\bбез кошел|\b(?:not|without|no)\b[^.,]{0,15}\bwallet|\b(?:yalniz|ancaq|tekce|sirf)\W+(?:\w+\W+)?mobil\w*\W*(?:balans\w*d[ae]n|hesab\w*d[ae]n)|не\W+\w*\W*(?:из|с)?\W*кошел")

ASK_FIRST = re.compile(r"sorus(?:madan|mamis|mayinca)|icazem\w* olmadan|icazesiz|razilig\w* olmadan|xeber\w* (?:etmeden|vermeden)|demeden|without (?:asking|permission|my)|bez (?:sprosa|razresheni\w*)|без (?:спроса|разрешения)")  # "not without asking me" is not a refusal

def wallet_cap(m):
    """'At most 2 manat from the wallet' in qəpik, or None."""
    t = plain(m)
    if "pulqab" not in t or NO_WALLET.search(t) or not re.search(r"en cox|maksimum|\bmax\b|qeder|artiq|limit|\w+dan cox", t): return None
    near = [q for c in _CLAUSE.split(t) if "pulqab" in c for q in amounts(c) if q < 5000]
    if not near and not re.search(r"budce|umumi|paket|\bgb\b", t): near = [q for q in amounts(t) if q < 5000]
    return near[-1] if len(near) == 1 else None

_WISH = re.compile(r"\b(?:al|alin|alim|alaq|almaq|aliram|gotur\w*|isteyirem|isteyirdim|lazim\w*|olsun|axtariram|aktiv\w*|qos\w*|teklif|sec\w*)\b")
_ANY = r"\W+(?:\w+\W+){0,3}?(?:vacib dey|onemli dey|ferq etm|ferqi yox|ne olsa)"

def update(prefs, m):
    """Applies the conditions of one message to the remembered ones."""
    t, hard = plain(m), minimums(m)
    days, gb = stated(m)
    asks = "?" in m and not _WISH.search(t)
    if re.search(r"(?:butun )?sertler\w*(?:im\w*)?\W+(?:hamisini )?(?:unut|legv|sil\b|sifirla)", t):
        for k in ("budget_q", "min_gb", "min_days", "max_days", "days", "wallet", "wallet_cap_q"): prefs.pop(k, None)
    if re.search(rf"\b(?:muddet|gun)\w*{_ANY}|\bnece gun olsa", t):
        for k in ("min_days", "max_days", "days"): prefs.pop(k, None)
    if re.search(rf"\b(?:hecm|gb|qb)\w*{_ANY}", t): prefs.pop("min_gb", None)
    if not asks:  # 'weekly 2 GB, take it' after 'at least 28 days': the newer wish replaces the older limit of the same kind
        if days is not None and (_WISH.search(t) or len(t.split()) < 5):
            if "min_days" not in hard and prefs.get("min_days", 0) > days: prefs.pop("min_days")
            if "max_days" not in hard and prefs.get("max_days", days) < days: prefs.pop("max_days")
            prefs["days"] = days
        if gb is not None and _WISH.search(t) and "min_gb" not in hard and prefs.get("min_gb", 0) > gb: prefs.pop("min_gb")
    prefs.update(hard)
    if "min_days" in hard and prefs.get("max_days", 10**6) < hard["min_days"] and "max_days" not in hard: prefs.pop("max_days")
    if "max_days" in hard and prefs.get("min_days", 0) > hard["max_days"] and "min_days" not in hard: prefs.pop("min_days")
    return hard

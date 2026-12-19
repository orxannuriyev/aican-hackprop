"""The subscriber's conditions, read from their own words by code: budget, minimum volume, period, use of the wallet.

The model reads them too, but a condition that protects money must not depend on the model noticing or remembering it.
A condition stays until the subscriber changes it. Values: budget_q, min_gb, min_days, max_days, exact_gb, exact_days (hard), days (a wish), wallet, wallet_cap_q.
'At least 3 GB' accepts 6 GB, 'exactly 3 GB' does not.
"""
import re
from .charges import amounts
from .kb import plain

_MIN = r"(?:minimum|minimal|min|en az\w*|azi|hec olmasa|не менее|минимум|at least)"
_MAX = r"(?:maksimum|maximum|maksimal|maks|max|en coxu?|en yuxari|не больше|не более|максимум|at most|up to)"
_EXACT = r"(?:deqiq|tam|duz|mehz|yalniz|ancaq|tekce|sirf|exactly|only|ровно|точно|только)"
_GB = r"(?:gb|qb|гб|giq\w*)"
_N = r"(\d+(?:\.\d+)?)"
_DAY = r"(gun|hefte|ay(?=\b|liq|a\b|dan\b)|il(?=\b|lik)|дн|ден|недел|месяц|day|week|month|year)"
_DAYS = {"gun": 1, "дн": 1, "ден": 1, "day": 1, "hefte": 7, "недел": 7, "week": 7, "ay": 28, "месяц": 28, "month": 28, "il": 365, "year": 365}
_LESS, _NOT = r"\W+(?:daha )?(?:az|qisa|asagi|kicik)\b", r"[^.,;!?]{0,25}?\b(?:\w*(?:masin|mesin|meyin|mayin)|istemir\w*|yox|olmaz|lazim deyil)\b"
_HAPPENED = re.compile(r"\b(?:bit\w*|qurtar\w*|qalib|qalir|kec(?:ib|di|en)|evvel|isle(?:me\w*|di|yib)|dunen)\b")  # 'exactly 7 days have passed' is no condition

def _num(s): v = float(s); return int(v) if v == int(v) else v

def _first(t, *patterns):
    for p in patterns:
        if m := re.search(p, t): return m
    return None

def volumes(t):
    """Every volume in plain() text, in GB."""
    return {_num(n) for n in re.findall(rf"{_N}\s*{_GB}", t)}

def durations(t):
    """Every period in plain() text, in days: '4 həftə' -> 28, 'həftəlik' -> 7, 'aylıq' -> 28."""
    return ({int(n) * _DAYS[u] for n, u in re.findall(rf"(?<![\d.,])(\d+)\W*{_DAY}", t)}
            | {_DAYS[u] for u in re.findall(r"(?<!\d )(?<!\d)(?<!\d-)\b(hefte|ay|il)li[kqgy]", t)} | ({1} if re.search(r"(?<!\d )(?<!\d)(?<!\d-)\bgunluk", t) else set()))

# 'in 7 days', 'a week ago', 'tomorrow' name a moment, not the period of a pack
_MOMENT = re.compile(rf"(?<![\d.,])\d+\W*{_DAY}\w*\W+(?:sonra\w*|evvel\w*|qabaq\w*)|\b(?:sabah|birisi gun)\w*|\bgelen (?:hefte|ay)\w*|через \d+ \w+")
_SCHEDULE = re.compile(rf"(?<![\d.,])\d+\W*{_DAY}\w*\W+sonra\w*|\bsabah(?:a|dan)?\b|\bbirisi gun\w*|\bgelen (?:hefte|ay)\w*|\bplanlasdir\w*|\bplanla(?:yin)?\b|\bteyin et\w*|\btexire sal\w*|\bsonraya\b|"
                       r"\bavtomatik (?:al|aktiv)\w*|\bschedul\w*|\blater\b|заплан\w*|через \d+|\bпозже\b")
_DOES = re.compile(r"\b(?:al|alin|alim|alaq|alarsan|aktiv\w*|qos\w*|planla\w*|teyin|texire|yandir\w*|baslat\w*|schedul\w*|activate|buy|заплан\w*|подключи\w*|купи\w*|активир\w*)\b")
def periods(m): return _MOMENT.sub(" ", plain(m))
def later(m):
    """Does the message ask for something to be activated at a later date? The service can only activate now (HP-01)."""
    t = plain(m)
    return bool(_SCHEDULE.search(t) and _DOES.search(t))

_NOT_WEEKLY = re.compile(r"\b(?:7\W?gun\w*|heftelik\w*)\W+(?:(?:paket|internet|olan)\w*\W+){0,2}(?:istemir\w*|lazim deyil|olmasin)")
def minimums(m):
    """Hard limits named in this message: min_gb, min_days, max_days, exact_gb, exact_days."""
    t, out = periods(m), {}
    if g := _first(t, rf"\b{_MIN}\W+(?:[^\W\d]+\W+){{0,3}}?{_N}\s*{_GB}", rf"{_N}\s*{_GB}\W*\w*{_LESS}{_NOT}", rf"{_N}\s*{_GB}\W+ve (?:daha )?(?:cox|artiq|yuxari)"): out["min_gb"] = _num(g[1])
    if d := _first(t, rf"\b{_MIN}\W+(?:[^\W\d]+\W+){{0,3}}?(\d+)\W*{_DAY}", rf"(\d+)\W*{_DAY}\w*{_LESS}{_NOT}", rf"(\d+)\W*{_DAY}\w*\W+ve (?:daha )?(?:cox|artiq|uzun|yuxari)"): out["min_days"] = int(d[1]) * _DAYS[d[2]]
    elif d := re.search(rf"\b{_MIN}\W+(ay|hefte)(?:liq|lik)\b", t): out["min_days"] = _DAYS[d[1]]
    if "min_days" not in out and _NOT_WEEKLY.search(t): out["min_days"] = 28  # the other packs all last 28 days
    if d := _first(t, rf"\b{_MAX}\W+(\d+)\W*{_DAY}", rf"(\d+)\W*{_DAY}\w*\W+(?:daha )?(?:cox|artiq|uzun)\b{_NOT}"): out["max_days"] = int(d[1]) * _DAYS[d[2]]
    if (_WISH.search(t) or len(t.split()) < 5) and not _HAPPENED.search(t):
        if "min_gb" not in out and (g := _first(t, rf"\b{_EXACT}\W+{_N}\s*{_GB}(?!-?\w*(?:dan|den)\b)", rf"{_N}\s*{_GB}\w*\W+(?:deqiq|tam olaraq)\b", rf"{_N}\s*{_GB}\W*\w*\W+ne (?:az|cox|artiq)\W+ne\b")): out["exact_gb"] = _num(g[1])
        if not {"min_days", "max_days"} & set(out):
            if d := _first(t, rf"\b{_EXACT}\W+(\d+)\W*{_DAY}(?!-?\w*(?:dan|den)\b)", rf"(\d+)\W*{_DAY}\w*\W+(?:deqiq|tam olaraq)\b"): out["exact_days"] = int(d[1]) * _DAYS[d[2]]
            elif d := re.search(rf"\b{_EXACT}\W+(ay|hefte)(?:liq|lik)\b", t): out["exact_days"] = _DAYS[d[1]]
    return out

def stated(m):
    """The one period and the one volume this message names, as (days, gb). None when absent or ambiguous."""
    t = periods(m)
    days, gb = durations(t), volumes(t)
    return days.pop() if len(days) == 1 else None, gb.pop() if len(gb) == 1 else None

_AMOUNT = r"(\d+(?:[.,]\d{1,2})?)[\s-]*(?:azn|manat|man\b|₼|ман)\w*"
_OTHER_MONEY = re.compile(r"\b(?:yukle|artir|kocur|cixil|cixir|cixib|tutul|tutur|balansim\w*|hesabim\w*)")
_CLAUSE = re.compile(r"[,;.!?\n](?!\d)|\b(?:amma|ancaq|lakin|ve|hem)\b")
_q = lambda s: round(float(s.replace(",", ".")) * 100)

def _clauses(t):
    """Clauses, with the price limit and the wallet limit apart even when no comma separates them."""
    return [p for c in _CLAUSE.split(t) for p in re.split(r"(?<=\s)(?=pulqab|wallet|кошел)" if re.search(r"\b(?:budce|umumi|cemi)\w*.*\b(?:pulqab|wallet|кошел)", c) else
            r"(?<=\s)(?=budce|umumi)" if re.search(r"\b(?:pulqab|wallet|кошел).*\b(?:budce\w*|umumi\w*)\W+.*\d", c) else r"(?!)", c)]

def _without_wallet(t): return ", ".join(c for c in _clauses(t) if not re.search(r"pulqab|wallet|кошел", c))

def budget(m):
    """('set', qəpik), ('clear', None) or None when the message says nothing certain about the maximum price."""
    t = _without_wallet(plain(m))
    for c in (t, *_CLAUSE.split(t)):
        if _OTHER_MONEY.search(c): continue
        hit = _first(c, rf"\b(?:{_MAX}|budce\w*|limit\w*)\W+(?:[^\W\d]+\W+){{0,4}}?{_AMOUNT}", rf"{_AMOUNT}\W+(?:budce|limit)", rf"{_AMOUNT}\W+(?:daha )?(?:cox|artiq|baha|yuxari)\b[^.,;!?]{{0,30}}?\b\w*(?:masin|mesin|marem|merem|maram|mayim|meyim|mayin|bilmer\w*|istemir\w*|olmaz|yox|xercleme(?:yin|yek)?)\b", rf"{_AMOUNT}\W+(?:kecme(?:sin|yin)|asma(?:sin|yin))\b",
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

_KEEP = r"(?:(?:az|asagi)\W+(?:qalmasin|olmasin|dusmesin)|qal(?:sin|malidir|mali|maq\w*)|saxla(?:yin|maq\w*)?\b|toxunma\w*|deyme\w*|ehtiyat\w*)"
_PURSE = (("wallet_floor_q", r"pulqab|wallet|кошел"), ("mobile_floor_q", r"mobil|balans|баланс|\bmain\b"))

def floors(m):
    """Money that must stay after a purchase: 'pulqabımda minimum 3 manat qalmalıdır' -> {'wallet_floor_q': 300}.
    Named for the wallet, for the mobile balance, or for both together (total_floor_q) when no purse is named."""
    out = {}
    for c in _CLAUSE.split(plain(m)):
        if not c: continue
        hit = _first(c, rf"{_AMOUNT}(?:\W+\w+){{0,3}}?\W+{_KEEP}", rf"\b(?:keep|leave|остав\w*|остат\w*|остал\w*)\b(?:\W+\w+){{0,5}}?\W+{_AMOUNT}", rf"{_AMOUNT}(?:\W+\w+){{0,4}}?\W+(?:remain\w*|left\b|остат\w*|остав\w*)")
        if not hit or not _q(hit[1]): continue
        out[next((k for k, purse in _PURSE if re.search(purse, c)), "total_floor_q")] = _q(hit[1])
    return out

def wallet_cap(m):
    """'At most 2 manat from the wallet' in qəpik, or None."""
    t = plain(m)
    if "pulqab" not in t or NO_WALLET.search(t) or "wallet_floor_q" in floors(t) or not re.search(r"en cox|maksimum|\bmax\b|qeder|artiq|limit|\w+dan cox|\b(?:yalniz|ancaq|tekce|cemi|sadece)\b", t): return None
    near = [q for c in _clauses(t) if "pulqab" in c for q in amounts(c) if q < 5000]
    if not near and not re.search(r"budce|umumi|paket|\bgb\b", t): near = [q for q in amounts(t) if q < 5000]
    return near[-1] if len(near) == 1 else None

FLOORS = ("wallet_floor_q", "mobile_floor_q", "total_floor_q")  # they outlive a purchase
LIMITS = ("budget_q", "min_gb", "min_days", "max_days", "exact_gb", "exact_days", "days")  # what describes one purchase
_WISH = re.compile(r"\b(?:al|alin|alim|alaq|almaq|aliram|gotur\w*|isteyirem|isteyirdim|lazim\w*|olsun|axtariram|aktiv\w*|qos\w*|teklif|sec\w*)\b")
_ANY = r"\W+(?:\w+\W+){0,3}?(?:vacib dey|onemli dey|ferq etm|ferqi yox|ne olsa)"

def update(prefs, m):
    """Applies the conditions of one message to the remembered ones."""
    t, hard = plain(m), minimums(m)
    days, gb = stated(m)
    if days is not None and hard.get("min_days", 0) > days: days = None  # "not a weekly one" names the period that is refused
    asks = "?" in m and not _WISH.search(t)
    if re.search(r"(?:butun )?sertler\w*(?:im\w*)?\W+(?:hamisini )?(?:unut|legv|sil\b|sifirla)", t):
        for k in (*LIMITS, "wallet", "wallet_cap_q", *FLOORS): prefs.pop(k, None)
    prefs.update(floors(m))  # what must stay after a purchase holds for every later purchase too, until the subscriber changes it
    if re.search(rf"\b(?:muddet|gun)\w*{_ANY}|\bnece gun olsa", t):
        for k in ("min_days", "max_days", "exact_days", "days"): prefs.pop(k, None)
    if re.search(rf"\b(?:hecm|gb|qb)\w*{_ANY}", t):
        for k in ("min_gb", "exact_gb"): prefs.pop(k, None)
    if not asks:  # 'weekly 2 GB, take it' after 'at least 28 days': the newer wish replaces the older limit of the same kind
        if days is not None and (_WISH.search(t) or len(t.split()) < 5):
            if "min_days" not in hard and prefs.get("min_days", 0) > days: prefs.pop("min_days")
            if "max_days" not in hard and prefs.get("max_days", days) < days: prefs.pop("max_days")
            if "exact_days" not in hard and prefs.get("exact_days", days) != days: prefs.pop("exact_days")
            prefs["days"] = days
        if gb is not None and _WISH.search(t) and "min_gb" not in hard and prefs.get("min_gb", 0) > gb: prefs.pop("min_gb")
        if gb is not None and _WISH.search(t) and "exact_gb" not in hard and prefs.get("exact_gb", gb) != gb: prefs.pop("exact_gb")
    if "exact_gb" in hard: prefs.pop("min_gb", None)  # the newest requirement of a kind replaces the older one
    if "min_gb" in hard: prefs.pop("exact_gb", None)
    if "exact_days" in hard:
        for k in ("min_days", "max_days"): prefs.pop(k, None)
    if "min_days" in hard or "max_days" in hard: prefs.pop("exact_days", None)
    prefs.update(hard)
    if "min_days" in hard and prefs.get("max_days", 10**6) < hard["min_days"] and "max_days" not in hard: prefs.pop("max_days")
    if "max_days" in hard and prefs.get("min_days", 0) > hard["max_days"] and "min_days" not in hard: prefs.pop("min_days")
    return hard

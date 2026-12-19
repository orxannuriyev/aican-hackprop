"""Extension "Pulum hara gedir?": match an unexplained recurring charge to services that cost exactly that much.

The account service has no transaction history, so these are candidates, never a verdict.
tests/test_core.py checks every amount and stop command against the cited section.
"""
import re
from .kb import ROWS, fold, plain

# name, provider, period, amount (qəpik), SMS number, SMS text or USSD, source
SERVICES = [
 ("İnanırsan İnanmırsan", "BG Mobile", "gün", 35, "6000", "stop oyun", "VAS-03"),
 ("Hesablama", "BG Mobile", "gün", 25, "3000", "stop", "VAS-03"),
 ("Krossvord", "BG Mobile", "gün", 25, "7117", "stop krossvord", "VAS-03"),
 ("Balans Oyunu", "BG Mobile", "gün", 35, "4000", "stop mentiq", "VAS-04"),
 ("Səs dəyişmə", "Intellic", "gün", 15, "5775", "Stop ses", "VAS-06"),
 ("Tapmaca", "Intellic", "gün", 20, "4404", "Stop Tapmaca", "VAS-06"),
 ("Oxuman", "Intellic", "gün", 30, "2404", "stop oxuman", "VAS-06"),
 ("Tap Qazan", "Intellic", "gün", 21, "9009", "Stop", "VAS-07"),
 ("Foto Priz", "Intellic", "gün", 21, "2300", "Stopf", "VAS-07"),
 ("ZuniGames", "Intellic", "gün", 15, "7557", "Stop", "VAS-07"),
 ("SMS Balans", "Intellic", "gün", 20, "8008", "Stop", "VAS-08"),
 ("az.trainbrain.online", "Beat Media", "gün", 40, "4051", "STOP", "VAS-10"),
 ("LikemeChat", "Beat Media", "gün", 40, "4050", "STOP", "VAS-10"),
 ("videoaz.online", "Beat Media", "gün", 45, "4053", "STOP", "VAS-10"),
 ("musicaz.online", "Beat Media", "gün", 45, "4052", "STOP", "VAS-10"),
 ("Rusça Danış", "InfoCELL", "gün", 9, "7048", "STOP RUS", "VAS-12"),
 ("MobiClub", "Mobisky", "gün", 61, "9858", "STOP", "VAS-13"),
 ("Söz oyunu", "Lsim", "gün", 27, "9606", "STOP", "VAS-14"),
 ("Brandsbox", "Smile MMC", "ay", 118, "2222", "STOP", "VAS-15"),
 ("Kinon (günlük)", "Kinon", "gün", 40, "6606", "Stop Kinon", "KIN-01"),
 ("Kinon (aylıq)", "Kinon", "ay", 599, "6606", "Stop Kinon", "KIN-01"),
 ("Kinon Plus (günlük)", "Kinon", "gün", 100, "6606", "Stop Kinon Plus", "KIN-01"),
 ("Kinon Plus (aylıq)", "Kinon", "ay", 1590, "6606", "Stop Kinon Plus", "KIN-01"),
 ("Viju", "Kinon", "ay", 399, None, "*760#", "KIN-05"),
 ("Premier", "Kinon", "ay", 299, None, "*720#", "KIN-05"),
 ("Setanta Sports + TV", "Kinon", "ay", 1099, "6660", "Stop TV&Sport ay", "KIN-06"),
 ("Yandex Plus (günlük)", "Yandex Plus", "gün", 25, "5055", "Stop gun", "YAN-02"),
 ("Yandex Plus (aylıq)", "Yandex Plus", "ay", 399, "5055", "Stop Ay+", "YAN-02"),
 ("350 MB günlük internet", "Azercell", "gün", 99, "2525", "MINUS", "NET-12"),
 ("1,5 GB günlük internet", "Azercell", "gün", 199, "2525", "MINUS", "NET-13"),
 ("Həftəlik 2 GB internet", "Azercell", "həftə", 400, "2525", "2000-", "NET-09"),
 ("3 GB internet paketi", "Azercell", "28 gün", 900, "2525", "AY-", "NET-01"),
 ("6 GB internet paketi", "Azercell", "28 gün", 1200, "2525", "AY-", "NET-02"),
 ("DigiMax Günlük tarifi", "Azercell", "gün", 100, None, None, "DM-01"),
]
# One free “STOP” ends every service of the provider.
STOP_ALL = {"BG Mobile": ("4027", "VAS-02"), "Intellic": ("4011", "VAS-05"), "Beat Media": ("4026", "VAS-09"), "Lsim": ("4016", "VAS-14")}
# Sections that state the stop command when the price section does not.
STOP_SOURCE = {"KIN-01": "KIN-04", "YAN-02": "YAN-06", "NET-12": "NET-14", "NET-13": "NET-14", "NET-09": "NET-10", "NET-01": "NET-07", "NET-02": "NET-07", "DM-01": "GEN-02"}

_CHARGE = re.compile(r"tutul|tutur|tutub|cixil|cixir|cixib|cixar|yox olur|gedir|kesil|silin|azal|itir|odenis|abune|хара|спис|снима|uje|hara")
_PERIOD = re.compile(r"\d+ (?:gun|hefte|ay)\w*(?: de)? bir|gun ?asiri|her gun|hergun|gunluk|gunde|her ay|ayliq|ayda|her hefte|heftelik|hefted|28 gun|каждый|davamli|daim|tekrar|yene")

def amounts(text):
    """Money amounts in qəpik found in free text: '0,35 AZN', '35 qəpik', '1 manat 18 qəpik'."""
    t, out = fold(text), []
    for a, b in re.findall(r"(\d+)\s*(?:azn|manat|man)\s*(\d{1,2})\s*(?:qepik|qep)", t): out.append(int(a) * 100 + int(b))
    if not out:
        for a, b in re.findall(r"(?<![\d*#])(\d{1,3})[.,](\d{1,2})(?![\d#]|\s*(?:gb|qb|mb|giq))", t): out.append(int(a) * 100 + int(b.ljust(2, "0")))
        for a in re.findall(r"(\d{1,3})\s*(?:qepik|qep|qəpik|коп)", t): out.append(int(a))
        for a in re.findall(r"(?<![\d.,])(\d{1,3})\s*(?:azn|manat|ман)", t): out.append(int(a) * 100)
    return list(dict.fromkeys(out))

_MONTHLY_DAYS = {src: f"{m[1]} gün" for _, _, per, _, _, _, src in SERVICES if per == "ay" and (m := re.search(r"hər (\d+) gündən bir", ROWS[src]["text"]))}  # 'monthly' services whose section gives the exact interval

def period(text):
    """How often the charge is taken, if the message says so: 'gün', 'həftə', 'ay' or 'N gün'. 28 days, 30 days and a month are three different periods."""
    t = re.sub(r"\b(?:son|kecen|axirinci|последн\w*|last) \d+[ -]?\w+", " ", plain(text))  # 'in the last 30 days' is not how often
    n, unit = r"(\d+)[ -]?(gun|hefte|дн|ден|недел|day|week)\w*", {"gun": 1, "дн": 1, "ден": 1, "day": 1, "hefte": 7, "недел": 7, "week": 7}
    def every(m): days = int(m[1]) * unit[m[2]]; return {1: "gün", 7: "həftə"}.get(days, f"{days} gün")
    if m := re.search(rf"(?:\bher|кажд\w*|every|раз в) {n}", t) or re.search(rf"{n}(?: de)? (?:bir|один|раз)\b", t): return every(m)
    if re.search(r"gun ?asiri|через день|every other day", t): return "2 gün"
    if m := re.search(r"\b(\d+) ay(?:dan|da)(?: de)? bir", t): return "ay" if m[1] == "1" else f"{m[1]} ay"
    if re.search(r"her heft|hefted[ae]|hefte\w* bir|кажд\w* недел|every week|weekly", t): return "həftə"
    if re.search(r"her ay|\bayda\b|ayd?an bir|кажд\w* месяц|every month|monthly", t): return "ay"
    if re.search(r"her gun|hergun|(?<!\d )gunde\b|кажд\w* день|every day|daily", t): return "gün"
    if m := re.search(n, t): return every(m)
    return "həftə" if "heftelik" in t else "ay" if "ayliq" in t else "gün" if re.search(r"gunluk|gundelik", t) else None

# 'how much is that a month?' asks for a sum over a month, it does not say how often the money is taken
_HORIZON = r"(?:ayda|ilde|heftede|gunde|bir (?:ayda|ilde|heftede)|(?:\d+|bir) (?:gun|ay|hefte|il)\w*|ay erzinde|il erzinde|ayliq|illik)"
_SUM = re.compile(rf"\b({_HORIZON})\W+(?:(?!her\b)\w+\W+){{0,2}}?(?:ne ?qeder|nece|neceye)\b[^,;!?]*|\b(?:ne ?qeder|nece)\W+(?:\w+\W+){{0,2}}?({_HORIZON})\b[^,;!?]*")
def horizon(text):
    """Days of the period a sum is asked for ('ayda nə qədər edir?' -> 30), or None."""
    m = _SUM.search(plain(text))
    if not m: return None
    h = m[1] or m[2]; n = int(x[0]) if (x := re.match(r"\d+", h)) else 1
    return n * (365 if re.search(r"il\b|ilde|illik", h) else 30 if "ay" in h else 7 if "hefte" in h else 1)

def charges_in(text):
    """Every charge the message names, as (amount in qəpik, period or None): 'hər gün 0,35 AZN, hər ay 3,99 AZN' -> [(35, 'gün'), (399, 'ay')]."""
    t = _SUM.sub(" ", plain(text))
    parts = [p for p in re.split(r"[,;!?\n](?!\d)|\.(?!\d)|\b(?:ve|hem(?: de)?|bir de|and|plus)\b", t) if p.strip()]
    rows, everywhere = [], {p for x in parts if (p := period(x))}
    for x in parts:
        named, every = amounts(x), period(x)
        marks = [m.start() for m in re.finditer(r"\bher (?!\w* ?bir\b)", x)]
        if len(named) > 1 and len(marks) > 1:  # no comma between them: 'hər gün 35 qəpik hər ay 3,99'
            cut = [x[i:j] for i, j in zip([0, *marks[1:]], [*marks[1:], None])]; rows += [(q, period(c)) for c in cut for q in amounts(c)]
        else: rows += [(q, every) for q in named]
    if len(everywhere) == 1: rows = [(q, p or next(iter(everywhere))) for q, p in rows]  # the period was said once, for all of them
    return list(dict.fromkeys(rows))

def about_charge(text):
    t = fold(text)
    return bool(_CHARGE.search(t) and (_PERIOD.search(t) or amounts(text)))

_TROUBLE = re.compile(r"\b(?:legv|dayandir|yenilenme|imtina|sondur|sikayet|narazi|aldat|geri qaytar|qaytarin|pulum\w* (?:qaytar|hara|niye)|xeberim olmadan|cancel|stop|unsubscribe|complain|refund|отключ|отмен|жалоб|верните)\w*")
_BUYS = re.compile(r"\b(?:al|alin|alim|alaq|almaq|aliram|gotur\w*|gotururem|aktiv (?:et|edin|ele|eleyin)|aktivlesdir\w*|qos|qosun|qosul\w*|buy|купи\w*|подключи\w*)\b")

_WHERE = re.compile(r"\bpul\w* (?:hara|nereye|neye) (?:ged|xerclen|yox|ucur|sərf|serf)|\bhara gedir (?:menim )?pul|\bxerc\w* (?:goster|tehlil|xulase|siyahi|hesabat|ne ?qeder|nedir|izah)|\b(?:ayliq|muntezem|daimi|sabit) xerc\w*|"
                    r"\bneye (?:bu qeder )?(?:pul|xerc)\w* (?:ged|ver|ode|cix)|\bbalans\w* (?:niye|nece|neden|ne ucun) (?:bele )?(?:tez )?(?:azal|bit|eriy|qurtar)|куда (?:уходят|деваются|делись|идут) (?:мои )?деньги|where (?:does|is|did) (?:all )?my money")
def overview_asked(text):
    """'Pulum hara gedir?' with no amount: a question about all regular costs, answered from the account."""
    return len(fold(text).split()) <= 14 and not amounts(text) and bool(_WHERE.search(fold(text)))

def fee(tariff):
    """(days, qəpik) of a tariff as its section states it, or None."""
    text = ROWS.get(tariff, {}).get("text", "")
    if m := re.search(r"(\d+) gün üçün (\d+)(?:,(\d\d))? AZN", text): return int(m[1]), int(m[2]) * 100 + int(m[3] or 0)
    if m := re.search(r"Günlük haqq (\d+)(?:,(\d\d))? AZN", text): return 1, int(m[1]) * 100 + int(m[2] or 0)
    return None

def monthly(q, per):
    """What a recurring charge adds up to in 30 days, by plain arithmetic; None when the period does not say."""
    step = {"gün": 1, "həftə": 7, "ay": 30}.get(per) or (int(m[1]) if (m := re.match(r"(\d+) gün", per or "")) else None)
    return q * (30 // step) if step else None

def about_trouble(text):
    """An unexpected charge, a cancellation or a complaint, and no wish to buy: such a message must not be answered with a pack to buy."""
    t = fold(text)
    return not _BUYS.search(t) and bool(_TROUBLE.search(t) or about_charge(text) or amounts(text) and re.search(r"\bged\w*|getdi|cixdi|tutdu|azal", t))

_SMS = re.compile(r"(?<![\d.,*#+])(\d{4})(?![\d#]|[.,]\d)")
def hinted(text):
    """Services the message points at by name or by short number."""
    t, numbers = fold(text), set(_SMS.findall(text))
    return {s[0] for s in SERVICES if s[4] in numbers or re.search(rf"\b{re.escape(re.sub(r' *[(].*', '', fold(s[0])))}", t) and len(re.sub(r" *[(].*", "", s[0])) > 3 and not s[0][0].isdigit()}

def _hits(q, every):
    hits = [s for s in SERVICES if s[3] == q and (every is None or s[2] == every)]
    if not hits: hits = [(*s[:2], every, *s[3:]) for s in SERVICES if s[3] == q and s[2] == "ay" and _MONTHLY_DAYS.get(s[6]) == every]
    if not hits and every == "ay": hits = [s for s in SERVICES if s[3] == q and s[2] == "28 gün"]  # "every month" is how people say 28 days; the period is shown as it is
    return hits

def find(text):
    """Candidates whose price and period equal a charge named in the message, grouped by charge; the ones the subscriber points at come first."""
    if not about_charge(text): return []
    out, seen, hints = [], set(), hinted(text)
    for q, every in charges_in(text):
        for n, v, per, q_, to, txt, src in sorted(_hits(q, every), key=lambda s: s[0] not in hints):
            if (n, per) in seen: continue
            seen.add((n, per)); out.append({"name": n, "provider": v, "period": per, "amount_q": q_, "sms_to": to, "sms_text": txt, "likely": n in hints, "source_ids": list(dict.fromkeys([src, STOP_SOURCE.get(src, src)]))})
    return out

def unmatched(text):
    """Charges with a stated period that no service in the knowledge base explains."""
    return [(q, p) for q, p in charges_in(text) if p and not _hits(q, p)] if about_charge(text) else []

def total(text):
    """(amount, period, days, sum) for 'how much is that a month?': exact arithmetic on what the subscriber wrote, not a forecast."""
    days, rows = horizon(text), charges_in(text)
    if not days or len(rows) != 1 or not rows[0][1]: return None
    q, p = rows[0]
    if p == "ay": return (q, p, days, q * 12) if days == 365 else None
    step = {"gün": 1, "həftə": 7}.get(p) or (int(m[1]) if (m := re.match(r"(\d+) gün", p)) else None)
    return (q, p, days, q * (days // step)) if step and days >= step else None

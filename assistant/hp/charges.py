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

def about_charge(text):
    t = fold(text)
    return bool(_CHARGE.search(t) and (_PERIOD.search(t) or amounts(text)))

_TROUBLE = re.compile(r"\b(?:legv|dayandir|yenilenme|imtina|sondur|sikayet|narazi|aldat|geri qaytar|qaytarin|pulum\w* (?:qaytar|hara|niye)|xeberim olmadan|cancel|stop|unsubscribe|complain|refund|отключ|отмен|жалоб|верните)\w*")
_BUYS = re.compile(r"\b(?:al|alin|alim|alaq|almaq|aliram|gotur\w*|gotururem|aktiv (?:et|edin|ele|eleyin)|aktivlesdir\w*|qos|qosun|qosul\w*|buy|купи\w*|подключи\w*)\b")

def about_trouble(text):
    """An unexpected charge, a cancellation or a complaint, and no wish to buy: such a message must not be answered with a pack to buy."""
    t = fold(text)
    return not _BUYS.search(t) and bool(_TROUBLE.search(t) or about_charge(text) or amounts(text) and re.search(r"\bged\w*|getdi|cixdi|tutdu|azal", t))

def find(text):
    """Candidates whose price equals an amount named in the message."""
    if not about_charge(text): return []
    want = set(amounts(text))
    every = period(text)
    hits = [s for s in SERVICES if s[3] in want and (every is None or s[2] == every)]
    if not hits: hits = [(*s[:2], every, *s[3:]) for s in SERVICES if s[3] in want and s[2] == "ay" and _MONTHLY_DAYS.get(s[6]) == every]
    if not hits and every == "ay": hits = [s for s in SERVICES if s[3] in want and s[2] == "28 gün"]  # "every month" is how people say 28 days; the period is shown as it is
    return [{"name": n, "provider": v, "period": per, "amount_q": q, "sms_to": to, "sms_text": txt,
             "source_ids": list(dict.fromkeys([src, STOP_SOURCE.get(src, src)]))} for n, v, per, q, to, txt, src in hits]

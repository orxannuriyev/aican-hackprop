"""Extension "Pulum hara gedir?": match an unexplained recurring charge to services that cost exactly that much.

The account service has no transaction history, so these are candidates, never a verdict.
tests/test_core.py checks every amount and stop command against the cited section.
"""
import re
from .kb import fold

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
_PERIOD = re.compile(r"her gun|hergun|gunluk|gunde|her ay|ayliq|ayda|her hefte|heftelik|hefted|28 gun|каждый|davamli|daim|tekrar|yene")

def amounts(text):
    """Money amounts in qəpik found in free text: '0,35 AZN', '35 qəpik', '1 manat 18 qəpik'."""
    t, out = fold(text), []
    for a, b in re.findall(r"(\d+)\s*(?:azn|manat|man)\s*(\d{1,2})\s*(?:qepik|qep)", t): out.append(int(a) * 100 + int(b))
    if not out:
        for a, b in re.findall(r"(?<![\d*#])(\d{1,3})[.,](\d{1,2})(?![\d#])", t): out.append(int(a) * 100 + int(b.ljust(2, "0")))
        for a in re.findall(r"(\d{1,3})\s*(?:qepik|qep|qəpik|коп)", t): out.append(int(a))
        for a in re.findall(r"(?<![\d.,])(\d{1,3})\s*(?:azn|manat|ман)", t): out.append(int(a) * 100)
    return list(dict.fromkeys(out))

def period(text):
    """How often the charge is taken, if the message says so. '28 gün' and 'ay' are different periods."""
    t = fold(text)
    if re.search(r"28 gun|iyirmi sekkiz gun", t): return "28 gün"
    if re.search(r"her heft|heftelik|hefted[ae]|hefte\w* bir|кажд\w* недел|every week|weekly", t): return "həftə"
    if re.search(r"her ay|ayliq|\bayda|ayd?an bir|кажд\w* месяц|every month|monthly", t): return "ay"
    if re.search(r"her gun|hergun|gunluk|gunde|gunasiri|кажд\w* день|every day|daily", t): return "gün"
    return None

def about_charge(text):
    t = fold(text)
    return bool(_CHARGE.search(t) and (_PERIOD.search(t) or amounts(text)))

def find(text):
    """Candidates whose price equals an amount named in the message."""
    if not about_charge(text): return []
    want = set(amounts(text))
    every = period(text)
    hits = [s for s in SERVICES if s[3] in want and (every is None or s[2] == every)]
    if not hits and every == "ay": hits = [s for s in SERVICES if s[3] in want and s[2] == "28 gün"]  # "every month" is how people say 28 days; the period is shown as it is
    return [{"name": n, "provider": v, "period": per, "amount_q": q, "sms_to": to, "sms_text": txt,
             "source_ids": list(dict.fromkeys([src, STOP_SOURCE.get(src, src)]))} for n, v, per, q, to, txt, src in hits]

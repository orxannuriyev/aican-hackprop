"""How long a top-up keeps the line active. The ranges are parsed from the knowledge base, the lookup is done in code."""
import re
from .charges import amounts
from .kb import ROWS, fold

_q = lambda s: round(float(s.replace(",", ".")) * 100)
RANGES = []  # (from, to, days or None, section)
for _id in ("PAY-01", "PAY-02"):
    _t = ROWS[_id]["text"]
    RANGES += [(_q(a), _q(b), int(d), _id) for a, b, d in re.findall(r"(\d+(?:,\d+)?)–(\d+(?:,\d+)?) AZN üçün (\d+) gün", _t)]
    RANGES += [(_q(a), _q(b), None, _id) for a, b in re.findall(r"(\d+(?:,\d+)?)–(\d+(?:,\d+)?) AZN aralığının müddəti mənbədə yoxdur", _t)]
    RANGES += [(_q(a), 10**9, int(d), _id) for a, d in re.findall(r"(\d+) AZN və daha çox məbləğ üçün də (\d+) gün", _t)]

_ABOUT = re.compile(r"\b(yukle|artir|gun|aktiv|muddet|kart|balans)|пополн|дн", re.I)

def lookup(message):
    """[(amount, days or None, section)] for amounts in a message about topping up."""
    if not _ABOUT.search(fold(message)): return []
    return [(q, days, sid) for q in amounts(message) for lo, hi, days, sid in RANGES if lo <= q <= hi]

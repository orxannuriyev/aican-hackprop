"""Knowledge base: loaded once, rendered into the cached prompt, searchable when no model answers."""
import collections, json, math, os, re, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / os.getenv("KB_DIR", "kb")
ROWS = {}
for scope in ("policy", "core", "optional"):
    for line in (DIR / f"{scope}.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        ROWS[row["source_id"]] = row

def line(r): return f"[{r['source_id']}] {r['title']}: {r['text']}"

# Messages subscribers could send about each section, written by a model when the index is built (hp/index.py). Search only, never shown.
_asked = DIR / "questions.json"
ASKED = json.loads(_asked.read_text(encoding="utf-8")) if _asked.exists() else {}
def asked(i): return " ".join(ASKED.get(i, {}).get("q", ()))

def render(scopes=("policy", "core", "optional"), ids=None):
    """Sections (all, or only ids) as one line each. The order never changes, so the prompt prefix stays cacheable."""
    out, topic = [], None
    for r in ROWS.values():
        if r["scope"] not in scopes or ids is not None and r["source_id"] not in ids: continue
        if r["topic"] != topic:
            topic = r["topic"]; out.append(f"\n## {topic}")
        out.append(line(r))
    return "\n".join(out)

_FOLD = str.maketrans("əğıöşüç", "egiosuc")
def fold(s):
    """Lower-case and drop Azerbaijani diacritics: 'Pulqabı' and 'pulqabi' compare equal."""
    s = s.replace("İ", "i").replace("I", "i")
    return unicodedata.normalize("NFKC", s).casefold().replace("\u0307", "").translate(_FOLD)

_WORDS = {"sifir": 0, "bir": 1, "iki": 2, "uc": 3, "dord": 4, "bes": 5, "alti": 6, "yeddi": 7, "sekkiz": 8, "doqquz": 9, "on": 10, "iyirmi": 20, "otuz": 30, "qirx": 40, "elli": 50}
_UNIT = r"(?:manat|azn|gb|qb|giq|mb|meqabayt|gun|hefte|saat|il\b|illik|ay\b|ayliq|aydan|yarim)"
_SPELLED = re.compile(rf"\b(?:(on|iyirmi|otuz|qirx|elli) )?(sifir|bir|iki|uc|dord|bes|alti|yeddi|sekkiz|doqquz|on|iyirmi|otuz|qirx|elli)\b(?=\W+{_UNIT})")
_MB = re.compile(r"(\d+)\s*(?:mb|meqabayt\w*|meqa|мб)(?![a-z])")

def plain(m):
    """Folded text with every quantity in one spelling: 'on beş manat' -> '15 manat', '3000 MB' -> '3 gb', '3,5 GB' -> '3.5 gb'."""
    t = re.sub(r"\W*\b(?:zehmet olmasa|xahis (?:edirem|olunur))\b[^\w?]*", " ", fold(m))  # politeness is neither a condition nor a clause
    t = _SPELLED.sub(lambda x: str(_WORDS.get(x[1], 0) + _WORDS[x[2]]), t)
    t = re.sub(r"(\d+) yarim(?=\W+(?:gb|qb|giq))", r"\1.5", t)
    t = _MB.sub(lambda x: f"{int(x[1]) / (1000 if int(x[1]) % 1000 == 0 or int(x[1]) % 512 else 1024):g} gb", t)
    return re.sub(r"(\d+),(\d+)(?=\s*(?:gb|qb|гб|giq))", r"\1.\2", t).strip()

_STOP = {"de", "bir", "ve", "ne", "ucun", "bu", "ki", "mi", "men", "ile", "da", "var", "nedir", "nece", "olar"}
def tokens(s): return [w[:6] for w in re.findall(r"\w+", fold(s)) if w not in _STOP]

def tokens_full(s): return re.findall(r"\w+", fold(s))

def words(r): return collections.Counter(tokens(" ".join((r["topic"], r["title"], r["title"], r["text"], asked(r["source_id"])))))
_DOCS = {i: words(r) for i, r in ROWS.items()}
_DF = collections.Counter(w for d in _DOCS.values() for w in d)
_AVG = sum(sum(d.values()) for d in _DOCS.values()) / len(_DOCS)

def search(q, k=3):
    """BM25 with six-letter stems. Returns [(score, row)]."""
    query = set(tokens(q))
    def score(doc):
        n = sum(doc.values())
        return sum(math.log((len(_DOCS) + 1) / (_DF[w] + .5)) * doc[w] * 2.2 / (doc[w] + 1.2 * (.25 + .75 * n / _AVG))
                   for w in query & doc.keys())
    ranked = sorted(((score(d), i) for i, d in _DOCS.items()), reverse=True)
    return [(s, ROWS[i]) for s, i in ranked[:k] if s > 0]

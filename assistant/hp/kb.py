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

_STOP = {"de", "bir", "ve", "ne", "ucun", "bu", "ki", "mi", "men", "ile", "da", "var", "nedir", "nece", "olar"}
def tokens(s): return [w[:6] for w in re.findall(r"\w+", fold(s)) if w not in _STOP]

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

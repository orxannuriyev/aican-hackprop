"""Builds the retrieval test data with a model that is neither the embedder nor the answering model.
queries.json: two spoken questions per section. distractors.json: invented telecom sections that imitate a larger company's documents.
Both are for measurement only and are never loaded by the app. Run: set -a; . ./.env; set +a; .venv/bin/python bench/make_retrieval_set.py"""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
from hp import kb, llm
import httpx; llm._http = httpx.Client(timeout=120)
def ask(system, user, schema, tokens):
    for _ in range(4):
        try: return json.loads(llm._anthropic(system, [], user, None, "claude-haiku-5-5", schema, tokens)[0])
        except (llm.ProviderError, ValueError): pass
    return None
Q = {"type": "object", "additionalProperties": False, "required": ["spoken", "paraphrase"], "properties": {"spoken": {"type": "string"}, "paraphrase": {"type": "string"}}}
QS = """You write test questions for an Azerbaijani telecom help desk. Given ONE knowledge-base section, write two questions a real prepaid subscriber would type that this section answers. They must be answerable from this section specifically, so keep the detail that sets it apart (volume, period, product name if people would say it).
- spoken: casual, as typed on a phone, without Azerbaijani letters (e instead of ə, i instead of ı, s instead of ş, c instead of ç), a typo is fine.
- paraphrase: correct Azerbaijani, describing the situation in everyday words and AVOIDING the section's own wording and title wherever possible.
Never mention section IDs."""
def queries(r):
    d = ask(QS, f"{r['topic']} / {r['title']}: {r['text']}", Q, 400)
    return [{"id": r["source_id"], "kind": k, "q": d[k]} for k in ("spoken", "paraphrase")] if d else []
D = {"type": "object", "additionalProperties": False, "required": ["sections"], "properties": {"sections": {"type": "array", "items": {"type": "object", "additionalProperties": False,
     "required": ["title", "text"], "properties": {"title": {"type": "string"}, "text": {"type": "string"}}}}}}
THEMES = ["korporativ tariflər", "ev interneti (fiber)", "ev interneti cihazları və quraşdırma", "fakturalı fərdi tariflər", "cihaz kreditləri", "mağaza və xidmət mərkəzləri", "IoT və GPS izləmə", "bulud saxlanması", "IPTV kanalları",
  "loyallıq proqramı və xallar", "nömrə seçimi və qızıl nömrələr", "korporativ SMS göndərişi", "M2M SIM-lər", "təhlükəsizlik və antivirus xidməti", "uşaq nəzarəti xidməti", "ailə paketi", "tələbə kampaniyaları", "bayram kampaniyaları",
  "telefon sığortası", "ikinci nömrə xidməti", "səsli poçt", "konfrans zəng", "beynəlxalq zəng paketləri", "dəniz və təyyarə rominqi", "planşet interneti", "modem və router satışı", "fakturanın ödənilməsi", "müqavilə və sənədləşmə",
  "şirkət daxili nömrələr", "iş elanları və təcrübə", "texniki dəstək: ev interneti", "texniki dəstək: IPTV", "API və tərtibatçı portalı", "ekoloji layihələr", "şəbəkə təmiri xəbərdarlıqları", "qocalar üçün tarif", "turist SIM", "oyun abunələri", "musiqi abunələri", "e-kitab abunələri"]
def distract(a):
    theme, part = a
    d = ask("You invent realistic internal help-desk sections in Azerbaijani for a FICTIONAL large telecom company. Include concrete fictional prices, periods, codes and conditions. Each text is 30-60 words. Do not name any real company.",
            f"Mövzu: {theme}. Hissə {part}/3. 10 müxtəlif bölmə yaz (bu hissədə başqa hissələrdən fərqli alt mövzular).", D, 4000)
    return [{"source_id": f"X{THEMES.index(theme):02d}{part}-{i:02d}", "topic": theme, **s} for i, s in enumerate(d["sections"])] if d else []
with ThreadPoolExecutor(16) as e:
    q = [x for l in e.map(queries, kb.ROWS.values()) for x in l]
    x = [s for l in e.map(distract, [(t, p) for t in THEMES for p in (1, 2, 3)]) for s in l]
(HERE / "queries.json").write_text(json.dumps(q, ensure_ascii=False, indent=0)); (HERE / "distractors.json").write_text(json.dumps(x, ensure_ascii=False, indent=0))
print(len(q), "queries,", len(x), "distractors,", sum(len(s["text"]) for s in x), "chars")
for y in q[40:48]: print(y)

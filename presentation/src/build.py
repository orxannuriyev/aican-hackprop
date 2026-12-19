"""python3 build.py ["Komanda adı"]  ->  ../AICan_Teqdimat.html, one self-contained file."""
import base64, json, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent; P = H.parent.parent / "assistant"; PUB = P / "public"
rd = lambda p: Path(p).read_text(encoding="utf-8")
uri = lambda p, t: f"data:{t};base64," + base64.b64encode(Path(p).read_bytes()).decode()
page, css, js = rd(PUB / "index.html"), rd(PUB / "assets/app.css"), rd(PUB / "assets/app.js")
fonts = {f: uri(PUB / "assets" / f, "font/woff2") for f in ("onest-latin.woff2", "onest-latin-ext.woff2")}
svgs = re.findall(r'<svg class="simka".*?</svg>', page, re.S); assert len(svgs) >= 2
safe = lambda o: json.dumps(o, ensure_ascii=False).replace("<", "\\u003c")

# the product's own page with its own code; only the network is replaced by the recording
app_css, app_js = css, js
for f, u in fonts.items(): app_css = app_css.replace(f"url({f})", f"url({u})")
app_js, n = re.subn(r"/assets/simka-yes\.svg\?v=\d+", uri(PUB / "assets/simka-yes.svg", "image/svg+xml"), app_js); assert n == 1
body = re.search(r"<body>(.*?)<script src=", page, re.S).group(1)
rec = (f'<!doctype html><html lang="az"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>{app_css}</style></head><body>{body}'
       f'<script type="application/json" id="rec">{safe(json.loads(rd(H / "recorded.json")))}</script><script>{rd(H / "replay.js")}</script><script>{app_js}</script><script>{rd(H / "driver.js")}</script></body></html>')
assert "/assets/" not in rec, re.findall(r".{40}/assets/.{30}", rec)[:3]

face = "".join(re.findall(r"@font-face\{.*?\}", css))
for f, u in fonts.items(): face = face.replace(f"url({f})", f"url({u})")
CAP = [("shot1.jpg", "Təklif: 9 ₼ iki mənbəyə bölünür"), ("shot2.jpg", "Təsdiqdən sonra qəbz və qalıqlar"), ("shot3.jpg", "Alışın cavabı itəndə hesab yoxlanılır"), ("shot4.jpg", "“Pulum hara gedir?”")]
shots = "".join(f'<figure><figcaption>{c}</figcaption><img alt="" src="{uri(H / f, "image/jpeg")}"></figure>' for f, c in CAP if (H / f).exists())
out = rd(H / "deck.html")
for k, v in {"CSS": rd(H / "deck.css").replace("{{FONTS}}", face), "ICON": uri(PUB / "assets/icon.svg", "image/svg+xml"), "SIMKA": svgs[0], "SIMKA_W": svgs[1], "QR": rd(H / "qr.svg"), "SHOTS": shots,
             "NOTES": safe(json.loads(rd(H / "notes.json"))), "RECDOC": safe(rec), "JS": rd(H / "deck.js").replace("{{TEAM}}", sys.argv[1] if len(sys.argv) > 1 else "")}.items(): out = out.replace("{{" + k + "}}", v)
dst = H.parent / "AICan_Teqdimat.html"; dst.write_text(out, encoding="utf-8"); print(dst, round(len(out.encode()) / 1024), "KB")

# speaker notes as a document, from the same texts
n, t = json.loads(rd(H / "notes.json")), 0
o = ["# Natiq qeydləri və suallar", "", "Cəmi 5:00, sonra 2 dəqiqə sual-cavab. Eyni mətn slaydda **S** düyməsi ilə açılır.", ""]
for i, (k, d) in enumerate(re.findall(r'<section class="s(?: dark)?" id="(\w+)" data-t="(\d+)"', out)):
    e = t + int(d); x = n[k]; o += [f"## {i + 1}. {x['title']} ({t // 60}:{t % 60:02d}–{e // 60}:{e % 60:02d})", "", x["say"].replace("\n", "\n\n"), ""]; t = e
    if x.get("say1"): o += ["**→ basdıqdan sonra:** " + x["say1"], ""]
    if x.get("steps"): o += ["- " + s.replace("\n\n", " ") for s in x["steps"]] + [""]
    if x.get("do"): o += ["> " + x["do"].replace("\n", "\n> "), ""]
assert t == 300, t
(H.parent / "NATIQ_QEYDLERI.md").write_text("\n".join(o) + "\n" + rd(H / "qa.md"), encoding="utf-8")

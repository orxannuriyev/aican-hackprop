"""Draws the AICan mascot and logo files. Run from assistant/: .venv/bin/python brand/simka.py"""
import math
BODY = "M44 12H66.500c2.900 0 5.700 1.200 7.800 3.200L84.800 25.700A11 11 0 0 1 88 33.500V82a12 12 0 0 1-12 12H44a12 12 0 0 1-12-12V24A12 12 0 0 1 44 12z"
def arc(cx, cy, r, a0, a1):
    p = lambda a: f"{cx + r * math.sin(math.radians(a)):.1f} {cy - r * math.cos(math.radians(a)):.1f}"
    return f"M{p(a0)}A{r} {r} 0 0 1 {p(a1)}"
def simka(m, n, c, pose="wave"):
    """m body, n face (background colour), c accent."""
    up = pose == "yes"
    left = (f'<path d="M33 60C21 58 15 48 16 36"/><circle cx="16" cy="35" r="2.200"/>' if up else '<path d="M33 60C21 62 16 70 19 80"/><circle cx="19.500" cy="81" r="2.200"/>')
    waves = "" if up else f'<g class="sig" fill="none" stroke="{c}" stroke-width="4.500" stroke-linecap="round"><path d="{arc(104,33,12.5,15,80)}"/><path d="{arc(104,33,21,18,77)}"/></g>'
    eyes = (f'<g fill="none" stroke="{n}" stroke-width="4.600" stroke-linecap="round"><path d="M43.500 43c1.500-6 9-6 10.500 0M66 43c1.500-6 9-6 10.500 0"/></g>' if up else
            f'<g class="eyes"><ellipse cx="48.500" cy="40" rx="5.400" ry="7" fill="{n}"/><ellipse cx="71.500" cy="40" rx="5.400" ry="7" fill="{n}"/><g class="pu" fill="{m}"><circle cx="50.600" cy="37.200" r="2.300"/><circle cx="73.600" cy="37.200" r="2.300"/></g></g>')
    return (f'<g fill="none" stroke="{m}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round">{left}'
            f'<g class="arm"><path d="M87 60C99 58 105 49 104 35"/><circle cx="104" cy="34" r="2.200"/></g></g>{waves}'
            f'<g class="leg l"><path stroke="{m}" stroke-width="8" stroke-linecap="round" d="M50 90v17"/><path fill="{c}" d="M45 104h8.500c6.500 0 10 3.500 10 8.200 0 1-.8 1.800-1.800 1.800H47a2.500 2.500 0 0 1-2.500-2.500z"/></g>'
            f'<g class="leg r"><path stroke="{m}" stroke-width="8" stroke-linecap="round" d="M70 90l6 15"/><path fill="{c}" transform="rotate(-20 76 106)" d="M71 101h8.500c6.500 0 10 3.500 10 8.200 0 1-.8 1.800-1.800 1.800H73a2.500 2.500 0 0 1-2.500-2.500z"/></g>'
            f'<path fill="{m}" d="{BODY}"/>{eyes}'
            f'<path fill="{n}" d="M52.500 51.500h15c1.200 0 2 1 1.800 2.200-.8 4.600-4.500 7.800-9.300 7.800s-8.500-3.200-9.300-7.800c-.2-1.200.6-2.200 1.800-2.200z"/>'
            f'<rect x="43.500" y="67.500" width="33" height="20" rx="5" fill="{c}"/><path d="M54 67.500v20M66 67.500v20M43.500 77.500H54M66 77.500h10.500" stroke="{m}" stroke-width="2.600" fill="none"/>')
def face(m, n, c):
    """Simplified head for 16-40 px."""
    return (f'<path fill="{m}" d="M14 3h14.800c1.600 0 3.100.6 4.200 1.700l6.300 6.300A6 6 0 0 1 41 15.200V37a8 8 0 0 1-8 8H14a8 8 0 0 1-8-8V11a8 8 0 0 1 8-8z"/>'
            f'<ellipse cx="16.500" cy="21" rx="3.500" ry="4.400" fill="{n}"/><ellipse cx="30.500" cy="21" rx="3.500" ry="4.400" fill="{n}"/><path d="M15 31.500c2.500 6 14.500 6 17 0" fill="none" stroke="{c}" stroke-width="4.600" stroke-linecap="round"/>')
D, W = "#3b1672", "#fff"
THEMES = {"light": (D, W, "#1fa9be", "#1398ad", D), "dark": (W, D, "#1fb3c8", "#38c6d9", W)}

if __name__ == "__main__":
    import re
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen
    f = instantiateVariableFont(TTFont("public/assets/onest-latin.woff2"), {"wght": 800})
    gs, cm, up, hm = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm, f["hmtx"]
    def word(t, x, size, base):
        out, k = [], size / up
        for ch in t:
            g = cm[ord(ch)]; p = SVGPathPen(gs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip(".")); gs[g].draw(TransformPen(p, (k, 0, 0, -k, x, base))); out.append(p.getCommands()); x += hm[g][0] * k - .03 * size
        return "".join(out), x
    svg = lambda w, h, b: f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h}" role="img" aria-label="AICan">{b}</svg>\n'
    w = lambda n, s: open(n, "w").write(s)
    for t, (m, n, c, ai, can) in THEMES.items():
        for pose in ("wave", "yes"): w(f"brand/simka-{pose}-{t}.svg", svg(132, 120, simka(m, n, c, pose)))
        p1, x = word("AI", 142, 72, 80); p2, x = word("Can", x, 72, 80)
        w(f"brand/aican-logo-{t}.svg", svg(x + 4, 120, simka(m, n, c) + f'<path fill="{ai}" d="{p1}"/><path fill="{can}" d="{p2}"/>'))
        w(f"brand/aican-icon-{t}.svg", svg(48, 48, face(m, n, c)))
    w("brand/aican-app-icon.svg", svg(48, 48, f'<rect width="48" height="48" rx="11" fill="{D}"/><g transform="translate(6.600 5.800) scale(.74 .76)">' + face(W, D, "#1fb3c8") + "</g>"))

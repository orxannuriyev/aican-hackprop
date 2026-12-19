"use strict";
const $ = id => document.getElementById(id), LIVE = "https://hackprop-assistant.vercel.app/", TEAM = "{{TEAM}}";
const Q = new URLSearchParams(location.search), PRINT = Q.has("print"), STILL = PRINT || Q.has("still") || matchMedia("(prefers-reduced-motion:reduce)").matches;
const root = document.documentElement, all = [...document.querySelectorAll(".s")], main = all.filter(s => !s.classList.contains("bk")), backup = all.filter(s => s.classList.contains("bk"));
const NOTES = JSON.parse($("notes").textContent);
root.classList.toggle("still", STILL); root.classList.toggle("print", PRINT);
if (TEAM) document.querySelector("[data-team]").textContent = ", komanda: " + TEAM;

// ---------- fill repeated marks ----------
const bits = (box, n) => { for (let i = 0; i < n; i++) { const e = document.createElement("i"); e.style.setProperty("--i", i); box.append(e); } };
bits(document.querySelector(".t68"), 68); bits(document.querySelector(".t32"), 32);
document.querySelectorAll(".msgs li").forEach((e, i) => e.style.setProperty("--i", i));
const pal = w => { const n = $(w ? "simka-w" : "simka").content.firstElementChild.cloneNode(true); return n; };
for (const b of document.querySelectorAll("[data-simka]")) { const n = pal(b.dataset.simka === "w"); n.classList.add("stand"); b.append(n); }
{ const v = pal(false), w = pal(true); v.classList.add("vi"); w.classList.add("wh"); $("walker").append(v, w); }
main.forEach((s, i) => { const b = document.createElement("button"); b.setAttribute("aria-label", "Slayd " + (i + 1)); b.append(document.createElement("i")); b.onclick = () => go(i); $("stops").append(b); });
backup.forEach((s, i) => { const li = document.createElement("li"), b = document.createElement("button"), n = document.createElement("b"); n.textContent = i + 1; b.append(n, s.dataset.name); b.onclick = () => { $("index").close(); go(main.length + i); }; li.append(b); $("index").querySelector("ol").append(li); });

// ---------- scale ----------
function fit() { if (PRINT) return; const k = Math.min(innerWidth / 1920, innerHeight / 1080); $("stage").style.transform = `scale(${k}) translate(-50%,-50%)`; }
addEventListener("resize", fit); fit();

// ---------- navigation ----------
let at = -1, build = 0, lastMain = 0, walkT;
function counts(s) {                             // numbers run up once, when their slide opens
  for (const e of s.querySelectorAll("[data-count]")) {
    const to = +e.dataset.count, end = e.dataset.after || "", pre = e.dataset.before || "", t0 = performance.now() + 450, run = e.run = {}; e.textContent = pre + "0" + end;
    const f = t => { if (e.run !== run) return; const k = Math.max(0, Math.min((t - t0) / 1400, 1)), v = Math.round(to * (1 - (1 - k) ** 3)); e.textContent = pre + fmt(v) + end; if (k < 1) requestAnimationFrame(f); }; requestAnimationFrame(f);
    setTimeout(() => { if (e.run === run) { e.run = null; e.textContent = pre + fmt(to) + end; } }, 2600);
  }
}
const builds = s => Number(s.dataset.builds || 0);
function paint(i, b) {
  const fromSolo = document.body.classList.contains("solo");
  all.forEach((s, k) => s.classList.toggle("on", k === i)); const s = all[i];
  s.classList.toggle("b1on", b > 0); document.body.classList.toggle("night", s.classList.contains("dark")); document.body.classList.toggle("backup", i >= main.length); document.body.classList.toggle("solo", i === 0 || i === main.length - 1);
  if (i < main.length) {
    [...$("stops").children].forEach((e, k) => { e.className = k < i ? "past" : k === i ? "now" : ""; });
    const w = $("walker"), x = (i + .5) / main.length * 100 + "%";
    if (i === 0 || i === main.length - 1 || (fromSolo && i < main.length)) { w.style.transition = "none"; w.style.left = x; void w.offsetWidth; w.style.transition = ""; }
    else if (w.style.left && w.style.left !== x && !STILL) { w.classList.toggle("back", parseFloat(w.style.left) > parseFloat(x)); w.classList.add("walk"); clearTimeout(walkT); walkT = setTimeout(() => w.classList.remove("walk", "back"), 950); }
    w.style.left = x;
  }
}
function go(i, b = 0) {
  i = Math.max(0, Math.min(all.length - 1, i)); const jump = i !== at, was = at; if (i < main.length) lastMain = i;
  at = i; build = b; history.replaceState(null, "", location.search + "#" + (i + 1) + (b ? "." + b : ""));
  if (jump && was >= 0 && document.startViewTransition && !STILL && !document.hidden) { const solo = k => k === 0 || k === main.length - 1; document.body.classList.toggle("morph", i < main.length && was < main.length && solo(was) !== solo(i)); const t = document.startViewTransition(() => paint(i, b)); t.finished.then(() => document.body.classList.remove("morph"), () => {}); t.ready.catch(() => {}); t.finished.catch(() => {}); } else paint(i, b);
  if (jump && !STILL) counts(all[i]);
  if (all[i].id === "demo") Demo.enter(); else if (main[i + 1]?.id === "demo") Demo.prepare();
  Speaker.sync();
}
function next() {
  if (all[at].id === "demo" && Demo.next()) return;
  if (build < builds(all[at])) return go(at, build + 1);
  if (at === main.length - 1 || at === all.length - 1) return;
  go(at + 1);
}
function prev() { if (at >= main.length) return go(lastMain); if (build) return go(at, build - 1); if (at) go(at - 1, builds(all[at - 1])); }
const index = () => $("index").open ? $("index").close() : $("index").showModal();
let black;
function key(e) {
  if (e.metaKey || e.ctrlKey || e.altKey) return; const k = e.key, typing = e.target.matches?.("input"), low = k.toLowerCase();
  if ($("index").open) { if (/^[1-9]$/.test(k) && backup[k - 1]) { $("index").close(); go(main.length + Number(k) - 1); } else if (low === "q") $("index").close(); else return; e.preventDefault(); return; }
  if (typing && k.startsWith("Arrow")) return;
  if (black && low !== "b") { black.remove(); black = null; }
  if (["ArrowRight", "PageDown"].includes(k) || (k === " " && e.target.tagName !== "BUTTON")) next();
  else if (["ArrowLeft", "PageUp"].includes(k)) prev();
  else if (k === "Home") go(0); else if (k === "End") go(main.length - 1);
  else if (low === "f") document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen?.();
  else if (low === "s") Speaker.open(); else if (low === "q") index(); else if (low === "l" && all[at].id === "demo") Demo.use(Demo.mode === "live" ? "rec" : "live", true);
  else if (low === "b") { if (black) { black.remove(); black = null; } else { black = document.createElement("div"); black.id = "black"; document.body.append(black); } }
  else return; e.preventDefault();
}
addEventListener("keydown", key);
let tx = null; addEventListener("touchstart", e => tx = e.touches[0].clientX, { passive: true }); addEventListener("touchend", e => { if (tx === null) return; const d = e.changedTouches[0].clientX - tx; tx = null; if (Math.abs(d) > 70) d < 0 ? next() : prev(); });

// ---------- demo: the live product, or the same product answering from a recording ----------
const G3 = "28 günlük 3 GB internet al";
const STEPS = [
  ["Paketi istəyir", "Məbləğ iki yerə bölünür, hələ heç nə tutulmayıb", [["reset", "split"], ["say", G3]]],
  ["Sual verir", "Sualına cavab alır, pul yenə yerindədir", [["say", "Tarifim dəyişəcək?"]]],
  ["Təsdiqləyir", "Paket qoşulur, qəbz gəlir", [["pay"]]],
  ["Qəsdən xəta yaradırıq", "Pul tutulacaq, amma cavabı bizə çatmayacaq", [["fixture", "lost_once"], ["say", G3]]],
  ["Yenə təsdiqləyir", "Hesaba baxır, ikinci dəfə pul tutmur", [["pay"]]],
  ["Pulum hara gedir?", "Gündə 0,35 ₼ çıxılır. Səbəbini axtarırıq", [["reset", "split"], ["charge", "0,35"]]],
];
const Demo = {
  mode: "rec", i: -1, busy: false, ready: false, checked: false, chosen: false, id: 0,
  prepare() {
    if (PRINT) return;
    if (!$("rec-app").srcdoc) $("rec-app").srcdoc = JSON.parse($("recdoc").textContent);
    if (!this.checked) { this.checked = true; this.use("rec"); this.ping(); }
  },
  async ping() {                                  // starts on the first slide: a stale proxy can hold the first connection for half a minute
    for (let n = 0; n < 20 && !this.online; n++) {
      try { const c = new AbortController(), k = setTimeout(() => c.abort(), 45000); await fetch(LIVE + "health", { mode: "no-cors", cache: "no-store", signal: c.signal }); clearTimeout(k); this.online = true; }
      catch { this.online = false; this.note(); await new Promise(r => setTimeout(r, 6000)); }
    }
    if (!this.online) return; if (!$("live").src) $("live").src = LIVE;
    if (!this.chosen && this.i < 0) this.use("live"); else this.note();   // never switches in the middle of a demo
  },
  use(m, byHand) {
    if (this.busy) return; if (byHand) this.chosen = true;
    if (m !== this.mode) this.i = -1;
    this.mode = m; if (m === "live" && !$("live").src) $("live").src = LIVE;
    $("live").classList.toggle("use", m === "live"); $("rec-app").classList.toggle("use", m === "rec");
    $("m-live").setAttribute("aria-pressed", m === "live"); $("m-rec").setAttribute("aria-pressed", m === "rec"); this.note(); this.draw();
  },
  note() { $("m-note").textContent = this.mode === "live" ? "hackprop-assistant.vercel.app" : (this.online === false ? "Canlı ünvan cavab vermir. " : this.online ? "" : "Canlı ünvan yoxlanılır. ") + "19.12.2026-da yazılmış cavablar"; },
  enter() { this.prepare(); if (this.mode === "rec") this.use("rec"); this.draw(); },
  draw() {
    const ol = $("steps");
    if (!ol.children.length) STEPS.forEach(([t, d], k) => { const li = document.createElement("li"), b = document.createElement("button"), h = document.createElement("b"), s = document.createElement("span"); h.textContent = t; s.textContent = d; b.append(h, s); b.onclick = () => { if (this.mode === "live") { this.i = k; this.draw(); } }; li.append(b); ol.append(li); });
    [...ol.children].forEach((li, k) => li.firstChild.className = k === this.i ? "now" : k < this.i ? "done" : "");
    $("step-go").textContent = this.i < 0 ? "Başla" : this.i === STEPS.length - 1 ? "Növbəti slayd" : "Davam et"; $("step-go").disabled = this.busy; Speaker.sync();
  },
  next() {                                        // true: handled here, the slide stays
    if (this.busy) return true; if (this.i >= STEPS.length - 1) return false;
    this.i++; if (this.mode === "rec" && this.ready) { this.busy = true; $("rec-app").contentWindow.postMessage({ aican: STEPS[this.i][2], id: ++this.id }, "*"); clearTimeout(this.t); this.t = setTimeout(() => { this.busy = false; this.draw(); }, 15000); }
    this.draw(); return true;
  },
};
for (const n of [document.querySelector("#demo .rail"), $("track")]) n.addEventListener("pointerenter", () => { if (document.activeElement?.tagName === "IFRAME") { document.activeElement.blur(); window.focus(); } });  // keys work again as soon as the pointer leaves the product
$("m-live").onclick = () => Demo.use("live", true); $("m-rec").onclick = () => Demo.use("rec", true); $("step-go").onclick = e => { next(); e.currentTarget.blur(); };
addEventListener("message", e => {
  if (e.source !== $("rec-app").contentWindow || !e.data) return;
  if (e.data.aicanReady) Demo.ready = true;
  if (e.data.aicanDone === Demo.id) { clearTimeout(Demo.t); Demo.busy = false; $("rec-app").blur(); window.focus(); Demo.draw(); }
  if (["PageDown", "ArrowRight"].includes(e.data.aicanKey)) next(); if (["PageUp", "ArrowLeft"].includes(e.data.aicanKey)) prev();
});

// ---------- calculator ----------
function fmt(n, d = 0) { return n.toFixed(d).replace(".", ",").replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0"); }   // 256 000 and 1,0 in every browser
function calc() {
  const n = +$("i-n").value, p = +$("i-p").value, c = +$("i-c").value, m = +$("i-m").value, k = n * p / 100;
  $("c-n").textContent = fmt(n); $("c-p").textContent = p + "%"; $("c-c").textContent = fmt(c, 1) + " ₼"; $("c-m").textContent = m;
  $("o-n").textContent = fmt(k); $("o-s").textContent = fmt(k * c) + " ₼"; $("o-m").textContent = "≈ " + fmt(Math.ceil(n * m * .0006 * 1.7)) + " ₼";
}
for (const i of ["i-n", "i-p", "i-c", "i-m"]) $(i).oninput = calc; calc();

// ---------- speaker window ----------
const Speaker = {
  w: null, t0: null,
  open() {
    if (this.w && !this.w.closed) return this.w.focus();
    this.w = open("", "aican-notes", "width=980,height=760"); if (!this.w) return alert("Brauzer qeyd pəncərəsini blokladı. Bu səhifə üçün açılan pəncərələrə icazə verin.");
    const d = this.w.document; d.title = "AICan, natiq qeydləri";
    d.head.innerHTML = '<meta charset="utf-8"><style>body{font:24px/1.45 system-ui,sans-serif;margin:0;padding:24px 32px;background:#fff;color:#111}header{display:flex;gap:22px;align-items:center;border-bottom:2px solid #ddd;padding-bottom:14px}#clock{font-size:60px;font-weight:700;font-variant-numeric:tabular-nums;min-width:170px}#clock.late{color:#c22f00}button{font:18px system-ui;padding:9px 16px;border:1px solid #aaa;border-radius:9px;background:#f5f5f5}h1{font-size:28px;margin:20px 0 6px}#say{font-size:29px;line-height:1.45;white-space:pre-line}#do{margin-top:18px;padding:14px 18px;background:#efe9f8;border-radius:12px;white-space:pre-line}#do:empty{display:none}#nx{margin-top:22px;color:#555}</style>';
    d.body.innerHTML = '<header><div id="clock">0:00</div><div id="plan"></div><button id="start">Vaxtı başlat</button><button id="zero">Sıfırla</button><button id="pv">Geri</button><button id="nt">İrəli</button></header><h1 id="ti"></h1><div id="say"></div><div id="do"></div><p id="nx"></p>';
    d.getElementById("start").onclick = () => { this.t0 = Date.now(); }; d.getElementById("zero").onclick = () => { this.t0 = null; this.tick(); }; d.getElementById("pv").onclick = prev; d.getElementById("nt").onclick = next;
    d.addEventListener("keydown", e => { if (["ArrowRight", "PageDown", "ArrowLeft", "PageUp"].includes(e.key)) key(e); });
    clearInterval(this.iv); this.iv = setInterval(() => this.tick(), 250); this.sync();
  },
  tick() { if (!this.w || this.w.closed) return; const s = this.t0 ? Math.floor((Date.now() - this.t0) / 1000) : 0, c = this.w.document.getElementById("clock"); c.textContent = Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); c.className = s > this.by && at < main.length ? "late" : ""; },
  sync() {
    if (!this.w || this.w.closed) return; const d = this.w.document, s = all[at], n = NOTES[s.id] || {}, set = (i, t) => d.getElementById(i).textContent = t || "";
    this.by = main.slice(0, at + 1).reduce((a, x) => a + +x.dataset.t, 0); const mm = x => Math.floor(x / 60) + ":" + String(x % 60).padStart(2, "0");
    set("plan", at < main.length ? `Bu slayd ${mm(this.by)}-dək bitir` : "Sual-cavab, 2 dəqiqə"); set("ti", (at < main.length ? at + 1 + ". " : "Ehtiyat: ") + n.title);
    set("say", s.id === "demo" && Demo.i >= 0 ? n.steps[Demo.i] : (build && n.say1) || n.say); set("do", n.do); const nx = all[at + 1]; set("nx", at < main.length - 1 && nx ? "Növbəti: " + NOTES[nx.id].title : "Q: ehtiyat slaydlar"); this.tick();
  },
};

// ---------- start ----------
if (PRINT) all.forEach(s => s.classList.add("on", "b1on"));
else {
  const [h, b] = location.hash.slice(1).split("."); go(h ? h - 1 : 0, +b || 0);
  addEventListener("hashchange", () => { const [x, y] = location.hash.slice(1).split("."); if (x && x - 1 !== at) go(x - 1, +y || 0); });
  setTimeout(() => Demo.prepare(), 300);
  if (Q.has("demo")) Demo.use(Q.get("demo"), true);
}

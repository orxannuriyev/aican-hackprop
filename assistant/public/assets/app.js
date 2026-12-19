"use strict";
const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
const azn = q => Math.floor(q / 100) + "," + String(q % 100).padStart(2, "0");
const PACKS = { "NET-09": { gb: 2, days: 7, price: 400 }, "NET-01": { gb: 3, days: 28, price: 900 }, "NET-02": { gb: 6, days: 28, price: 1200 } };
const TARIFFS = { "DM-01": "DigiMax Günlük", "DM-02": "DigiMax Həftəlik", "DM-03": "DigiMax 3 GB", "DM-04": "DigiMax 5 GB", "DM-05": "DigiMax 10 GB", "DM-06": "DigiMax 25 GB", "PP-01": "Premium+ 60 GB", "PP-02": "Premium+ 100 GB" };
const STARTERS = [["3 GB al, 28 gün", "28 günlük 3 GB internet al"], ["Yenilənməsin, qalığım itməsin", "Paket yenilənməsin, amma qalan internetimi itirmək istəmirəm"], ["Xaricdəyəm, şəbəkə yoxdur", "Xaricdəyəm, şəbəkə yoxdur"], ["Pulum hara gedir?", null]];
const still = () => matchMedia("(prefers-reduced-motion:reduce)").matches;
const swap = f => { if (!document.startViewTransition || still()) return f(); const t = document.startViewTransition(f); t.ready.catch(() => {}); t.finished.catch(() => {}); };  // a newer transition may skip this one
const simka = cls => { const n = $("simka").content.firstElementChild.cloneNode(true); n.classList.add(cls); return n; };
const mood = m => { document.body.dataset.mood = ""; void document.body.offsetWidth; document.body.dataset.mood = m; };
const log = $("log"), text = $("text");
let session = null, lastRequest = null, busy = false, card = null, account = null, run = 0;

// ---------- account ----------
function count(node, to) {                       // balances move only when the account really changed
  const from = Number(node.dataset.q || to); node.dataset.q = to;
  if (from === to || matchMedia("(prefers-reduced-motion:reduce)").matches) { node.textContent = azn(to); return; }
  const t0 = performance.now();
  (function step(t) { const k = Math.min((t - t0) / 700, 1), e = 1 - (1 - k) ** 3; node.textContent = azn(Math.round(from + (to - from) * e)); if (k < 1) requestAnimationFrame(step); })(t0);
}
function showAccount(a) {
  if (!a) return;
  account = a;
  count($("mobile"), a.mobile_q); count($("wallet"), a.wallet_q);
  $("blend-m").style.flexGrow = a.mobile_q; $("blend-w").style.flexGrow = a.wallet_q;
  $("tariff").textContent = TARIFFS[a.tariff] || a.tariff;
  const blocked = a.line_status !== "active";
  $("line").textContent = blocked ? "Birtərəfli bağlı" : "Açıq"; $("line").className = blocked ? "warn" : ""; $("alert").hidden = !blocked;
  $("roam").textContent = a.roaming_active ? "Aktiv" : "Söndürülüb";
  const box = $("packs"), key = JSON.stringify(a.packs); if (box.dataset.key === key) return; box.dataset.key = key; box.replaceChildren();
  for (const p of a.packs) {
    const s = PACKS[p.pack_id], row = el("div", "pack"), m = el("div", "meter"), i = el("i");
    const left = 100 - p.used_pct, gb = s ? (s.gb * left / 100).toFixed(left % 100 ? 1 : 0).replace(".", ",") : "";
    i.style.width = Math.max(left, 2) + "%"; m.append(i);
    row.append(el("b", "", s ? `${gb} GB qalıb` : p.pack_id), el("span", "", s ? `${s.gb} GB paketdən` : ""), el("small", "", p.auto_renew ? "Avtomatik yenilənir" : "Yenilənmir"), m);
    box.append(row);
  }
}

// ---------- messages ----------
const bottom = () => log.scrollTo({ top: log.scrollHeight, behavior: "smooth" });
function prose(s) {
  const box = el("div", "say");
  for (const par of s.split(/\n+/).filter(Boolean)) {
    const p = el("p");
    for (const part of par.split(/(\*\d[\d*]*#)/)) {       // USSD codes become one-tap dial links
      if (/^\*\d[\d*]*#$/.test(part)) { const a = el("a", "", part); a.href = "tel:" + part.replace("#", "%23"); p.append(a); }
      else p.append(part);
    }
    box.append(p);
  }
  return box;
}
function closeCard(why) { if (!card) return; card.classList.add("closed"); card.querySelector(".ended").textContent = why; card = null; }
function offerCard(o) {
  const p = PACKS[o.pack_id], n = el("section", "offer"); n.setAttribute("aria-label", "Təklif");
  const top = el("div", "top"); top.append(el("h3", "", `${p.gb} GB internet`), el("div", "price", azn(p.price) + " ₼"));
  const split = el("div", "split"); split.setAttribute("aria-hidden", "true");
  for (const [q, c] of [[o.mobile_q, ""], [o.wallet_q, "w"]]) if (q) { const i = el("i", c); i.style.flex = q; split.append(i); }
  const legend = el("div", "legend");
  for (const [q, name, c] of [[o.mobile_q, "mobil balansdan", "m"], [o.wallet_q, "pulqabından", "w"]]) {
    const d = el("div", c + (q ? "" : " zero")); d.append(el("b", "", azn(q) + " ₼"), name); legend.append(d);
  }
  const act = el("div", "act"), yes = el("button", "pay", `${azn(p.price)} ₼ ödə və aktiv et`), no = el("button", "quiet", "İmtina et");
  yes.onclick = () => send("Bəli, bu şərtlərlə aktiv et."); no.onclick = () => send("Yox, istəmirəm.");
  act.append(yes, no);
  n.append(top, el("p", "meta", `${p.days} gün qüvvədədir, avtomatik yenilənir`), split, legend, act, el("p", "ended"));
  return n;
}
function receiptCard(r, before, after) {
  const n = el("section", "receipt"), h = el("h3"); n.setAttribute("aria-label", "Qəbz");
  const pal = el("img", "pal"); pal.src = "/assets/simka-yes.svg?v=10"; pal.alt = ""; n.append(pal);
  h.innerHTML = '<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><circle cx="13" cy="13" r="13" fill="#6a35b8"/><path d="m7.5 13.5 3.6 3.6 7.4-7.8" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  h.append(`${PACKS[r.pack_id].gb} GB aktivdir, ${r.days} gün`);
  const t = el("table"), head = el("tr"); head.append(el("th"), el("td", "", "Tutuldu"), el("td", "", "Qaldı")); t.append(head);
  for (const [name, paid, left] of [["Mobil balans", r.paid_mobile_q, after.mobile_q], ["Pulqabı", r.paid_wallet_q, after.wallet_q]]) {
    const row = el("tr"); row.append(el("th", "", name), el("td", "", azn(paid) + " ₼"), el("td", "", azn(left) + " ₼")); t.append(row);
  }
  n.append(h, t); return n;
}
function candidates(list) {
  const n = el("div", "found");
  for (const c of list) {
    const row = el("div", "cand"), d = el("div");
    d.append(el("b", "", c.name), el("span", "", `${c.provider}, ${c.period === "gün" ? "gündə" : c.period === "ay" ? "ayda" : "həftədə"} ${azn(c.amount_q)} ₼`)); row.append(d);
    if (c.sms_to) { const a = el("a", "", `${c.sms_to}-ə “${c.sms_text}”`); a.href = `sms:${c.sms_to}?&body=${encodeURIComponent(c.sms_text)}`; a.title = "SMS-i hazırla"; row.append(a); }
    else if (c.sms_text) { const a = el("a", "", c.sms_text); a.href = "tel:" + c.sms_text.replace("#", "%23"); row.append(a); }
    n.append(row);
  }
  return n;
}
function evidence(list) {
  const d = el("details", "src"), s = el("summary"), dl = el("dl"); s.append("Mənbə");
  for (const x of list) { s.append(el("code", "", x.id)); dl.append(el("dt", "", x.title), el("dd", "", x.text)); }
  d.append(s, dl); return d;
}
function render(d, before) {
  const n = el("article", "bot");
  n.append(prose(d.reply));
  if (d.receipt) { closeCard("Təsdiqləndi"); n.append(receiptCard(d.receipt, before, d.account)); }
  if (d.offer) { closeCard("Yeni təkliflə əvəz olundu"); card = offerCard(d.offer); n.append(card); }
  else closeCard("Bu təklif artıq qüvvədə deyil");
  if (d.charges && d.charges.length) n.append(candidates(d.charges));
  const note = d.reply.match(/Operator üçün xülasə:\s*(.+)/);
  if (note && navigator.clipboard) {
    const b = el("button", "copy", "Xülasəni kopyala");
    b.onclick = async () => { try { await navigator.clipboard.writeText(note[1].replace(/[“”]/g, "").trim()); b.textContent = "Kopyalandı"; } catch { b.textContent = "Kopyalanmadı, mətni seçin"; } };
    n.append(b);
  }
  if (d.sources && d.sources.length) n.append(evidence(d.sources));
  return n;
}
function followUps(d) {                         // one tap for the questions people ask next
  const box = $("next"); box.replaceChildren();
  const ids = (d.sources || []).map(x => x.id), pack = Object.keys(PACKS).filter(k => ids.includes(k));
  const list = d.receipt ? ["Yenilənməni necə dayandırım?", "Nə qədər balansım qaldı?"]
    : d.offer ? ["Tarifim dəyişəcək?", ...(d.offer.wallet_q ? ["Pulqabımdan istifadə etmə"] : []), "Avtomatik yenilənir?"]
    : pack.length === 1 && d.account && !d.account.packs.length && d.account.line_status === "active" ? [`${PACKS[pack[0]].days === 7 ? "Həftəlik" : "28 günlük"} ${PACKS[pack[0]].gb} GB al`] : [];
  for (const q of list) { const b = el("button", "", q); b.onclick = () => send(q); box.append(b); }
}
function burst(from) {                          // the two payment colours fly off the receipt once
  if (still() || !from.animate) return;
  const r = from.getBoundingClientRect();
  for (let i = 0; i < 16; i++) {
    const c = el("i", "bit"); c.style.cssText = `left:${r.left + r.width / 2}px;top:${r.top + r.height / 3}px;background:${i % 3 ? "#6a35b8" : "#38c6d9"}`; document.body.append(c);
    const x = (Math.random() - .5) * 240, up = 50 + Math.random() * 90;
    c.animate([{ transform: "none", opacity: 1 }, { transform: `translate(${x * .6}px,${-up}px) rotate(${x}deg)`, opacity: 1, offset: .4, easing: "ease-in" }, { transform: `translate(${x}px,${130 - up}px) rotate(${x * 4}deg)`, opacity: 0 }], { duration: 900 + Math.random() * 500, easing: "ease-out" }).onfinish = () => c.remove();
  }
}

// ---------- history: kept only in this browser, never holds a token or a long card-like number ----------
const KEY = "aican.chats";
const chats = () => { try { const v = JSON.parse(localStorage.getItem(KEY)); return Array.isArray(v) ? v : []; } catch { return []; } };
const keep = list => { try { localStorage.setItem(KEY, JSON.stringify(list.slice(0, 20))); } catch { /* storage full or blocked: the chat still works */ } };
const current = id => { try { id ? sessionStorage.setItem("aican.now", id) : sessionStorage.removeItem("aican.now"); } catch { /* same */ } };
const safe = m => m.replace(/\d(?:[ -]?\d){11,}/g, "••••");
function remember(message, d) {
  if (!d.session_id) return;
  const list = chats(), old = list.find(c => c.id === d.session_id), c = old || { id: d.session_id, title: safe(message).slice(0, 80), fixture: $("fixture").value, turns: [] };
  const { reply, sources, offer, receipt, account, charges, request_id } = d;
  c.turns = [...c.turns, { m: safe(message), d: { reply, sources, offer, receipt, account, charges, request_id } }].slice(-40); c.at = Date.now();
  keep([c, ...list.filter(x => x !== old)]); current(c.id); listChats();
}
function open(c) { swap(() => show(c)); }
function show(c) {
  run++; $("next").replaceChildren(); busy = false; card = null; session = c.id; $("send").disabled = false; log.replaceChildren(); $("fixture").value = c.fixture;
  for (const t of c.turns) { const me = el("div", "me"); me.append(el("p", "", t.m)); log.append(me, render(t.d, null)); }
  const last = [...c.turns].reverse().find(t => t.d.account);
  lastRequest = c.turns.at(-1).d.request_id || null; $("replay").disabled = !lastRequest;
  delete $("mobile").dataset.q; delete $("wallet").dataset.q; if (last) showAccount(last.d.account);
  followUps(c.turns.at(-1).d); current(c.id); listChats(); log.scrollTop = log.scrollHeight;
}
const day = t => { const d = new Date(), k = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - new Date(new Date(t).setHours(0, 0, 0, 0))) / 864e5); return k < 1 ? "Bu gün" : k < 2 ? "Dünən" : k < 7 ? "Bu həftə" : "Daha əvvəl"; };
const stamp = t => day(t) === "Bu gün" || day(t) === "Dünən" ? new Date(t).toLocaleTimeString("az", { hour: "2-digit", minute: "2-digit" }) : `${new Date(t).getDate()}.${String(new Date(t).getMonth() + 1).padStart(2, "0")}`;
const GLIDE = { duration: 380, easing: "cubic-bezier(.2,.8,.2,1)" }, rows = new Map();
function chatRow(c) {
  const row = el("div", "past"), go = el("button", "go"), del = el("button", "del");
  del.innerHTML = '<svg viewBox="0 0 16 16" width="13" height="13" aria-hidden="true"><path d="m3 3 10 10M13 3 3 13" stroke="currentColor" stroke-width="2.200" stroke-linecap="round"/></svg>';
  go.append(el("b", "", c.title), el("time")); row.append(go, del);
  del.setAttribute("aria-label", "Söhbəti sil: " + c.title);
  go.onclick = () => { closeMenu(); const now = chats().find(x => x.id === c.id); if (now && c.id !== session) open(now); };
  del.onclick = () => { keep(chats().filter(x => x.id !== c.id)); if (c.id === session) fresh(); else listChats(); };
  return row;
}
function listChats() {                          // rows are kept and moved, so the eye can follow what changed
  const box = $("chats"), list = chats(), first = !box.children.length, calm = still() || first || !box.offsetParent;
  const was = new Map([...box.querySelectorAll(".past,h3")].map(n => [n, n.offsetTop])), view = box.scrollTop;
  for (const [id, row] of rows) if (!list.some(c => c.id === id)) {
    rows.delete(id); was.delete(row);
    if (calm) row.remove();
    else { const ghost = row; ghost.style.cssText = `position:absolute;left:0;right:0;top:${ghost.offsetTop}px;pointer-events:none`; ghost.animate([{ opacity: 1 }, { opacity: 0, transform: "translateX(-28px)" }], { duration: 220, easing: "ease-in", fill: "forwards" }).onfinish = () => ghost.remove(); }
  }
  let pill = box.querySelector(".pill"); if (!pill) { pill = el("i", "pill"); pill.setAttribute("aria-hidden", "true"); }
  const heads = new Map([...box.querySelectorAll("h3")].map(h => [h.textContent, h])), out = [pill], fresh_ = [];
  for (const c of list) {
    const d = day(c.at);
    if (!out.some(n => n.tagName === "H3" && n.textContent === d)) out.push(heads.get(d) || el("h3", "", d));
    let row = rows.get(c.id); if (!row) { row = chatRow(c); rows.set(c.id, row); fresh_.push(row); }
    const t = row.querySelector("time"), bought = c.turns.some(x => x.d.receipt), now = c.id === session; t.textContent = stamp(c.at); t.dateTime = new Date(c.at).toISOString();
    if (bought && !row.querySelector(".got")) { const g = el("span", "got"); g.innerHTML = '<svg viewBox="0 0 16 16" width="16" height="16" role="img" aria-label="Paket alınıb"><circle cx="8" cy="8" r="8" fill="#38c6d9"/><path d="m4.600 8.300 2.300 2.300 4.500-4.800" fill="none" stroke="#3b1672" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'; t.before(g); }
    row.classList.toggle("now", now); now ? row.firstChild.setAttribute("aria-current", "true") : row.firstChild.removeAttribute("aria-current"); out.push(row);
  }
  if (!list.length) out.push(el("p", "", "Söhbətləriniz burada görünəcək."));
  for (const n of [...box.children]) if (!out.includes(n) && !n.style.position) n.remove();
  out.forEach((n, k) => { if (box.children[k] !== n) box.insertBefore(n, box.children[k] || null); });
  box.scrollTop = view;
  if (!calm) for (const n of out) {
    const from = was.get(n), to = n.offsetTop;
    if (from !== undefined && from !== to) n.animate([{ transform: `translateY(${from - to}px)` }, { transform: "none" }], GLIDE);
    else if (fresh_.includes(n)) n.animate([{ opacity: 0, transform: "translateY(-14px) scale(.97)" }, { opacity: 1, transform: "none" }], GLIDE);
  }
  const on = session && rows.get(session);
  pill.classList.toggle("off", !on);
  if (on) { if (pill.dataset.at === undefined || calm) { pill.style.transition = "none"; requestAnimationFrame(() => requestAnimationFrame(() => pill.style.transition = "")); } pill.style.transform = `translateY(${pill.dataset.at = on.offsetTop}px)`; pill.style.height = on.offsetHeight + "px"; }
}
const menu = open => { $("rail").classList.toggle("open", open); $("fold").setAttribute("aria-expanded", open); $("fold").textContent = open ? "Bağla" : "Menyu"; if (open) listChats(); };
const closeMenu = () => { if ($("rail").classList.contains("open")) menu(false); };

async function call(payload) {
  const r = await fetch("/ui/message", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  if (!r.ok) throw new Error(r.status); return r.json();
}
async function send(message) {
  message = message.trim(); if (!message || busy) return;
  busy = true; $("send").disabled = true; const mine = run;
  const hello = log.querySelector(".hello"); if (hello) hello.remove();
  closeMenu(); $("next").replaceChildren(); mood("think");
  const me = el("div", "me new"); me.append(el("p", "", message));
  const wait = el("div", "bot walk"); wait.setAttribute("role", "status"); wait.setAttribute("aria-label", "Cavab hazırlanır"); wait.append(simka("walker"));
  log.append(me, wait); bottom();
  try {
    const d = await call({ message, session_id: session, fixture: $("fixture").value });
    if (mine !== run) return;
    if (d.session_id) session = d.session_id;
    lastRequest = d.request_id || null; $("replay").disabled = !lastRequest;
    const answer = render(d, account); answer.classList.add("new"); wait.replaceWith(answer); showAccount(d.account); remember(message, d); followUps(d);
    mood(d.receipt ? "yes" : "idle"); if (d.receipt) setTimeout(() => { const pal = answer.querySelector(".pal"); if (pal) burst(pal); }, 350);
    if (d.total_ms != null) $("tech").textContent = `Cavab ${(d.total_ms / 1000).toFixed(2).replace(".", ",")} saniyəyə hazır oldu (${{ anthropic: "Claude", openai: "OpenAI", rule: "qayda, modelsiz", none: "ehtiyat rejimi" }[d.provider] || "yaddaş"}).`;
  } catch { if (mine === run) { mood("idle"); wait.className = "bot"; wait.removeAttribute("aria-label"); wait.replaceChildren(prose("Bağlantı kəsildi, mesaj çatmadı. İnterneti yoxlayıb yenidən göndərin.")); text.value = message; } }
  finally { if (mine === run) { busy = false; $("send").disabled = false; bottom(); if (matchMedia("(min-width:861px)").matches) text.focus(); } }
}

async function fresh() {
  run++; session = lastRequest = card = null; busy = false; current(null); $("send").disabled = false; $("replay").disabled = true;
  swap(() => { log.replaceChildren(hello()); $("next").replaceChildren(); listChats(); });
  try { const a = await (await fetch("/ui/account/" + $("fixture").value)).json(); delete $("mobile").dataset.q; delete $("wallet").dataset.q; showAccount(a); } catch { /* shown after the first reply */ }
}
function alive(s) {                             // small idle actions, one at a time, never the same twice in a row
  const acts = ["wave", "tap", "look", "hop"], time = { wave: 1600, tap: 1950, look: 1950, hop: 660 }; let last = "", off;
  const act = a => { clearTimeout(off); delete s.dataset.act; void s.getBoundingClientRect(); s.dataset.act = last = a; off = setTimeout(() => delete s.dataset.act, time[a]); };
  s.addEventListener("click", () => act("hop"));
  if (still()) return s;
  setTimeout(() => s.isConnected && act("wave"), 850);
  const t = setInterval(() => { if (!s.isConnected) clearInterval(t); else if (!document.hidden && !s.dataset.act) { const c = acts.filter(a => a !== last); act(c[Math.floor(Math.random() * c.length)]); } }, 4200);
  return s;
}
function hello() {                              // the quick actions are laid out like the contacts of a SIM chip
  const h = el("div", "hello"), t = el("div", "greet"), chip = el("div", "chip");
  t.append(el("h2", "", "Salam, mən AICan. Nə lazımdır?"), el("p", "", "Yazın və ya seçin. Siz təsdiqləməyincə pul tutulmur."));
  const pads = STARTERS.map(([label, message]) => { const b = el("button", "pad", label); b.onclick = () => message ? send(message) : $("charge").showModal(); return b; });
  const core = el("button", "pad core"); core.append(el("b", "", "Paket seç"), el("span", "", "Büdcənizə uyğun olanı tapın"));
  const bars = el("div", "mini"); bars.setAttribute("aria-hidden", "true"); for (const k of ["NET-09", "NET-01", "NET-02"]) { const i = el("i"); i.style.height = PACKS[k].gb / 6 * 100 + "%"; bars.append(i); } core.prepend(bars);
  core.onclick = openPicker;
  chip.append(pads[0], core, pads[1], pads[2], pads[3]); h.append(t, alive(simka("stand")), chip); return h;
}

// ---------- pack picker: what the budget buys and how it would be paid ----------
let pick = null;
function openPicker() {
  const total = account ? account.mobile_q + account.wallet_q : 900;
  $("budget").value = Math.min(15, Math.max(3, Math.floor(total / 100))); pick = null; drawPicker(); $("picker").showModal();
}
function drawPicker() {
  const b = Number($("budget").value) * 100, box = $("towers"); $("budget-out").textContent = azn(b) + " ₼";
  $("budget").style.setProperty("--at", (b / 100 - 3) / 12 * 100 + "%");
  const fits = Object.keys(PACKS).filter(k => PACKS[k].price <= b);
  if (!pick || !fits.includes(pick)) pick = fits.at(-1) || null;
  if (!box.children.length) for (const k of ["NET-09", "NET-01", "NET-02"]) {
    const p = PACKS[k], t = el("button", "tower"), col = el("span", "col"), bar = el("i"); t.type = "button"; t.dataset.id = k; t.setAttribute("role", "radio");
    bar.style.height = p.gb / 6 * 100 + "%"; col.append(bar); t.append(col, el("b", "", p.gb + " GB"), el("span", "", p.days + " gün"), el("span", "cost", azn(p.price) + " ₼"));
    t.onclick = () => { if (PACKS[k].price > Number($("budget").value) * 100) $("budget").value = PACKS[k].price / 100; pick = k; drawPicker(); }; box.append(t);
  }
  for (const t of box.children) { t.classList.toggle("out", !fits.includes(t.dataset.id)); t.setAttribute("aria-checked", t.dataset.id === pick); }
  $("pick-go").disabled = !pick;
  if (!pick) { $("pick-note").textContent = "Bu büdcəyə paket yoxdur. Ən ucuzu 4,00 ₼-dir."; return; }
  const p = PACKS[pick], m = account ? Math.min(account.mobile_q, p.price) : p.price, w = p.price - m;
  $("pick-note").textContent = !account ? "" : account.line_status !== "active" ? "Xətt bağlı olduğu üçün paket hazırda alına bilməz." : w > account.wallet_q ? `Vəsaitiniz ${azn(w - account.wallet_q)} ₼ çatmır.`
    : w ? `${azn(m)} ₼ mobil balansdan, ${azn(w)} ₼ pulqabından ödənə bilər.` : "Mobil balansınız tam çatır.";
}
$("budget").oninput = drawPicker;
$("picker").onclose = () => { if ($("picker").returnValue === "go" && pick) send(`${PACKS[pick].days === 7 ? "Həftəlik" : "28 günlük"} ${PACKS[pick].gb} GB internet al`); $("picker").returnValue = ""; };

// ---------- voice ----------
const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
if (Speech) {
  const mic = $("mic"); let rec = null; mic.hidden = false;
  mic.onclick = () => {
    if (rec) { rec.stop(); return; }
    rec = new Speech(); rec.lang = "az-AZ"; rec.interimResults = true; mic.setAttribute("aria-pressed", "true"); text.placeholder = "Danışın, yazıram";
    rec.onresult = e => { text.value = [...e.results].map(x => x[0].transcript).join(""); text.oninput(); };
    rec.onerror = e => { if (e.error !== "aborted" && e.error !== "no-speech") text.placeholder = "Mikrofon açılmadı, yazın"; };
    rec.onend = () => { rec = null; mic.setAttribute("aria-pressed", "false"); if (text.placeholder === "Danışın, yazıram") text.placeholder = "Sualınızı yazın"; text.focus(); };
    rec.start();
  };
}

// ---------- Simka watches the pointer ----------
if (matchMedia("(hover:hover)").matches && !still()) addEventListener("pointermove", e => {
  for (const s of document.querySelectorAll(".simka")) {
    const r = s.getBoundingClientRect(), x = e.clientX - r.left - r.width * .42, y = e.clientY - r.top - r.height * .3, d = Math.hypot(x, y) || 1, k = Math.min(d / 120, 1);
    s.querySelector(".pu").style.transform = `translate(${-2 + x / d * 2.600 * k}px,${2.800 + y / d * 3.200 * k}px)`;
  }
}, { passive: true });

$("form").onsubmit = e => { e.preventDefault(); const m = text.value; if (!m.trim() || busy) return; text.value = ""; text.style.height = ""; send(m); };
text.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("form").requestSubmit(); } };
text.oninput = () => { text.style.height = "auto"; text.style.height = text.scrollHeight + "px"; };
$("fresh").onclick = fresh; $("fixture").onchange = fresh;
$("fold").onclick = () => menu(!$("rail").classList.contains("open"));
$("replay").onclick = async () => {
  $("tech").textContent = "Eyni sorğu göndərilir…";
  try { const d = await call({ message: "təkrar", session_id: session, replay: lastRequest }); $("tech").textContent = d.replayed ? "Eyni cavab yaddaşdan gəldi. Hesab xidmətinə yeni ödəniş sorğusu getmədi." : "Təkrar alınmadı."; }
  catch { $("tech").textContent = "Bağlantı kəsildi. Yenidən yoxlayın."; }
};
$("open-charge").onclick = () => $("charge").showModal();
$("charge").onclose = () => {
  if ($("charge").returnValue !== "go") return;
  const p = new FormData($("charge-form")).get("period"), a = $("amount").value.replace(".", ",");
  send(`Balansımdan ${p ? p.toLowerCase() + " " : ""}${a} AZN tutulur. Bu nədir və necə dayandırım?`); $("charge-form").reset();
};
let now = null; try { now = sessionStorage.getItem("aican.now"); } catch { /* start fresh */ }
const back = now && chats().find(c => c.id === now);       // a reload continues the same conversation
if (back) show(back); else fresh();

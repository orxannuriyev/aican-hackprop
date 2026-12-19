"use strict";
const $ = id => document.getElementById(id);
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
const azn = q => Math.floor(q / 100) + "," + String(q % 100).padStart(2, "0");
const PACKS = { "NET-09": { gb: 2, days: 7, price: 400 }, "NET-01": { gb: 3, days: 28, price: 900 }, "NET-02": { gb: 6, days: 28, price: 1200 } };
const TARIFFS = { "DM-01": "DigiMax Günlük", "DM-02": "DigiMax Həftəlik", "DM-03": "DigiMax 3 GB", "DM-04": "DigiMax 5 GB", "DM-05": "DigiMax 10 GB", "DM-06": "DigiMax 25 GB", "PP-01": "Premium+ 60 GB", "PP-02": "Premium+ 100 GB" };
const STARTERS = [["3 GB al, 28 gün", "28 günlük 3 GB internet al"], ["Yenilənməsin, qalığım itməsin", "Paket yenilənməsin, amma qalan internetimi itirmək istəmirəm"], ["Xaricdəyəm, şəbəkə yoxdur", "Xaricdəyəm, şəbəkə yoxdur"], ["Pulum hara gedir?", null]];
const still = () => matchMedia("(prefers-reduced-motion:reduce)").matches;
let todo = null;                                  // a screen change waiting for its animation; whatever happens next must find it done
const settle = () => { const f = todo; todo = null; if (f) f(); };
const swap = f => { settle(); if (!document.startViewTransition || still() || document.hidden) return f(); todo = f; const t = document.startViewTransition(settle); t.ready.catch(() => {}); t.finished.catch(() => {}); };  // a newer transition may skip this one
const simka = cls => { const n = $("simka").content.firstElementChild.cloneNode(true); n.classList.add(cls); return n; };
const mood = m => { document.body.dataset.mood = ""; void document.body.offsetWidth; document.body.dataset.mood = m; };
const log = $("log"), text = $("text"), ASK = text.placeholder;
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
  const note = renewal(a), box = $("packs"), key = JSON.stringify([a.packs, note]); if (box.dataset.key === key) return; box.dataset.key = key; box.replaceChildren();
  for (const p of a.packs) {
    const s = PACKS[p.pack_id], row = el("div", "pack"), m = el("div", "meter"), i = el("i");
    const left = 100 - p.used_pct, gb = s ? (s.gb * left / 100).toFixed(left % 100 ? 1 : 0).replace(".", ",") : "";
    i.style.width = Math.max(left, 2) + "%"; m.append(i);
    row.append(el("b", "", s ? `${gb} GB qalıb` : p.pack_id), el("span", "", s ? `${s.gb} GB paketdən` : ""), el("small", "", p.auto_renew ? "Avtomatik yenilənir" : "Yenilənmir"), m);
    box.append(row);
  }
  if (note) { const n = el("p", "renew" + (note[1] ? " short" : "")); n.append(el("span", "", note[0])); if (note[1]) n.append(" ", el("b", "", note[1])); box.append(n); }
}
/** What the next renewal needs: [sentence, what is missing or ""], or null. Only the last pack renews (NET-25); the wallet is asked for once per purchase, so it is not counted (HP-05); the account has no date, so none is shown. */
function renewal(a) {
  const p = a.packs.at(-1), s = p && p.auto_renew && PACKS[p.pack_id]; if (!s) return null;
  const miss = s.price - a.mobile_q;
  return [`Növbəti yenilənmə üçün mobil balansınızda ${azn(s.price)} AZN olmalıdır.`, miss > 0 ? `Hazırda ${azn(miss)} AZN çatmır.` : ""];
}

// ---------- messages ----------
const bottom = () => log.scrollTo({ top: log.scrollHeight, behavior: "smooth" });
function prose(s) {
  const box = el("div", "say");
  const pars = s.split(/\n+/).filter(Boolean);
  for (let par of pars) {
    const p = el("p"), lead = pars.length > 2 && par.match(/^([^:.!?]{3,48}):\s/);  // a long answer in parts: each part's label stands out
    if (lead) { p.append(el("b", "", lead[1] + ":"), " "); par = par.slice(lead[0].length); }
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
  // the id ties the button to this very offer: the server ignores it once another offer has taken its place
  yes.onclick = () => { if (card === n) send("Bəli, bu şərtlərlə aktiv et.", o.quote_request_id); }; no.onclick = () => { if (card === n) send("Yox, istəmirəm."); };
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
  const n = el("div", "found"); n.append(el("p", "maybe", "Ehtimal olunan xidmətlər"));
  for (const c of list) {
    const row = el("div", "cand"), d = el("div");
    d.append(el("b", "", c.name), el("span", "", `${c.provider}, ${c.period === "gün" ? "gündə" : c.period === "ay" ? "ayda" : c.period === "həftə" ? "həftədə" : c.period + "dən bir"} ${azn(c.amount_q)} ₼`)); row.append(d);
    if (c.sms_to) { const a = el("a", "", `${c.sms_to}-ə “${c.sms_text}”`); a.href = `sms:${c.sms_to}?&body=${encodeURIComponent(c.sms_text)}`; a.title = "SMS-i hazırla"; row.append(a); }
    else if (c.sms_text) { const a = el("a", "", c.sms_text); a.href = "tel:" + c.sms_text.replace("#", "%23"); row.append(a); }
    n.append(row);
  }
  return n;
}
function evidence(list) {
  const d = el("details", "src"), s = el("summary"), dl = el("dl"); s.append("Mənbə");
  for (const x of list) { s.append(el("code", "", x.id)); dl.append(el("dt", "", x.title), el("dd", "", x.text)); }
  if (LANG !== "az") dl.prepend(el("dd", "", "Mənbələrin mətni azərbaycancadır."));
  d.append(s, dl); return d;
}
const clock = t => new Date(t).toLocaleTimeString("az", { hour: "2-digit", minute: "2-digit" });
const THUMB = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M7.500 10.500 11.300 3c1.600 0 2.700 1.200 2.700 2.700v3.600h4.700a2 2 0 0 1 2 2.300l-1.200 7.200a2 2 0 0 1-2 1.700h-10zM7.500 10.500v10H4.800a1.300 1.300 0 0 1-1.300-1.300v-7.400a1.300 1.300 0 0 1 1.300-1.300z" stroke="currentColor" stroke-width="1.800" stroke-linejoin="round"/></svg>';
const tell = row => fetch("/feedback", { method: "POST", keepalive: true, headers: { "Content-Type": "application/json" }, body: JSON.stringify(row) }).catch(() => {});  // never waited for
let rating = null;                              // the answer whose "thumb down" sheet is open
function foot(d, at, vote) {
  const n = el("div", "foot"), sid = session, said = el("span", "said"); said.setAttribute("role", "status");
  if (at) { const t = el("time", "", clock(at)); t.dateTime = new Date(at).toISOString(); n.append(t); }
  if (!d.request_id) return n;
  const pair = [["up", "Cavab faydalıdır"], ["down", "Cavab faydalı deyil"]].map(([v, name]) => {
    const b = el("button", v); b.type = "button"; b.innerHTML = THUMB; b.title = name; b.setAttribute("aria-label", name); b.setAttribute("aria-pressed", vote === v); b.onclick = () => cast(v); return b;
  });
  const cast = v => {
    pair.forEach(b => b.setAttribute("aria-pressed", b.classList.contains(v)));
    tell({ session_id: sid, request_id: d.request_id, kind: "rating", value: v }); setVote(sid, d.request_id, v);
    said.textContent = v === "up" ? "Təşəkkür edirik" : "";
    if (v === "down") { rating = { sid, rid: d.request_id, said }; $("rate-form").reset(); drawRate(); $("rate").showModal(); }
  };
  n.append(...pair, said); return n;
}
function drawRate() {
  const f = new FormData($("rate-form")); $("comment-count").textContent = `${$("comment").value.length}/255`;
  $("rate-go").disabled = !f.get("reason") && !$("comment").value.trim();
}
$("rate-form").oninput = drawRate;
$("rate").onclose = () => {
  if ($("rate").returnValue === "go" && rating) {
    const f = new FormData($("rate-form"));
    tell({ session_id: rating.sid, request_id: rating.rid, kind: "rating", value: "down", reason: f.get("reason"), comment: f.get("comment") });
    rating.said.textContent = "Rəyiniz göndərildi, təşəkkür edirik";
  }
  $("rate").returnValue = ""; rating = null;
};
function render(d, before, at, vote) {
  const n = el("article", "bot");
  n.append(prose(d.reply));
  if (d.receipt) { closeCard("Təsdiqləndi"); n.append(receiptCard(d.receipt, before, d.account)); }
  if (d.offer) { closeCard("Yeni təkliflə əvəz olundu"); card = offerCard(d.offer); n.append(card); }
  else if ("offer" in d) closeCard("Bu təklif artıq qüvvədə deyil");  // no field: the message was not processed, so the offer still stands
  if (d.charges && d.charges.length) n.append(candidates(d.charges));
  const note = d.reply.match(/(?:Operator üçün xülasə|Summary for the operator|Кратко для оператора):\s*(.+)/);
  if (note && navigator.clipboard) {
    const b = el("button", "copy", "Xülasəni kopyala");
    b.onclick = async () => { try { await navigator.clipboard.writeText(note[1].replace(/[“”]/g, "").trim()); b.textContent = "Kopyalandı"; } catch { b.textContent = "Kopyalanmadı, mətni seçin"; } };
    n.append(b);
  }
  if (d.sources && d.sources.length) n.append(evidence(d.sources));
  if (d.untranslated) n.append(el("p", "untold", "Tərcümə hazırda alınmadı, cavab azərbaycancadır."));
  n.append(foot(d, at, vote));
  return n;
}
/** The finished, checked answer opens word by word. All of the text is on the page from the start, so nothing jumps and a screen reader gets it whole.
 *  Cards and buttons come after the text and cannot be pressed before they are seen. A tap on the answer shows everything at once. Returns the length in ms. */
function unroll(answer) {
  const say = answer.querySelector(".say"); if (!say || still() || document.hidden) return 0;
  const spans = [], walk = document.createTreeWalker(say, NodeFilter.SHOW_TEXT), texts = []; while (walk.nextNode()) texts.push(walk.currentNode);
  for (const t of texts) t.replaceWith(...t.data.split(/(?<=\s)(?=\S)/).map(w => { const i = el("span", "word", w); if (w.trim()) spans.push(i); return i; }));
  const step = Math.min(32, 850 / spans.length), all = Math.round(step * spans.length); spans.forEach((i, k) => { i.style.animationDelay = `${Math.round(k * step)}ms`; });
  const after = [...answer.children].filter(n => n !== say); after.forEach(n => { n.inert = true; });
  answer.style.setProperty("--say", `${all}ms`); answer.classList.add("spoken", "telling");
  const end = () => {
    if (!answer.classList.contains("telling")) return; clearTimeout(timer);
    answer.classList.remove("telling"); answer.style.setProperty("--say", "0ms"); after.forEach(n => { n.inert = false; });
    for (const i of say.querySelectorAll(".word")) i.replaceWith(i.textContent); say.normalize();
  };
  const timer = setTimeout(end, all + 160); answer.addEventListener("pointerdown", end, { once: true });
  return all;
}
function followUps(d) {                         // one tap for the questions people ask next
  const box = $("next"); box.replaceChildren();
  const pack = d.suggest || [];  // checked by the server against the account and every condition
  const list = d.receipt ? ["Yenilənməni necə dayandırım?", "Nə qədər balansım qaldı?"]
    : d.offer ? ["Tarifim dəyişəcək?", ...(d.offer.wallet_q ? ["Pulqabımdan istifadə etmə"] : []), "Avtomatik yenilənir?"]
    : pack.length ? [`${PACKS[pack[0]].days === 7 ? "Həftəlik" : "28 günlük"} ${PACKS[pack[0]].gb} GB al`] : [];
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
  const { reply, sources, offer, receipt, account, charges, suggest, request_id } = d;
  c.turns = [...c.turns, { m: safe(message), t: Date.now(), d: { reply, sources, offer, receipt, account, charges, suggest, request_id } }].slice(-40); c.at = Date.now();
  keep([c, ...list.filter(x => x !== old)]); current(c.id); listChats();
}
const change = (id, f) => { const list = chats(), c = list.find(x => x.id === id); if (c) { f(c); keep(list); } };
const setVote = (id, rid, v) => change(id, c => { const t = c.turns.find(x => x.d.request_id === rid); if (t) t.v = v; });
function open(c) { swap(() => show(c)); }
function show(c) {
  run++; rest(); $("next").replaceChildren(); setBusy(false); card = null; session = c.id; $("send").disabled = false; log.replaceChildren(); $("fixture").value = c.fixture;
  for (const t of c.turns) { const me = el("div", "me"); me.append(el("p", "", t.m)); log.append(me, render(t.d, null, t.t, t.v)); }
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
  const r = await fetch("/ui/message", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...payload, lang: LANG }) });
  if (!r.ok) throw new Error(r.status); return r.json();
}
const setBusy = b => { busy = b; document.body.toggleAttribute("data-busy", b); };
async function send(message, quote) {
  message = message.trim(); if (!message || busy) return;
  settle();
  setBusy(true); rest(); $("send").disabled = true; const mine = run, pending = !!session && (!!quote || !!(card && !card.classList.contains("closed")) || message === "Alışın nəticəsini yoxla");
  const hello = log.querySelector(".hello"); if (hello) hello.remove();
  closeMenu(); $("next").replaceChildren(); mood("think");
  const me = el("div", "me new"); me.append(el("p", "", message));
  const wait = el("div", "bot walk"); wait.setAttribute("role", "status"); wait.setAttribute("aria-label", "Cavab hazırlanır"); wait.append(simka("walker"));
  log.append(me, wait); bottom();
  try {
    const d = await call({ message, session_id: session, fixture: $("fixture").value, quote });
    if (mine !== run) return;
    if (d.session_id) session = d.session_id;
    lastRequest = d.request_id || null; $("replay").disabled = !lastRequest;
    const answer = render(d, account, Date.now()); answer.classList.add("new"); const told = unroll(answer); wait.replaceWith(answer); showAccount(d.account); remember(message, d); followUps(d); watch(d);
    mood(d.receipt ? "yes" : "idle"); if (d.receipt) setTimeout(() => { const pal = answer.querySelector(".pal"); if (pal) burst(pal); }, told + 350);
    if (d.total_ms != null) $("tech").textContent = `Cavab ${(d.total_ms / 1000).toFixed(2).replace(".", ",")} saniyəyə hazır oldu (${{ anthropic: "Claude", openai: "OpenAI", rule: "qayda, modelsiz", none: "ehtiyat rejimi" }[d.provider] || "yaddaş"}).`;
  } catch { if (mine === run) { mood("idle"); wait.className = "bot"; wait.removeAttribute("aria-label"); if (pending) {  // the answer to a possible payment is lost: its result is unknown here, so ask the account instead of sending the yes again
    wait.replaceChildren(prose("Bağlantı kəsildi, alışın nəticəsi hələ bəlli deyil. Təsdiqi təkrar göndərməyin, əvvəlcə nəticəni yoxlayın."));
    const b = el("button", "", "Alışın nəticəsini yoxla"); b.onclick = () => send("Alışın nəticəsini yoxla"); $("next").replaceChildren(b);
  } else { wait.replaceChildren(prose("Bağlantı kəsildi, cavab gəlmədi. İnterneti yoxlayıb yenidən göndərin.")); text.value = message; } } }
  finally { if (mine === run) { setBusy(false); $("send").disabled = false; bottom(); if (matchMedia("(min-width:861px)").matches) text.focus(); } }
}

async function fresh() {
  run++; rest(); session = lastRequest = card = null; setBusy(false); current(null); $("send").disabled = false; $("replay").disabled = true;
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
const mem = (k, v) => { try { if (v === undefined) return sessionStorage.getItem(k) || ""; v ? sessionStorage.setItem(k, v) : sessionStorage.removeItem(k); } catch { /* private mode: greet without a name */ } return ""; };
const tidyName = s => { const w = s.replace(/[^\p{L}\p{M}' -]/gu, " ").trim().replace(/\s+/g, " ").slice(0, 24).trim(); return w.replace(/(^|[ -])\p{L}/gu, c => c.toLocaleUpperCase("az")); };
const myName = () => tidyName(mem("aican.name")), skipped = () => mem("aican.noname") === "1";
function nameForm(draw, name) {
  const f = el("form", "name"), id = "my-name", l = el("label", "", "Sizə necə müraciət edim?"), i = el("input"), ok = el("button", "solid", "Yadda saxla"), no = el("button", "plain", name ? "Adımı sil" : "Keç");
  l.htmlFor = i.id = id; i.maxLength = 24; i.autocomplete = "given-name"; i.placeholder = "Adınız"; i.value = name; i.enterKeyHint = "done"; no.type = "button";
  const line = el("div"); line.append(i, ok, no); f.append(l, line);
  f.onsubmit = e => { e.preventDefault(); const v = tidyName(i.value); if (!v) return i.focus(); mem("aican.name", v); mem("aican.noname", ""); swap(() => draw(false)); };
  no.onclick = () => { mem("aican.name", ""); mem("aican.noname", "1"); swap(() => draw(false)); };
  return f;
}
function hello() {                              // the quick actions are laid out like the contacts of a SIM chip
  const h = el("div", "hello"), t = el("div", "greet"), chip = el("div", "chip");
  const draw = asking => {                      // the name stays in this tab: it is never sent to the server
    const name = myName(), head = el("h2", "", name ? `Salam, ${name}!` : "Salam!");
    t.replaceChildren(head, el("p", "lead", "AICan xidmətinizdədir."), el("p", "", "Yazın və ya seçin. Siz təsdiqləməyincə pul tutulmur."));
    if (asking || (!name && !skipped())) t.append(nameForm(draw, name));
    else { const b = el("button", "rename", name ? "Adı dəyiş" : "Adımı yazım"); b.onclick = () => { draw(true); t.querySelector("input").focus(); }; t.append(b); }
  };
  draw(false);
  const pads = STARTERS.map(([label, message]) => { const b = el("button", "pad", label); b.onclick = () => message ? send(message) : $("charge").showModal(); return b; });
  const core = el("button", "pad core"); core.append(el("b", "", "Paket seç"), el("span", "", "Büdcənizə uyğun olanı tapın"));
  const bars = el("div", "mini"); bars.setAttribute("aria-hidden", "true"); for (const k of ["NET-09", "NET-01", "NET-02"]) { const i = el("i"); i.style.height = PACKS[k].gb / 6 * 100 + "%"; bars.append(i); } core.prepend(bars);
  core.onclick = openPicker;
  chip.append(pads[0], core, pads[1], pads[2], pads[3]); h.append(t, alive(simka("stand")), chip); return h;
}

// ---------- pack picker: what the budget buys and how it would be paid ----------
let pick = null, chosen = false;                 // chosen: the subscriber moved the budget, so it is a real limit
function openPicker() {
  const total = account ? account.mobile_q + account.wallet_q : 900;
  $("budget").value = Math.min(15, Math.max(3, Math.floor(total / 100))); pick = null; chosen = false; drawPicker(); $("picker").showModal();
}
function drawPicker() {
  const b = Number($("budget").value) * 100, box = $("towers"); $("budget-out").textContent = azn(b) + " ₼";
  $("budget").style.setProperty("--at", (b / 100 - 3) / 12 * 100 + "%");
  const fits = Object.keys(PACKS).filter(k => PACKS[k].price <= b);
  if (!pick) pick = fits.at(-1) || null;
  if (!box.children.length) for (const k of ["NET-09", "NET-01", "NET-02"]) {
    const p = PACKS[k], t = el("button", "tower"), col = el("span", "col"), bar = el("i"); t.type = "button"; t.dataset.id = k; t.setAttribute("role", "radio");
    bar.style.height = p.gb / 6 * 100 + "%"; col.append(bar); t.append(col, el("b", "", p.gb + " GB"), el("span", "", p.days + " gün"), el("span", "cost", azn(p.price) + " ₼"));
    t.onclick = () => { pick = k; drawPicker(); }; box.append(t);
  }
  for (const t of box.children) { t.classList.toggle("out", !fits.includes(t.dataset.id)); t.setAttribute("aria-checked", t.dataset.id === pick); }
  const short = pick ? PACKS[pick].price - b : 0;       // the budget belongs to the subscriber: show what is missing, never raise it for them
  $("pick-go").disabled = !pick || short > 0; $("pick-raise").hidden = !(short > 0);
  if (short > 0) { $("pick-raise").textContent = `Büdcəni ${azn(PACKS[pick].price)} ₼ et`; $("pick-note").textContent = `${PACKS[pick].gb} GB paket ${azn(PACKS[pick].price)} ₼-dir, büdcənizdən ${azn(short)} ₼ çoxdur.`; return; }
  if (!pick) { $("pick-note").textContent = "Bu büdcəyə paket yoxdur. Ən ucuzu 4,00 ₼-dir."; return; }
  const p = PACKS[pick], m = account ? Math.min(account.mobile_q, p.price) : p.price, w = p.price - m;
  $("pick-note").textContent = !account ? "" : account.line_status !== "active" ? "Xətt bağlı olduğu üçün paket hazırda alına bilməz." : w > account.wallet_q ? `Vəsaitiniz ${azn(w - account.wallet_q)} ₼ çatmır.`
    : w ? `${azn(m)} ₼ mobil balansdan, ${azn(w)} ₼ pulqabından ödənə bilər.` : "Mobil balansınız tam çatır.";
}
$("budget").oninput = () => { chosen = true; const b = Number($("budget").value) * 100; if (pick && PACKS[pick].price > b) pick = null; drawPicker(); };
$("pick-raise").onclick = () => { chosen = true; $("budget").value = PACKS[pick].price / 100; drawPicker(); };
$("picker").onclose = () => { if ($("picker").returnValue === "go" && pick) send(`${chosen ? `Büdcəm ən çoxu ${$("budget").value} manatdır. ` : ""}${PACKS[pick].days === 7 ? "Həftəlik" : "28 günlük"} ${PACKS[pick].gb} GB internet al`); $("picker").returnValue = ""; };

// ---------- quick actions: every one of them ends as an ordinary message, so the offer and consent rules stay the same ----------
const V = "#6a35b8", C = "#1398ad", line = (d, c = V) => `<path d="${d}" fill="none" stroke="${c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>`;
const QUICK = [
  ["Balansım", "Balansımda nə qədər pul var?", line("M4 8.500A2.500 2.500 0 0 1 6.500 6H19a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2zM4 8.500C4 6 6 4.500 8 4h9") + line("M21 11h-4a2 2 0 0 0 0 4h4", C)],
  ["İnternet paketi al", () => openPicker(), line("M6 20v-5M12 20v-9") + line("M18 20V4", C)],
  ["Paketimin istifadəsi", "Əlavə internet paketim var? Nə qədəri istifadə olunub, nə qədəri qalıb?", line("M4.500 17.500a8.500 8.500 0 1 1 15 0") + line("m12 14 4-4.500", C)],
  ["Pulum hara gedir?", () => $("charge").showModal(), line("M16.500 16.500 21 21M18 10.500a7.500 7.500 0 1 1-15 0 7.500 7.500 0 0 1 15 0z") + line("M8 10.500h5", C)],
  ["Abunəlikləri dayandır", "Balansımdan pul çıxan ödənişli abunəlikləri necə dayandırım?", line("M12 3a9 9 0 1 0 9 9 9 9 0 0 0-9-9z") + line("m9 9 6 6M15 9l-6 6", C)],
  ["Rominq", "Xaricə gedirəm, rominqi necə aktivləşdirim?", line("M12 3a9 9 0 1 0 9 9 9 9 0 0 0-9-9zM3.500 9.500h17M3.500 14.500h17") + line("M12 3c-5 5.500-5 12.500 0 18 5-5.500 5-12.500 0-18z", C)],
  ["eSIM və SIM kart", "Nömrəmi eSIM-ə necə keçirə bilərəm?", line("M7 3h7l5 5v11a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z") + line("M9 12h6v5H9zM12 12v5", C)],
  ["Operatorla əlaqə", "Canlı operatorla necə əlaqə saxlaya bilərəm?", line("M4 14v-2a8 8 0 0 1 16 0v2M4 13h3v6H5.500A1.500 1.500 0 0 1 4 17.500zM20 13h-3v6h1.500a1.500 1.500 0 0 0 1.500-1.500z") + line("M18 19c-1 1.500-2.500 2-5 2", C)],
];
{
  const box = $("quick").querySelector(".quick");
  for (const [name, act, art] of QUICK) {
    const b = el("button"); b.type = "button"; b.innerHTML = `<svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true">${art}</svg>`; b.append(el("span", "", name));
    b.onclick = () => { if (busy) return; $("quick").close(); typeof act === "string" ? send(act) : act(); }; box.append(b);
  }
}
$("open-quick").onclick = () => {
  const r = $("open-quick").closest(".composer").getBoundingClientRect(), d = $("quick");
  d.style.setProperty("--up", innerHeight - r.top + 10 + "px"); d.style.setProperty("--from", r.left + "px"); d.showModal();
};
for (const s of document.querySelectorAll("dialog")) {
  const x = s.querySelector(".x"); if (x) x.onclick = () => s.close();
  s.addEventListener("click", e => { if (e.target === s) { const r = s.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) s.close(); } });
  const h = s.querySelector(".sheet-head, h2"); let y = null;  // on a phone the sheet can be pulled down
  h.onpointerdown = e => { if (innerWidth > 860 || e.target.closest("button")) return; y = e.clientY; h.setPointerCapture(e.pointerId); };
  h.onpointermove = e => { if (y !== null) s.style.translate = `0 ${Math.max(0, e.clientY - y)}px`; };
  h.onpointerup = h.onpointercancel = e => { if (y === null) return; const far = e.type === "pointerup" && e.clientY - y > 80; y = null; s.style.translate = ""; if (far) s.close(); };
}

// ---------- "did that solve it?": once per topic, only when the person is idle and nothing is waiting for an answer ----------
const IDLE = 75000;
let due = null, idle = 0;
const asked = () => chats().find(c => c.id === session)?.asked || [];
const rest = () => { clearTimeout(idle); due = null; for (const q of log.querySelectorAll(".solved .choose")) (q.parentNode.classList.contains("check") ? q.parentNode : q).remove(); };  // an ignored question leaves no trace
const topic = d => d.receipt ? "alış" : d.sources?.map(x => x.id.split("-")[0]).find(k => k !== "HP" && k !== "SUP");  // being sent to support is already the next step
function watch(d) {                             // an offer, an open question or a refusal is not a finished topic
  if (d.offer || !d.request_id || !topic(d) || /\?\s*$/.test(d.reply) || asked().includes(topic(d))) return;
  due = { topic: topic(d), rid: d.request_id, sid: session }; touch();
}
const touch = () => { clearTimeout(idle); if (due) idle = setTimeout(() => ready() ? solved() : touch(), IDLE); };
const ready = () => due && due.sid === session && !busy && !card && !text.value.trim() && !document.hidden && !document.querySelector("dialog[open]");
for (const e of ["pointerdown", "keydown", "wheel", "touchmove"]) addEventListener(e, () => due && touch(), { passive: true });
document.addEventListener("visibilitychange", () => due && touch());
function aside(s, options) {                    // a line the page says by itself; it never goes to the assistant's memory
  const n = el("article", "bot new solved"), c = el("div", "choose"); n.append(prose(s));
  for (const [name, act, main] of options) { const b = el("button", main ? "main" : "", name); b.type = "button"; b.onclick = act; c.append(b); }
  if (options.length) n.append(c); log.append(n); bottom(); return n;
}
function answerAside(n, s) { n.classList.remove("check"); n.querySelector(".choose").remove(); const me = el("div", "me new"); me.append(el("p", "", s)); log.append(me); }
function solved() {
  const { topic, rid, sid } = due; due = null; $("next").replaceChildren();
  change(sid, c => c.asked = [...new Set([...(c.asked || []), topic])]);
  const YES = "Bəli, problem həll olundu", NO = "Xeyr, əlavə köməyə ehtiyacım var", log_ = value => tell({ session_id: sid, request_id: rid, kind: "resolution", value });
  const n = aside("Sualınıza cavab verə bildimmi?", [
    [YES, () => { log_("yes"); answerAside(n, YES); mood("yes"); aside("Əla! Başqa sualınız olsa, buradayam.", []); }, true],
    [NO, () => {
      log_("no"); answerAside(n, NO);
      const k = aside("Başa düşdüm. Sualı bir az fərqli yazsanız, yenidən baxım. İstəsəniz, operatorla əlaqə yolunu və ona deyiləcək qısa xülasəni hazırlayım.", [
        ["Sualı dəqiqləşdirim", () => { k.querySelector(".choose").remove(); text.placeholder = "Nə çatmadı? Bir cümlə ilə yazın"; text.focus(); }],
        ["Operatorla əlaqə", () => send("Cavab problemimi həll etmədi. Canlı operatorla necə əlaqə saxlayım? Söhbətimizə əsasən operator üçün qısa xülasə də yaz.")],
      ]);
    }],
  ]);
  n.classList.add("check");
}
$("ask-now").onclick = () => {                  // for the demo: the same question without the wait, under the same rules
  const c = chats().find(x => x.id === session), d = c?.turns.at(-1)?.d;
  if (!due && d && !d.offer && d.request_id && topic(d)) due = { topic: topic(d), rid: d.request_id, sid: session };
  if (due && !card && !busy) { clearTimeout(idle); closeMenu(); solved(); } else $("tech").textContent = "Əvvəlcə sual verin. Təklif gözləyərkən bu sual göstərilmir.";
};

// ---------- voice ----------
const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
if (Speech) {
  const mic = $("mic"); let rec = null; mic.hidden = false;
  mic.onclick = () => {
    if (rec) { rec.stop(); return; }
    rec = new Speech(); rec.lang = { az: "az-AZ", en: "en-US", ru: "ru-RU" }[LANG]; rec.interimResults = true; mic.setAttribute("aria-pressed", "true"); text.placeholder = "Danışın, yazıram";
    rec.onresult = e => { text.value = [...e.results].map(x => x[0].transcript).join(""); text.oninput(); };
    rec.onerror = e => { if (e.error !== "aborted" && e.error !== "no-speech") text.placeholder = "Mikrofon açılmadı, yazın"; };
    rec.onend = () => { rec = null; mic.setAttribute("aria-pressed", "false"); if (text.placeholder === T("Danışın, yazıram")) text.placeholder = ASK; text.focus(); };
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

$("form").onsubmit = e => { e.preventDefault(); const m = text.value; if (!m.trim() || busy) return; text.value = ""; text.placeholder = ASK; text.style.height = ""; send(m); };
text.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("form").requestSubmit(); } };
text.oninput = () => { text.style.height = "auto"; text.style.height = text.scrollHeight + "px"; };
$("fresh").onclick = fresh; $("fixture").onchange = fresh;
$("fold").onclick = () => menu(!$("rail").classList.contains("open"));
$("replay").onclick = async () => {
  $("tech").textContent = "Eyni sorğu göndərilir…";
  try { const d = await call({ message: "təkrar", session_id: session, replay: lastRequest }); $("tech").textContent = d.replayed ? "Eyni cavab yaddaşdan gəldi. Hesab xidmətinə yeni ödəniş sorğusu getmədi." : "Təkrar alınmadı."; }
  catch { $("tech").textContent = "Bağlantı kəsildi. Yenidən yoxlayın."; }
};
$("charge").onclose = () => {
  const how = $("charge").returnValue, go = how === "go"; $("charge").returnValue = "";
  if (how === "all") { send("Pulum hara gedir?"); $("charge-form").reset(); return; }  // every regular cost the account shows
  if (!go) return;
  const p = new FormData($("charge-form")).get("period"), a = $("amount").value.replace(".", ",");
  send(`Balansımdan ${p ? p.toLowerCase() + " " : ""}${a} AZN tutulur. Bu nədir və necə dayandırım?`); $("charge-form").reset();
};
let now = null; try { now = sessionStorage.getItem("aican.now"); } catch { /* start fresh */ }
const back = now && chats().find(c => c.id === now);       // a reload continues the same conversation
if (back) show(back); else fresh();

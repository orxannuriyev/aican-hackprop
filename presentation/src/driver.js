// Runs after app.js: the presentation asks it to perform a demo step with the real controls.
(() => {
  const nap = ms => new Promise(r => setTimeout(r, ms));
  const css = document.createElement("style");
  css.textContent = "@keyframes tapring{from{transform:scale(.2);opacity:1}to{transform:scale(1.5);opacity:0}}.tapring{position:fixed;z-index:99;width:72px;height:72px;margin:-36px 0 0 -36px;border-radius:50%;border:6px solid #38c6d9;background:#38c6d955;pointer-events:none;animation:tapring .6s ease-out forwards}";
  document.head.append(css);
  async function tap(n) {
    n.scrollIntoView({ block: "nearest" }); await nap(250);
    const r = n.getBoundingClientRect(), i = document.createElement("i"); i.className = "tapring"; i.style.left = r.left + r.width / 2 + "px"; i.style.top = r.top + r.height / 2 + "px";
    (n.closest("dialog") || document.body).append(i); await nap(330); n.click(); setTimeout(() => i.remove(), 400);
  }
  async function type(box, s, ms) { box.focus(); for (let i = 1; i <= s.length; i++) { box.value = s.slice(0, i); await nap(ms); } if (box === text) text.oninput(); }
  async function settle() { await nap(80); while (busy) await nap(60); await nap(120); }
  const DO = {
    say: async m => { await type(text, m, 26); await nap(200); $("form").requestSubmit(); await settle(); },
    pay: async () => { const b = document.querySelector(".offer:not(.closed) .pay"); if (b) { await tap(b); await settle(); } },
    fixture: async v => { const d = document.querySelector(".demo"); d.open = true; await nap(450); $("fixture").value = v; await tap($("fixture")); await nap(350); fresh(); d.open = false; await nap(700); },
    charge: async a => { await tap($("open-charge")); await nap(350); await type($("amount"), a, 130); await nap(350); await tap(document.querySelector("#charge .solid")); await settle(); },
    reset: async v => { $("fixture").value = v; fresh(); await nap(50); },
  };
  let chain = Promise.resolve();
  addEventListener("message", e => {
    const d = e.data; if (!d || !d.aican) return;
    chain = chain.then(async () => { for (const [k, v] of d.aican) { try { await DO[k](v); } catch (x) { console.error("demo step", k, x); } } document.activeElement?.blur?.(); parent.postMessage({ aicanDone: d.id }, "*"); });
  });
  addEventListener("keydown", e => { if (["PageDown", "PageUp"].includes(e.key) || (["ArrowRight", "ArrowLeft"].includes(e.key) && !e.target.value && !document.querySelector("dialog[open]"))) { e.preventDefault(); parent.postMessage({ aicanKey: e.key }, "*"); } });
  parent.postMessage({ aicanReady: true }, "*");
})();

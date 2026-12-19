// node shoot.mjs <outdir> <spec...>   spec: name=hash[?query][@key,key...][+waitMs]   opens the built deck in headless Chrome
import { spawn } from "node:child_process"; import fs from "node:fs"; import path from "node:path"; import os from "node:os"; import { pathToFileURL } from "node:url";
const CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", [out, ...specs] = process.argv.slice(2);
const prof = fs.mkdtempSync(path.join(os.tmpdir(), "aican-")), port = 9400 + Math.floor(Math.random() * 400), offline = process.env.OFFLINE === "1";
const [W, HH] = (process.env.SIZE || "1920x1080").split("x").map(Number);
const ch = spawn(CH, ["--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, "--no-first-run", "--hide-scrollbars", ...(process.env.NOPROXY ? ["--no-proxy-server"] : []), `--window-size=${W},${HH}`, "about:blank"], { stdio: "ignore" });
const nap = ms => new Promise(r => setTimeout(r, ms));
let tabs; for (let i = 0; i < 60; i++) { await nap(250); try { tabs = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); if (tabs.length) break; } catch {} }
const ws = new WebSocket(tabs.find(t => t.type === "page").webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let n = 0; const wait = new Map();
ws.onmessage = e => { const d = JSON.parse(e.data); if (d.id) { wait.get(d.id)?.(d.result || d.error); wait.delete(d.id); } else if (d.method === "Runtime.exceptionThrown") console.log("EXCEPTION", d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text); else if (d.method === "Runtime.consoleAPICalled" && d.params.type === "error") console.log("CONSOLE", JSON.stringify(d.params.args.map(a => a.value || a.description))); };
const cdp = (method, params = {}) => new Promise(r => { wait.set(++n, r); ws.send(JSON.stringify({ id: n, method, params })); });
await cdp("Page.enable"); await cdp("Runtime.enable"); await cdp("Network.enable");
await cdp("Emulation.setDeviceMetricsOverride", { width: W, height: HH, deviceScaleFactor: 1, mobile: false });
if (offline) await cdp("Network.emulateNetworkConditions", { offline: true, latency: 0, downloadThroughput: 0, uploadThroughput: 0 });
const file = pathToFileURL(path.resolve(import.meta.dirname, "../AICan_Teqdimat.html")).href, K = { R: ["ArrowRight", 39], L: ["ArrowLeft", 37], Q: ["q", 81] };
for (const s of specs) {
  const m = s.match(/^([^=]+)=([\d.]*)(\?[^@+]*)?(?:@([^+]*))?(?:\+(\d+))?$/), [, name, hash, q = "", keys, w = 900] = m;
  await cdp("Page.navigate", { url: "about:blank" }); await cdp("Page.navigate", { url: file + q + "#" + hash }); await nap(900);
  for (const k of (keys || "").split(",").filter(Boolean)) { if (/^\d+$/.test(k)) { await nap(+k); continue; } const [key, code] = K[k] || [k, k.toUpperCase().charCodeAt(0)]; for (const type of ["keyDown", "keyUp"]) await cdp("Input.dispatchKeyEvent", { type, key, windowsVirtualKeyCode: code }); }
  await nap(+w); const shot = await cdp("Page.captureScreenshot", { format: "jpeg", quality: 88 }); fs.writeFileSync(path.join(out, name + ".jpg"), Buffer.from(shot.data, "base64"));
  const over = await cdp("Runtime.evaluate", { returnByValue: true, expression: `(() => { const s = document.querySelector(".s.on"), b = document.getElementById("stage").getBoundingClientRect(), k = b.width / 1920, bad = []; const tr = 1080 - (document.body.classList.contains("backup") ? 20 : 88); const src = s.querySelector(".src")?.getBoundingClientRect(); for (const e of s.querySelectorAll("h1,h2,h3,p,li,td,span,b,button,input")) { if (e.closest(".shots") || !e.textContent.trim() && e.tagName !== "INPUT") continue; const r = e.getBoundingClientRect(); if (!r.width) continue; if (getComputedStyle(e).opacity === "0") continue; const B = (r.bottom - b.top) / k, R = (r.right - b.left) / k; if (B > tr || R > 1900) bad.push("OUT " + e.textContent.trim().slice(0, 40) + " b" + B.toFixed(0) + " r" + R.toFixed(0)); if (src && !e.closest(".src") && r.bottom > src.top + 2 && r.left < src.right) bad.push("HITS-SRC " + e.textContent.trim().slice(0, 40) + " " + B.toFixed(0)); } return bad.slice(0, 8); })()` });
  console.log(name, JSON.stringify(over.result?.value));
}
ws.close(); ch.kill(); await nap(500); fs.rmSync(prof, { recursive: true, force: true });

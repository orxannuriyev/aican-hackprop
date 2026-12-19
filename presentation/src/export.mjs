// node export.mjs   ->  demo screenshots for the PDF, then ../AICan_Teqdimat.pdf.  node export.mjs test <dir>  ->  real clicks in live mode and the speaker window
import { spawn, execFileSync } from "node:child_process"; import fs from "node:fs"; import os from "node:os"; import path from "node:path"; import { pathToFileURL } from "node:url";
const here = import.meta.dirname, file = pathToFileURL(path.join(here, "../AICan_Teqdimat.html")).href, nap = ms => new Promise(r => setTimeout(r, ms)), test = process.argv[2] === "test";
const prof = fs.mkdtempSync(path.join(os.tmpdir(), "aican-")), port = 9200 + Math.floor(Math.random() * 90);
const ch = spawn("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", ["--headless=new", `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`, "--no-first-run", "--hide-scrollbars", "--disable-popup-blocking", "--no-proxy-server", "--window-size=1920,1080", "about:blank"], { stdio: "ignore" });
const list = async () => (await fetch(`http://127.0.0.1:${port}/json`)).json(); let tabs; for (let i = 0; i < 60; i++) { await nap(250); try { tabs = await list(); if (tabs.length) break; } catch { } }
async function attach(t) { const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r); let n = 0; const w = new Map(); ws.onmessage = e => { const d = JSON.parse(e.data); if (d.id) { w.get(d.id)?.(d.result || d.error); w.delete(d.id); } else if (d.method === "Runtime.exceptionThrown") console.log("EXCEPTION", d.params.exceptionDetails.exception?.description); }; return (method, params = {}) => new Promise(r => { w.set(++n, r); ws.send(JSON.stringify({ id: n, method, params })); }); }
const cdp = await attach(tabs.find(t => t.type === "page")); await cdp("Page.enable"); await cdp("Runtime.enable");
const size = (width, height) => cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false }), ev = async x => (await cdp("Runtime.evaluate", { expression: x, returnByValue: true, awaitPromise: true, userGesture: true })).result?.value;
const open = async u => { await cdp("Page.navigate", { url: "about:blank" }); await cdp("Page.navigate", { url: u }); await nap(1200); };
const shot = async (f, clip) => fs.writeFileSync(f, Buffer.from((await cdp("Page.captureScreenshot", { format: "jpeg", quality: 86, ...(clip ? { clip: { ...clip, scale: 1 } } : {}) })).data, "base64"));
await size(1920, 1080);
if (test) {
  const dir = process.argv[3], click = async (x, y) => { for (const type of ["mousePressed", "mouseReleased"]) await cdp("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1 }); };
  await open(file + "#4"); await nap(6000); console.log("mode", await ev("Demo.mode"));
  await click(660, 390); await nap(5000); await shot(dir + "/L1.jpg"); await click(910, 516); await nap(4000); await shot(dir + "/L2.jpg");
  await open(file + "#2"); await cdp("Page.bringToFront"); await ev("Speaker.open()"); await nap(1200); console.log("speaker", await ev("[Speaker.w.document.getElementById('plan').textContent, Speaker.w.document.getElementById('say').textContent.slice(0,60)].join(' | ')"));
  await ev("next()"); await nap(300); console.log("after next", await ev("Speaker.w.document.getElementById('say').textContent.slice(0,60)"));
  const sp = (await list()).find(t => t.type === "page" && t.url === "about:blank"); if (sp) { const c2 = await attach(sp); await c2("Emulation.setDeviceMetricsOverride", { width: 980, height: 760, deviceScaleFactor: 1, mobile: false }); fs.writeFileSync(dir + "/S1.jpg", Buffer.from((await c2("Page.captureScreenshot", { format: "jpeg" })).data, "base64")); }
  await ev("Speaker.w.close()"); await open(file + "#1"); await nap(3000); await ev("next()"); await nap(230); await shot(dir + "/T1.jpg"); await nap(1500); await shot(dir + "/T2.jpg"); await ev("next();next()"); await nap(260); await shot(dir + "/T3.jpg");
} else {
  await open(file + "?demo=rec#4"); await nap(1500);
  const done = async () => { await nap(300); while (await ev("Demo.busy")) await nap(200); await nap(1800); };
  for (const [i, f] of [[1, "shot1"], [2], [3, "shot2"], [4], [5, "shot3"], [6, "shot4"]]) { await ev("next()"); await done(); if (f) await shot(path.join(here, f + ".jpg"), { x: 36, y: 32, width: 1480, height: 940 }); }
  console.log(execFileSync("python3", [path.join(here, "build.py"), ...process.argv.slice(2)]).toString().trim());
  await open(file + "?print"); await nap(2500);
  const pdf = await cdp("Page.printToPDF", { printBackground: true, preferCSSPageSize: true }); fs.writeFileSync(path.join(here, "../AICan_Teqdimat.pdf"), Buffer.from(pdf.data, "base64")); console.log("PDF yazıldı");
}
ch.kill(); await nap(500); fs.rmSync(prof, { recursive: true, force: true }); process.exit(0);

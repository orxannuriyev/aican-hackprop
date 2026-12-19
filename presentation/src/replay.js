// Runs before the product's own app.js: answers its requests from the recording instead of the network.
(() => {
  const REC = JSON.parse(document.getElementById("rec").textContent), paths = {};
  try { localStorage.removeItem("aican.chats"); sessionStorage.removeItem("aican.now"); } catch { /* storage blocked */ }
  delete window.SpeechRecognition; delete window.webkitSpeechRecognition;
  const norm = s => s.toLocaleLowerCase("az").replace(/[.!?,“”"]+/g, "").replace(/\s+/g, " ").trim();
  const TURNS = new Map(Object.entries(REC.turns).map(([k, v]) => [k.split(" > ").map(norm).join(" > "), v]));
  const reply = (d, ms) => new Promise(r => setTimeout(() => r(new Response(JSON.stringify(d), { status: 200, headers: { "Content-Type": "application/json" } })), ms));
  window.fetch = (url, opt) => {
    url = String(url);
    if (url.includes("/ui/account/")) return reply(REC.accounts[url.split("/").pop()] || REC.accounts.split, 60);
    const b = JSON.parse(opt.body);
    if (b.replay) return reply({ replayed: true, reply: "", source_ids: [] }, 300);
    const sid = b.session_id || "rec-" + Math.random().toString(36).slice(2), path = (paths[sid] || norm(b.fixture || "split")) + " > " + norm(b.message), hit = TURNS.get(path);
    if (!hit) return reply({ reply: "Yazılış rejimindəsiniz. Bu mesajın cavabı əvvəlcədən yazılmayıb, onu canlı rejimdə yoxlamaq olar.", source_ids: [], sources: [], session_id: sid }, 250);
    paths[sid] = path; return reply({ ...hit, session_id: sid }, hit.round_trip_ms);
  };
})();

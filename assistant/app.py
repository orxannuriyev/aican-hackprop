"""HackProp assistant. POST /chat for the organizers, web chat at /, the same engine behind both."""
import json, os, re, time
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from hp import account as acc, db, engine, feedback, kb, llm, rag, translate

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
PUBLIC = Path(__file__).resolve().parent / "public"
FIELDS = ("session_id", "request_id", "message", "account_token")
UNREADABLE = {"reply": "Mesajınızı oxuya bilmədim. Zəhmət olmasa, sualınızı mətn şəklində yenidən yazın.", "source_ids": []}

class UTF8(JSONResponse):
    media_type = "application/json; charset=utf-8"
    def __init__(self, content, status_code=200): super().__init__(content, status_code, {"Cache-Control": "no-store"})

async def body(request, limit=65536):
    raw = await request.body()
    try: d = json.loads(raw.decode("utf-8")) if len(raw) <= limit else None
    except (ValueError, RecursionError): d = None
    return d if isinstance(d, dict) else None

@app.post("/chat")
async def chat(request: Request):
    d = await body(request)
    if not d or not all(isinstance(d.get(k), str) and d[k].strip() for k in FIELDS) or len(d["session_id"]) > 200 or len(d["request_id"]) > 200:
        return UTF8(UNREADABLE)
    out = await run_in_threadpool(engine.handle, acc.base_url(), *(d[k] for k in FIELDS))
    return UTF8({"reply": out["reply"], "source_ids": out["source_ids"]})

# ---------- web UI: creates sandbox turns on the server, so the token never reaches the browser ----------
def demo_base(): return (os.getenv("DEMO_HP_URL") or acc.base_url()).rstrip("/")
FIXTURES = ("split", "standard", "exact", "wallet", "low", "blocked", "used94", "used95", "weekly", "offline", "reject_once", "lost_once")

def ui_turn(d):
    if isinstance(d.get("replay"), str) and d.get("session_id"):  # same request_id again: answered from the stored result
        return engine.handle(demo_base(), d["session_id"], d["replay"], d["message"], "")
    body = {"message": d["message"].strip()[:2000]}
    if d.get("session_id"): body["session_id"] = d["session_id"]
    else: body["fixture"] = d["fixture"] if d.get("fixture") in FIXTURES else "split"
    status, turn = acc.practice(demo_base(), "/practice/turn", body)
    if status != 200: return {"reply": "Sınaq hesabına qoşula bilmədim. Səhifəni yeniləyib yenidən yoxlayın.", "source_ids": [], "failed": True}
    out = engine.handle(demo_base(), *(turn[k] for k in FIELDS), quote=d["quote"] if isinstance(d.get("quote"), str) else None)
    return {**out, "session_id": turn["session_id"], "request_id": turn["request_id"], "sources": [
        {"id": i, "title": kb.ROWS[i]["title"], "text": kb.ROWS[i]["text"], "page": kb.ROWS[i].get("page")} for i in out["source_ids"]]}

@app.post("/ui/message")
async def ui_message(request: Request):
    d = await body(request)
    if not d or not isinstance(d.get("message"), str) or not d["message"].strip() or not isinstance(d.get("session_id") or "", str): return UTF8(UNREADABLE)
    return UTF8(await run_in_threadpool(lambda: translate.view(ui_turn(d), d.get("lang"))))

@app.get("/ui/account/{fixture}")
async def ui_account(fixture: str):
    """The starting state of a demo account, so the UI can show balances before the first message."""
    rows = json.loads((kb.ROOT / "kb" / "demo_accounts.json").read_text(encoding="utf-8"))
    a = rows.get(fixture)
    return UTF8({**{k: v for k, v in a.items() if k != "fault"}, "version": 1} if a else {"error": "unknown"}, 200 if a else 404)

@app.post("/feedback")
async def rate(request: Request):
    """Thumbs and "was it solved?" from the web chat. Best effort: the page never waits for it."""
    row = feedback.clean(await body(request, 4096))
    if not row: return UTF8({"ok": False}, 400)
    try: return UTF8({"ok": bool(await run_in_threadpool(db.save_feedback, *row))})
    except Exception as e:
        engine.log("feedback_error", error=type(e).__name__)
        return UTF8({"ok": False})

_warmed = [0.0]
@app.get("/health")
async def health(warm: int = 0):
    """Liveness. ?warm=1 (called every few minutes by the database scheduler) also refreshes prompt caches, at most once a minute."""
    def probe():
        t = time.monotonic()
        try: ok = db.ping() == 1
        except Exception: ok = False
        out = {"ok": ok, "db_ms": round((time.monotonic() - t) * 1000), "sections": len(kb.ROWS), "kb_mode": "hybrid" if rag.ON else "full", "models": [llm.MODELS[p] for p in llm.ORDER],
               "build": os.getenv("VERCEL_GIT_COMMIT_SHA") or os.getenv("VERCEL_DEPLOYMENT_ID") or "local"}
        if warm and time.time() - _warmed[0] > 60:
            _warmed[0] = time.time()
            if rag.ON: rag.warm()
            out["warm"] = [{k: m.get(k) for k in ("provider", "llm_ms", "cached", "written", "error") if k in m} for m in llm.warm(rag.SYSTEM if rag.ON else llm.SYSTEM)]
        return out
    out = await run_in_threadpool(probe)
    return UTF8(out, 200 if out["ok"] else 503)

app.mount("/assets", StaticFiles(directory="public/assets", check_dir=False), name="assets")

@app.get("/")
async def home(): return FileResponse(PUBLIC / "index.html")

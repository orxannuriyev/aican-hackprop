"""The organizers' practice service (service.py, unmodified) on Postgres, so it can run on Vercel.

Used for public testing and the live demo only. Organizer evaluation uses their own HP_URL.
"""
import os, threading, time
from contextlib import contextmanager
import psycopg
from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
import service

class Row:
    """Like sqlite3.Row: readable by column name and by position."""
    def __init__(self, names, values): self._v, self._d = values, dict(zip(names, values))
    def __getitem__(self, k): return self._v[k] if isinstance(k, int) else self._d[k]
    def keys(self): return self._d.keys()

def row_factory(cursor):
    names = [c.name for c in cursor.description or []]
    return lambda values: Row(names, values)

class Tx:
    def __init__(self, conn): self.conn = conn
    def execute(self, sql, args=()): return self.conn.execute(sql.replace("%", "%%").replace("?", "%s"), args)

class Store(service.Store):
    def __init__(self): self.idle, self.lock = [], threading.Lock()
    @contextmanager
    def tx(self, write=True):
        conn = None
        with self.lock:
            while self.idle and conn is None:
                c, t = self.idle.pop()
                if time.monotonic() - t < 120 and not c.closed: conn = c
                else: c.close()
        if conn is None: conn = psycopg.connect(os.environ["DATABASE_URL"], prepare_threshold=None, connect_timeout=5, row_factory=row_factory)
        try:
            conn.execute("set local search_path to sim")
            if write: conn.execute("select pg_advisory_xact_lock(20261219)")  # stands in for BEGIN IMMEDIATE
            yield Tx(conn)
            conn.commit()
        except BaseException:
            try: conn.rollback()
            except psycopg.Error: conn.close()
            raise
        finally:
            with self.lock:
                if not conn.closed: self.idle.append((conn, time.monotonic()))

class Reply(service.Handler):
    """Runs service.Handler.dispatch without a socket, so routes and error codes stay identical."""
    def __init__(self, server, command, path, headers, raw):
        import io
        self.server, self.command, self.path, self.headers, self.rfile = server, command, path, headers, io.BytesIO(raw)

class Server: store, practice = Store(), True

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

def run(method, path, headers, raw):
    try: status, result = Reply(Server, method, path, headers, raw).dispatch()
    except psycopg.Error: status, result = 503, {"error": "outcome_unknown"}
    return Response(service.dumps(result), status, {"Cache-Control": "no-store"}, "application/json; charset=utf-8")

@app.api_route("/{path:path}", methods=["GET", "POST"])
async def route(path: str, request: Request):
    raw = await request.body()
    headers = {"Content-Length": str(len(raw)), "Authorization": request.headers.get("authorization", "")}
    return await run_in_threadpool(run, request.method, "/" + path, headers, raw)

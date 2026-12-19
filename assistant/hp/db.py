"""Postgres access: a tiny connection pool that survives frozen serverless instances."""
import json, os, threading, time
import psycopg
from psycopg.types.json import Jsonb

class Unavailable(Exception):
    """The database could not be reached."""

_idle, _lock = [], threading.Lock()
MAX_IDLE, MAX_AGE = 8, 240  # seconds; the pooler drops idle clients, so do not trust old sockets

def _connect():
    return psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, connect_timeout=3,
        prepare_threshold=None,  # required by the transaction-mode pooler
        options="-c statement_timeout=4000" if "pooler." not in os.environ["DATABASE_URL"] else None)

def _run(sql, args):
    for attempt in range(2):
        conn = None
        with _lock:
            while _idle and conn is None:
                candidate, used = _idle.pop()
                if time.monotonic() - used < MAX_AGE and not candidate.closed: conn = candidate
                else: candidate.close()
        try:
            if conn is None: conn = _connect()
            row = conn.execute(sql, args).fetchone()
        except (psycopg.OperationalError, psycopg.InterfaceError) as e:
            if conn is not None: conn.close()
            if attempt: raise Unavailable(type(e).__name__) from None
            continue
        with _lock:
            if len(_idle) < MAX_IDLE: _idle.append((conn, time.monotonic()))
            else: conn.close()
        return row[0] if row else None

def ping():
    return _run("select 1", ())

# Every call below is safe to retry once: the claim carries an owner id, the rest are guarded updates.
def begin_turn(sid, rid, owner):
    return _run("select hp.begin_turn(%s,%s,%s)", (sid, rid, owner))

def finish_turn(sid, rid, owner, response, meta, entry, state):
    return _run("select hp.finish_turn(%s,%s,%s,%s,%s,%s,%s)",
                (sid, rid, owner, Jsonb(response), Jsonb(meta), Jsonb(entry), Jsonb(state)))

def search_kb(terms, embedding, k):
    return _run("select hp.search_kb(%s,%s,%s)", (terms, embedding, k)) or []

def claim_activation(sid, quote, rid, pack, version, mobile_q, wallet_q):
    return _run("select hp.claim_activation(%s,%s,%s,%s,%s,%s,%s)",
                (sid, quote, rid, pack, version, mobile_q, wallet_q))

def save_feedback(sid, rid, label, kind, value, reason, comment):
    return _run("select hp.save_feedback(%s,%s,%s,%s,%s,%s,%s)", (sid, rid, label, kind, value, reason, comment))

def settle_activation(sid, quote, status, receipt_id=None, detail=None):
    return _run("""with u as (update hp.activations set status=%s, receipt_id=%s, detail=%s, updated_at=now()
                   where session_id=%s and quote_request_id=%s returning 1) select count(*) from u""",
                (status, receipt_id, detail, sid, quote))

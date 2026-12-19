"""One JSON object per line. Messages and tokens are never logged."""
import json, sys, time

def log(event, **fields):
    print(json.dumps({"t": round(time.time(), 3), "event": event, **fields}, ensure_ascii=False, default=str), file=sys.stdout, flush=True)

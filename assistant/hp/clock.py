"""One time budget for the whole turn, shared by every network call, so retries can never add up past the 20 s limit."""
import os, threading, time

TURN_S = float(os.getenv("TURN_DEADLINE_S", "17"))  # 3 s are left for the network on both sides
_now = threading.local()

def start(): _now.end = time.monotonic() + TURN_S

def left(cap=TURN_S, reserve=0):
    """Seconds this step may take: at most cap, and never the part reserved for the steps after it."""
    end = getattr(_now, "end", None)
    return cap if end is None else max(min(cap, end - time.monotonic() - reserve), .05)

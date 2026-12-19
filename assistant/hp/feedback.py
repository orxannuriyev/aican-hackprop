"""Answer feedback from the web chat. Separate from /chat: nothing here can slow or break a conversation."""
import hashlib, hmac, os, re

VALUES = {"rating": ("up", "down"), "resolution": ("yes", "no")}
REASONS = ("wrong", "tone", "not_asked", "other")
_PRIVATE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\+?\d(?:[ ()-]?\d){5,}")  # e-mails, phone, card and code-like numbers

def clean(d):
    """The arguments for db.save_feedback, or None when the request is not a valid feedback."""
    if not isinstance(d, dict): return None
    sid, rid, kind, value = (d.get(k) for k in ("session_id", "request_id", "kind", "value"))
    if not all(isinstance(x, str) and 0 < len(x) <= 200 for x in (sid, rid)): return None
    if not isinstance(kind, str) or value not in VALUES.get(kind, ()): return None
    reason, comment = d.get("reason"), d.get("comment")
    if reason not in REASONS or value != "down": reason = None
    comment = _PRIVATE.sub("••••", " ".join(comment.replace("\0", "").split()))[:255] if isinstance(comment, str) and value == "down" else None
    return sid, rid, anonymous(sid), kind, value, reason, comment or None

def anonymous(sid):
    """A keyed hash: the same conversation keeps one label, and the label cannot be turned back into a session id."""
    key = os.getenv("FEEDBACK_SALT") or os.getenv("DATABASE_URL") or "local"
    return hmac.new(key.encode(), sid.encode(), hashlib.sha256).hexdigest()[:24]

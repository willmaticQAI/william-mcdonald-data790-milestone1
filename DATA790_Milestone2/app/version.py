"""Version identifiers recorded with every request, log line, metric and run."""
import hashlib

APP_VERSION = "0.3.0"


def short_hash(*parts: str) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode("utf-8")); h.update(b"\x00")
    return h.hexdigest()[:10]

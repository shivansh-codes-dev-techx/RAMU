"""Small in-memory sliding-window rate limiter (per client IP, per bucket).

Good enough for a single-instance capstone deployment. State is per process and resets on restart.
"""
import time
from collections import defaultdict, deque
from typing import Optional, Tuple

WINDOW_SECONDS = 60.0


class RateLimiter:
    def __init__(self, chat_per_minute: int, sessions_per_minute: int):
        self.limits = {"chat": chat_per_minute, "sessions": sessions_per_minute}
        self._hits = defaultdict(deque)
        self._last_prune = time.monotonic()

    def bucket_for(self, method: str, path: str) -> Optional[str]:
        if method != "POST":
            return None
        if path.rstrip("/") in ("/api/v1/chat", "/api/v1/chat/image"):
            return "chat"
        if path.rstrip("/") == "/api/v1/sessions":
            return "sessions"
        return None

    def check(self, client: str, bucket: str) -> Tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        limit = self.limits.get(bucket, 0)
        if limit <= 0:
            return True, 0
        now = time.monotonic()
        self._prune(now)
        hits = self._hits[(client, bucket)]
        while hits and now - hits[0] > WINDOW_SECONDS:
            hits.popleft()
        if len(hits) >= limit:
            return False, max(1, int(WINDOW_SECONDS - (now - hits[0])) + 1)
        hits.append(now)
        return True, 0

    def _prune(self, now: float) -> None:
        if now - self._last_prune < WINDOW_SECONDS:
            return
        self._last_prune = now
        for key in [k for k, v in self._hits.items() if not v or now - v[-1] > WINDOW_SECONDS]:
            del self._hits[key]

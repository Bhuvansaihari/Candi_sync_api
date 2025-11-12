import threading
import time
from typing import Any, Dict, Optional, Tuple


class TTLCache:
    """A simple thread-safe TTL cache for storing candidate lookups."""

    def __init__(self, ttl_seconds: int = 300, max_items: int = 10_000) -> None:
        self._ttl = max(0, ttl_seconds)
        self._max_items = max(1, max_items)
        self._store: Dict[str, Tuple[float, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        now = time.time()
        with self._lock:
            payload = self._store.get(key)
            if not payload:
                return None
            expires_at, value = payload
            if expires_at and expires_at < now:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any) -> None:
        if self._ttl == 0:
            return
        expires_at = time.time() + self._ttl if self._ttl > 0 else 0
        with self._lock:
            if len(self._store) >= self._max_items:
                oldest_key = min(self._store, key=lambda k: self._store[k][0])
                self._store.pop(oldest_key, None)
            self._store[key] = (expires_at, value)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


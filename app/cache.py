import time
from threading import Lock
from app.config import settings


class TTLCache:
    """Thread-safe in-memory cache with TTL — drop-in ready to swap for Redis."""

    def __init__(self, ttl: int = settings.cache_ttl_seconds):
        self._store: dict[str, tuple[object, float]] = {}
        self._ttl = ttl
        self._lock = Lock()

    def get(self, key: str) -> object | None:
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            value, expires_at = entry
            if time.monotonic() > expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: object) -> None:
        with self._lock:
            self._store[key] = (value, time.monotonic() + self._ttl)

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def size(self) -> int:
        with self._lock:
            now = time.monotonic()
            return sum(1 for _, (_, exp) in self._store.items() if exp > now)


cache = TTLCache()

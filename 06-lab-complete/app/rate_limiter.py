"""Sliding-window rate limiter with Redis-first storage."""
import json
import time
from collections import defaultdict, deque

from fastapi import HTTPException

from app.config import settings

try:
    import redis
except ImportError:  # pragma: no cover
    redis = None


class RateLimiter:
    def __init__(self, redis_url: str, limit_per_minute: int):
        self.limit_per_minute = limit_per_minute
        self._memory_windows: dict[str, deque] = defaultdict(deque)
        self._redis = None

        if redis and redis_url:
            try:
                client = redis.from_url(redis_url, decode_responses=True)
                client.ping()
                self._redis = client
            except Exception:
                self._redis = None

    @property
    def storage_mode(self) -> str:
        return "redis" if self._redis else "memory"

    def _check_memory(self, bucket: str) -> dict:
        now = time.time()
        window = self._memory_windows[bucket]
        while window and window[0] <= now - 60:
            window.popleft()
        if len(window) >= self.limit_per_minute:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded: {self.limit_per_minute} req/min",
                headers={"Retry-After": "60"},
            )
        window.append(now)
        return {"remaining": self.limit_per_minute - len(window)}

    def _check_redis(self, bucket: str) -> dict:
        assert self._redis is not None
        now = time.time()
        key = f"rate:{bucket}"
        window_start = now - 60
        raw_items = self._redis.get(key)
        timestamps = [float(item) for item in json.loads(raw_items)] if raw_items else []
        timestamps = [ts for ts in timestamps if ts > window_start]
        if len(timestamps) >= self.limit_per_minute:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded: {self.limit_per_minute} req/min",
                headers={"Retry-After": "60"},
            )
        timestamps.append(now)
        self._redis.setex(key, 60, json.dumps(timestamps))
        return {"remaining": self.limit_per_minute - len(timestamps)}

    def check(self, bucket: str) -> dict:
        if self._redis:
            try:
                return self._check_redis(bucket)
            except HTTPException:
                raise
            except Exception:
                pass
        return self._check_memory(bucket)


rate_limiter = RateLimiter(settings.redis_url, settings.rate_limit_per_minute)

"""Stateless session storage backed by Redis when available."""
import json
import uuid
from datetime import datetime, timezone

from app.config import settings

try:
    import redis
except ImportError:  # pragma: no cover
    redis = None


class SessionStore:
    def __init__(self, redis_url: str, ttl_seconds: int):
        self.ttl_seconds = ttl_seconds
        self._memory_store: dict[str, dict] = {}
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

    def _key(self, session_id: str) -> str:
        return f"session:{session_id}"

    def create_session(self) -> str:
        return str(uuid.uuid4())

    def load(self, session_id: str) -> dict:
        if self._redis:
            try:
                raw = self._redis.get(self._key(session_id))
                return json.loads(raw) if raw else {}
            except Exception:
                pass
        return self._memory_store.get(session_id, {})

    def save(self, session_id: str, data: dict) -> None:
        if self._redis:
            try:
                self._redis.setex(self._key(session_id), self.ttl_seconds, json.dumps(data))
                return
            except Exception:
                pass
        self._memory_store[session_id] = data

    def append_message(self, session_id: str, role: str, content: str) -> dict:
        session = self.load(session_id) or {"history": []}
        history = session.get("history", [])
        history.append(
            {
                "role": role,
                "content": content,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        session["history"] = history[-20:]
        self.save(session_id, session)
        return session

    def delete(self, session_id: str) -> None:
        if self._redis:
            try:
                self._redis.delete(self._key(session_id))
                return
            except Exception:
                pass
        self._memory_store.pop(session_id, None)


session_store = SessionStore(settings.redis_url, settings.session_ttl_seconds)

"""Monthly budget guard with Redis-first storage."""
import json
from dataclasses import dataclass
from datetime import datetime, timezone

from fastapi import HTTPException

from app.config import settings

try:
    import redis
except ImportError:  # pragma: no cover
    redis = None


@dataclass
class UsageState:
    month: str
    total_cost_usd: float
    request_count: int


class CostGuard:
    def __init__(self, redis_url: str, monthly_budget_usd: float):
        self.monthly_budget_usd = monthly_budget_usd
        self._memory_usage: dict[str, UsageState] = {}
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

    def _current_month(self) -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m")

    def _estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens / 1000) * 0.00015 + (output_tokens / 1000) * 0.0006

    def _get_memory_state(self, subject: str) -> UsageState:
        state = self._memory_usage.get(subject)
        current_month = self._current_month()
        if not state or state.month != current_month:
            state = UsageState(month=current_month, total_cost_usd=0.0, request_count=0)
            self._memory_usage[subject] = state
        return state

    def _get_redis_state(self, subject: str) -> UsageState:
        assert self._redis is not None
        current_month = self._current_month()
        key = f"budget:{subject}:{current_month}"
        raw = self._redis.get(key)
        if not raw:
            return UsageState(month=current_month, total_cost_usd=0.0, request_count=0)
        data = json.loads(raw)
        return UsageState(
            month=data["month"],
            total_cost_usd=float(data["total_cost_usd"]),
            request_count=int(data["request_count"]),
        )

    def _save_redis_state(self, subject: str, state: UsageState) -> None:
        assert self._redis is not None
        key = f"budget:{subject}:{state.month}"
        self._redis.setex(
            key,
            35 * 24 * 3600,
            json.dumps(
                {
                    "month": state.month,
                    "total_cost_usd": round(state.total_cost_usd, 6),
                    "request_count": state.request_count,
                }
            ),
        )

    def record_usage(self, subject: str, input_tokens: int, output_tokens: int) -> UsageState:
        cost = self._estimate_cost(input_tokens, output_tokens)

        if self._redis:
            try:
                state = self._get_redis_state(subject)
                if state.total_cost_usd + cost > self.monthly_budget_usd:
                    raise HTTPException(
                        status_code=402,
                        detail=f"Monthly budget exhausted (${self.monthly_budget_usd}).",
                    )
                state.total_cost_usd += cost
                state.request_count += 1
                self._save_redis_state(subject, state)
                return state
            except HTTPException:
                raise
            except Exception:
                pass

        state = self._get_memory_state(subject)
        if state.total_cost_usd + cost > self.monthly_budget_usd:
            raise HTTPException(
                status_code=402,
                detail=f"Monthly budget exhausted (${self.monthly_budget_usd}).",
            )
        state.total_cost_usd += cost
        state.request_count += 1
        self._memory_usage[subject] = state
        return state

    def get_usage(self, subject: str) -> dict:
        if self._redis:
            try:
                state = self._get_redis_state(subject)
                return {
                    "month": state.month,
                    "total_cost_usd": round(state.total_cost_usd, 6),
                    "request_count": state.request_count,
                    "budget_limit_usd": self.monthly_budget_usd,
                }
            except Exception:
                pass

        state = self._get_memory_state(subject)
        return {
            "month": state.month,
            "total_cost_usd": round(state.total_cost_usd, 6),
            "request_count": state.request_count,
            "budget_limit_usd": self.monthly_budget_usd,
        }


cost_guard = CostGuard(settings.redis_url, settings.monthly_budget_usd)

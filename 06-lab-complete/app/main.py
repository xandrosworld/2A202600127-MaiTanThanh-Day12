"""Production-ready Day 12 agent combining security, reliability, and stateless state."""
import hashlib
import json
import logging
import signal
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from app.auth import verify_api_key
from app.config import settings
from app.cost_guard import cost_guard
from app.rate_limiter import rate_limiter
from app.session_store import session_store
from utils.mock_llm import ask as llm_ask

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(message)s",
)
logger = logging.getLogger(__name__)

START_TIME = time.time()
IS_READY = False
IN_FLIGHT = 0
REQUEST_COUNT = 0
ERROR_COUNT = 0
INSTANCE_ID = f"agent-{uuid.uuid4().hex[:8]}"


def log_event(level: int, event: str, **fields) -> None:
    payload = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "level": logging.getLevelName(level),
        "event": event,
        **fields,
    }
    logger.log(level, json.dumps(payload))


class AskRequest(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=100)
    question: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=128)


class AskResponse(BaseModel):
    user_id: str
    session_id: str
    answer: str
    model: str
    served_by: str
    storage: str
    timestamp: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    global IS_READY
    log_event(
        logging.INFO,
        "startup",
        app=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        instance_id=INSTANCE_ID,
    )
    time.sleep(0.1)
    IS_READY = True
    yield
    IS_READY = False
    log_event(logging.INFO, "shutdown", in_flight_requests=IN_FLIGHT)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs" if settings.environment != "production" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins or ["*"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key"],
)


@app.middleware("http")
async def request_middleware(request: Request, call_next):
    global IN_FLIGHT, REQUEST_COUNT, ERROR_COUNT
    start = time.time()
    REQUEST_COUNT += 1
    IN_FLIGHT += 1
    try:
        response: Response = await call_next(request)
    except Exception:
        ERROR_COUNT += 1
        IN_FLIGHT -= 1
        raise

    IN_FLIGHT -= 1
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Instance-Id"] = INSTANCE_ID
    if "server" in response.headers:
        del response.headers["server"]

    log_event(
        logging.INFO,
        "request",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        ms=round((time.time() - start) * 1000, 1),
    )
    return response


@app.get("/", tags=["Info"])
def root():
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "instance_id": INSTANCE_ID,
        "storage": session_store.storage_mode,
    }


@app.post("/ask", response_model=AskResponse, tags=["Agent"])
async def ask_agent(
    body: AskRequest,
    request: Request,
    _api_key: str = Depends(verify_api_key),
):
    if not IS_READY:
        raise HTTPException(status_code=503, detail="Agent not ready")

    rate_bucket = hashlib.sha256(body.user_id.encode("utf-8")).hexdigest()[:16]
    rate_info = rate_limiter.check(rate_bucket)
    session_id = body.session_id or session_store.create_session()
    session_store.append_message(session_id, "user", body.question)

    answer = llm_ask(body.question)
    session = session_store.append_message(session_id, "assistant", answer)

    input_tokens = max(len(body.question.split()) * 2, 1)
    output_tokens = max(len(answer.split()) * 2, 1)
    usage = cost_guard.record_usage(body.user_id, input_tokens, output_tokens)

    log_event(
        logging.INFO,
        "agent_call",
        user_id=body.user_id,
        session_id=session_id,
        question_length=len(body.question),
        history_size=len(session.get("history", [])),
        remaining_requests=rate_info["remaining"],
        monthly_cost_usd=round(usage.total_cost_usd, 6),
        client_ip=request.client.host if request.client else "unknown",
    )

    return AskResponse(
        user_id=body.user_id,
        session_id=session_id,
        answer=answer,
        model=settings.llm_model,
        served_by=INSTANCE_ID,
        storage=session_store.storage_mode,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@app.get("/sessions/{session_id}", tags=["Agent"])
def get_session(session_id: str, _api_key: str = Depends(verify_api_key)):
    session = session_store.load(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found or expired")
    return {
        "session_id": session_id,
        "messages": session.get("history", []),
        "message_count": len(session.get("history", [])),
        "storage": session_store.storage_mode,
    }


@app.delete("/sessions/{session_id}", tags=["Agent"])
def delete_session(session_id: str, _api_key: str = Depends(verify_api_key)):
    session_store.delete(session_id)
    return {"deleted": session_id}


@app.get("/usage/{user_id}", tags=["Operations"])
def get_usage(user_id: str, _api_key: str = Depends(verify_api_key)):
    return cost_guard.get_usage(user_id)


@app.get("/health", tags=["Operations"])
def health():
    return {
        "status": "ok",
        "version": settings.app_version,
        "environment": settings.environment,
        "instance_id": INSTANCE_ID,
        "uptime_seconds": round(time.time() - START_TIME, 1),
        "storage": {
            "sessions": session_store.storage_mode,
            "rate_limit": rate_limiter.storage_mode,
            "cost_guard": cost_guard.storage_mode,
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/ready", tags=["Operations"])
def ready():
    if not IS_READY:
        raise HTTPException(status_code=503, detail="Agent not ready")
    return {"ready": True, "instance_id": INSTANCE_ID, "in_flight_requests": IN_FLIGHT}


@app.get("/metrics", tags=["Operations"])
def metrics(_api_key: str = Depends(verify_api_key)):
    return {
        "uptime_seconds": round(time.time() - START_TIME, 1),
        "request_count": REQUEST_COUNT,
        "error_count": ERROR_COUNT,
        "in_flight_requests": IN_FLIGHT,
        "session_storage": session_store.storage_mode,
        "rate_limit_storage": rate_limiter.storage_mode,
        "cost_guard_storage": cost_guard.storage_mode,
        "monthly_budget_usd": settings.monthly_budget_usd,
    }


def _handle_signal(signum, _frame):
    log_event(logging.INFO, "signal", signum=signum)


signal.signal(signal.SIGTERM, _handle_signal)
signal.signal(signal.SIGINT, _handle_signal)


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        timeout_graceful_shutdown=30,
    )

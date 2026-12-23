"""FastAPI app for TrustDesk.

Endpoints:
  POST /chat                     — question → answer + sources + confidence
  GET  /health                   — liveness probe
  GET  /tickets                  — admin list (X-Admin-Key header)
  POST /tickets/{id}/resolve     — mark resolved (X-Admin-Key header)
"""

import os
import secrets
import time
from collections import defaultdict, deque

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.db import (
    create_ticket,
    init_db,
    list_tickets,
    log_audit,
    resolve_ticket,
)
from backend.schemas import ChatRequest, ChatResponse, TicketItem
from pipeline.answer import generate_answer
from pipeline.clean import mask_pii
from pipeline.retrieve import Retriever
from pipeline.trust import decide

# ---------- startup (module-level so tests import once) ----------

retriever = Retriever()
init_db()

ADMIN_KEY = os.environ.get("ADMIN_KEY", "changeme-set-in-env")

app = FastAPI(title="TrustDesk", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# ---------- rate limiting: simple per-IP token bucket ----------

RATE_LIMIT_PER_MINUTE = 30
_buckets: dict[str, deque] = defaultdict(deque)


def _check_rate_limit(ip: str) -> None:
    now = time.time()
    q = _buckets[ip]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= RATE_LIMIT_PER_MINUTE:
        raise HTTPException(
            status_code=429,
            detail="Too many requests — please wait a moment.",
        )
    q.append(now)


# ---------- admin auth: API key header for now ----------


def _require_admin(request: Request) -> None:
    key = request.headers.get("X-Admin-Key", "")
    if not secrets.compare_digest(key, ADMIN_KEY):
        raise HTTPException(status_code=401, detail="Unauthorized")


# ---------- safe errors: never leak stack traces ----------


@app.exception_handler(Exception)
async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error. Please try again later."},
    )


# ---------- routes ----------


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, request: Request) -> ChatResponse:
    ip = request.client.host if request.client else "unknown"
    _check_rate_limit(ip)

    t0 = time.perf_counter()
    question = mask_pii(req.question.strip())

    hits = retriever.search(question, k=4)
    decision = decide(hits)
    result = generate_answer(question, decision)

    ticket_id = None
    if result["ticket_raised"]:
        ticket_id = create_ticket(
            question=question,
            reason=result["confidence_reason"],
            confidence=result["confidence"],
        )

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    log_audit(
        question=question,
        answer=result["answer"],
        confidence=result["confidence"],
        sources=result["sources"],
        ticket_id=ticket_id,
        blocked_action=result.get("blocked_action"),
        elapsed_ms=elapsed_ms,
    )

    return ChatResponse(
        answer=result["answer"],
        confidence=result["confidence"],
        confidence_reason=result["confidence_reason"],
        sources=result["sources"],
        ticket_raised=result["ticket_raised"],
        ticket_id=ticket_id,
        blocked_action=result.get("blocked_action"),
    )


@app.get("/tickets", response_model=list[TicketItem])
def get_tickets(request: Request, only_open: bool = False):
    _require_admin(request)
    return list_tickets(only_open=only_open)


@app.post("/tickets/{ticket_id}/resolve")
def resolve(ticket_id: int, request: Request) -> dict:
    _require_admin(request)
    if not resolve_ticket(ticket_id):
        raise HTTPException(
            status_code=404, detail="Ticket not found or already resolved"
        )
    return {"id": ticket_id, "resolved": True}

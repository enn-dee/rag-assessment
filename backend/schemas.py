"""Request and response shapes for the API."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)


class SourceItem(BaseModel):
    file: str
    section: str
    trust: str


class ChatResponse(BaseModel):
    answer: str
    confidence: str
    confidence_reason: str
    sources: list[SourceItem]
    ticket_raised: bool
    ticket_id: int | None = None
    blocked_action: str | None = None


class TicketItem(BaseModel):
    id: int
    question: str
    reason: str
    confidence: str
    created_at: str
    resolved: bool
    resolved_at: str | None

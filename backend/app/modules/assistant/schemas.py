from datetime import datetime
import uuid
from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    title: str = Field(default="GramSetu Saathi", max_length=200)
    language: str = Field(default="hi", pattern="^(en|hi|mr)$")


class ConversationResponse(BaseModel):
    id: uuid.UUID
    title: str
    language: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content: str
    detected_language: str | None
    intent: str | None
    citations: list[dict]
    provider_used: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatRequest(BaseModel):
    conversation_id: uuid.UUID | None = None
    message: str = Field(..., min_length=1, max_length=2000)
    preferred_language: str | None = Field(default=None, pattern="^(en|hi|mr)$")


class ChatResponse(BaseModel):
    conversation_id: uuid.UUID
    user_message: MessageResponse
    assistant_message: MessageResponse

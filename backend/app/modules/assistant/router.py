import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Conversation, FarmerProfile, Message
from app.modules.assistant.schemas import (
    ChatRequest,
    ChatResponse,
    ConversationCreate,
    ConversationResponse,
    MessageResponse,
)
from app.modules.assistant.service import generate_assistant_reply, stream_assistant_reply
from app.modules.authentication.dependencies import get_current_farmer

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.get("/conversations", response_model=list[ConversationResponse])
def list_conversations(
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    return (
        db.query(Conversation)
        .filter(Conversation.farmer_id == farmer.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


@router.post("/conversations", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationCreate,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    conv = Conversation(farmer_id=farmer.id, title=payload.title.strip(), language=payload.language)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageResponse])
def get_messages(
    conversation_id: uuid.UUID,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.farmer_id == farmer.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.created_at.asc())
        .all()
    )


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    if payload.conversation_id:
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == payload.conversation_id, Conversation.farmer_id == farmer.id)
            .first()
        )
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    else:
        conv = Conversation(
            farmer_id=farmer.id,
            title=payload.message[:60].strip(),
            language=payload.preferred_language or farmer.preferred_language,
        )
        db.add(conv)
        db.flush()

    prior_messages: list[dict] = []
    if payload.conversation_id:
        recent = (
            db.query(Message)
            .filter(Message.conversation_id == conv.id)
            .order_by(Message.created_at.desc())
            .limit(10)
            .all()
        )
        prior_messages = [{"role": m.role, "content": m.content} for m in reversed(recent)]

    reply_text, detected_lang, intent, citations, provider_used = generate_assistant_reply(
        db, farmer, payload.message, payload.preferred_language, history=prior_messages
    )

    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=payload.message.strip(),
        detected_language=detected_lang,
        intent=intent,
        citations=[],
    )
    asst_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=reply_text,
        detected_language=detected_lang,
        intent=intent,
        citations=citations,
        provider_used=provider_used,
    )
    db.add(user_msg)
    db.add(asst_msg)
    db.commit()
    db.refresh(user_msg)
    db.refresh(asst_msg)

    return ChatResponse(
        conversation_id=conv.id,
        user_message=MessageResponse.model_validate(user_msg),
        assistant_message=MessageResponse.model_validate(asst_msg),
    )


@router.post("/chat/stream")
def chat_stream(
    payload: ChatRequest,
    farmer: FarmerProfile = Depends(get_current_farmer),
    db: Session = Depends(get_db),
):
    prior_messages: list[dict] = []
    if payload.conversation_id:
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == payload.conversation_id, Conversation.farmer_id == farmer.id)
            .first()
        )
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
        recent = (
            db.query(Message)
            .filter(Message.conversation_id == conv.id)
            .order_by(Message.created_at.desc())
            .limit(6)
            .all()
        )
        prior_messages = [{"role": m.role, "content": m.content} for m in reversed(recent)]

    def event_stream():
        for chunk in stream_assistant_reply(
            db, farmer, payload.message, payload.preferred_language, history=prior_messages
        ):
            yield f"data: {json.dumps({'text': chunk}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")

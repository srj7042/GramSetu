from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.modules.language.provider import detect_language, get_voice_capability

router = APIRouter(prefix="/language", tags=["language"])


class DetectRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)


class DetectResponse(BaseModel):
    detected_language: str


class VoiceStatusResponse(BaseModel):
    bhashini_configured: bool
    browser_speech_fallback: bool
    text_only_fallback: bool
    active_provider: str
    message: str


@router.post("/detect", response_model=DetectResponse)
def detect_text_language(payload: DetectRequest):
    return DetectResponse(detected_language=detect_language(payload.text))


@router.get("/voice-status", response_model=VoiceStatusResponse)
def voice_status():
    cap = get_voice_capability()
    return VoiceStatusResponse(
        bhashini_configured=cap.bhashini_configured,
        browser_speech_fallback=cap.browser_speech_fallback,
        text_only_fallback=cap.text_only_fallback,
        active_provider=cap.active_provider,
        message=cap.message,
    )


@router.post("/transcribe")
def transcribe_audio():
    cap = get_voice_capability()
    if not cap.bhashini_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "bhashini_unavailable",
                "message": "Server-side BHASHINI transcription is not configured. Use browser speech or text input fallback.",
                "fallback": "browser_speech_or_text",
            },
        )
    # Placeholder for live BHASHINI Udyat ASR call when credentials are supplied
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="BHASHINI live inference endpoint requires runtime credentials verification.",
    )

from dataclasses import dataclass
import re

from app.core.config import get_settings


MARATHI_CUES = {"शेतकरी", "पीक", "योजना", "शेती", "पाणी", "आहे", "माझे", "तुमचे", "काय", "कसे"}
HINDI_CUES = {"किसान", "फसल", "योजना", "खेत", "पानी", "है", "मेरा", "आपका", "क्या", "कैसे"}


def detect_language(text: str) -> str:
    if not text or not text.strip():
        return "en"
    devanagari_chars = re.findall(r"[\u0900-\u097F]", text)
    if len(devanagari_chars) < 2:
        return "en"

    words = set(re.findall(r"[\u0900-\u097F]+", text))
    mr_score = len(words & MARATHI_CUES)
    hi_score = len(words & HINDI_CUES)
    if mr_score > hi_score:
        return "mr"
    return "hi"


@dataclass
class VoiceCapability:
    bhashini_configured: bool
    browser_speech_fallback: bool
    text_only_fallback: bool
    active_provider: str
    message: str


def get_voice_capability() -> VoiceCapability:
    settings = get_settings()
    if settings.BHASHINI_USER_ID and settings.BHASHINI_API_KEY and settings.BHASHINI_INFERENCE_API_KEY:
        return VoiceCapability(
            bhashini_configured=True,
            browser_speech_fallback=True,
            text_only_fallback=True,
            active_provider="bhashini",
            message="BHASHINI voice pipeline is configured.",
        )
    return VoiceCapability(
        bhashini_configured=False,
        browser_speech_fallback=True,
        text_only_fallback=True,
        active_provider="browser_speech_fallback",
        message="BHASHINI credentials are not configured. Using browser Web Speech API with text-only fallback.",
    )

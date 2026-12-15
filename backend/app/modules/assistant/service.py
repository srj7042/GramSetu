import re
import httpx
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models import EligibilityResult, Farm, FarmCrop, FarmerProfile, Scheme
from app.modules.knowledge.retrieval import retrieve_knowledge_chunks
from app.modules.language.provider import detect_language


GEMINI_MODEL = "gemini-2.5-flash"


def _synthesize_with_gemini(
    api_key: str,
    user_message: str,
    lang: str,
    context_blocks: list[str],
    state: str | None,
    crops: list[str],
) -> str | None:
    if not api_key or not context_blocks:
        return None
    lang_name = "Hindi" if lang == "hi" else "Marathi" if lang == "mr" else "English"
    system_instruction = (
        f"You are GramSetu Saathi, a helpful agricultural and government-scheme assistant for Indian farmers. "
        f"Respond clearly and concisely in {lang_name}. "
        f"Use ONLY the verified context provided below. Do not invent schemes, eligibility rules, benefits, "
        f"or pesticide/chemical dosages. Always recommend consulting the nearest Krishi Vigyan Kendra (KVK) "
        f"for field-level treatment decisions."
    )
    non_pii_context = f"Region/State: {state or 'India'}\nRegistered crops: {', '.join(crops) if crops else 'Unspecified'}\n\nVerified Sources:\n" + "\n".join(context_blocks)
    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": [
            {
                "role": "user",
                "parts": [{"text": f"{non_pii_context}\n\nFarmer question: {user_message}"}],
            }
        ],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 500},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    try:
        with httpx.Client(timeout=12.0) as client:
            resp = client.post(url, headers={"x-goog-api-key": api_key}, json=payload)
            if resp.status_code != 200:
                return None
            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                return None
            parts = candidates[0].get("content", {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts).strip()
            return text or None
    except httpx.HTTPError:
        return None


SCHEME_KEYWORDS = {
    "scheme", "yojana", "subsidy", "kisan", "pm-kisan", "pmfby", "insurance", "loan", "benefit", "eligible",
    "योजना", "अनुदान", "सब्सिडी", "किसान", "बीमा", "पात्र", "फायदा", "लाभ", "पैसे",
}
CROP_KEYWORDS = {
    "crop", "disease", "rust", "blight", "blast", "leaf", "pest", "soil", "wheat", "rice", "onion", "cotton", "soybean",
    "फसल", "रोग", "कीट", "पत्ती", "गेहूं", "धान", "सोयाबीन", "कापूस", "पीक", "माती",
}
DOSAGE_KEYWORDS = {"dosage", "dose", "ml per liter", "spray quantity", "pesticide amount", "मात्रा", "कितना छिड़काव", "औषध प्रमाण"}
WEATHER_KEYWORDS = {"weather", "rain", "temperature", "forecast", "monsoon", "humidity", "मौसम", "बारिश", "तापमान", "हवामान", "पाऊस"}


def classify_intent(query: str) -> str:
    lower = query.lower()
    tokens = set(re.findall(r"[\w\u0900-\u097F-]+", lower))
    if tokens & WEATHER_KEYWORDS:
        return "weather_query"
    if tokens & SCHEME_KEYWORDS or any(k in lower for k in ("pm-kisan", "pm kisan", "pmfby", "yojana", "योजना")):
        return "scheme_query"
    if tokens & CROP_KEYWORDS or any(k in lower for k in ("disease", "rust", "blast", "रोग", "पीक")):
        return "crop_advice"
    return "general_help"


def generate_assistant_reply(
    db: Session,
    farmer: FarmerProfile,
    user_message: str,
    preferred_lang: str | None = None,
) -> tuple[str, str, str, list[dict], str]:
    detected_lang = detect_language(user_message)
    lang = preferred_lang or detected_lang or farmer.preferred_language or "en"
    intent = classify_intent(user_message)
    settings = get_settings()
    provider_used = settings.AI_PROVIDER if settings.AI_PROVIDER != "none" else "deterministic_rag_fallback"

    lower_msg = user_message.lower()
    if any(k in lower_msg for k in DOSAGE_KEYWORDS):
        reply = (
            "I cannot provide specific pesticide or chemical dosage recommendations. "
            "Please consult your nearest Krishi Vigyan Kendra (KVK) or state agriculture officer "
            "for verified crop- and region-specific dosage guidance."
        )
        return reply, detected_lang, intent, [], provider_used

    if intent == "weather_query":
        reply = (
            "लाइव मौसम सेवा अभी इस सिस्टम से जुड़ी नहीं है। सटीक जिला-वार मौसम पूर्वानुमान के लिए कृपया भारत मौसम विज्ञान विभाग (IMD Mausam: https://mausam.imd.gov.in/) या मेघदूत ऐप देखें।"
            if lang == "hi"
            else "थेट हवामान सेवा अद्याप या प्रणालीशी जोडलेली नाही. अचूक जिल्हावार हवामान अंदाजासाठी कृपया IMD Mausam (https://mausam.imd.gov.in/) किंवा मेघदूत अ‍ॅप पहा."
            if lang == "mr"
            else "Live weather data is currently unavailable (no weather API integration configured). Please check the India Meteorological Department portal (https://mausam.imd.gov.in/) for official district-level forecasts."
        )
        return (
            reply,
            detected_lang,
            intent,
            [{"type": "weather", "organization": "India Meteorological Department (IMD)", "title": "IMD Mausam Portal", "original_url": "https://mausam.imd.gov.in/"}],
            provider_used,
        )

    citations: list[dict] = []

    if intent == "scheme_query":
        schemes = (
            db.query(Scheme)
            .filter(Scheme.is_active.is_(True), Scheme.verification_status == "verified")
            .order_by(Scheme.code)
            .limit(5)
            .all()
        )
        elig_rows = (
            db.query(EligibilityResult)
            .filter(EligibilityResult.farmer_id == farmer.id)
            .all()
        )
        elig_by_scheme = {e.scheme_id: e for e in elig_rows}

        lines = []
        for s in schemes:
            if farmer.state and s.state and s.state.lower() != farmer.state.lower():
                continue
            title = s.title_translations.get(lang) or s.title_translations.get("en") or s.code
            benefit = s.benefit_summary_translations.get(lang) or s.benefit_summary_translations.get("en") or ""
            er = elig_by_scheme.get(s.id)
            status_txt = er.status if er else "run_match_to_check"
            lines.append(f"- {title}: {benefit} (Status: {status_txt}, Official: {s.official_url})")
            citations.append(
                {
                    "type": "scheme",
                    "title": title,
                    "organization": s.department,
                    "original_url": s.official_url,
                    "verification_date": s.verified_at.isoformat() if s.verified_at else None,
                }
            )

        if lines:
            if settings.GEMINI_API_KEY:
                gem = _synthesize_with_gemini(
                    settings.GEMINI_API_KEY, user_message, lang, lines, farmer.state, []
                )
                if gem:
                    return gem, detected_lang, intent, citations, f"gemini:{GEMINI_MODEL}"
            header = (
                "आपके प्रोफ़ाइल के आधार पर सत्यापित सरकारी योजनाएं:"
                if lang == "hi"
                else "तुमच्या प्रोफाइलनुसार सत्यापित सरकारी योजना:"
                if lang == "mr"
                else "Verified government schemes relevant to your profile:"
            )
            reply = header + "\n" + "\n".join(lines)
        else:
            reply = "No verified schemes matched your current filters. Please check Yojana Mitra or update your state and landholding."
        return reply, detected_lang, intent, citations, provider_used

    # Agricultural RAG retrieval (crop_advice or general_help)
    farms = (
        db.query(Farm)
        .options(joinedload(Farm.farm_crops).joinedload(FarmCrop.crop))
        .filter(Farm.farmer_id == farmer.id)
        .all()
    )
    farmer_crops = [
        fc.crop.code for f in farms for fc in f.farm_crops if fc.is_active and fc.crop
    ]
    crop_filter = next((c for c in farmer_crops if c in lower_msg), None)

    chunks = retrieve_knowledge_chunks(
        db,
        user_message,
        language=detected_lang if detected_lang in ("en", "hi") else None,
        crop_tag=crop_filter,
        limit=3,
    )
    if not chunks:
        # Retry without language filter for cross-lingual knowledge retrieval
        chunks = retrieve_knowledge_chunks(db, user_message, crop_tag=crop_filter, limit=3)

    if not chunks:
        reply = (
            "I could not find a verified agricultural source matching your question in the knowledge base. "
            "Please avoid unverified chemical treatments and consult your local Krishi Vigyan Kendra (KVK)."
        )
        return reply, detected_lang, intent, [], provider_used

    excerpts = []
    for ch in chunks:
        excerpts.append(f"• {ch.content} [{ch.organization}, {ch.title}]")
        citations.append(
            {
                "type": "knowledge",
                "organization": ch.organization,
                "title": ch.title,
                "original_url": ch.original_url,
                "language": ch.language,
                "document_version": ch.document_version,
                "page_number": ch.page_number,
                "content_hash": ch.content_hash,
                "similarity": ch.similarity,
            }
        )

    if settings.GEMINI_API_KEY:
        gem = _synthesize_with_gemini(
            settings.GEMINI_API_KEY, user_message, lang, excerpts, farmer.state, farmer_crops
        )
        if gem:
            return gem, detected_lang, intent, citations, f"gemini:{GEMINI_MODEL}"

    disclaimer = (
        "\n\nनोट: सटीक उपचार हेतु स्थानीय कृषि विज्ञान केंद्र (KVK) से परामर्श लें।"
        if lang == "hi"
        else "\n\nटीप: अचूक उपचारासाठी जवळच्या कृषी विज्ञान केंद्राचा (KVK) सल्ला घ्या."
        if lang == "mr"
        else "\n\nNote: Retrieved from verified agricultural advisories (no external LLM synthesis configured). Consult your local KVK for field-level decisions."
    )
    reply = "\n".join(excerpts) + disclaimer
    return reply, detected_lang, intent, citations, provider_used

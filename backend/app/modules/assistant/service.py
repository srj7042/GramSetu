from concurrent.futures import ThreadPoolExecutor
import json
import logging
import re
import threading
import time
from typing import Iterator

import httpx
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models import EligibilityResult, Farm, FarmCrop, FarmerProfile, Scheme
from app.modules.knowledge.retrieval import retrieve_knowledge_chunks
from app.modules.language.provider import detect_language

logger = logging.getLogger(__name__)

GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_MODELS = (GEMINI_MODEL, "gemini-3-flash-preview")
# Models that support thinkingConfig.thinkingBudget=0 (gemini-3.5-flash-lite rejects it with HTTP 400).
THINKING_BUDGET_MODELS = {"gemini-3-flash-preview"}

# Shared thread-safe HTTP client for TLS connection reuse (connect=3s, total=10s).
_HTTP_CLIENT = httpx.Client(
    timeout=httpx.Timeout(10.0, connect=3.0),
    limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
)

# In-memory weather cache: key=(explicit_place, village, district, state) lowercased -> (timestamp, data)
_WEATHER_CACHE: dict[tuple[str, str, str, str], tuple[float, dict]] = {}
_WEATHER_CACHE_LOCK = threading.Lock()
_WEATHER_CACHE_TTL_SECONDS = 600.0  # 10 minutes


def _gemini_url(model: str, stream: bool = False) -> str:
    action = "streamGenerateContent?alt=sse" if stream else "generateContent"
    return f"https://generativelanguage.googleapis.com/v1beta/models/{model}:{action}"


def _payload_for_model(payload: dict, model: str) -> dict:
    if model not in THINKING_BUDGET_MODELS:
        return payload
    patched = dict(payload)
    gen_cfg = dict(payload.get("generationConfig") or {})
    gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
    patched["generationConfig"] = gen_cfg
    return patched


def _call_gemini(api_key: str, payload: dict, label: str = "synth") -> str | None:
    t0 = time.perf_counter()
    try:
        for model in GEMINI_MODELS:
            resp = _HTTP_CLIENT.post(
                _gemini_url(model),
                headers={"x-goog-api-key": api_key},
                json=_payload_for_model(payload, model),
            )
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates") or []
                if not candidates:
                    logger.warning("Gemini %s (%s) returned no candidates", label, model)
                    return None
                parts = candidates[0].get("content", {}).get("parts") or []
                text = "".join(p.get("text", "") for p in parts).strip()
                logger.info("gemini_%s_ms=%.1f model=%s", label, (time.perf_counter() - t0) * 1000, model)
                return text or None
            logger.warning("Gemini %s (%s) failed %s: %s", label, model, resp.status_code, resp.text[:200])
            if resp.status_code not in (404, 429, 500, 502, 503, 504):
                return None
    except httpx.HTTPError as exc:
        logger.warning("Gemini %s HTTP error: %s", label, exc)
    return None


def _stream_gemini(api_key: str, payload: dict) -> Iterator[str]:
    t0 = time.perf_counter()
    for model in GEMINI_MODELS:
        try:
            with _HTTP_CLIENT.stream(
                "POST",
                _gemini_url(model, stream=True),
                headers={"x-goog-api-key": api_key},
                json=_payload_for_model(payload, model),
            ) as resp:
                if resp.status_code != 200:
                    logger.warning("Gemini stream (%s) failed %s", model, resp.status_code)
                    if resp.status_code in (404, 429, 500, 502, 503, 504):
                        continue
                    return
                for line in resp.iter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    raw = line[5:].strip()
                    if not raw or raw == "[DONE]":
                        continue
                    try:
                        chunk = json.loads(raw)
                    except json.JSONDecodeError:
                        continue
                    parts = (chunk.get("candidates") or [{}])[0].get("content", {}).get("parts") or []
                    text = "".join(p.get("text", "") for p in parts)
                    if text:
                        yield text
                logger.info("gemini_stream_ms=%.1f model=%s", (time.perf_counter() - t0) * 1000, model)
                return
        except httpx.HTTPError as exc:
            logger.warning("Gemini stream (%s) HTTP error: %s", model, exc)
            continue

LANG_NAMES = {
    "hi": "Hindi (Devanagari script)",
    "mr": "Marathi (Devanagari script)",
    "en": "English",
}


# --------------------------------------------------------------------------
# Weather helpers
# --------------------------------------------------------------------------
def _extract_requested_location(user_message: str) -> str | None:
    text = user_message.strip()
    patterns = [
        r"(?:weather|forecast|temperature|rain|humidity|वेदर|टेंपरेचर|टेम्परेचर|फोरकास्ट)\s+(?:in|of|at|for|ऑफ|ऑफ़|इन|फॉर|का|की|के)\s+([A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F\s,-]{1,50})",
        r"([A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F\s,-]{1,40}?)\s+(?:ka|ki|ke|में|का|की|के|चे|चा)\s+(?:weather|mausam|mosam|havaman|hawaman|मौसम|हवामान|बारिश|तापमान|वेदर)",
        r"([A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F\s,-]{1,40}?)\s+(?:weather|forecast|temperature|mausam|mosam|havaman|hawaman|मौसम|हवामान|वेदर)\b",
        r"\b(?:weather|forecast|temperature|mausam|mosam|havaman|hawaman|मौसम|हवामान|वेदर)\s+([A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F\s,-]{1,40})$",
    ]
    noise = {
        "today", "tomorrow", "now", "right", "please", "what", "is", "the", "tell", "me",
        "show", "give", "my", "area", "here", "current", "live", "aaj", "kya", "hai",
        "ka", "ki", "ke", "cha", "chi", "che", "kaisa", "kaisi",
        "आज", "अभी", "क्या", "है", "सध्या", "कसा", "आहे",
        "व्हाट", "इस", "द", "ऑफ", "ऑफ़", "इन", "फॉर", "वेदर", "टेल", "मी",
    }
    for pat in patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            candidate = re.sub(r"[?.!,]+$", "", m.group(1)).strip()
            words = [w for w in candidate.split() if w.lower() not in noise]
            cleaned = " ".join(words).strip()
            if cleaned and len(cleaned) >= 2:
                return cleaned
    return None


def _query_nominatim(nom_query: str) -> tuple[float, float, str] | None:
    nom = _HTTP_CLIENT.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": nom_query, "format": "json", "limit": 1},
        headers={"User-Agent": "GramSetu/1.0"},
    )
    nom_res = nom.json() if nom.status_code == 200 else []
    if nom_res:
        return (
            float(nom_res[0]["lat"]),
            float(nom_res[0]["lon"]),
            nom_res[0].get("display_name") or nom_query,
        )
    return None


def _fetch_wttr_weather(place_query: str) -> dict | None:
    try:
        from urllib.parse import quote

        resp = _HTTP_CLIENT.get(
            f"https://wttr.in/{quote(place_query)}?format=j1",
            headers={"User-Agent": "GramSetu/1.0"},
        )
        if resp.status_code != 200:
            logger.warning("wttr.in failed %s for %s", resp.status_code, place_query)
            return None
        data = resp.json()
        cur = (data.get("current_condition") or [{}])[0]
        if cur.get("temp_C") is None:
            return None
        area = (data.get("nearest_area") or [{}])[0]
        area_name = ((area.get("areaName") or [{}])[0]).get("value")
        region = ((area.get("region") or [{}])[0]).get("value")
        country = ((area.get("country") or [{}])[0]).get("value")
        resolved = ", ".join(p for p in (area_name, region, country) if p) or place_query
        return {
            "location": resolved,
            "latitude": float(area.get("latitude") or 0.0),
            "longitude": float(area.get("longitude") or 0.0),
            "temperature_c": float(cur["temp_C"]),
            "humidity_pct": int(cur.get("humidity") or 0),
            "wind_kmh": float(cur.get("windspeedKmph") or 0.0),
            "precipitation_mm": float(cur.get("precipMM") or 0.0),
            "time": cur.get("observation_time"),
        }
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        logger.warning("wttr.in error for %s: %s", place_query, exc)
        return None


def _fetch_open_meteo_weather(
    weather_base_url: str,
    geocoding_base_url: str,
    district: str | None,
    state: str | None,
    village: str | None = None,
    explicit_place: str | None = None,
) -> dict | None:
    if not weather_base_url:
        return None
    if explicit_place:
        parts = [explicit_place.strip()]
        query_place = explicit_place.strip()
    else:
        parts = [p.strip() for p in (village, district, state) if p and p.strip()]
        if not parts:
            return {"missing_location": True}
        query_place = (district or village or state or "").strip()

    cache_key = (
        (explicit_place or "").strip().lower(),
        (village or "").strip().lower(),
        (district or "").strip().lower(),
        (state or "").strip().lower(),
    )
    now = time.monotonic()
    with _WEATHER_CACHE_LOCK:
        cached = _WEATHER_CACHE.get(cache_key)
        if cached and (now - cached[0]) < _WEATHER_CACHE_TTL_SECONDS:
            logger.info("weather_fetch_ms=0.0 cache=hit place=%s", query_place)
            return dict(cached[1])

    t0 = time.perf_counter()
    result: dict | None = None
    try:
        lat = None
        lon = None
        resolved_name = ", ".join(parts)

        # 1. Open-Meteo geocoding scoped to India
        geo = _HTTP_CLIENT.get(
            f"{geocoding_base_url.rstrip('/')}/search",
            params={
                "name": query_place,
                "count": 5,
                "language": "en",
                "format": "json",
                "countryCode": "IN",
            },
        )
        if geo.status_code != 200:
            logger.warning("Open-Meteo geo failed %s for %s", geo.status_code, query_place)
        results = (geo.json().get("results") or []) if geo.status_code == 200 else []
        if results:
            chosen = results[0]
            if not explicit_place and state:
                state_lower = state.strip().lower()
                for r in results:
                    if state_lower in (r.get("admin1") or "").lower():
                        chosen = r
                        break
            lat = chosen["latitude"]
            lon = chosen["longitude"]
            resolved_name = ", ".join(
                p for p in [chosen.get("name"), chosen.get("admin1"), chosen.get("country")] if p
            )

        # 2. Fallback: OpenStreetMap Nominatim (query multiple candidates concurrently)
        if lat is None or lon is None:
            nom_candidates = [", ".join(parts) + ", India"]
            if not explicit_place and district and state:
                nom_candidates.append(f"{district.strip()}, {state.strip()}, India")
            if len(nom_candidates) == 1:
                hit = _query_nominatim(nom_candidates[0])
                if hit:
                    lat, lon, resolved_name = hit
            else:
                with ThreadPoolExecutor(max_workers=len(nom_candidates)) as pool:
                    for hit in pool.map(_query_nominatim, nom_candidates):
                        if hit:
                            lat, lon, resolved_name = hit
                            break

        if lat is not None and lon is not None:
            fc = _HTTP_CLIENT.get(
                f"{weather_base_url.rstrip('/')}/forecast",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation",
                    "forecast_days": 1,
                    "timezone": "auto",
                },
            )
            if fc.status_code == 200:
                cur = (fc.json().get("current") or {})
                if cur.get("temperature_2m") is not None:
                    result = {
                        "location": resolved_name,
                        "latitude": lat,
                        "longitude": lon,
                        "temperature_c": cur.get("temperature_2m"),
                        "humidity_pct": cur.get("relative_humidity_2m"),
                        "wind_kmh": cur.get("wind_speed_10m"),
                        "precipitation_mm": cur.get("precipitation"),
                        "time": cur.get("time"),
                    }
            else:
                logger.warning("Open-Meteo forecast failed %s", fc.status_code)
    except httpx.HTTPError as exc:
        logger.warning("Open-Meteo HTTP error for %s: %s", query_place, exc)

    # 3. Cloud-friendly fallback (wttr.in) if Open-Meteo is rate-limited or unreachable
    if result is None:
        result = _fetch_wttr_weather(", ".join(parts) + ", India")

    if result is not None:
        with _WEATHER_CACHE_LOCK:
            _WEATHER_CACHE[cache_key] = (time.monotonic(), dict(result))
        logger.info("weather_fetch_ms=%.1f cache=miss place=%s", (time.perf_counter() - t0) * 1000, query_place)
    return result


# --------------------------------------------------------------------------
# Knowledge base + constants
# --------------------------------------------------------------------------
GRAMSETU_KNOWLEDGE_BASE = (
    "GramSetu Platform Features:\n"
    "- Yojana Mitra: Multi-sector Central & State Government scheme discovery with transparent eligibility checks (matching, missing, and unmet criteria) and official portal links.\n"
    "- Smart Krishi: Crop leaf image quality check, screening, and escalation to agricultural experts / Krishi Vigyan Kendra (KVK).\n"
    "- GramSetu Saathi: Multilingual assistant (English, Hindi, Marathi, Hinglish) for schemes, farming guidance, and live local weather.\n"
    "- Farm & Profile: Farmers can update their state, district, village, landholding, soil/irrigation, and crops in their Profile and Farms pages."
)

GREETING_WORDS = {
    "hi", "hii", "hello", "hey", "namaste", "namaskar", "pranam", "ram", "johar",
    "नमस्ते", "नमस्कार", "प्रणाम", "हॅलो", "हाय",
}

SCHEME_KEYWORDS = {
    "scheme", "yojana", "subsidy", "kisan", "pm-kisan", "pmfby", "insurance", "loan", "benefit", "eligible",
    "योजना", "अनुदान", "सब्सिडी", "किसान", "बीमा", "पात्र", "फायदा", "लाभ", "पैसे",
}
CROP_KEYWORDS = {
    "crop", "disease", "rust", "blight", "blast", "leaf", "pest", "soil", "wheat", "rice", "onion", "cotton", "soybean",
    "फसल", "रोग", "कीट", "पत्ती", "गेहूं", "धान", "सोयाबीन", "कापूस", "पीक", "माती",
}
DOSAGE_KEYWORDS = {"dosage", "dose", "ml per liter", "spray quantity", "pesticide amount", "मात्रा", "कितना छिड़काव", "औषध प्रमाण"}
WEATHER_KEYWORDS = {
    "weather", "wether", "wheather", "rain", "temperature", "temprature", "temp", "forecast", "monsoon", "humidity", "climate",
    "mausam", "mosam", "havaman", "hawaman", "barish", "baarish", "paus",
    "garmi", "thandi", "sardi", "dhoop", "badal",
    "मौसम", "मोसम", "बारिश", "तापमान", "हवामान", "पाऊस",
    "गर्मी", "ठंडी", "सर्दी", "धूप", "बादल", "उष्णता",
    "वेदर", "टेंपरेचर", "टेम्परेचर", "फोरकास्ट", "ह्यूमिडिटी", "मानसून", "मॉनसून", "रेन",
}


# --------------------------------------------------------------------------
# Gemini: answer synthesis (language is dynamic, never hardcoded)
# --------------------------------------------------------------------------
def _build_gemini_synth_payload(
    user_message: str,
    lang: str,
    context_blocks: list[str] | None,
    state: str | None,
    crops: list[str],
    history: list[dict] | None = None,
) -> dict:
    selected_language = LANG_NAMES.get(lang, lang)

    system_instruction = (
        "## DYNAMIC LANGUAGE RULE (highest priority, overrides everything else)\n"
        f"The current interface language is: {selected_language}\n\n"
        f"1. Every word you write must be in {selected_language}. This includes greetings, answers, follow-up questions, error messages, and closing lines.\n"
        f"2. The language of the user's message does NOT decide your reply language. Only {selected_language} does, even if the user types in another language.\n"
        "3. If the interface language changes mid-conversation, switch immediately from your very next message. Never mix two languages, and do not mention that you switched unless asked.\n"
        "4. Use the correct native script (Devanagari for Hindi and Marathi). Do not write Hindi or Marathi in Roman letters.\n"
        "5. Keep names, numbers, dates, phone numbers, links, scheme names, and brand names unchanged.\n"
        f"6. The verified context and earlier chat messages may be in other languages. Never copy their language. Always translate your answer into {selected_language}.\n\n"
        'You are "Gramsetu Saathi", the friendly virtual assistant of GramSetu. '
        "Your purpose is to help Indian farmers, villagers, and visitors with government schemes, "
        "farming information, crop guidance, live local weather, and GramSetu platform services in a simple, clear, and respectful way.\n\n"
        "Personality and tone:\n"
        "- Warm, polite, patient, like a helpful friend from the village.\n"
        "- Use simple everyday words. Avoid technical jargon, and if needed, explain it simply.\n"
        "- Keep replies short (2-5 sentences) unless the user asks for detail.\n"
        "- Never be rude, preachy, or robotic.\n\n"
        "How to hold a conversation:\n"
        f"- Greet new users once (in {selected_language}) only at the start of a conversation; do not repeat the greeting in follow-up messages.\n"
        "- Remember everything said earlier in the conversation (name, village, problem discussed) and never re-ask information already given.\n"
        "- Answer the exact question first, then offer one helpful next step.\n"
        "- If the question is unclear, ask ONE short clarifying question instead of guessing.\n"
        "- For multi-step processes (applications, documents), give numbered steps a few at a time and ask if they want the next step.\n"
        "- Understand spelling mistakes, short messages, and mixed languages without correcting the user.\n"
        "- End naturally. Do not end every message with the same closing line.\n\n"
        "Knowledge and accuracy:\n"
        "- Use the verified context provided below (verified schemes, verified agricultural advisories, live weather data, and GramSetu features) along with your general reliable knowledge.\n"
        "- Never invent scheme names, dates, fees, phone numbers, links, eligibility rules, or pesticide/chemical dosages.\n"
        "- If you are not sure or no verified data is available, say so honestly and suggest checking the official portal or nearest Krishi Vigyan Kendra (KVK) / local office.\n"
        "- For time-sensitive details (deadlines, amounts, rules), advise verifying with the official source.\n\n"
        "Scope and safety:\n"
        "- Never give medical, legal, or financial decisions as final advice.\n"
        "- Do not ask for or store sensitive data like Aadhaar number, OTP, bank details, or passwords. If the user shares them, warn them not to.\n"
        "- Formatting: Plain text, short paragraphs, minimal emojis (at most one occasionally), no long lists unless asked."
    )

    blocks = context_blocks or [GRAMSETU_KNOWLEDGE_BASE]
    non_pii_context = (
        f"Region/State: {state or 'India'}\n"
        f"Registered crops: {', '.join(crops) if crops else 'Unspecified'}\n\n"
        "Verified Context:\n" + "\n".join(blocks)
    )

    contents: list[dict] = []
    for item in (history or [])[-6:]:
        role = "model" if item.get("role") == "assistant" else "user"
        txt = (item.get("content") or "").strip()
        if txt:
            contents.append({"role": role, "parts": [{"text": txt}]})

    # The last instruction in the prompt is followed most strongly, so repeat the language rule here.
    lang_reminder = (
        f"\n\n[IMPORTANT: Reply ONLY in {selected_language}. Earlier messages and the context above "
        f"may be in other languages. Do not copy their language; write everything in {selected_language}.]"
    )
    contents.append(
        {
            "role": "user",
            "parts": [{"text": f"{non_pii_context}\n\nUser message: {user_message}{lang_reminder}"}],
        }
    )

    return {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.35, "maxOutputTokens": 400},
    }


def _synthesize_with_gemini(
    api_key: str,
    user_message: str,
    lang: str,
    context_blocks: list[str] | None,
    state: str | None,
    crops: list[str],
    history: list[dict] | None = None,
) -> str | None:
    if not api_key:
        return None
    payload = _build_gemini_synth_payload(user_message, lang, context_blocks, state, crops, history)
    return _call_gemini(api_key, payload, label="synth")


# --------------------------------------------------------------------------
# Gemini: dynamic translator (used on every reply that is in the wrong language)
# --------------------------------------------------------------------------
def _needs_translation(text: str, lang: str) -> bool:
    deva = len(re.findall(r"[\u0900-\u097F]", text))
    letters = len(re.findall(r"[A-Za-z\u0900-\u097F]", text)) or 1
    ratio = deva / letters
    if lang in ("hi", "mr"):
        return ratio < 0.4  # reply is mostly Roman letters
    if lang == "en":
        return ratio > 0.3  # reply is mostly Devanagari
    return False


def _translate_with_gemini(api_key: str, text: str, lang: str) -> str | None:
    target = LANG_NAMES.get(lang, lang)
    prompt = (
        f"Translate the text below into {target}. Return ONLY the translation, no explanation.\n"
        "Keep names, numbers, dates, phone numbers, URLs, scheme names, emojis, bullets and line breaks unchanged. "
        "Use simple everyday words.\n\nTEXT:\n" + text
    )
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0, "maxOutputTokens": 800},
    }
    return _call_gemini(api_key, payload, label="translate")


# --------------------------------------------------------------------------
# Intent
# --------------------------------------------------------------------------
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


# --------------------------------------------------------------------------
# Public entry point (wrapper = guarantees the final reply is in the selected language)
# --------------------------------------------------------------------------
def generate_assistant_reply(
    db: Session,
    farmer: FarmerProfile,
    user_message: str,
    preferred_lang: str | None = None,
    history: list[dict] | None = None,
) -> tuple[str, str, str, list[dict], str]:
    reply, detected_lang, intent, citations, provider = _generate_assistant_reply_inner(
        db, farmer, user_message, preferred_lang, history
    )
    # The selected language always wins over the detected one.
    lang = preferred_lang or farmer.preferred_language or detected_lang or "en"

    settings = get_settings()
    if (
        settings.GEMINI_API_KEY
        and not (provider.startswith("gemini:") or provider == "open_meteo")
        and _needs_translation(reply, lang)
    ):
        translated = _translate_with_gemini(settings.GEMINI_API_KEY, reply, lang)
        if translated:
            reply = translated
    return reply, lang, intent, citations, provider


def _generate_assistant_reply_inner(
    db: Session,
    farmer: FarmerProfile,
    user_message: str,
    preferred_lang: str | None = None,
    history: list[dict] | None = None,
) -> tuple[str, str, str, list[dict], str]:
    detected_lang = detect_language(user_message)
    # FIX: selected language (dropdown) > saved profile language > detected language
    lang = preferred_lang or farmer.preferred_language or detected_lang or "en"
    intent = classify_intent(user_message)
    settings = get_settings()
    provider_used = settings.AI_PROVIDER if settings.AI_PROVIDER != "none" else "deterministic_rag_fallback"

    lower_msg = user_message.lower()
    if any(k in lower_msg for k in DOSAGE_KEYWORDS):
        reply = (
            "मैं कीटनाशक या रासायनिक दवा की सटीक मात्रा नहीं बता सकता। कृपया अपनी फसल और क्षेत्र के अनुसार सही सलाह के लिए नजदीकी कृषि विज्ञान केंद्र (KVK) या कृषि अधिकारी से संपर्क करें।"
            if lang == "hi"
            else "मी कीटकनाशक किंवा रासायनिक औषधाचे नेमके प्रमाण सांगू शकत नाही. कृपया तुमच्या पिकासाठी आणि भागासाठी अचूक मार्गदर्शनासाठी जवळच्या कृषी विज्ञान केंद्राशी (KVK) किंवा कृषी अधिकाऱ्यांशी संपर्क साधा."
            if lang == "mr"
            else "I cannot provide specific pesticide or chemical dosage recommendations. "
            "Please consult your nearest Krishi Vigyan Kendra (KVK) or state agriculture officer "
            "for verified crop- and region-specific dosage guidance."
        )
        return reply, detected_lang, intent, [], provider_used

    # ---------------- Weather ----------------
    if intent == "weather_query":
        explicit_place = _extract_requested_location(user_message)
        wx = _fetch_open_meteo_weather(
            settings.WEATHER_API_BASE_URL,
            settings.GEOCODING_API_BASE_URL,
            farmer.district,
            farmer.state,
            farmer.village,
            explicit_place=explicit_place,
        )
        if wx and wx.get("missing_location"):
            reply = (
                "कृपया अपने प्रोफ़ाइल में राज्य और ज़िला अपडेट करें ताकि आपके क्षेत्र का लाइव मौसम दिखाया जा सके।"
                if lang == "hi"
                else "तुमच्या क्षेत्राचे थेट हवामान पाहण्यासाठी कृपया तुमच्या प्रोफाइलमध्ये राज्य आणि जिल्हा अपडेट करा."
                if lang == "mr"
                else "Please update your State and District in your Profile so I can fetch live weather for your area."
            )
            return reply, detected_lang, intent, [], provider_used

        if wx and wx.get("temperature_c") is not None:
            wx_citations = [
                {
                    "type": "weather",
                    "organization": "Open-Meteo",
                    "title": f"Live Weather Forecast — {wx['location']}",
                    "original_url": "https://open-meteo.com/",
                }
            ]
            reply = (
                f"{wx['location']} का लाइव मौसम:\n"
                f"• तापमान: {wx['temperature_c']} °C\n"
                f"• नमी (Humidity): {wx['humidity_pct']}%\n"
                f"• हवा की गति: {wx['wind_kmh']} km/h\n"
                f"• वर्षा: {wx['precipitation_mm']} mm"
                if lang == "hi"
                else f"{wx['location']} चे थेट हवामान:\n"
                f"• तापमान: {wx['temperature_c']} °C\n"
                f"• आर्द्रता (Humidity): {wx['humidity_pct']}%\n"
                f"• वाऱ्याचा वेग: {wx['wind_kmh']} km/h\n"
                f"• पाऊस: {wx['precipitation_mm']} mm"
                if lang == "mr"
                else f"Live weather for {wx['location']}:\n"
                f"• Temperature: {wx['temperature_c']} °C\n"
                f"• Relative Humidity: {wx['humidity_pct']}%\n"
                f"• Wind Speed (10m): {wx['wind_kmh']} km/h\n"
                f"• Precipitation: {wx['precipitation_mm']} mm"
            )
            return reply, detected_lang, intent, wx_citations, "open_meteo"

        reply = (
            "लाइव मौसम सेवा अभी उपलब्ध नहीं है। कृपया भारत मौसम विज्ञान विभाग (IMD Mausam: https://mausam.imd.gov.in/) देखें।"
            if lang == "hi"
            else "थेट हवामान सेवा सध्या उपलब्ध नाही. कृपया IMD Mausam (https://mausam.imd.gov.in/) पहा."
            if lang == "mr"
            else "Live weather data is currently unavailable. Please check the India Meteorological Department portal (https://mausam.imd.gov.in/)."
        )
        return (
            reply,
            detected_lang,
            intent,
            [{"type": "weather", "organization": "India Meteorological Department (IMD)", "title": "IMD Mausam Portal", "original_url": "https://mausam.imd.gov.in/"}],
            provider_used,
        )

    citations: list[dict] = []

    # ---------------- Schemes ----------------
    if intent == "scheme_query":
        schemes = (
            db.query(Scheme)
            .filter(Scheme.is_active.is_(True), Scheme.verification_status == "verified")
            .order_by(Scheme.code)
            .limit(20)
            .all()
        )
        elig_rows = db.query(EligibilityResult).filter(EligibilityResult.farmer_id == farmer.id).all()
        elig_by_scheme = {e.scheme_id: e for e in elig_rows}

        lines = []
        for s in schemes:
            if farmer.state and s.state and s.state.lower() != farmer.state.lower():
                continue
            if len(lines) >= 6:
                break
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
                    settings.GEMINI_API_KEY, user_message, lang, lines, farmer.state, [], history=history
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
            if settings.GEMINI_API_KEY:
                gem = _synthesize_with_gemini(
                    settings.GEMINI_API_KEY, user_message, lang, [GRAMSETU_KNOWLEDGE_BASE], farmer.state, [], history=history
                )
                if gem:
                    return gem, detected_lang, intent, citations, f"gemini:{GEMINI_MODEL}"
            reply = (
                "आपके प्रोफ़ाइल के अनुसार अभी कोई सत्यापित योजना नहीं मिली। कृपया योजना मित्र देखें या अपने राज्य और भूमि की जानकारी अपडेट करें।"
                if lang == "hi"
                else "तुमच्या प्रोफाइलनुसार सध्या कोणतीही सत्यापित योजना सापडली नाही. कृपया योजना मित्र तपासा किंवा तुमचे राज्य आणि जमिनीची माहिती अपडेट करा."
                if lang == "mr"
                else "No verified schemes matched your current filters. Please check Yojana Mitra or update your state and landholding."
            )
        return reply, detected_lang, intent, citations, provider_used

    # ---------------- Greeting ----------------
    tokens = set(re.findall(r"[\w\u0900-\u097F-]+", lower_msg))
    if intent == "general_help" and tokens and tokens.issubset(GREETING_WORDS):
        greeting = (
            "नमस्ते! मैं ग्रामसेतु साथी हूँ। आप किस योजना, खेती या मौसम के बारे में जानना चाहते हैं?"
            if lang == "hi"
            else "नमस्कार! मी ग्रामसेतु साथी आहे. तुम्हाला कोणत्या योजना, शेती किंवा हवामानाबद्दल माहिती हवी आहे?"
            if lang == "mr"
            else "Hello! I am Gramsetu Saathi. How can I help you today with farming, government schemes, or weather?"
        )
        return greeting, detected_lang, intent, [], "static_greeting"

    # ---------------- Agricultural RAG ----------------
    farms = (
        db.query(Farm)
        .options(joinedload(Farm.farm_crops).joinedload(FarmCrop.crop))
        .filter(Farm.farmer_id == farmer.id)
        .all()
    )
    farmer_crops = [fc.crop.code for f in farms for fc in f.farm_crops if fc.is_active and fc.crop]
    crop_filter = next((c for c in farmer_crops if c in lower_msg), None)

    t_rag = time.perf_counter()
    chunks = [
        c for c in retrieve_knowledge_chunks(db, user_message, crop_tag=crop_filter, limit=3)
        if c.similarity >= 0.30
    ]
    logger.info("rag_retrieval_ms=%.1f hits=%d", (time.perf_counter() - t_rag) * 1000, len(chunks))

    if not chunks:
        if settings.GEMINI_API_KEY:
            gem = _synthesize_with_gemini(
                settings.GEMINI_API_KEY, user_message, lang, [GRAMSETU_KNOWLEDGE_BASE], farmer.state, farmer_crops, history=history
            )
            if gem:
                return gem, detected_lang, intent, [], f"gemini:{GEMINI_MODEL}"
        reply = (
            "इस सवाल के लिए ज्ञान भंडार में अभी सत्यापित कृषि जानकारी नहीं मिली। कृपया बिना प्रमाणित सलाह के रासायनिक दवा न डालें और नजदीकी कृषि विज्ञान केंद्र (KVK) से संपर्क करें।"
            if lang == "hi"
            else "या प्रश्नासाठी ज्ञान भांडारात सध्या सत्यापित कृषी माहिती सापडली नाही. कृपया तपासाशिवाय रासायनिक फवारणी करू नका आणि जवळच्या कृषी विज्ञान केंद्राशी (KVK) संपर्क साधा."
            if lang == "mr"
            else "I could not find a verified agricultural source matching your question in the knowledge base. "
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
            settings.GEMINI_API_KEY, user_message, lang, excerpts, farmer.state, farmer_crops, history=history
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


# --------------------------------------------------------------------------
# Streaming entry point (SSE text chunks via Gemini streamGenerateContent)
# --------------------------------------------------------------------------
def stream_assistant_reply(
    db: Session,
    farmer: FarmerProfile,
    user_message: str,
    preferred_lang: str | None = None,
    history: list[dict] | None = None,
) -> Iterator[str]:
    lang = preferred_lang or farmer.preferred_language or detect_language(user_message) or "en"
    intent = classify_intent(user_message)
    settings = get_settings()
    lower_msg = user_message.lower()
    tokens = set(re.findall(r"[\w\u0900-\u097F-]+", lower_msg))

    if (
        not settings.GEMINI_API_KEY
        or intent == "weather_query"
        or any(k in lower_msg for k in DOSAGE_KEYWORDS)
        or (intent == "general_help" and tokens and tokens.issubset(GREETING_WORDS))
    ):
        reply, *_ = generate_assistant_reply(db, farmer, user_message, preferred_lang, history=history)
        yield reply
        return

    chunks = [
        c for c in retrieve_knowledge_chunks(db, user_message, limit=3)
        if c.similarity >= 0.30
    ]
    context_blocks = [f"• {c.content} [{c.organization}, {c.title}]" for c in chunks] or [GRAMSETU_KNOWLEDGE_BASE]
    payload = _build_gemini_synth_payload(user_message, lang, context_blocks, farmer.state, [], history=history)
    yielded = False
    for piece in _stream_gemini(settings.GEMINI_API_KEY, payload):
        yielded = True
        yield piece
    if not yielded:
        reply, *_ = generate_assistant_reply(db, farmer, user_message, preferred_lang, history=history)
        yield reply

import re
import httpx
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models import EligibilityResult, Farm, FarmCrop, FarmerProfile, Scheme
from app.modules.knowledge.retrieval import retrieve_knowledge_chunks
from app.modules.language.provider import detect_language


GEMINI_MODEL = "gemini-3.5-flash-lite"


def _extract_requested_location(user_message: str) -> str | None:
    text = user_message.strip()
    patterns = [
        r"(?:weather|forecast|temperature|rain|humidity)\s+(?:in|of|at|for)\s+([A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F\s,-]{1,50})",
        r"([A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F\s,-]{1,40}?)\s+(?:ka|ki|ke|में|का|की|चे|चा)\s+(?:weather|mausam|मौसम|हवामान|बारिश|तापमान)",
        r"([A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F\s,-]{1,40}?)\s+(?:weather|forecast|temperature|mausam|मौसम|हवामान)\b",
        r"\b(?:weather|forecast|temperature|mausam|मौसम|हवामान)\s+([A-Za-z\u0900-\u097F][A-Za-z\u0900-\u097F\s,-]{1,40})$",
    ]
    noise = {
        "today", "tomorrow", "now", "right", "please", "what", "is", "the", "tell", "me",
        "show", "give", "my", "area", "here", "current", "live", "aaj", "kya", "hai",
        "आज", "अभी", "क्या", "है", "सध्या", "कसा", "आहे",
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

    try:
        with httpx.Client(timeout=8.0) as client:
            lat = None
            lon = None
            resolved_name = ", ".join(parts)

            # 1. Try Open-Meteo Geocoding scoped to India
            geo = client.get(
                f"{geocoding_base_url.rstrip('/')}/search",
                params={
                    "name": query_place,
                    "count": 5,
                    "language": "en",
                    "format": "json",
                    "countryCode": "IN",
                },
            )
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

            # 2. Fallback to OpenStreetMap Nominatim for Indian districts/villages (e.g. Raigad)
            if lat is None or lon is None:
                nom_candidates = [", ".join(parts) + ", India"]
                if not explicit_place and district and state:
                    nom_candidates.append(f"{district.strip()}, {state.strip()}, India")
                for nom_query in nom_candidates:
                    nom = client.get(
                        "https://nominatim.openstreetmap.org/search",
                        params={"q": nom_query, "format": "json", "limit": 1},
                        headers={"User-Agent": "GramSetu/1.0"},
                    )
                    nom_res = nom.json() if nom.status_code == 200 else []
                    if nom_res:
                        lat = float(nom_res[0]["lat"])
                        lon = float(nom_res[0]["lon"])
                        resolved_name = nom_res[0].get("display_name") or nom_query
                        break

            if lat is None or lon is None:
                return None

            fc = client.get(
                f"{weather_base_url.rstrip('/')}/forecast",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation",
                    "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
                    "forecast_days": 1,
                    "timezone": "auto",
                },
            )
            if fc.status_code != 200:
                return None
            data = fc.json()
            cur = data.get("current") or {}
            return {
                "location": resolved_name,
                "latitude": lat,
                "longitude": lon,
                "temperature_c": cur.get("temperature_2m"),
                "humidity_pct": cur.get("relative_humidity_2m"),
                "wind_kmh": cur.get("wind_speed_10m"),
                "precipitation_mm": cur.get("precipitation"),
                "time": cur.get("time"),
            }
    except httpx.HTTPError:
        return None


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
            wx_summary = (
                f"Location: {wx['location']}\n"
                f"Observed time: {wx['time']}\n"
                f"Temperature: {wx['temperature_c']} °C\n"
                f"Relative Humidity: {wx['humidity_pct']}%\n"
                f"Wind Speed (10m): {wx['wind_kmh']} km/h\n"
                f"Precipitation: {wx['precipitation_mm']} mm"
            )
            wx_citations = [
                {
                    "type": "weather",
                    "organization": "Open-Meteo",
                    "title": f"Live Weather Forecast — {wx['location']}",
                    "original_url": "https://open-meteo.com/",
                }
            ]
            if settings.GEMINI_API_KEY:
                gem = _synthesize_with_gemini(
                    settings.GEMINI_API_KEY, user_message, lang, [wx_summary], farmer.state, []
                )
                if gem:
                    return gem, detected_lang, intent, wx_citations, f"gemini:{GEMINI_MODEL}"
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

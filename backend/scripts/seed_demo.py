"""Explicit demonstration seed script for GramSetu.

Populates:
- Language catalogue (en, hi, mr)
- Crop catalogue
- System settings
- Verified & lifecycle-test government schemes with rules and documents
- Verified agricultural knowledge documents & chunks with pgvector embeddings
- Clearly flagged demo farmer and demo admin accounts (is_demo=True)

Run:
    cd backend && .venv/bin/python -m scripts.seed_demo
"""
from datetime import date, datetime, timezone
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import get_session_factory
from app.core.security import hash_password
from app.models import (
    Crop,
    Farm,
    FarmCrop,
    FarmerProfile,
    KnowledgeChunk,
    KnowledgeDocument,
    LanguageCatalogue,
    Scheme,
    SchemeDocument,
    SchemeRule,
    SchemeVersion,
    SystemSetting,
    User,
)
from app.modules.knowledge.embeddings import compute_embedding


def seed() -> None:
    SessionLocal = get_session_factory()
    db = SessionLocal()
    now = datetime.now(timezone.utc)

    try:
        # 1. Language Catalogue
        languages = [
            {
                "code": "en",
                "name_english": "English",
                "name_native": "English",
                "script": "Latin",
                "speech_supported": True,
                "ui_strings": {
                    "tagline": "Your Farm. Your Benefits. Your Language.",
                    "welcome_title": "Welcome to GramSetu",
                    "continue_btn": "Continue",
                    "dashboard": "Dashboard",
                    "farms": "My Farms",
                    "schemes": "Yojana Mitra",
                    "crop_ai": "Smart Krishi",
                    "assistant": "GramSetu Saathi",
                    "profile": "Profile",
                    "offline_banner": "You are offline. Showing cached scheme records.",
                },
            },
            {
                "code": "hi",
                "name_english": "Hindi",
                "name_native": "हिन्दी",
                "script": "Devanagari",
                "speech_supported": True,
                "ui_strings": {
                    "tagline": "आपका खेत। आपके लाभ। आपकी भाषा।",
                    "welcome_title": "ग्रामसेतु में आपका स्वागत है",
                    "continue_btn": "आगे बढ़ें",
                    "dashboard": "डैशबोर्ड",
                    "farms": "मेरे खेत",
                    "schemes": "योजना मित्र",
                    "crop_ai": "स्मार्ट कृषि",
                    "assistant": "ग्रामसेतु साथी",
                    "profile": "प्रोफ़ाइल",
                    "offline_banner": "आप ऑफ़लाइन हैं। सहेजी गई योजना जानकारी दिखाई जा रही है।",
                },
            },
            {
                "code": "mr",
                "name_english": "Marathi",
                "name_native": "मराठी",
                "script": "Devanagari",
                "speech_supported": True,
                "ui_strings": {
                    "tagline": "तुमचे शेत. तुमचे फायदे. तुमची भाषा.",
                    "welcome_title": "ग्रामसेतूमध्ये आपले स्वागत आहे",
                    "continue_btn": "पुढे जा",
                    "dashboard": "डॅशबोर्ड",
                    "farms": "माझी शेते",
                    "schemes": "योजना मित्र",
                    "crop_ai": "स्मार्ट कृषी",
                    "assistant": "ग्रामसेतू साथी",
                    "profile": "प्रोफाइल",
                    "offline_banner": "तुम्ही ऑफलाइन आहात. जतन केलेल्या योजनांची माहिती दाखवत आहोत.",
                },
            },
        ]
        for lang_data in languages:
            existing = db.query(LanguageCatalogue).filter_by(code=lang_data["code"]).first()
            if not existing:
                db.add(LanguageCatalogue(**lang_data))

        # 2. Dynamic Crop Catalogue
        crops_data = [
            {"code": "wheat", "season": "rabi", "category": "cereal", "name_translations": {"en": "Wheat", "hi": "गेहूं", "mr": "गहू"}},
            {"code": "rice", "season": "kharif", "category": "cereal", "name_translations": {"en": "Rice (Paddy)", "hi": "धान (चावल)", "mr": "भात (तांदूळ)"}},
            {"code": "soybean", "season": "kharif", "category": "oilseed", "name_translations": {"en": "Soybean", "hi": "सोयाबीन", "mr": "सोयाबीन"}},
            {"code": "cotton", "season": "kharif", "category": "fiber", "name_translations": {"en": "Cotton", "hi": "कपास", "mr": "कापूस"}},
            {"code": "sugarcane", "season": "perennial", "category": "cash_crop", "name_translations": {"en": "Sugarcane", "hi": "गन्ना", "mr": "ऊस"}},
            {"code": "tomato", "season": "zaid", "category": "vegetable", "name_translations": {"en": "Tomato", "hi": "टमाटर", "mr": "टोमॅटो"}},
            {"code": "onion", "season": "rabi", "category": "vegetable", "name_translations": {"en": "Onion", "hi": "प्याज", "mr": "कांदा"}},
            {"code": "maize", "season": "kharif", "category": "cereal", "name_translations": {"en": "Maize", "hi": "मक्का", "mr": "मका"}},
        ]
        crop_map: dict[str, Crop] = {}
        for c in crops_data:
            existing = db.query(Crop).filter_by(code=c["code"]).first()
            if not existing:
                existing = Crop(**c)
                db.add(existing)
                db.flush()
            crop_map[c["code"]] = existing

        # 3. System Settings
        settings_data = [
            {"key": "max_upload_bytes", "value_json": {"value": 5242880}, "description": "Max crop image upload size in bytes (5 MB)"},
            {"key": "image_retention_days", "value_json": {"value": 90}, "description": "Retention period for uploaded crop diagnosis images"},
            {"key": "active_ai_provider", "value_json": {"value": "none"}, "description": "Configured LLM synthesis provider"},
            {"key": "bhashini_enabled", "value_json": {"value": False}, "description": "Whether BHASHINI credentials are active"},
        ]
        for s in settings_data:
            if not db.query(SystemSetting).filter_by(key=s["key"]).first():
                db.add(SystemSetting(**s))

        # 4. Schemes (Verified + 1 Expired + 1 Unverified for lifecycle accuracy)
        schemes_data = [
            {
                "code": "PM_KISAN",
                "title_translations": {
                    "en": "PM-KISAN Samman Nidhi",
                    "hi": "पीएम-किसान सम्मान निधि",
                    "mr": "पीएम-किसान सन्मान निधी",
                },
                "description_translations": {
                    "en": "Income support of Rs 6,000 per year in three equal installments to landholding farmer families.",
                    "hi": "भूमिधारक किसान परिवारों को तीन समान किस्तों में प्रति वर्ष ₹6,000 की आय सहायता।",
                    "mr": "भूधारक शेतकरी कुटुंबांना तीन समान हप्त्यांत दरवर्षी ₹६,००० चे उत्पन्न सहाय्य.",
                },
                "benefit_summary_translations": {
                    "en": "₹6,000 / year Direct Benefit Transfer",
                    "hi": "₹6,000 / वर्ष प्रत्यक्ष लाभ अंतरण",
                    "mr": "₹६,००० / वर्ष थेट लाभ हस्तांतरण",
                },
                "department": "Ministry of Agriculture & Farmers Welfare, Government of India",
                "level": "central",
                "state": None,
                "official_url": "https://pmkisan.gov.in/",
                "application_start_date": date(2019, 2, 24),
                "application_end_date": None,
                "verification_status": "verified",
                "verified_at": now,
                "rules": [
                    {
                        "rule_type": "inclusion",
                        "field_path": "total_land_acres",
                        "operator": "gt",
                        "expected_value": {"value": 0},
                        "description_translations": {"en": "Must own cultivable land (> 0 acres)", "hi": "कृषि योग्य भूमि होना आवश्यक है (> 0 एकड़)"},
                    },
                    {
                        "rule_type": "exclusion",
                        "field_path": "farmer_category",
                        "operator": "eq",
                        "expected_value": {"value": "institutional"},
                        "description_translations": {"en": "Institutional landholders are excluded", "hi": "संस्थागत भूमिधारक पात्र नहीं हैं"},
                    },
                ],
                "documents": [
                    {"code": "land_record", "name_translations": {"en": "Landholding Record (7/12 or Khatauni)", "hi": "भूमि अभिलेख (खतौनी / 7/12)", "mr": "जमीन उतारा (७/१२)"}, "is_mandatory": True},
                    {"code": "identity_aadhaar", "name_translations": {"en": "Identity Proof (at official portal)", "hi": "पहचान पत्र (आधिकारिक पोर्टल पर)", "mr": "ओळखपत्र (अधिकृत पोर्टलवर)"}, "is_mandatory": True},
                ],
            },
            {
                "code": "PMFBY_KHARIF_RABI",
                "title_translations": {
                    "en": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
                    "hi": "प्रधानमंत्री फसल बीमा योजना (PMFBY)",
                    "mr": "प्रधानमंत्री पीक विमा योजना (PMFBY)",
                },
                "description_translations": {
                    "en": "Crop insurance coverage against non-preventable natural risks from pre-sowing to post-harvest.",
                    "hi": "बुवाई पूर्व से कटाई के बाद तक प्राकृतिक आपदाओं के विरुद्ध फसल बीमा सुरक्षा।",
                    "mr": "पेरणीपूर्व ते काढणीपश्चात नैसर्गिक आपत्तींपासून पीक विमा संरक्षण.",
                },
                "benefit_summary_translations": {
                    "en": "Subsidized crop loss insurance (1.5% Rabi / 2% Kharif premium)",
                    "hi": "रियायती फसल नुकसान बीमा (1.5% रबी / 2% खरीफ प्रीमियम)",
                    "mr": "सवलतीचा पीक नुकसान विमा (१.५% रब्बी / २% खरीप हप्ता)",
                },
                "department": "Department of Agriculture & Farmers Welfare",
                "level": "central",
                "state": None,
                "official_url": "https://pmfby.gov.in/",
                "application_start_date": date(2026, 1, 1),
                "application_end_date": date(2027, 7, 31),
                "verification_status": "verified",
                "verified_at": now,
                "rules": [
                    {
                        "rule_type": "inclusion",
                        "field_path": "has_active_crops",
                        "operator": "is_true",
                        "expected_value": {"value": True},
                        "description_translations": {"en": "Must have active registered crops", "hi": "सक्रिय पंजीकृत फसल होना आवश्यक है"},
                    },
                    {
                        "rule_type": "inclusion",
                        "field_path": "state",
                        "operator": "ne",
                        "expected_value": {"value": ""},
                        "description_translations": {"en": "State must be specified for notified crop areas", "hi": "अधिसूचित क्षेत्र के लिए राज्य आवश्यक है"},
                    },
                ],
                "documents": [
                    {"code": "sowing_cert", "name_translations": {"en": "Crop Sowing Certificate", "hi": "फसल बुवाई प्रमाणपत्र", "mr": "पीक पेरणी दाखला"}, "is_mandatory": True},
                    {"code": "land_or_lease", "name_translations": {"en": "Land Record or Lease Agreement", "hi": "भूमि अभिलेख या पट्टा समझौता", "mr": "जमीन उतारा किंवा भाडेपट्टा करार"}, "is_mandatory": True},
                ],
            },
            {
                "code": "MH_NAMO_SHETKARI",
                "title_translations": {
                    "en": "Namo Shetkari Mahasanman Nidhi (Maharashtra)",
                    "hi": "नमो शेतकरी महासम्मान निधि (महाराष्ट्र)",
                    "mr": "नमो शेतकरी महासन्मान निधी (महाराष्ट्र)",
                },
                "description_translations": {
                    "en": "Additional Rs 6,000 annual financial assistance for eligible farmers residing in Maharashtra.",
                    "hi": "महाराष्ट्र के पात्र किसानों को प्रति वर्ष अतिरिक्त ₹6,000 की वित्तीय सहायता।",
                    "mr": "महाराष्ट्रातील पात्र शेतकऱ्यांना दरवर्षी अतिरिक्त ₹६,००० ची आर्थिक मदत.",
                },
                "benefit_summary_translations": {
                    "en": "₹6,000 / year state top-up over PM-KISAN",
                    "hi": "पीएम-किसान के अतिरिक्त ₹6,000 / वर्ष",
                    "mr": "पीएम-किसान व्यतिरिक्त ₹६,००० / वर्ष",
                },
                "department": "Department of Agriculture, Government of Maharashtra",
                "level": "state",
                "state": "Maharashtra",
                "official_url": "https://mahadbt.maharashtra.gov.in/",
                "application_start_date": date(2023, 6, 1),
                "application_end_date": None,
                "verification_status": "verified",
                "verified_at": now,
                "rules": [
                    {
                        "rule_type": "inclusion",
                        "field_path": "state",
                        "operator": "eq",
                        "expected_value": {"value": "Maharashtra"},
                        "description_translations": {"en": "Farmer must be located in Maharashtra", "hi": "किसान महाराष्ट्र का निवासी होना चाहिए"},
                    },
                    {
                        "rule_type": "inclusion",
                        "field_path": "total_land_acres",
                        "operator": "gt",
                        "expected_value": {"value": 0},
                        "description_translations": {"en": "Must hold agricultural land (> 0 acres)", "hi": "कृषि भूमि होना आवश्यक है"},
                    },
                ],
                "documents": [
                    {"code": "7_12_extract", "name_translations": {"en": "7/12 & 8A Land Extract", "hi": "7/12 और 8A भूमि उतारा", "mr": "७/१२ आणि ८अ उतारा"}, "is_mandatory": True},
                ],
            },
            {
                "code": "EXPIRED_SUBSIDY_2024",
                "title_translations": {"en": "Legacy Solar Pump Window (2024)", "hi": "पुरानी सौर पंप योजना (2024)", "mr": "जुनी सौर पंप योजना (२०२४)"},
                "description_translations": {"en": "Closed 2024 state subsidy window kept for historical reference only."},
                "benefit_summary_translations": {"en": "Expired"},
                "department": "Ministry of New and Renewable Energy",
                "level": "central",
                "state": None,
                "official_url": "https://pmkusum.mnre.gov.in/",
                "application_start_date": date(2024, 1, 1),
                "application_end_date": date(2024, 12, 31),
                "verification_status": "expired",
                "verified_at": now,
                "rules": [],
                "documents": [],
            },
        ]

        for sdata in schemes_data:
            existing = db.query(Scheme).filter_by(code=sdata["code"]).first()
            if existing:
                continue
            rules = sdata.pop("rules")
            docs = sdata.pop("documents")
            scheme = Scheme(**sdata)
            db.add(scheme)
            db.flush()

            db.add(
                SchemeVersion(
                    scheme_id=scheme.id,
                    version_number=1,
                    snapshot={"code": scheme.code, "level": scheme.level, "state": scheme.state},
                    change_summary="Initial verified seed record",
                )
            )
            for r in rules:
                db.add(SchemeRule(scheme_id=scheme.id, version_number=1, **r))
            for d in docs:
                db.add(SchemeDocument(scheme_id=scheme.id, **d))

        # 5. Verified Agricultural Knowledge Documents & Chunks
        docs_data = [
            {
                "organization": "ICAR - Indian Institute of Wheat and Barley Research",
                "title": "Wheat Rust Integrated Management Advisory",
                "original_url": "https://iiwbr.icar.gov.in/",
                "publication_date": date(2025, 11, 15),
                "verification_date": now,
                "language": "en",
                "document_version": "1.0",
                "crop_tag": "wheat",
                "topic_tag": "disease_management",
                "chunks": [
                    (1, "Yellow (stripe) rust in wheat appears as yellow pustules arranged in linear stripes on leaves. Regular field scouting during cool, humid weather helps early detection."),
                    (2, "Grow rust-resistant varieties recommended for your agro-climatic zone and consult the nearest Krishi Vigyan Kendra (KVK) before applying any fungicide."),
                ],
            },
            {
                "organization": "ICAR - National Rice Research Institute",
                "title": "धान में झुलसा एवं ब्लास्ट रोग प्रबंधन (Rice Blast Advisory)",
                "original_url": "https://icar-nrri.in/",
                "publication_date": date(2025, 7, 10),
                "verification_date": now,
                "language": "hi",
                "document_version": "1.0",
                "crop_tag": "rice",
                "topic_tag": "disease_management",
                "chunks": [
                    (1, "धान के ब्लास्ट रोग में पत्तियों पर नाव के आकार के धब्बे दिखाई देते हैं। अत्यधिक नाइट्रोजन उर्वरक के प्रयोग से बचें और खेत में जल निकासी बनाए रखें।"),
                    (2, "किसी भी रासायनिक छिड़काव से पहले स्थानीय कृषि विज्ञान केंद्र (KVK) या कृषि अधिकारी से सटीक सलाह अवश्य लें।"),
                ],
            },
            {
                "organization": "Department of Agriculture & Farmers Welfare",
                "title": "PM-KISAN Official Operational Guidelines Summary",
                "original_url": "https://pmkisan.gov.in/",
                "publication_date": date(2025, 4, 1),
                "verification_date": now,
                "language": "en",
                "document_version": "2.0",
                "crop_tag": None,
                "topic_tag": "schemes",
                "chunks": [
                    (1, "PM-KISAN provides Rs 6,000 per year in three installments of Rs 2,000 each to eligible landholding farmer families, subject to e-KYC and land record verification on pmkisan.gov.in."),
                ],
            },
        ]

        for d in docs_data:
            chunks = d.pop("chunks")
            raw_text = "\n".join(c[1] for c in chunks)
            content_hash = hashlib.sha256(f"{d['title']}:{raw_text}".encode("utf-8")).hexdigest()
            if db.query(KnowledgeDocument).filter_by(content_hash=content_hash).first():
                continue
            kdoc = KnowledgeDocument(content_hash=content_hash, **d)
            db.add(kdoc)
            db.flush()
            for idx, (page_no, text_content) in enumerate(chunks):
                db.add(
                    KnowledgeChunk(
                        document_id=kdoc.id,
                        chunk_index=idx,
                        page_number=page_no,
                        content=text_content,
                        language=kdoc.language,
                        embedding=compute_embedding(text_content),
                        metadata_json={"crop_tag": kdoc.crop_tag, "topic_tag": kdoc.topic_tag},
                    )
                )

        # 6. Explicit Demo Users (strictly flagged is_demo=True)
        demo_farmer_user = db.query(User).filter_by(phone="9999900001").first()
        if not demo_farmer_user:
            demo_farmer_user = User(
                phone="9999900001",
                email="demo.farmer@gramsetu.local",
                password_hash=hash_password("DemoFarmer#2026"),
                role="farmer",
                is_demo=True,
            )
            db.add(demo_farmer_user)
            db.flush()

            profile = FarmerProfile(
                user_id=demo_farmer_user.id,
                full_name="Ramesh Patil (Demo)",
                preferred_language="mr",
                state="Maharashtra",
                district="Nashik",
                village="Niphad",
                total_land_acres=3.5,
                farmer_category="small",
                irrigation_access=True,
                onboarding_completed=True,
            )
            db.add(profile)
            db.flush()

            farm = Farm(
                farmer_id=profile.id,
                name="Demo North Plot",
                area_acres=3.5,
                soil_type="Black Cotton (Regur)",
                irrigation_type="Drip",
                state="Maharashtra",
                district="Nashik",
                village="Niphad",
            )
            db.add(farm)
            db.flush()

            db.add(
                FarmCrop(
                    farm_id=farm.id,
                    crop_id=crop_map["onion"].id,
                    growth_stage="vegetative",
                    area_acres=2.0,
                    is_active=True,
                )
            )

        demo_admin = db.query(User).filter_by(email="admin@gramsetu.local").first()
        if not demo_admin:
            demo_admin = User(
                email="admin@gramsetu.local",
                password_hash=hash_password("DemoAdmin#2026"),
                role="admin",
                is_demo=True,
            )
            db.add(demo_admin)

        db.commit()
        print("Seed completed successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()

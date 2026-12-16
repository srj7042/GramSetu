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
from scripts.seed_multi_sector import seed_multi_sector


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
                    "sign_in": "Sign In",
                    "sign_up": "Sign Up (New Farmer)",
                    "sign_up_short": "Sign Up",
                    "open_dashboard": "Open Dashboard",
                    "go_dashboard": "Go to My Dashboard",
                    "hero_banner": "Multilingual, voice-first agricultural & government-benefit platform for Indian farmers",
                    "hero_desc": "GramSetu helps farmers discover verified government schemes with transparent eligibility checks, screen crop photos with honest expert escalation, and get source-backed answers in Hindi, Marathi, or English. No Aadhaar or bank details required to start.",
                    "what_we_provide": "What GramSetu Provides",
                    "cap_yojana_title": "Yojana Mitra — Scheme Discovery",
                    "cap_yojana_desc": "Deterministic rule-based eligibility checks across Central and State schemes, with missing-information alerts, document checklists, and official portal links.",
                    "cap_yojana_tag": "Rule-Verified",
                    "cap_krishi_title": "Smart Krishi — Crop Photo Check",
                    "cap_krishi_desc": "Upload crop leaf photos for automated OpenCV quality checks and validated model screening, with honest uncertainty warnings and direct expert escalation.",
                    "cap_krishi_tag": "Expert Escalation",
                    "cap_saathi_title": "GramSetu Saathi — Multilingual Assistant",
                    "cap_saathi_desc": "Ask questions in Hindi, Marathi, or English by voice or text, grounded in verified ICAR and Ministry of Agriculture advisories.",
                    "cap_saathi_tag": "HI • MR • EN",
                    "cap_farms_title": "Farm & Crop Records + Offline PWA",
                    "cap_farms_desc": "Manage multiple farm plots, soil and irrigation details, and active crops—with offline access to cached public scheme catalogues.",
                    "cap_farms_tag": "Android PWA",
                    "trust_title": "Transparent & Source-Backed",
                    "trust_desc": "Every scheme links directly to its official government portal, eligibility is computed deterministically without AI guesswork, and crop checks never fabricate diagnoses.",
                    "home": "Home",
                    "full_name": "Full Name",
                    "mobile_or_email": "Mobile Number or Email",
                    "mobile_number": "Mobile Number (10 digits)",
                    "password": "Password",
                    "create_account": "Create Farmer Account",
                    "sign_in_dashboard": "Sign In to Dashboard",
                    "please_wait": "Please wait...",
                    "language_label": "Language",
                    "next_step_farm": "Next Step: Register your first farm plot",
                    "next_step_farm_sub": "Add landholding & crops so schemes can match automatically",
                    "next_step_match": "Next Step: Run Yojana Mitra eligibility check",
                    "next_step_match_sub": "Deterministic check against verified Central & State schemes",
                    "next_step_review": "Next Step: Review matched schemes",
                    "next_step_review_sub": "Open verified scheme details and document checklists",
                    "check_eligibility": "Check My Eligibility",
                    "checking": "Checking...",
                    "deterministic_note": "Expired & unverified schemes are excluded by default.",
                    "filter_all": "All",
                    "filter_central": "Central",
                    "filter_state": "State",
                    "status_match": "Match",
                    "status_needs_info": "Needs Info",
                    "status_not_matched": "Not Matched",
                    "status_verify": "Verify Officially",
                    "back_schemes": "Back to Yojana Mitra",
                    "eligibility_explanation": "Eligibility Explanation",
                    "document_checklist": "Document Checklist",
                    "official_portal": "Official Source Portal",
                    "crop_image_check": "Crop Image Check",
                    "select_crop": "Select Crop",
                    "upload_photo": "Upload or Capture Leaf Photo (JPEG/PNG/WebP)",
                    "analyze_photo": "Analyze Crop Photo",
                    "escalate_expert": "Escalate to Agricultural Expert",
                    "send_expert": "Send to Expert",
                    "recent_checks": "Recent Checks",
                    "ask_saathi_placeholder": "Ask GramSetu Saathi...",
                    "saathi_empty": "Ask in Hindi, Marathi, or English about government schemes (PM-KISAN, PMFBY) or crop advisories (wheat rust, rice blast).",
                    "listen": "Listen",
                    "verified_sources": "Verified Sources:",
                    "register_farm": "Register a New Farm Plot",
                    "add_farm": "Add Farm",
                    "add_crop": "Add Crop",
                    "active_crops": "Active Crops",
                    "save_profile": "Save Profile",
                    "sign_out": "Sign Out",
                    "status_diagnosed": "Diagnosed",
                    "status_low_confidence": "Low Confidence",
                    "status_unsupported_crop": "Unsupported Crop",
                    "status_model_unavailable": "Model Unavailable",
                    "label_healthy": "Healthy",
                    "label_diseased": "Diseased",
                    "observation_label": "Observation",
                    "model_label": "Model",
                    "focus_label": "Focus",
                    "lighting_label": "Lighting",
                    "status_ok": "OK",
                    "status_low": "Low",
                    "status_check": "Check",
                    "warning_diagnosed": "Automated screening only. Consult your local Krishi Vigyan Kendra (KVK) before applying treatments.",
                    "warning_low_confidence": "Prediction confidence is below the validation threshold. Do not treat this as a confirmed diagnosis; please escalate to an agricultural expert.",
                    "warning_model_unavailable": "No validated crop disease model is currently active. Your image passed quality checks and can be escalated to an agricultural expert.",
                    "warning_unsupported_crop": "No active validated model supports this crop. Please escalate to an agricultural expert.",
                    "escalate_placeholder": "Describe symptoms (e.g. yellow stripes on lower leaves)...",
                    "escalate_success": "Escalated to agricultural expert for review.",
                    "precautions_title": "Precautions & Verified Advisories",
                    "source_link": "Source",
                    "ask_saathi_crop": "Ask GramSetu Saathi for guidance in Hindi / Marathi / English",
                    "delete_check": "Delete",
                    "new_conversation": "+ New Chat",
                    "previous_conversations": "Previous Conversations",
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
                    "sign_in": "लॉग इन करें",
                    "sign_up": "नया किसान पंजीकरण",
                    "sign_up_short": "पंजीकरण",
                    "open_dashboard": "डैशबोर्ड खोलें",
                    "go_dashboard": "मेरे डैशबोर्ड पर जाएं",
                    "hero_banner": "भारतीय किसानों के लिए बहुभाषी, आवाज़-आधारित कृषि एवं सरकारी योजना मंच",
                    "hero_desc": "ग्रामसेतु किसानों को पारदर्शी पात्रता जांच के साथ सत्यापित सरकारी योजनाएं खोजने, फसल की तस्वीरों की जांच कर विशेषज्ञ सलाह लेने और हिन्दी, मराठी या अंग्रेज़ी में प्रमाणित उत्तर पाने में मदद करता है। शुरू करने के लिए आधार या बैंक विवरण की आवश्यकता नहीं है।",
                    "what_we_provide": "ग्रामसेतु क्या प्रदान करता है",
                    "cap_yojana_title": "योजना मित्र — योजना खोज",
                    "cap_yojana_desc": "केंद्र और राज्य योजनाओं की नियम-आधारित पात्रता जांच, अधूरी जानकारी की सूचना, दस्तावेज़ सूची और आधिकारिक पोर्टल लिंक।",
                    "cap_yojana_tag": "नियम-सत्यापित",
                    "cap_krishi_title": "स्मार्ट कृषि — फसल फोटो जांच",
                    "cap_krishi_desc": "फसल की पत्ती की फोटो अपलोड करें; गुणवत्ता जांच, ईमानदार अनिश्चितता चेतावनी और कृषि विशेषज्ञ को सीधे भेजने की सुविधा।",
                    "cap_krishi_tag": "विशेषज्ञ सहायता",
                    "cap_saathi_title": "ग्रामसेतु साथी — बहुभाषी सहायक",
                    "cap_saathi_desc": "हिन्दी, मराठी या अंग्रेज़ी में बोलकर या लिखकर प्रश्न पूछें, जो सत्यापित ICAR और कृषि मंत्रालय स्रोतों पर आधारित हैं।",
                    "cap_saathi_tag": "हिन्दी • मराठी • EN",
                    "cap_farms_title": "खेत व फसल रिकॉर्ड + ऑफ़लाइन PWA",
                    "cap_farms_desc": "कई खेतों, मिट्टी, सिंचाई और फसलों का विवरण संभालें—ऑफ़लाइन में भी सहेजी गई योजनाएं देखें।",
                    "cap_farms_tag": "एंड्रॉइड PWA",
                    "trust_title": "पारदर्शी और स्रोत-आधारित",
                    "trust_desc": "प्रत्येक योजना सीधे आधिकारिक सरकारी पोर्टल से जुड़ी है, पात्रता बिना AI अनुमान के तय होती है, और फसल जांच कभी झूठा निदान नहीं बनाती।",
                    "home": "होम",
                    "full_name": "पूरा नाम",
                    "mobile_or_email": "मोबाइल नंबर या ईमेल",
                    "mobile_number": "मोबाइल नंबर (10 अंक)",
                    "password": "पासवर्ड",
                    "create_account": "किसान खाता बनाएं",
                    "sign_in_dashboard": "डैशबोर्ड में लॉग इन करें",
                    "please_wait": "कृपया प्रतीक्षा करें...",
                    "language_label": "भाषा",
                    "next_step_farm": "अगला कदम: अपना पहला खेत पंजीकृत करें",
                    "next_step_farm_sub": "ज़मीन और फसल जोड़ें ताकि योजनाएं अपने आप मिल सकें",
                    "next_step_match": "अगला कदम: योजना मित्र पात्रता जांच चलाएं",
                    "next_step_match_sub": "सत्यापित केंद्र व राज्य योजनाओं के विरुद्ध जांच",
                    "next_step_review": "अगला कदम: मेल खाने वाली योजनाएं देखें",
                    "next_step_review_sub": "सत्यापित योजना विवरण और दस्तावेज़ सूची खोलें",
                    "check_eligibility": "पात्रता जांचें",
                    "checking": "जांच हो रही है...",
                    "deterministic_note": "समाप्त और असत्यापित योजनाएं डिफ़ॉल्ट रूप से बाहर रखी जाती हैं।",
                    "filter_all": "सभी",
                    "filter_central": "केंद्रीय",
                    "filter_state": "राज्य",
                    "status_match": "पात्र संभावित",
                    "status_needs_info": "जानकारी चाहिए",
                    "status_not_matched": "मेल नहीं",
                    "status_verify": "आधिकारिक जांच",
                    "back_schemes": "योजना मित्र पर वापस जाएं",
                    "eligibility_explanation": "पात्रता विवरण",
                    "document_checklist": "दस्तावेज़ सूची",
                    "official_portal": "आधिकारिक पोर्टल",
                    "crop_image_check": "फसल फोटो जांच",
                    "select_crop": "फसल चुनें",
                    "upload_photo": "पत्ती की फोटो अपलोड करें (JPEG/PNG/WebP)",
                    "analyze_photo": "फसल फोटो जांचें",
                    "escalate_expert": "कृषि विशेषज्ञ को भेजें",
                    "send_expert": "विशेषज्ञ को भेजें",
                    "recent_checks": "हाल की जांच",
                    "ask_saathi_placeholder": "ग्रामसेतु साथी से पूछें...",
                    "saathi_empty": "सरकारी योजनाओं (PM-KISAN, PMFBY) या फसल सलाह के बारे में हिन्दी, मराठी या अंग्रेज़ी में पूछें।",
                    "listen": "सुनें",
                    "verified_sources": "सत्यापित स्रोत:",
                    "register_farm": "नया खेत पंजीकृत करें",
                    "add_farm": "खेत जोड़ें",
                    "add_crop": "फसल जोड़ें",
                    "active_crops": "सक्रिय फसलें",
                    "save_profile": "प्रोफ़ाइल सहेजें",
                    "sign_out": "लॉग आउट",
                    "status_diagnosed": "जांच पूर्ण",
                    "status_low_confidence": "कम विश्वास",
                    "status_unsupported_crop": "असमर्थित फसल",
                    "status_model_unavailable": "मॉडल उपलब्ध नहीं",
                    "label_healthy": "स्वस्थ",
                    "label_diseased": "रोगग्रस्त",
                    "observation_label": "अवलोकन",
                    "model_label": "मॉडल",
                    "focus_label": "फ़ोकस",
                    "lighting_label": "रोशनी",
                    "status_ok": "ठीक",
                    "status_low": "कम",
                    "status_check": "जांचें",
                    "warning_diagnosed": "यह केवल स्वचालित प्रारंभिक जांच है। कोई भी उपचार करने से पहले अपने नजदीकी कृषि विज्ञान केंद्र (KVK) से परामर्श अवश्य लें।",
                    "warning_low_confidence": "अनुमान का विश्वास स्तर मान्य सीमा से कम है। इसे पक्का निदान न मानें; कृपया कृषि विशेषज्ञ को भेजें।",
                    "warning_model_unavailable": "इस समय कोई मान्य फसल रोग मॉडल सक्रिय नहीं है। आपकी फोटो गुणवत्ता जांच में पास है और इसे कृषि विशेषज्ञ को भेजा जा सकता है।",
                    "warning_unsupported_crop": "इस फसल के लिए कोई सक्रिय मॉडल उपलब्ध नहीं है। कृपया कृषि विशेषज्ञ को भेजें।",
                    "escalate_placeholder": "लक्षण लिखें (जैसे निचली पत्तियों पर पीली धारियां)...",
                    "escalate_success": "समीक्षा के लिए कृषि विशेषज्ञ को भेज दिया गया है।",
                    "precautions_title": "सावधानियां और सत्यापित सलाह",
                    "source_link": "स्रोत",
                    "ask_saathi_crop": "हिन्दी / मराठी / अंग्रेज़ी में सलाह के लिए ग्रामसेतु साथी से पूछें",
                    "delete_check": "हटाएं",
                    "new_conversation": "+ नई बातचीत",
                    "previous_conversations": "पुरानी बातचीत",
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
                    "sign_in": "लॉग इन करा",
                    "sign_up": "नवीन शेतकरी नोंदणी",
                    "sign_up_short": "नोंदणी",
                    "open_dashboard": "डॅशबोर्ड उघडा",
                    "go_dashboard": "माझ्या डॅशबोर्डवर जा",
                    "hero_banner": "भारतीय शेतकऱ्यांसाठी बहुभाषिक, आवाज-आधारित कृषी व सरकारी योजना मंच",
                    "hero_desc": "ग्रामसेतू शेतकऱ्यांना पारदर्शक पात्रता तपासणीसह सत्यापित सरकारी योजना शोधण्यास, पिकांच्या फोटोची तपासणी करून तज्ञांचा सल्ला घेण्यास आणि मराठी, हिन्दी किंवा इंग्रजीमध्ये प्रमाणित उत्तरे मिळवण्यास मदत करते. सुरू करण्यासाठी आधार किंवा बँक तपशील आवश्यक नाहीत.",
                    "what_we_provide": "ग्रामसेतू काय देते",
                    "cap_yojana_title": "योजना मित्र — योजना शोध",
                    "cap_yojana_desc": "केंद्र व राज्य योजनांची नियम-आधारित पात्रता तपासणी, अपूर्ण माहितीची सूचना, कागदपत्रांची यादी आणि अधिकृत पोर्टल लिंक.",
                    "cap_yojana_tag": "नियम-सत्यापित",
                    "cap_krishi_title": "स्मार्ट कृषी — पीक फोटो तपासणी",
                    "cap_krishi_desc": "पानांचा फोटो अपलोड करा; गुणवत्ता तपासणी, प्रामाणिक अनिश्चितता सूचना आणि कृषी तज्ञांकडे थेट पाठवण्याची सोय.",
                    "cap_krishi_tag": "तज्ञ सल्ला",
                    "cap_saathi_title": "ग्रामसेतू साथी — बहुभाषिक सहाय्यक",
                    "cap_saathi_desc": "मराठी, हिन्दी किंवा इंग्रजीमध्ये बोलून किंवा टाइप करून प्रश्न विचारा, जे सत्यापित ICAR व कृषी मंत्रालय स्रोतांवर आधारित आहेत.",
                    "cap_saathi_tag": "मराठी • हिन्दी • EN",
                    "cap_farms_title": "शेत व पीक नोंदी + ऑफलाइन PWA",
                    "cap_farms_desc": "अनेक शेते, माती, सिंचन आणि पिकांचे तपशील जतन करा—ऑफलाइन असतानाही योजना पहा.",
                    "cap_farms_tag": "अँड्रॉइड PWA",
                    "trust_title": "पारदर्शक आणि स्रोत-आधारित",
                    "trust_desc": "प्रत्येक योजना थेट अधिकृत सरकारी पोर्टलशी जोडलेली आहे, पात्रता AI अंदाजाशिवाय ठरवली जाते, आणि पीक तपासणी कधीही खोटे निदान देत नाही.",
                    "home": "होम",
                    "full_name": "पूर्ण नाव",
                    "mobile_or_email": "मोबाईल नंबर किंवा ईमेल",
                    "mobile_number": "मोबाईल नंबर (१० अंक)",
                    "password": "पासवर्ड",
                    "create_account": "शेतकरी खाते तयार करा",
                    "sign_in_dashboard": "डॅशबोर्डवर लॉग इन करा",
                    "please_wait": "कृपया प्रतीक्षा करा...",
                    "language_label": "भाषा",
                    "next_step_farm": "पुढील पाऊल: तुमचे पहिले शेत नोंदवा",
                    "next_step_farm_sub": "जमीन व पिके जोडा जेणेकरून योजना आपोआप जुळतील",
                    "next_step_match": "पुढील पाऊल: योजना मित्र पात्रता तपासा",
                    "next_step_match_sub": "सत्यापित केंद्र व राज्य योजनांशी तुलना करा",
                    "next_step_review": "पुढील पाऊल: जुळलेल्या योजना पहा",
                    "next_step_review_sub": "सत्यापित योजना तपशील आणि कागदपत्रांची यादी उघडा",
                    "check_eligibility": "पात्रता तपासा",
                    "checking": "तपासत आहे...",
                    "deterministic_note": "मुदत संपलेल्या आणि असत्यापित योजना डीफॉल्टनुसार वगळल्या आहेत.",
                    "filter_all": "सर्व",
                    "filter_central": "केंद्रीय",
                    "filter_state": "राज्य",
                    "status_match": "पात्र संभाव्य",
                    "status_needs_info": "माहिती हवी",
                    "status_not_matched": "जुळत नाही",
                    "status_verify": "अधिकृत तपासणी",
                    "back_schemes": "योजना मित्रकडे परत जा",
                    "eligibility_explanation": "पात्रता स्पष्टीकरण",
                    "document_checklist": "कागदपत्र यादी",
                    "official_portal": "अधिकृत पोर्टल",
                    "crop_image_check": "पीक फोटो तपासणी",
                    "select_crop": "पीक निवडा",
                    "upload_photo": "पानाचा फोटो अपलोड करा (JPEG/PNG/WebP)",
                    "analyze_photo": "पीक फोटो तपासा",
                    "escalate_expert": "कृषी तज्ञांकडे पाठवा",
                    "send_expert": "तज्ञांकडे पाठवा",
                    "recent_checks": "अलीकडील तपासण्या",
                    "ask_saathi_placeholder": "ग्रामसेतू साथीला विचारा...",
                    "saathi_empty": "सरकारी योजना (PM-KISAN, PMFBY) किंवा पीक सल्ल्याबद्दल मराठी, हिन्दी किंवा इंग्रजीमध्ये विचारा.",
                    "listen": "ऐका",
                    "verified_sources": "सत्यापित स्रोत:",
                    "register_farm": "नवीन शेत नोंदवा",
                    "add_farm": "शेत जोडा",
                    "add_crop": "पीक जोडा",
                    "active_crops": "सक्रिय पिके",
                    "save_profile": "प्रोफाइल जतन करा",
                    "sign_out": "बाहेर पडा",
                    "status_diagnosed": "तपासणी पूर्ण",
                    "status_low_confidence": "कमी विश्वासार्हता",
                    "status_unsupported_crop": "असमर्थित पीक",
                    "status_model_unavailable": "मॉडेल उपलब्ध नाही",
                    "label_healthy": "निरोगी",
                    "label_diseased": "रोगग्रस्त",
                    "observation_label": "निरीक्षण",
                    "model_label": "मॉडेल",
                    "focus_label": "फोकस",
                    "lighting_label": "प्रकाश",
                    "status_ok": "ठीक",
                    "status_low": "कमी",
                    "status_check": "तपासा",
                    "warning_diagnosed": "ही फक्त स्वयंचलित प्राथमिक तपासणी आहे. कोणताही उपचार करण्यापूर्वी जवळच्या कृषी विज्ञान केंद्राचा (KVK) सल्ला घ्या.",
                    "warning_low_confidence": "अंदाजाची विश्वासार्हता मर्यादेपेक्षा कमी आहे. हे अंतिम निदान मानू नका; कृपया कृषी तज्ञांकडे पाठवा.",
                    "warning_model_unavailable": "सध्या कोणतेही प्रमाणित पीक रोग मॉडेल सक्रिय नाही. तुमचा फोटो गुणवत्ता तपासणीत पास झाला आहे आणि कृषी तज्ञांकडे पाठवता येईल.",
                    "warning_unsupported_crop": "या पिकासाठी सक्रिय मॉडेल उपलब्ध नाही. कृपया कृषी तज्ञांकडे पाठवा.",
                    "escalate_placeholder": "लक्षणे लिहा (उदा. खालच्या पानांवर पिवळे पट्टे)...",
                    "escalate_success": "पुनरावलोकनासाठी कृषी तज्ञांकडे पाठवले आहे.",
                    "precautions_title": "खबरदारी आणि सत्यापित सल्ला",
                    "source_link": "स्रोत",
                    "ask_saathi_crop": "मराठी / हिन्दी / इंग्रजीमध्ये मार्गदर्शनासाठी ग्रामसेतू साथीला विचारा",
                    "delete_check": "हटवा",
                    "new_conversation": "+ नवीन संवाद",
                    "previous_conversations": "मागील संवाद",
                },
            },
        ]
        for lang_data in languages:
            existing = db.query(LanguageCatalogue).filter_by(code=lang_data["code"]).first()
            if not existing:
                db.add(LanguageCatalogue(**lang_data))
            else:
                existing.ui_strings = lang_data["ui_strings"]
                existing.name_native = lang_data["name_native"]
                existing.name_english = lang_data["name_english"]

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
                password_hash=hash_password("DemoFarmer"),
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

        else:
            demo_farmer_user.password_hash = hash_password("DemoFarmer")

        demo_admin = db.query(User).filter_by(email="admin@gramsetu.local").first()
        if not demo_admin:
            demo_admin = User(
                email="admin@gramsetu.local",
                password_hash=hash_password("DemoAdmin"),
                role="admin",
                is_demo=True,
            )
            db.add(demo_admin)
        else:
            demo_admin.password_hash = hash_password("DemoAdmin")

        seed_multi_sector(db)
        db.commit()
        print("Seed completed successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()

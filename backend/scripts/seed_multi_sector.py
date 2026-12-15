"""Seeds all 15 government scheme sectors and verified multi-sector schemes (Central, State, UT)."""
from datetime import date, datetime, timezone
from sqlalchemy.orm import Session

from app.models import Scheme, SchemeDocument, SchemeRule, SchemeVersion, Sector


SECTORS = [
    {"code": "agriculture", "display_order": 1, "name_translations": {"en": "Agriculture & Allied", "hi": "कृषि एवं संबद्ध", "mr": "कृषी व संलग्न"}},
    {"code": "education", "display_order": 2, "name_translations": {"en": "Education & Scholarships", "hi": "शिक्षा एवं छात्रवृत्ति", "mr": "शिक्षण व शिष्यवृत्ती"}},
    {"code": "healthcare", "display_order": 3, "name_translations": {"en": "Healthcare & Nutrition", "hi": "स्वास्थ्य एवं पोषण", "mr": "आरोग्य व पोषण"}},
    {"code": "women_child", "display_order": 4, "name_translations": {"en": "Women & Child Welfare", "hi": "महिला एवं बाल कल्याण", "mr": "महिला व बाल कल्याण"}},
    {"code": "housing", "display_order": 5, "name_translations": {"en": "Housing & Shelter", "hi": "आवास योजनाएं", "mr": "गृहनिर्माण व निवारा"}},
    {"code": "banking_insurance", "display_order": 6, "name_translations": {"en": "Banking & Insurance", "hi": "बैंकिंग एवं बीमा", "mr": "बँकिंग व विमा"}},
    {"code": "business_entrepreneurship", "display_order": 7, "name_translations": {"en": "Business & Entrepreneurship", "hi": "व्यवसाय एवं उद्यमिता", "mr": "व्यवसाय व उद्योजकता"}},
    {"code": "employment", "display_order": 8, "name_translations": {"en": "Employment & Skills", "hi": "रोजगार एवं कौशल", "mr": "रोजगार व कौशल्य"}},
    {"code": "social_welfare", "display_order": 9, "name_translations": {"en": "Social Welfare & Pensions", "hi": "सामाजिक कल्याण एवं पेंशन", "mr": "सामाजिक कल्याण व पेन्शन"}},
    {"code": "infrastructure", "display_order": 10, "name_translations": {"en": "Infrastructure & Water", "hi": "बुनियादी ढांचा एवं जल", "mr": "पायाभूत सुविधा व पाणी"}},
    {"code": "energy_sanitation", "display_order": 11, "name_translations": {"en": "Clean Energy & Sanitation", "hi": "स्वच्छ ऊर्जा एवं स्वच्छता", "mr": "स्वच्छ ऊर्जा व स्वच्छता"}},
    {"code": "tribal_minority", "display_order": 12, "name_translations": {"en": "Tribal & Minority Welfare", "hi": "जनजातीय एवं अल्पसंख्यक कल्याण", "mr": "आदिवासी व अल्पसंख्याक कल्याण"}},
    {"code": "senior_disability", "display_order": 13, "name_translations": {"en": "Senior Citizens & Disability", "hi": "वरिष्ठ नागरिक एवं दिव्यांग", "mr": "ज्येष्ठ नागरिक व दिव्यांग"}},
    {"code": "digital_inclusion", "display_order": 14, "name_translations": {"en": "Digital & Financial Inclusion", "hi": "डिजिटल एवं वित्तीय समावेशन", "mr": "डिजिटल व आर्थिक समावेशन"}},
    {"code": "fisheries_livestock", "display_order": 15, "name_translations": {"en": "Fisheries & Livestock", "hi": "मत्स्य एवं पशुपालन", "mr": "मत्स्यव्यवसाय व पशुसंवर्धन"}},
]


def seed_multi_sector(db: Session) -> None:
    now = datetime.now(timezone.utc)
    sector_map: dict[str, Sector] = {}

    for s in SECTORS:
        existing = db.query(Sector).filter_by(code=s["code"]).first()
        if not existing:
            existing = Sector(**s, description_translations={})
            db.add(existing)
            db.flush()
        else:
            existing.name_translations = s["name_translations"]
            existing.display_order = s["display_order"]
        sector_map[s["code"]] = existing

    # Backfill sector_id and beneficiary_types on existing agri schemes
    agri_backfill = {
        "PM_KISAN": ("agriculture", ["farmer"]),
        "PMFBY_KHARIF_RABI": ("agriculture", ["farmer"]),
        "MH_NAMO_SHETKARI": ("agriculture", ["farmer"]),
        "EXPIRED_SUBSIDY_2024": ("energy_sanitation", ["farmer"]),
    }
    for code, (sec_code, btypes) in agri_backfill.items():
        sch = db.query(Scheme).filter_by(code=code).first()
        if sch:
            sch.sector_id = sector_map[sec_code].id
            sch.beneficiary_types = btypes

    multi_schemes = [
        {
            "code": "AB_PMJAY",
            "sector_code": "healthcare",
            "title_translations": {"en": "Ayushman Bharat (PM-JAY)", "hi": "आयुष्मान भारत (पीएम-जेएवाई)", "mr": "आयुष्मान भारत (पीएम-जेएवाय)"},
            "description_translations": {"en": "Health cover of Rs 5 lakh per family per year for secondary and tertiary care hospitalization.", "hi": "द्वितीयक और तृतीयक देखभाल अस्पताल में भर्ती के लिए प्रति परिवार प्रति वर्ष ₹5 लाख का स्वास्थ्य कवर।", "mr": "रुग्णालयातील उपचारांसाठी प्रति कुटुंब प्रति वर्ष ₹५ लाखांचे आरोग्य संरक्षण."},
            "benefit_summary_translations": {"en": "₹5,00,000 / family / year health cover", "hi": "₹5,00,000 / परिवार / वर्ष स्वास्थ्य बीमा"},
            "department": "National Health Authority, Ministry of Health & Family Welfare",
            "level": "central",
            "state": None,
            "beneficiary_types": ["household", "worker", "farmer"],
            "official_url": "https://pmjay.gov.in/",
            "verification_status": "verified",
            "rules": [
                {"rule_type": "inclusion", "field_path": "annual_income_inr", "operator": "lte", "expected_value": {"value": 250000}, "description_translations": {"en": "Low-income / SECC eligible household (<= ₹2.5 lakh/year)"}},
            ],
            "documents": [
                {"code": "ration_card", "name_translations": {"en": "Ration Card / Family ID", "hi": "राशन कार्ड / परिवार आईडी"}, "is_mandatory": True},
            ],
        },
        {
            "code": "NSP_POST_MATRIC",
            "sector_code": "education",
            "title_translations": {"en": "National Scholarship Portal (NSP) Schemes", "hi": "राष्ट्रीय छात्रवृत्ति पोर्टल (NSP)", "mr": "राष्ट्रीय शिष्यवृत्ती पोर्टल (NSP)"},
            "description_translations": {"en": "Central and State scholarships for school and college students from eligible categories.", "hi": "पात्र वर्ग के स्कूल और कॉलेज छात्रों के लिए केंद्र एवं राज्य छात्रवृत्ति।", "mr": "पात्र प्रवर्गातील शालेय व महाविद्यालयीन विद्यार्थ्यांसाठी शिष्यवृत्ती."},
            "benefit_summary_translations": {"en": "Tuition & maintenance allowance", "hi": "शिक्षण शुल्क एवं भत्ता"},
            "department": "Ministry of Electronics & IT / Ministry of Education",
            "level": "central",
            "state": None,
            "beneficiary_types": ["student"],
            "official_url": "https://scholarships.gov.in/",
            "verification_status": "verified",
            "rules": [
                {"rule_type": "inclusion", "field_path": "occupation", "operator": "eq", "expected_value": {"value": "student"}, "description_translations": {"en": "Applicant must be an enrolled student"}},
                {"rule_type": "inclusion", "field_path": "annual_income_inr", "operator": "lte", "expected_value": {"value": 250000}, "description_translations": {"en": "Family annual income <= ₹2.5 lakh"}},
            ],
            "documents": [
                {"code": "bonafide", "name_translations": {"en": "Institute Bonafide & Marksheet", "hi": "संस्थान प्रमाणपत्र एवं अंकतालिका"}, "is_mandatory": True},
                {"code": "income_cert", "name_translations": {"en": "Income Certificate", "hi": "आय प्रमाण पत्र"}, "is_mandatory": True},
            ],
        },
        {
            "code": "SUKANYA_SAMRIDDHI",
            "sector_code": "women_child",
            "title_translations": {"en": "Sukanya Samriddhi Yojana", "hi": "सुकन्या समृद्धि योजना", "mr": "सुकन्या समृद्धी योजना"},
            "description_translations": {"en": "Government-backed small savings scheme for the education and marriage expenses of a girl child.", "hi": "बालिका की शिक्षा और भविष्य के लिए सरकार समर्थित बचत योजना।", "mr": "मुलीच्या शिक्षणासाठी व भविष्यासाठी शासन समर्थित बचत योजना."},
            "benefit_summary_translations": {"en": "Tax-free high-interest savings account for girl child", "hi": "बालिका के लिए कर-मुक्त उच्च ब्याज बचत खाता"},
            "department": "Ministry of Finance & Department of Posts",
            "level": "central",
            "state": None,
            "beneficiary_types": ["woman", "household"],
            "official_url": "https://www.nsiindia.gov.in/",
            "verification_status": "verified",
            "rules": [],
            "documents": [
                {"code": "birth_cert", "name_translations": {"en": "Girl Child Birth Certificate", "hi": "बालिका का जन्म प्रमाण पत्र"}, "is_mandatory": True},
            ],
        },
        {
            "code": "PMAY_GRAMIN",
            "sector_code": "housing",
            "title_translations": {"en": "Pradhan Mantri Awaas Yojana - Gramin", "hi": "प्रधानमंत्री आवास योजना - ग्रामीण", "mr": "प्रधानमंत्री आवास योजना - ग्रामीण"},
            "description_translations": {"en": "Financial assistance to rural houseless families and those living in kutcha/dilapidated houses.", "hi": "ग्रामीण बेघर और कच्चे मकान में रहने वाले परिवारों को पक्के घर के लिए सहायता।", "mr": "ग्रामीण बेघर व कच्च्या घरात राहणाऱ्या कुटुंबांना पक्क्या घरासाठी अर्थसहाय्य."},
            "benefit_summary_translations": {"en": "₹1.20 lakh – ₹1.30 lakh housing grant", "hi": "₹1.20 लाख – ₹1.30 लाख आवास सहायता"},
            "department": "Ministry of Rural Development",
            "level": "central",
            "state": None,
            "beneficiary_types": ["household", "farmer", "worker"],
            "official_url": "https://pmayg.nic.in/",
            "verification_status": "verified",
            "rules": [],
            "documents": [
                {"code": "job_card_or_secc", "name_translations": {"en": "MGNREGA Job Card / SECC Record"}, "is_mandatory": True},
            ],
        },
        {
            "code": "PM_MUDRA",
            "sector_code": "business_entrepreneurship",
            "title_translations": {"en": "Pradhan Mantri MUDRA Yojana (PMMY)", "hi": "प्रधानमंत्री मुद्रा योजना", "mr": "प्रधानमंत्री मुद्रा योजना"},
            "description_translations": {"en": "Collateral-free micro-credit loans (Shishu, Kishore, Tarun) up to Rs 10 lakh for small businesses.", "hi": "छोटे व्यवसायों के लिए ₹10 लाख तक का बिना गारंटी सूक्ष्म ऋण।", "mr": "लहान व्यवसायांसाठी ₹१० लाखांपर्यंत तारणमुक्त सूक्ष्म कर्ज."},
            "benefit_summary_translations": {"en": "Collateral-free business loans up to ₹10 lakh", "hi": "₹10 लाख तक बिना गारंटी ऋण"},
            "department": "Ministry of Finance (DFS)",
            "level": "central",
            "state": None,
            "beneficiary_types": ["entrepreneur", "woman"],
            "official_url": "https://www.mudra.org.in/",
            "verification_status": "verified",
            "rules": [
                {"rule_type": "inclusion", "field_path": "age", "operator": "gte", "expected_value": {"value": 18}, "description_translations": {"en": "Applicant must be at least 18 years old"}},
            ],
            "documents": [
                {"code": "business_plan", "name_translations": {"en": "Business Activity / Udyam Registration"}, "is_mandatory": True},
            ],
        },
        {
            "code": "ATAL_PENSION",
            "sector_code": "banking_insurance",
            "title_translations": {"en": "Atal Pension Yojana (APY)", "hi": "अटल पेंशन योजना", "mr": "अटल पेन्शन योजना"},
            "description_translations": {"en": "Guaranteed minimum monthly pension of Rs 1,000 to Rs 5,000 after age 60 for unorganized sector workers.", "hi": "असंगठित क्षेत्र के श्रमिकों के लिए 60 वर्ष की आयु के बाद ₹1,000 से ₹5,000 मासिक पेंशन।", "mr": "असंघटित क्षेत्रातील कामगारांसाठी वयाच्या ६० नंतर ₹१,००० ते ₹५,००० मासिक पेन्शन."},
            "benefit_summary_translations": {"en": "₹1,000–₹5,000/month guaranteed pension", "hi": "₹1,000–₹5,000/माह गारंटीकृत पेंशन"},
            "department": "PFRDA, Ministry of Finance",
            "level": "central",
            "state": None,
            "beneficiary_types": ["worker", "farmer", "entrepreneur"],
            "official_url": "https://www.npscra.nsdl.co.in/scheme-details.php",
            "verification_status": "verified",
            "rules": [
                {"rule_type": "inclusion", "field_path": "age", "operator": "gte", "expected_value": {"value": 18}, "description_translations": {"en": "Minimum age 18 years"}},
                {"rule_type": "inclusion", "field_path": "age", "operator": "lte", "expected_value": {"value": 40}, "description_translations": {"en": "Maximum enrollment age 40 years"}},
            ],
            "documents": [],
        },
        {
            "code": "MGNREGA",
            "sector_code": "employment",
            "title_translations": {"en": "MGNREGA Wage Employment Guarantee", "hi": "मनरेगा रोजगार गारंटी योजना", "mr": "मनरेगा रोजगार हमी योजना"},
            "description_translations": {"en": "Guarantees 100 days of wage employment per financial year to rural households.", "hi": "ग्रामीण परिवारों को प्रति वित्तीय वर्ष 100 दिनों के वेतन रोजगार की गारंटी।", "mr": "ग्रामीण कुटुंबांना प्रति आर्थिक वर्ष १०० दिवसांच्या मजुरी रोजगाराची हमी."},
            "benefit_summary_translations": {"en": "100 days guaranteed wage employment/year", "hi": "प्रति वर्ष 100 दिन रोजगार गारंटी"},
            "department": "Ministry of Rural Development",
            "level": "central",
            "state": None,
            "beneficiary_types": ["worker", "household", "farmer"],
            "official_url": "https://nrega.nic.in/",
            "verification_status": "verified",
            "rules": [
                {"rule_type": "inclusion", "field_path": "age", "operator": "gte", "expected_value": {"value": 18}, "description_translations": {"en": "Adult household member (>= 18 years)"}},
            ],
            "documents": [],
        },
        {
            "code": "NSAP_OLD_AGE",
            "sector_code": "social_welfare",
            "title_translations": {"en": "Indira Gandhi National Old Age Pension (NSAP)", "hi": "राष्ट्रीय वृद्धावस्था पेंशन योजना", "mr": "राष्ट्रीय वृद्धापकाळ निवृत्तीवेतन योजना"},
            "description_translations": {"en": "Monthly pension assistance for senior citizens belonging to Below Poverty Line households.", "hi": "गरीबी रेखा से नीचे के वरिष्ठ नागरिकों को मासिक पेंशन सहायता।", "mr": "दारिद्र्यरेषेखालील ज्येष्ठ नागरिकांना मासिक निवृत्तीवेतन सहाय्य."},
            "benefit_summary_translations": {"en": "Monthly senior citizen pension", "hi": "मासिक वरिष्ठ नागरिक पेंशन"},
            "department": "Ministry of Rural Development",
            "level": "central",
            "state": None,
            "beneficiary_types": ["senior_citizen"],
            "official_url": "https://nsap.nic.in/",
            "verification_status": "verified",
            "rules": [
                {"rule_type": "inclusion", "field_path": "age", "operator": "gte", "expected_value": {"value": 60}, "description_translations": {"en": "Age >= 60 years"}},
            ],
            "documents": [],
        },
        {
            "code": "JJM_RURAL_WATER",
            "sector_code": "infrastructure",
            "title_translations": {"en": "Jal Jeevan Mission (Har Ghar Jal)", "hi": "जल जीवन मिशन (हर घर जल)", "mr": "जल जीवन मिशन (हर घर जल)"},
            "description_translations": {"en": "Functional household tap water connection to every rural household.", "hi": "प्रत्येक ग्रामीण घर में नल से जल कनेक्शन उपलब्ध कराना।", "mr": "प्रत्येक ग्रामीण घरात नळ जोडणीद्वारे स्वच्छ पाणी."},
            "benefit_summary_translations": {"en": "Household tap water connection", "hi": "घरेलू नल जल कनेक्शन"},
            "department": "Ministry of Jal Shakti",
            "level": "central",
            "state": None,
            "beneficiary_types": ["household"],
            "official_url": "https://jaljeevanmission.gov.in/",
            "verification_status": "verified",
            "rules": [],
            "documents": [],
        },
        {
            "code": "SBM_GRAMIN",
            "sector_code": "energy_sanitation",
            "title_translations": {"en": "Swachh Bharat Mission (Gramin)", "hi": "स्वच्छ भारत मिशन (ग्रामीण)", "mr": "स्वच्छ भारत अभियान (ग्रामीण)"},
            "description_translations": {"en": "Incentive for construction of individual household latrines in rural areas.", "hi": "ग्रामीण क्षेत्रों में व्यक्तिगत शौचालय निर्माण हेतु प्रोत्साहन राशि।", "mr": "ग्रामीण भागात वैयक्तिक शौचालय बांधकामासाठी प्रोत्साहन अनुदान."},
            "benefit_summary_translations": {"en": "₹12,000 household sanitation incentive", "hi": "₹12,000 शौचालय निर्माण प्रोत्साहन"},
            "department": "Department of Drinking Water & Sanitation",
            "level": "central",
            "state": None,
            "beneficiary_types": ["household"],
            "official_url": "https://swachhbharatmission.ddws.gov.in/",
            "verification_status": "verified",
            "rules": [],
            "documents": [],
        },
        {
            "code": "TRIFED_VANDHAN",
            "sector_code": "tribal_minority",
            "title_translations": {"en": "Van Dhan Vikas Yojana (TRIFED)", "hi": "वन धन विकास योजना", "mr": "वन धन विकास योजना"},
            "description_translations": {"en": "Value addition and market linkage for minor forest produce gathered by tribal communities.", "hi": "जनजातीय समुदायों द्वारा एकत्रित लघु वनोपज का मूल्य संवर्धन और विपणन।", "mr": "आदिवासी समुदायांच्या गौण वनोपजाचे मूल्यवर्धन व बाजारपेठ जोडणी."},
            "benefit_summary_translations": {"en": "Training, equipment & MSP support for MFP", "hi": "प्रशिक्षण, उपकरण एवं न्यूनतम समर्थन मूल्य"},
            "department": "Ministry of Tribal Affairs (TRIFED)",
            "level": "central",
            "state": None,
            "beneficiary_types": ["worker", "entrepreneur"],
            "official_url": "https://trifed.tribal.gov.in/",
            "verification_status": "verified",
            "rules": [],
            "documents": [],
        },
        {
            "code": "UDID_ADIP",
            "sector_code": "senior_disability",
            "title_translations": {"en": "ADIP Scheme & UDID Card for Divyangjan", "hi": "एडिप योजना एवं यूडीआईडी कार्ड", "mr": "एडीआयपी योजना व यूडीआयडी कार्ड"},
            "description_translations": {"en": "Free or subsidized assistive devices and unique disability ID card for Persons with Disabilities.", "hi": "दिव्यांगजनों को निःशुल्क या रियायती सहायक उपकरण एवं विशिष्ट पहचान पत्र।", "mr": "दिव्यांग व्यक्तींसाठी मोफत किंवा सवलतीच्या दरात सहाय्यक साधने व ओळखपत्र."},
            "benefit_summary_translations": {"en": "Assistive aids & appliances grant", "hi": "सहायक उपकरण अनुदान"},
            "department": "Department of Empowerment of Persons with Disabilities",
            "level": "central",
            "state": None,
            "beneficiary_types": ["senior_citizen", "household"],
            "official_url": "https://www.swavlambancard.gov.in/",
            "verification_status": "verified",
            "rules": [],
            "documents": [],
        },
        {
            "code": "PM_JAN_DHAN",
            "sector_code": "digital_inclusion",
            "title_translations": {"en": "Pradhan Mantri Jan Dhan Yojana (PMJDY)", "hi": "प्रधानमंत्री जन धन योजना", "mr": "प्रधानमंत्री जन धन योजना"},
            "description_translations": {"en": "Zero-balance basic savings bank account with RuPay debit card and accidental insurance cover.", "hi": "रुपे डेबिट कार्ड और दुर्घटना बीमा के साथ जीरो-बैलेंस बैंक खाता।", "mr": "रुपे डेबिट कार्ड व अपघात विम्यासह झिरो-बॅलन्स बँक खाते."},
            "benefit_summary_translations": {"en": "Zero-balance account + ₹2 lakh accident cover", "hi": "जीरो-बैलेंस खाता + ₹2 लाख दुर्घटना बीमा"},
            "department": "Department of Financial Services",
            "level": "central",
            "state": None,
            "beneficiary_types": ["general", "farmer", "woman", "worker"],
            "official_url": "https://pmjdy.gov.in/",
            "verification_status": "verified",
            "rules": [],
            "documents": [],
        },
        {
            "code": "PM_MATSYA_SAMPADA",
            "sector_code": "fisheries_livestock",
            "title_translations": {"en": "Pradhan Mantri Matsya Sampada Yojana", "hi": "प्रधानमंत्री मत्स्य संपदा योजना", "mr": "प्रधानमंत्री मत्स्य संपदा योजना"},
            "description_translations": {"en": "Subsidy and infrastructure support for sustainable fisheries and aquaculture development.", "hi": "मत्स्य पालन एवं जलीय कृषि विकास के लिए अनुदान एवं बुनियादी ढांचा सहायता।", "mr": "मत्स्यव्यवसाय व जलसंवर्धन विकासासाठी अनुदान व पायाभूत सुविधा मदत."},
            "benefit_summary_translations": {"en": "40%–60% capital subsidy for fisheries", "hi": "मत्स्य पालन पर 40%–60% पूंजी अनुदान"},
            "department": "Department of Fisheries",
            "level": "central",
            "state": None,
            "beneficiary_types": ["farmer", "entrepreneur"],
            "official_url": "https://pmmsy.dof.gov.in/",
            "verification_status": "verified",
            "rules": [],
            "documents": [],
        },
        {
            "code": "DELHI_UT_MERIT_SCHOLARSHIP",
            "sector_code": "education",
            "title_translations": {"en": "NCT Delhi Merit-cum-Means Scholarship (UT)", "hi": "दिल्ली मेरिट-कम-मीन्स छात्रवृत्ति (UT)", "mr": "दिल्ली गुणवत्ता-नि-उत्पन्न शिष्यवृत्ती (UT)"},
            "description_translations": {"en": "Fee reimbursement for eligible undergraduate students residing in NCT of Delhi.", "hi": "दिल्ली के पात्र स्नातक छात्रों के लिए शुल्क प्रतिपूर्ति योजना।", "mr": "दिल्लीतील पात्र पदवी विद्यार्थ्यांसाठी शुल्क प्रतिपूर्ती योजना."},
            "benefit_summary_translations": {"en": "Up to 100% tuition fee reimbursement", "hi": "100% तक ट्यूशन शुल्क प्रतिपूर्ति"},
            "department": "Directorate of Higher Education, Govt. of NCT of Delhi",
            "level": "ut",
            "state": "Delhi",
            "beneficiary_types": ["student"],
            "official_url": "https://edistrict.delhigovt.nic.in/",
            "verification_status": "verified",
            "rules": [
                {"rule_type": "inclusion", "field_path": "state", "operator": "eq", "expected_value": {"value": "Delhi"}, "description_translations": {"en": "Resident of NCT of Delhi"}},
            ],
            "documents": [],
        },
        {
            "code": "UNVERIFIED_DRAFT_SCHEME",
            "sector_code": "social_welfare",
            "title_translations": {"en": "Pending State Welfare Notice (Unverified)", "hi": "लंबित राज्य कल्याण सूचना (असत्यापित)", "mr": "प्रलंबित राज्य कल्याण सूचना (असत्यापित)"},
            "description_translations": {"en": "Draft scheme record awaiting official portal verification before recommendation.", "hi": "आधिकारिक पोर्टल सत्यापन की प्रतीक्षा में मसौदा योजना।", "mr": "अधिकृत पोर्टल पडताळणीच्या प्रतीक्षेत असलेली मसुदा योजना."},
            "benefit_summary_translations": {"en": "Pending verification"},
            "department": "State Welfare Department",
            "level": "state",
            "state": "Maharashtra",
            "beneficiary_types": ["general"],
            "official_url": "https://mahadbt.maharashtra.gov.in/",
            "verification_status": "unverified",
            "rules": [],
            "documents": [],
        },
    ]

    for item in multi_schemes:
        if db.query(Scheme).filter_by(code=item["code"]).first():
            continue
        sec = sector_map[item.pop("sector_code")]
        rules = item.pop("rules")
        docs = item.pop("documents")
        sch = Scheme(
            sector_id=sec.id,
            verified_at=now if item["verification_status"] == "verified" else None,
            current_version=1,
            is_active=True,
            **item,
        )
        db.add(sch)
        db.flush()
        db.add(
            SchemeVersion(
                scheme_id=sch.id,
                version_number=1,
                snapshot={"code": sch.code, "sector": sec.code, "level": sch.level},
                change_summary="Initial multi-sector verified seed",
            )
        )
        for r in rules:
            db.add(SchemeRule(scheme_id=sch.id, version_number=1, **r))
        for d in docs:
            db.add(SchemeDocument(scheme_id=sch.id, **d))

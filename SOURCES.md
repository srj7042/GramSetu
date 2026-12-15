# Verified Data & Knowledge Sources

All scheme records and agricultural advisories seeded or indexed in GramSetu reference official public portals. GramSetu never assumes an unverified third-party government API exists; each scheme record stores `official_url`, `verification_status`, `verified_at`, `source_last_checked_at`, `source_check_status`, `source_check_http_status`, and `scheme_versions`. Admins can trigger live HTTP reachability checks via `POST /api/v1/admin/schemes/{id}/verify-source` and manually verify portal terms before marking a scheme `verified`.

## Multi-Sector Scheme Portals (15 Sectors)
1. **Agriculture & Allied:** PM-KISAN (`https://pmkisan.gov.in/`), PMFBY (`https://pmfby.gov.in/`), Namo Shetkari (`https://mahadbt.maharashtra.gov.in/`)
2. **Education & Scholarships:** National Scholarship Portal (`https://scholarships.gov.in/`), NCT Delhi Merit-cum-Means (`https://edistrict.delhigovt.nic.in/`)
3. **Healthcare & Nutrition:** Ayushman Bharat PM-JAY (`https://pmjay.gov.in/`)
4. **Women & Child Welfare:** Sukanya Samriddhi Yojana (`https://www.nsiindia.gov.in/`)
5. **Housing & Shelter:** PM Awaas Yojana - Gramin (`https://pmayg.nic.in/`)
6. **Banking & Insurance:** Atal Pension Yojana (`https://www.npscra.nsdl.co.in/scheme-details.php`)
7. **Business & Entrepreneurship:** PM MUDRA Yojana (`https://www.mudra.org.in/`)
8. **Employment & Skills:** MGNREGA (`https://nrega.nic.in/`)
9. **Social Welfare & Pensions:** NSAP Old Age Pension (`https://nsap.nic.in/`)
10. **Infrastructure & Water:** Jal Jeevan Mission (`https://jaljeevanmission.gov.in/`)
11. **Clean Energy & Sanitation:** Swachh Bharat Mission Gramin (`https://swachhbharatmission.ddws.gov.in/`)
12. **Tribal & Minority Welfare:** TRIFED Van Dhan (`https://trifed.tribal.gov.in/`)
13. **Senior Citizens & Disability:** ADIP & UDID (`https://www.swavlambancard.gov.in/`)
14. **Digital & Financial Inclusion:** PM Jan Dhan Yojana (`https://pmjdy.gov.in/`)
15. **Fisheries & Livestock:** PM Matsya Sampada Yojana (`https://pmmsy.dof.gov.in/`)

## Agricultural Knowledge Sources
- **Wheat Rust Integrated Management Advisory** — ICAR-IIWBR (`https://iiwbr.icar.gov.in/`)
- **Rice Blast Management Advisory (Hindi)** — ICAR-NRRI (`https://icar-nrri.in/`)

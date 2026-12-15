# GramSetu Architecture

## Modular Monolith
GramSetu is structured as a single FastAPI modular monolith paired with a Next.js App Router PWA:

- `authentication`: Argon2 password hashing, JWT in `HttpOnly`, `SameSite=Lax` cookies, RBAC (`farmer`, `admin`), Postgres RLS context binding (`set_rls_user`).
- `farmers`, `farms`, `crops`: Normalized farmer profiles, multiple farm plots, and dynamic crop/language catalogues.
- `schemes` & `eligibility`: Deterministic rule engine (`inclusion`/`exclusion` rules, missing-information detection, expired/unverified lifecycle filtering). No LLM is used for eligibility decisions.
- `crop_intelligence`: OpenCV image validation (size, MIME, decode, resolution, Laplacian blur, luminance), JPEG compression + thumbnailing, private local storage with HMAC-signed URLs, configurable `crop_models` ONNX registry, honest `model_unavailable` / `unsupported_crop` / `low_confidence` states, and `expert_escalations`.
- `knowledge`: PDF (`pypdf`) and text ingestion, multilingual sentence-aware chunking, SHA-256 deduplication, 384-d embeddings, and `pgvector` cosine retrieval.
- `language` & `assistant`: Script + lexical language detection (`en`, `hi`, `mr`), BHASHINI provider adapter with browser Web Speech and text-only fallbacks, intent routing (`scheme_query`, `crop_advice`), pesticide dosage safety guard, and conversation persistence.
- `administration`: Admin-only endpoints for scheme/rule versioning, model registry toggling, knowledge ingestion, escalation review, system settings, and `audit_logs`.

## Security Controls
- Same-origin Next.js `/api/v1/*` BFF rewrite keeps `HttpOnly` session cookies off client JS (`localStorage`/`sessionStorage` never store tokens).
- `Content-Security-Policy`, `X-Frame-Options: SAMEORIGIN`, `X-Content-Type-Options: nosniff`, and `X-Request-ID` tracing.
- Strict path-traversal protection in `LocalPrivateStorage`.
- Sliding-window rate limiting on API and auth endpoints.

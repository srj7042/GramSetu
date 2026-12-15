# GramSetu REST API (`/api/v1`)

Interactive OpenAPI documentation is served at `/api/v1/docs` and `/api/v1/openapi.json`.

## Endpoints
- **Health:** `GET /health`
- **Auth:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`
- **Farmers:** `GET /api/v1/farmers/me`, `PUT /api/v1/farmers/me`
- **Farms & Crops:** `GET /api/v1/farms`, `POST /api/v1/farms`, `PUT /api/v1/farms/{id}`, `DELETE /api/v1/farms/{id}`, `POST /api/v1/farms/{id}/crops`, `PATCH /api/v1/farms/{id}/crops/{crop_id}`
- **Catalogues:** `GET /api/v1/crops`, `GET /api/v1/languages`
- **Schemes & Eligibility:** `GET /api/v1/schemes`, `GET /api/v1/schemes/{id}`, `GET /api/v1/schemes/{id}/documents`, `POST /api/v1/schemes/match`, `GET /api/v1/schemes/eligibility-results`
- **Smart Krishi:** `GET /api/v1/crop-intelligence/models`, `POST /api/v1/crop-intelligence/analyze`, `GET /api/v1/crop-intelligence/history`, `POST /api/v1/crop-intelligence/escalate`, `GET /api/v1/crop-intelligence/media/{object_key}`
- **Knowledge RAG:** `GET /api/v1/knowledge/sources`, `GET /api/v1/knowledge/search`, `POST /api/v1/knowledge/ingest/text`, `POST /api/v1/knowledge/ingest/pdf`
- **Language:** `POST /api/v1/language/detect`, `GET /api/v1/language/voice-status`, `POST /api/v1/language/transcribe`
- **Assistant:** `GET /api/v1/assistant/conversations`, `POST /api/v1/assistant/conversations`, `GET /api/v1/assistant/conversations/{id}/messages`, `POST /api/v1/assistant/chat`
- **Admin:** `POST /api/v1/admin/schemes`, `PUT /api/v1/admin/schemes/{id}`, `POST /api/v1/admin/schemes/{id}/rules`, `GET /api/v1/admin/models`, `POST /api/v1/admin/models`, `PATCH /api/v1/admin/models/{id}/status`, `GET /api/v1/admin/escalations`, `PATCH /api/v1/admin/escalations/{id}`, `GET /api/v1/admin/settings`, `PUT /api/v1/admin/settings/{key}`, `GET /api/v1/admin/audit-logs`

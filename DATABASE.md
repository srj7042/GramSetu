# GramSetu Database Schema

Managed via Alembic (`backend/alembic/versions/`):
- `85760f06f622_initial_schema.py`: Creates all 20 normalized tables with UUID PKs, foreign keys, and indexes.
- `b1ec95182658_rls_and_vector_indexes.py`: Creates the HNSW cosine index on `knowledge_chunks.embedding` (`vector_cosine_ops`) and enables PostgreSQL Row-Level Security (RLS) policies on farmer-owned tables.

## Tables (20)
1. `users`
2. `farmer_profiles` (RLS)
3. `farms` (RLS)
4. `crops`
5. `farm_crops` (RLS)
6. `schemes`
7. `scheme_versions`
8. `scheme_rules`
9. `scheme_documents`
10. `eligibility_results` (RLS)
11. `crop_models`
12. `crop_diagnoses` (RLS)
13. `expert_escalations` (RLS)
14. `knowledge_documents`
15. `knowledge_chunks` (`Vector(384)` + HNSW index)
16. `conversations` (RLS)
17. `messages` (RLS)
18. `language_catalogue`
19. `system_settings`
20. `audit_logs`

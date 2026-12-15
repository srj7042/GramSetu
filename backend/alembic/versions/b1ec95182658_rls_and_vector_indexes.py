"""rls_and_vector_indexes

Revision ID: b1ec95182658
Revises: 85760f06f622
Create Date: 2026-12-15 12:35:00.000000

"""
from typing import Sequence, Union
from alembic import op

revision: str = "b1ec95182658"
down_revision: Union[str, Sequence[str], None] = "85760f06f622"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

FARMER_PROFILE_OWNED_TABLES = [
    "farms",
    "eligibility_results",
    "crop_diagnoses",
    "expert_escalations",
    "conversations",
]


def upgrade() -> None:
    # HNSW vector similarity index for pgvector
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_embedding_hnsw
        ON knowledge_chunks USING hnsw (embedding vector_cosine_ops)
        """
    )

    # Enable RLS on farmer-owned tables
    op.execute("ALTER TABLE farmer_profiles ENABLE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY farmer_profiles_owner_policy ON farmer_profiles
        USING (
            NULLIF(current_setting('app.current_user_id', true), '') IS NULL
            OR user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
        );
        """
    )

    for tbl in FARMER_PROFILE_OWNED_TABLES:
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(
            f"""
            CREATE POLICY {tbl}_owner_policy ON {tbl}
            USING (
                NULLIF(current_setting('app.current_user_id', true), '') IS NULL
                OR farmer_id IN (
                    SELECT id FROM farmer_profiles
                    WHERE user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
                )
            );
            """
        )

    op.execute("ALTER TABLE farm_crops ENABLE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY farm_crops_owner_policy ON farm_crops
        USING (
            NULLIF(current_setting('app.current_user_id', true), '') IS NULL
            OR farm_id IN (
                SELECT f.id FROM farms f
                JOIN farmer_profiles fp ON f.farmer_id = fp.id
                WHERE fp.user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
            )
        );
        """
    )

    op.execute("ALTER TABLE messages ENABLE ROW LEVEL SECURITY;")
    op.execute(
        """
        CREATE POLICY messages_owner_policy ON messages
        USING (
            NULLIF(current_setting('app.current_user_id', true), '') IS NULL
            OR conversation_id IN (
                SELECT c.id FROM conversations c
                JOIN farmer_profiles fp ON c.farmer_id = fp.id
                WHERE fp.user_id = NULLIF(current_setting('app.current_user_id', true), '')::uuid
            )
        );
        """
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS messages_owner_policy ON messages;")
    op.execute("ALTER TABLE messages DISABLE ROW LEVEL SECURITY;")

    op.execute("DROP POLICY IF EXISTS farm_crops_owner_policy ON farm_crops;")
    op.execute("ALTER TABLE farm_crops DISABLE ROW LEVEL SECURITY;")

    for tbl in FARMER_PROFILE_OWNED_TABLES:
        op.execute(f"DROP POLICY IF EXISTS {tbl}_owner_policy ON {tbl};")
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;")

    op.execute("DROP POLICY IF EXISTS farmer_profiles_owner_policy ON farmer_profiles;")
    op.execute("ALTER TABLE farmer_profiles DISABLE ROW LEVEL SECURITY;")

    op.execute("DROP INDEX IF EXISTS ix_knowledge_chunks_embedding_hnsw;")

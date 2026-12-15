import os

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://surajjaiswal@127.0.0.1:5432/gramsetu_test")
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-key-at-least-32-chars-long")
os.environ.setdefault("SIGNED_URL_SECRET", "test-signed-url-secret-key-at-least-32-chars")
os.environ.setdefault("APP_ENV", "test")

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from app.core.config import get_settings
from app.core.database import get_engine, get_session_factory
from app.main import app
from app.models import Crop, LanguageCatalogue


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    get_settings.cache_clear()
    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")

    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        if not db.query(LanguageCatalogue).filter_by(code="en").first():
            db.add(LanguageCatalogue(code="en", name_english="English", name_native="English", script="Latin", ui_strings={}))
        if not db.query(LanguageCatalogue).filter_by(code="hi").first():
            db.add(LanguageCatalogue(code="hi", name_english="Hindi", name_native="हिन्दी", script="Devanagari", ui_strings={}))
        if not db.query(Crop).filter_by(code="wheat").first():
            db.add(Crop(code="wheat", season="rabi", category="cereal", name_translations={"en": "Wheat", "hi": "गेहूं"}))
        db.commit()
    finally:
        db.close()

    yield


@pytest.fixture(autouse=True)
def clean_user_tables():
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE audit_logs, messages, conversations, expert_escalations, "
                "crop_diagnoses, eligibility_results, farm_crops, farms, farmer_profiles, users CASCADE"
            )
        )
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c

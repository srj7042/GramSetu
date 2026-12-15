import uuid
from datetime import date, datetime
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.users_farms import TimestampMixin


class Sector(Base, TimestampMixin):
    __tablename__ = "sectors"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name_translations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    description_translations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    display_order: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    schemes: Mapped[list["Scheme"]] = relationship(back_populates="sector")


class Scheme(Base, TimestampMixin):
    __tablename__ = "schemes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    sector_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sectors.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title_translations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    description_translations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    benefit_summary_translations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    department: Mapped[str] = mapped_column(String(200), nullable=False)
    level: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # central, state, ut
    state: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    beneficiary_types: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    official_url: Mapped[str] = mapped_column(Text, nullable=False)
    application_start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    application_end_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="unverified", nullable=False, index=True
    )  # verified, unverified, expired
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_check_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    source_check_http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_check_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)

    sector: Mapped["Sector | None"] = relationship(back_populates="schemes")
    versions: Mapped[list["SchemeVersion"]] = relationship(back_populates="scheme", cascade="all, delete-orphan")
    rules: Mapped[list["SchemeRule"]] = relationship(back_populates="scheme", cascade="all, delete-orphan")
    documents: Mapped[list["SchemeDocument"]] = relationship(back_populates="scheme", cascade="all, delete-orphan")


class SchemeVersion(Base, TimestampMixin):
    __tablename__ = "scheme_versions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    scheme: Mapped["Scheme"] = relationship(back_populates="versions")

    __table_args__ = (UniqueConstraint("scheme_id", "version_number", name="uq_scheme_version"),)


class SchemeRule(Base, TimestampMixin):
    __tablename__ = "scheme_rules"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    rule_type: Mapped[str] = mapped_column(String(20), nullable=False)  # inclusion, exclusion
    field_path: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g. state, total_land_acres, crops
    operator: Mapped[str] = mapped_column(String(32), nullable=False)  # eq, neq, in, lte, gte, contains_any, is_true
    expected_value: Mapped[dict] = mapped_column(JSONB, nullable=False)  # {"value": ...}
    description_translations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    scheme: Mapped["Scheme"] = relationship(back_populates="rules")


class SchemeDocument(Base, TimestampMixin):
    __tablename__ = "scheme_documents"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name_translations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    notes_translations: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    scheme: Mapped["Scheme"] = relationship(back_populates="documents")


class EligibilityResult(Base, TimestampMixin):
    __tablename__ = "eligibility_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    farmer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("farmer_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("schemes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scheme_version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    matching_criteria: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    failed_criteria: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    missing_information: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    next_recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (Index("ix_elig_farmer_scheme", "farmer_id", "scheme_id"),)

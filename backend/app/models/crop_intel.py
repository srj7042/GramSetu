import uuid
from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.users_farms import TimestampMixin


class CropModel(Base, TimestampMixin):
    __tablename__ = "crop_models"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[str] = mapped_column(String(40), nullable=False)
    artifact_path: Mapped[str] = mapped_column(Text, nullable=False)
    supported_crops: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    supported_classes: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    input_dimensions: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)  # {"width": 224, "height": 224}
    preprocessing_config: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    label_mapping: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    evaluation_metrics: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    dataset_provenance: Mapped[str] = mapped_column(Text, nullable=False)
    license: Mapped[str] = mapped_column(String(120), nullable=False)
    confidence_threshold: Mapped[float] = mapped_column(Float, default=0.65, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    __table_args__ = (UniqueConstraint("name", "version", name="uq_crop_model_name_version"),)


class CropDiagnosis(Base, TimestampMixin):
    __tablename__ = "crop_diagnoses"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    farmer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("farmer_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    farm_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("farms.id", ondelete="SET NULL"), nullable=True
    )
    crop_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    model_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("crop_models.id", ondelete="SET NULL"), nullable=True
    )
    model_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    image_object_key: Mapped[str] = mapped_column(Text, nullable=False)
    thumbnail_object_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    quality_checks: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(
        String(40), nullable=False, index=True
    )  # diagnosed, low_confidence, unsupported_crop, model_unavailable, quality_rejected
    predicted_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    uncertainty_warning: Mapped[str | None] = mapped_column(Text, nullable=True)
    citations: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)


class ExpertEscalation(Base, TimestampMixin):
    __tablename__ = "expert_escalations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    farmer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("farmer_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    diagnosis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("crop_diagnoses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    farmer_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="open", nullable=False, index=True)  # open, reviewed, closed
    expert_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

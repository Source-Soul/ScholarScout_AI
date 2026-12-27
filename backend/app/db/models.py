"""Relational schema for ScholarScout AI (Supabase Free PostgreSQL / local PostgreSQL)."""

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, PortableEmbeddingVector


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserProfile(Base):
    """Applicant profile linked to Supabase auth.users.id (or local UUID in tests)."""

    __tablename__ = "user_profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str | None] = mapped_column(String(320), unique=True, nullable=True, index=True)
    full_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="user", index=True)

    # Eligibility matching attributes
    citizenship_country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    residence_country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    education_level: Mapped[str | None] = mapped_column(String(60), nullable=True)
    field_of_study: Mapped[str | None] = mapped_column(String(120), nullable=True)
    gpa: Mapped[float | None] = mapped_column(Float, nullable=True)
    gpa_scale: Mapped[float | None] = mapped_column(Float, nullable=True, default=4.0)
    english_test_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    english_test_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    preferred_countries: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    financial_need: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    saved_scholarships: Mapped[list["SavedScholarship"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    applications: Mapped[list["ApplicationTracking"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class ScholarshipSource(Base):
    """Official scholarship source registry (prioritized over ad-hoc search)."""

    __tablename__ = "scholarship_sources"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    base_url: Mapped[str] = mapped_column(String(1000), unique=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    # priority order: government, university, international, research_institution, official_announcement
    priority_rank: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    feed_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    sitemap_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    crawl_interval_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=24)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_status: Mapped[str] = mapped_column(String(30), nullable=False, default="unavailable")
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    scholarships: Mapped[list["Scholarship"]] = relationship(back_populates="source")


class Scholarship(Base):
    """Core scholarship record with mandatory source traceability and reliability status."""

    __tablename__ = "scholarships"
    __table_args__ = (
        Index("ix_scholarships_status_deadline", "application_status", "deadline_at"),
        Index("ix_scholarships_verification_active", "verification_status", "is_active"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(220), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    degree_levels: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    fields_of_study: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    funding_type: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Mandatory source traceability
    official_source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    application_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("scholarship_sources.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # Never invent deadlines — keep nullable when official source does not specify one.
    deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    deadline_text: Mapped[str | None] = mapped_column(String(200), nullable=True)

    # Application state: open | upcoming | closed | expired | rolling | unknown
    application_status: Mapped[str] = mapped_column(String(30), nullable=False, default="unknown", index=True)
    # Reliability state: verified | needs_verification | unavailable
    verification_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="needs_verification", index=True
    )
    missing_information: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    source: Mapped["ScholarshipSource | None"] = relationship(back_populates="scholarships")
    requirements: Mapped[list["EligibilityRequirement"]] = relationship(
        back_populates="scholarship", cascade="all, delete-orphan"
    )
    deadlines: Mapped[list["ApplicationDeadline"]] = relationship(
        back_populates="scholarship", cascade="all, delete-orphan"
    )
    verifications: Mapped[list["VerificationHistory"]] = relationship(
        back_populates="scholarship", cascade="all, delete-orphan"
    )
    embeddings: Mapped[list["ScholarshipEmbedding"]] = relationship(
        back_populates="scholarship", cascade="all, delete-orphan"
    )


class EligibilityRequirement(Base):
    """Structured eligibility rule extracted from official guidelines."""

    __tablename__ = "eligibility_requirements"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scholarship_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requirement_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    label: Mapped[str] = mapped_column(String(255), nullable=False)
    operator: Mapped[str | None] = mapped_column(String(30), nullable=True)
    value_json: Mapped[dict[str, Any] | list[Any] | None] = mapped_column(JSON, nullable=True)
    is_mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    source_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    scholarship: Mapped["Scholarship"] = relationship(back_populates="requirements")


class ApplicationDeadline(Base):
    """Individual application rounds/deadlines linked to a scholarship."""

    __tablename__ = "application_deadlines"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scholarship_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    round_name: Mapped[str] = mapped_column(String(120), nullable=False, default="Main round")
    opens_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closes_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    timezone_name: Mapped[str | None] = mapped_column(String(60), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="unknown")
    source_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    scholarship: Mapped["Scholarship"] = relationship(back_populates="deadlines")


class VerificationHistory(Base):
    """Audit trail of official source checks and detected changes."""

    __tablename__ = "verification_history"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scholarship_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=True, index=True
    )
    source_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("scholarship_sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, index=True
    )
    previous_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    new_status: Mapped[str] = mapped_column(String(30), nullable=False)
    http_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    change_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    scholarship: Mapped["Scholarship | None"] = relationship(back_populates="verifications")


class SavedScholarship(Base):
    """User-saved scholarships (protected by Supabase RLS auth.uid() = user_id)."""

    __tablename__ = "saved_scholarships"
    __table_args__ = (UniqueConstraint("user_id", "scholarship_id", name="uq_saved_user_scholarship"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scholarship_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    user: Mapped["UserProfile"] = relationship(back_populates="saved_scholarships")
    scholarship: Mapped["Scholarship"] = relationship()


class ApplicationTracking(Base):
    """Personal application progress tracking (protected by Supabase RLS)."""

    __tablename__ = "application_tracking"
    __table_args__ = (UniqueConstraint("user_id", "scholarship_id", name="uq_tracking_user_scholarship"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scholarship_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    stage: Mapped[str] = mapped_column(String(30), nullable=False, default="interested", index=True)
    target_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    checklist: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    user: Mapped["UserProfile"] = relationship(back_populates="applications")
    scholarship: Mapped["Scholarship"] = relationship()


class ScholarshipEmbedding(Base):
    """Local sentence-transformers/all-MiniLM-L6-v2 (384-d) vector chunks."""

    __tablename__ = "scholarship_embeddings"
    __table_args__ = (
        UniqueConstraint("scholarship_id", "chunk_index", "model_name", name="uq_embedding_chunk"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scholarship_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    model_name: Mapped[str] = mapped_column(
        String(120), nullable=False, default="sentence-transformers/all-MiniLM-L6-v2"
    )
    embedding: Mapped[list[float]] = mapped_column(PortableEmbeddingVector(384), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)

    scholarship: Mapped["Scholarship"] = relationship(back_populates="embeddings")


class JobRunLog(Base):
    """Background APScheduler run and failure audit log (Phase 8)."""

    __tablename__ = "job_run_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    job_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    items_processed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

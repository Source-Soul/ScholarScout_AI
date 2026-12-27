"""Initial ScholarScout AI schema with portable pgvector support.

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2026-12-27
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.db.base import PortableEmbeddingVector

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    is_postgres = bind.dialect.name == "postgresql"

    if is_postgres:
        # Enable pgvector extension where supported (Supabase Free includes pgvector).
        op.execute(sa.text("CREATE EXTENSION IF NOT EXISTS vector"))

    op.create_table(
        "user_profiles",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("full_name", sa.String(length=200), nullable=True),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="user"),
        sa.Column("citizenship_country", sa.String(length=100), nullable=True),
        sa.Column("residence_country", sa.String(length=100), nullable=True),
        sa.Column("education_level", sa.String(length=60), nullable=True),
        sa.Column("field_of_study", sa.String(length=120), nullable=True),
        sa.Column("gpa", sa.Float(), nullable=True),
        sa.Column("gpa_scale", sa.Float(), nullable=True, server_default="4.0"),
        sa.Column("english_test_type", sa.String(length=30), nullable=True),
        sa.Column("english_test_score", sa.Float(), nullable=True),
        sa.Column("preferred_countries", sa.JSON(), nullable=False),
        sa.Column("financial_need", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_user_profiles_email", "user_profiles", ["email"], unique=True)
    op.create_index("ix_user_profiles_role", "user_profiles", ["role"])

    op.create_table(
        "scholarship_sources",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("base_url", sa.String(length=1000), nullable=False),
        sa.Column("source_type", sa.String(length=50), nullable=False),
        sa.Column("priority_rank", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("feed_url", sa.String(length=1000), nullable=True),
        sa.Column("sitemap_url", sa.String(length=1000), nullable=True),
        sa.Column("country", sa.String(length=100), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("crawl_interval_hours", sa.Integer(), nullable=False, server_default="24"),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_status", sa.String(length=30), nullable=False, server_default="unavailable"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("base_url", name="uq_scholarship_sources_base_url"),
    )
    op.create_index("ix_scholarship_sources_source_type", "scholarship_sources", ["source_type"])
    op.create_index("ix_scholarship_sources_country", "scholarship_sources", ["country"])
    op.create_index("ix_scholarship_sources_is_active", "scholarship_sources", ["is_active"])

    op.create_table(
        "scholarships",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=220), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("provider", sa.String(length=255), nullable=False),
        sa.Column("country", sa.String(length=100), nullable=True),
        sa.Column("degree_levels", sa.JSON(), nullable=False),
        sa.Column("fields_of_study", sa.JSON(), nullable=False),
        sa.Column("funding_type", sa.String(length=60), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("official_source_url", sa.String(length=1000), nullable=False),
        sa.Column("application_url", sa.String(length=1000), nullable=True),
        sa.Column(
            "source_id",
            sa.Uuid(),
            sa.ForeignKey("scholarship_sources.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deadline_text", sa.String(length=200), nullable=True),
        sa.Column("application_status", sa.String(length=30), nullable=False, server_default="unknown"),
        sa.Column(
            "verification_status",
            sa.String(length=30),
            nullable=False,
            server_default="needs_verification",
        ),
        sa.Column("missing_information", sa.JSON(), nullable=False),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_scholarships_slug", "scholarships", ["slug"], unique=True)
    op.create_index("ix_scholarships_title", "scholarships", ["title"])
    op.create_index("ix_scholarships_country", "scholarships", ["country"])
    op.create_index("ix_scholarships_funding_type", "scholarships", ["funding_type"])
    op.create_index("ix_scholarships_source_id", "scholarships", ["source_id"])
    op.create_index("ix_scholarships_deadline_at", "scholarships", ["deadline_at"])
    op.create_index("ix_scholarships_application_status", "scholarships", ["application_status"])
    op.create_index("ix_scholarships_verification_status", "scholarships", ["verification_status"])
    op.create_index("ix_scholarships_content_hash", "scholarships", ["content_hash"])
    op.create_index("ix_scholarships_is_active", "scholarships", ["is_active"])
    op.create_index(
        "ix_scholarships_status_deadline", "scholarships", ["application_status", "deadline_at"]
    )
    op.create_index(
        "ix_scholarships_verification_active", "scholarships", ["verification_status", "is_active"]
    )

    op.create_table(
        "eligibility_requirements",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "scholarship_id",
            sa.Uuid(),
            sa.ForeignKey("scholarships.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("requirement_type", sa.String(length=40), nullable=False),
        sa.Column("label", sa.String(length=255), nullable=False),
        sa.Column("operator", sa.String(length=30), nullable=True),
        sa.Column("value_json", sa.JSON(), nullable=True),
        sa.Column("is_mandatory", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("source_excerpt", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_eligibility_requirements_scholarship_id", "eligibility_requirements", ["scholarship_id"]
    )
    op.create_index(
        "ix_eligibility_requirements_requirement_type",
        "eligibility_requirements",
        ["requirement_type"],
    )

    op.create_table(
        "application_deadlines",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "scholarship_id",
            sa.Uuid(),
            sa.ForeignKey("scholarships.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("round_name", sa.String(length=120), nullable=False, server_default="Main round"),
        sa.Column("opens_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closes_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("timezone_name", sa.String(length=60), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="unknown"),
        sa.Column("source_url", sa.String(length=1000), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_application_deadlines_scholarship_id", "application_deadlines", ["scholarship_id"]
    )
    op.create_index("ix_application_deadlines_closes_at", "application_deadlines", ["closes_at"])

    op.create_table(
        "verification_history",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "scholarship_id",
            sa.Uuid(),
            sa.ForeignKey("scholarships.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "source_id",
            sa.Uuid(),
            sa.ForeignKey("scholarship_sources.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("previous_status", sa.String(length=30), nullable=True),
        sa.Column("new_status", sa.String(length=30), nullable=False),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("change_detected", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("notes", sa.Text(), nullable=True),
    )
    op.create_index(
        "ix_verification_history_scholarship_id", "verification_history", ["scholarship_id"]
    )
    op.create_index("ix_verification_history_source_id", "verification_history", ["source_id"])
    op.create_index("ix_verification_history_checked_at", "verification_history", ["checked_at"])

    op.create_table(
        "saved_scholarships",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("user_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "scholarship_id",
            sa.Uuid(),
            sa.ForeignKey("scholarships.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "scholarship_id", name="uq_saved_user_scholarship"),
    )
    op.create_index("ix_saved_scholarships_user_id", "saved_scholarships", ["user_id"])
    op.create_index(
        "ix_saved_scholarships_scholarship_id", "saved_scholarships", ["scholarship_id"]
    )

    op.create_table(
        "application_tracking",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("user_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "scholarship_id",
            sa.Uuid(),
            sa.ForeignKey("scholarships.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("stage", sa.String(length=30), nullable=False, server_default="interested"),
        sa.Column("target_deadline", sa.DateTime(timezone=True), nullable=True),
        sa.Column("checklist", sa.JSON(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "scholarship_id", name="uq_tracking_user_scholarship"),
    )
    op.create_index("ix_application_tracking_user_id", "application_tracking", ["user_id"])
    op.create_index(
        "ix_application_tracking_scholarship_id", "application_tracking", ["scholarship_id"]
    )
    op.create_index("ix_application_tracking_stage", "application_tracking", ["stage"])

    op.create_table(
        "scholarship_embeddings",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "scholarship_id",
            sa.Uuid(),
            sa.ForeignKey("scholarships.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("chunk_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("chunk_text", sa.Text(), nullable=False),
        sa.Column(
            "model_name",
            sa.String(length=120),
            nullable=False,
            server_default="sentence-transformers/all-MiniLM-L6-v2",
        ),
        sa.Column("embedding", PortableEmbeddingVector(384), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "scholarship_id", "chunk_index", "model_name", name="uq_embedding_chunk"
        ),
    )
    op.create_index(
        "ix_scholarship_embeddings_scholarship_id", "scholarship_embeddings", ["scholarship_id"]
    )

    if is_postgres:
        # Cosine similarity index (HNSW works well even on small tables with pgvector >= 0.5).
        op.execute(
            sa.text(
                "CREATE INDEX IF NOT EXISTS ix_scholarship_embeddings_hnsw "
                "ON scholarship_embeddings USING hnsw (embedding vector_cosine_ops)"
            )
        )

    op.create_table(
        "job_run_logs",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("job_name", sa.String(length=120), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("items_processed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
    )
    op.create_index("ix_job_run_logs_job_name", "job_run_logs", ["job_name"])
    op.create_index("ix_job_run_logs_status", "job_run_logs", ["status"])


def downgrade() -> None:
    op.drop_table("job_run_logs")
    op.drop_table("scholarship_embeddings")
    op.drop_table("application_tracking")
    op.drop_table("saved_scholarships")
    op.drop_table("verification_history")
    op.drop_table("application_deadlines")
    op.drop_table("eligibility_requirements")
    op.drop_table("scholarships")
    op.drop_table("scholarship_sources")
    op.drop_table("user_profiles")

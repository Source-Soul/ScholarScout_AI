"""Pydantic schemas for user profile, saved scholarships, and application tracking."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

ApplicationStage = Literal[
    "interested",
    "preparing",
    "submitted",
    "shortlisted",
    "accepted",
    "rejected",
    "withdrawn",
]


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str | None = None
    full_name: str | None = None
    role: str
    citizenship_country: str | None = None
    residence_country: str | None = None
    education_level: str | None = None
    field_of_study: str | None = None
    gpa: float | None = None
    gpa_scale: float | None = None
    english_test_type: str | None = None
    english_test_score: float | None = None
    preferred_countries: list[str] = Field(default_factory=list)
    financial_need: bool | None = None
    updated_at: datetime


class UserProfileUpdate(BaseModel):
    """Allowed profile fields (explicitly excludes 'role' and 'id')."""

    full_name: str | None = Field(default=None, max_length=200)
    citizenship_country: str | None = Field(default=None, max_length=100)
    residence_country: str | None = Field(default=None, max_length=100)
    education_level: str | None = Field(default=None, max_length=60)
    field_of_study: str | None = Field(default=None, max_length=120)
    gpa: float | None = Field(default=None, ge=0.0, le=10.0)
    gpa_scale: float | None = Field(default=None, ge=1.0, le=10.0)
    english_test_type: str | None = Field(default=None, max_length=30)
    english_test_score: float | None = Field(default=None, ge=0.0, le=120.0)
    preferred_countries: list[str] | None = Field(default=None, max_length=20)
    financial_need: bool | None = None


class SavedScholarshipCreate(BaseModel):
    scholarship_id: UUID
    notes: str | None = Field(default=None, max_length=1000)


class SavedScholarshipResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scholarship_id: UUID
    notes: str | None = None
    created_at: datetime


class ApplicationTrackingUpsert(BaseModel):
    stage: ApplicationStage = "interested"
    target_deadline: datetime | None = None
    checklist: list[dict[str, Any]] = Field(default_factory=list, max_length=30)
    notes: str | None = Field(default=None, max_length=2000)


class ApplicationTrackingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scholarship_id: UUID
    stage: str
    target_deadline: datetime | None = None
    checklist: list[dict[str, Any]] = Field(default_factory=list)
    notes: str | None = None
    updated_at: datetime

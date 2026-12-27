"""Authenticated user profile, saved scholarships, application tracking, and admin DB status."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import get_current_user, require_admin
from app.db.models import (
    ApplicationTracking,
    SavedScholarship,
    Scholarship,
    ScholarshipSource,
    UserProfile,
)
from app.db.session import get_db
from app.schemas.profile import (
    ApplicationTrackingResponse,
    ApplicationTrackingUpsert,
    SavedScholarshipCreate,
    SavedScholarshipResponse,
    UserProfileResponse,
    UserProfileUpdate,
)

router = APIRouter()


@router.get("/profile/me", response_model=UserProfileResponse, tags=["profile"])
def read_my_profile(user: UserProfile = Depends(get_current_user)) -> UserProfile:
    """Return the authenticated user's profile."""
    return user


@router.patch("/profile/me", response_model=UserProfileResponse, tags=["profile"])
def update_my_profile(
    payload: UserProfileUpdate,
    db: Session = Depends(get_db),
    user: UserProfile = Depends(get_current_user),
) -> UserProfile:
    """Update allowed eligibility profile fields (role cannot be modified here)."""
    updates = payload.model_dump(exclude_unset=True)
    for field_name, value in updates.items():
        setattr(user, field_name, value)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/saved", response_model=list[SavedScholarshipResponse], tags=["saved"])
def list_saved_scholarships(
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: UserProfile = Depends(get_current_user),
) -> list[SavedScholarship]:
    stmt = (
        select(SavedScholarship)
        .where(SavedScholarship.user_id == user.id)
        .order_by(SavedScholarship.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt))


@router.post(
    "/saved",
    response_model=SavedScholarshipResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["saved"],
)
def save_scholarship(
    payload: SavedScholarshipCreate,
    db: Session = Depends(get_db),
    user: UserProfile = Depends(get_current_user),
) -> SavedScholarship:
    scholarship = db.get(Scholarship, payload.scholarship_id)
    if scholarship is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scholarship not found.")

    existing = db.scalar(
        select(SavedScholarship).where(
            SavedScholarship.user_id == user.id,
            SavedScholarship.scholarship_id == payload.scholarship_id,
        )
    )
    if existing is not None:
        existing.notes = payload.notes
        db.commit()
        db.refresh(existing)
        return existing

    record = SavedScholarship(
        user_id=user.id,
        scholarship_id=payload.scholarship_id,
        notes=payload.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.delete(
    "/saved/{scholarship_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["saved"],
)
def remove_saved_scholarship(
    scholarship_id: UUID,
    db: Session = Depends(get_db),
    user: UserProfile = Depends(get_current_user),
) -> None:
    record = db.scalar(
        select(SavedScholarship).where(
            SavedScholarship.user_id == user.id,
            SavedScholarship.scholarship_id == scholarship_id,
        )
    )
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved item not found.")
    db.delete(record)
    db.commit()


@router.get("/applications", response_model=list[ApplicationTrackingResponse], tags=["applications"])
def list_applications(
    limit: int = Query(default=25, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    user: UserProfile = Depends(get_current_user),
) -> list[ApplicationTracking]:
    stmt = (
        select(ApplicationTracking)
        .where(ApplicationTracking.user_id == user.id)
        .order_by(ApplicationTracking.updated_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt))


@router.put(
    "/applications/{scholarship_id}",
    response_model=ApplicationTrackingResponse,
    tags=["applications"],
)
def upsert_application(
    scholarship_id: UUID,
    payload: ApplicationTrackingUpsert,
    db: Session = Depends(get_db),
    user: UserProfile = Depends(get_current_user),
) -> ApplicationTracking:
    scholarship = db.get(Scholarship, scholarship_id)
    if scholarship is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scholarship not found.")

    record = db.scalar(
        select(ApplicationTracking).where(
            ApplicationTracking.user_id == user.id,
            ApplicationTracking.scholarship_id == scholarship_id,
        )
    )
    if record is None:
        record = ApplicationTracking(
            user_id=user.id,
            scholarship_id=scholarship_id,
            stage=payload.stage,
            target_deadline=payload.target_deadline,
            checklist=payload.checklist,
            notes=payload.notes,
        )
        db.add(record)
    else:
        record.stage = payload.stage
        record.target_deadline = payload.target_deadline
        record.checklist = payload.checklist
        record.notes = payload.notes

    db.commit()
    db.refresh(record)
    return record


@router.get("/admin/db-summary", tags=["admin"])
def admin_database_summary(
    db: Session = Depends(get_db),
    _: UserProfile = Depends(require_admin),
) -> dict[str, int]:
    """Admin-only table count overview (protected by DB-backed RBAC)."""
    return {
        "user_profiles": int(db.scalar(select(func.count(UserProfile.id))) or 0),
        "scholarship_sources": int(db.scalar(select(func.count(ScholarshipSource.id))) or 0),
        "scholarships": int(db.scalar(select(func.count(Scholarship.id))) or 0),
        "saved_scholarships": int(db.scalar(select(func.count(SavedScholarship.id))) or 0),
        "application_tracking": int(db.scalar(select(func.count(ApplicationTracking.id))) or 0),
    }

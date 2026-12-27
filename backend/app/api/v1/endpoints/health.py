"""Health and subsystem readiness endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.db.session import check_database_status
from app.schemas.status import ComponentStatus, HealthResponse, SystemStatusResponse

router = APIRouter()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


@router.get("/health", response_model=HealthResponse, tags=["system"])
async def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return fast liveness status without hitting external dependencies."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=_utc_now(),
    )


@router.get("/status", response_model=SystemStatusResponse, tags=["system"])
def system_status(
    settings: Settings = Depends(get_settings),
) -> SystemStatusResponse:
    """Report honest readiness state for every subsystem (no secret leakage)."""
    db_status = check_database_status()

    components = {
        "backend": ComponentStatus(
            state="online",
            detail="FastAPI backend is running locally.",
            configured=True,
        ),
        "database": db_status,
        "auth": ComponentStatus(
            state="online"
            if (settings.supabase_jwt_secret.strip() or settings.supabase_url.strip())
            else "not_configured",
            detail=(
                "Supabase JWT verification is configured."
                if (settings.supabase_jwt_secret.strip() or settings.supabase_url.strip())
                else "Authentication provider is not configured on this server yet."
            ),
            configured=bool(settings.supabase_jwt_secret.strip() or settings.supabase_url.strip()),
        ),
        "ollama": ComponentStatus(
            state="not_configured" if not settings.ollama_enabled else "offline",
            detail=(
                "Local Ollama LLM integration is scheduled for Phase 3."
                if not settings.ollama_enabled
                else f"Ollama configured for model '{settings.ollama_model}'; probe added in Phase 3."
            ),
            configured=settings.ollama_enabled,
        ),
        "research": ComponentStatus(
            state="not_configured",
            detail="Official-source web research agent is scheduled for Phase 5.",
            configured=False,
        ),
        "scheduler": ComponentStatus(
            state="not_configured" if not settings.scheduler_enabled else "offline",
            detail=(
                "APScheduler background monitoring is scheduled for Phase 8."
                if not settings.scheduler_enabled
                else "Scheduler flag enabled; jobs are registered in Phase 8."
            ),
            configured=settings.scheduler_enabled,
        ),
    }

    mode = "degraded" if db_status.state != "online" else "foundation"
    notice = (
        "Database is not connected yet. Add your Supabase Free PostgreSQL URL in backend/.env "
        "to activate persistent profiles, saved scholarships, and search."
        if db_status.state != "online"
        else "Phase 2 database and auth are connected. Local Ollama AI (Phase 3) and research (Phase 5) are next."
    )

    return SystemStatusResponse(
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=_utc_now(),
        mode=mode,
        components=components,
        notice=notice,
    )

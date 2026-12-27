"""Portable SQLAlchemy engine, session factory, and safe live health probe."""

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.status import ComponentStatus

logger = get_logger(__name__)


def normalize_database_url(raw_url: str) -> str:
    """Ensure PostgreSQL URLs use the psycopg v3 SQLAlchemy driver."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def _build_engine(url: str) -> Engine:
    normalized = normalize_database_url(url)
    kwargs: dict = {
        "pool_pre_ping": True,
        "future": True,
    }
    if normalized.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        # Small connection pool friendly to Supabase Free PostgreSQL limits.
        kwargs["pool_size"] = 5
        kwargs["max_overflow"] = 5
        kwargs["pool_timeout"] = 10
        kwargs["connect_args"] = {"connect_timeout": 5}
    return create_engine(normalized, **kwargs)


@lru_cache(maxsize=1)
def get_engine() -> Engine | None:
    """Lazily create and cache the SQLAlchemy engine when DATABASE_URL is configured."""
    settings = get_settings()
    if not settings.database_configured:
        return None
    return _build_engine(settings.database_url)


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session] | None:
    engine = get_engine()
    if engine is None:
        return None
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def reset_db_cache() -> None:
    """Dispose cached engine (used by tests or after config changes)."""
    if get_engine.cache_info().currsize > 0:
        engine = get_engine()
        if engine is not None:
            engine.dispose()
    get_session_factory.cache_clear()
    get_engine.cache_clear()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a DB session or raising 503 if unconfigured."""
    from fastapi import HTTPException, status

    factory = get_session_factory()
    if factory is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured. Please try again when Supabase PostgreSQL is connected.",
        )

    db = factory()
    try:
        yield db
    finally:
        db.close()


def check_database_status() -> ComponentStatus:
    """Run a lightweight SELECT 1 probe without leaking connection details."""
    settings = get_settings()
    if not settings.database_configured:
        return ComponentStatus(
            state="not_configured",
            detail="Database connection is not configured yet.",
            configured=False,
        )

    engine = get_engine()
    if engine is None:
        return ComponentStatus(
            state="not_configured",
            detail="Database engine could not be initialized.",
            configured=False,
        )

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            dialect = conn.dialect.name
        label = "PostgreSQL" if dialect == "postgresql" else dialect.upper()
        return ComponentStatus(
            state="online",
            detail=f"Connected to {label} database.",
            configured=True,
        )
    except SQLAlchemyError as exc:
        logger.warning("Database health probe failed: %s", type(exc).__name__)
        return ComponentStatus(
            state="unavailable",
            detail="Database is configured but currently unreachable. Check network or Supabase project status.",
            configured=True,
        )
    except Exception as exc:
        logger.warning("Unexpected database probe error: %s", type(exc).__name__)
        return ComponentStatus(
            state="unavailable",
            detail="Database connectivity check failed.",
            configured=True,
        )

"""SQLAlchemy declarative base and portable custom column types."""

from typing import Any

from sqlalchemy import JSON
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator, UserDefinedType


class PgVector(UserDefinedType):
    """Lightweight pgvector column type without requiring an extra binary dependency."""

    cache_ok = True

    def __init__(self, dimensions: int = 384) -> None:
        self.dimensions = dimensions

    def get_col_spec(self, **kw: Any) -> str:
        return f"vector({self.dimensions})"


class PortableEmbeddingVector(TypeDecorator):
    """Uses PostgreSQL pgvector(dim) when on Postgres, JSON list elsewhere (e.g. SQLite tests)."""

    impl = JSON
    cache_ok = True

    def __init__(self, dimensions: int = 384) -> None:
        super().__init__()
        self.dimensions = dimensions

    def load_dialect_impl(self, dialect: Any):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PgVector(self.dimensions))
        return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: list[float] | None, dialect: Any):
        if value is None:
            return None
        if dialect.name == "postgresql":
            return "[" + ",".join(f"{float(v):.8f}" for v in value) + "]"
        return [float(v) for v in value]

    def process_result_value(self, value: Any, dialect: Any):
        if value is None:
            return None
        if isinstance(value, str):
            stripped = value.strip().strip("[]")
            if not stripped:
                return []
            return [float(item) for item in stripped.split(",")]
        return [float(item) for item in value]


class Base(DeclarativeBase):
    """Base class for all ORM models."""

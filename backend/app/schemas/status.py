"""Health, subsystem status, and graceful degradation schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ComponentState = Literal["online", "offline", "not_configured", "unavailable"]


class ComponentStatus(BaseModel):
    """Status snapshot for a single subsystem (never leaks secrets or internal URLs)."""

    state: ComponentState
    detail: str
    configured: bool = False


class HealthResponse(BaseModel):
    """Lightweight liveness check used by local probes and Cloudflare Tunnel checks."""

    status: Literal["ok"] = "ok"
    service: str
    version: str
    environment: str
    timestamp: datetime


class SystemStatusResponse(BaseModel):
    """Readiness overview supporting honest graceful degradation on the frontend."""

    service: str
    version: str
    environment: str
    timestamp: datetime
    mode: Literal["foundation", "degraded", "full"] = "foundation"
    components: dict[str, ComponentStatus] = Field(default_factory=dict)
    notice: str | None = None

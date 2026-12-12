from pydantic import BaseModel


class HostOut(BaseModel):
    """A host as returned by the API."""

    id: int
    name: str
    type: str
    url: str | None = None
    host: str | None = None
    port: int | None = None


class HostStats(BaseModel):
    """Statistics of one host for a time window."""

    host_id: int
    name: str
    hours: int
    total_checks: int
    uptime_percent: float | None = None
    avg_response_ms: float | None = None
    max_response_ms: float | None = None


class LogSummary(BaseModel):
    """Summary of a log file."""

    total_entries: int
    by_level: dict[str, int]
    errors_by_hour: dict[int, int]
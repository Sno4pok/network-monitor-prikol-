from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query

from app.database import get_all_hosts, get_host, get_host_stats, init_db
from app.log_parser import count_by_level, errors_by_hour, parse_file
from app.schemas import HostOut, HostStats, LogSummary

LOG_PATH = "sample_logs/app.log"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Code before `yield` runs once, when the server starts."""
    init_db()
    yield


app = FastAPI(
    title="Network Monitor",
    description="Service for monitoring availability of hosts and websites.",
    version="0.2.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict:
    """Simple endpoint to check that the service is running."""
    return {"status": "ok"}


@app.get("/hosts", response_model=list[HostOut])
def list_hosts():
    """Return all monitored hosts."""
    return get_all_hosts()


@app.get("/hosts/{host_id}/stats", response_model=HostStats)
def host_stats(host_id: int, hours: int = Query(24, ge=1, le=720)):
    """Return uptime and response time statistics of one host."""
    host = get_host(host_id)
    if host is None:
        raise HTTPException(status_code=404, detail="Host not found")
    stats = get_host_stats(host_id, hours)
    return {"host_id": host_id, "name": host["name"], "hours": hours, **stats}


@app.get("/logs/summary", response_model=LogSummary)
def logs_summary():
    """Return a summary of the sample log file."""
    try:
        entries = parse_file(LOG_PATH)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Log file not found")
    return {
        "total_entries": len(entries),
        "by_level": dict(count_by_level(entries)),
        "errors_by_hour": errors_by_hour(entries),
    }
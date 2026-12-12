from fastapi import FastAPI

app = FastAPI(
    title="Network Monitor",
    description="Service for monitoring availability of hosts and websites.",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict:
    """Checking"""
    return {"status": "ok"}
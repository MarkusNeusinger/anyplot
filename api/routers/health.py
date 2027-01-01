"""Health and info endpoints."""

import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.origin_gate import header_verdict
from api.version import APP_VERSION
from core.database import get_db


logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])

# How long `/health/ready` waits for the database before it answers 503. Below
# the uptime check's own 10 s (infra/monitoring/setup.sh), so a database that
# hangs reads as a 503 and not as a check that timed out, and far below
# asyncpg's 60 s connect timeout, which would hold one of this service's 40
# request slots for a minute per probe. The answer can take about two seconds
# more, the time SQLAlchemy gives a dead pooled connection to close.
READY_TIMEOUT_S = 3.0
_NO_STORE = "private, no-store"


@router.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Welcome to anyplot API", "version": APP_VERSION, "docs": "/docs", "health": "/health"}


@router.get("/health")
async def health_check(request: Request):
    """Health check endpoint for Cloud Run — and the one place the origin gate
    can be observed.

    `origin_gate` reports what `api/origin_gate.py` makes of THIS request —
    `off` · `off-seen` · `ok` · `missing` · `mismatch`. `/health` is exempt from
    the gate, so the answer comes back on every route into the service: the
    `api.` host, the apex `/api/*` Worker, the site's nginx, the raw `run.app`.
    That is what makes the rollout measurable instead of a leap — with the
    Transform Rule already stamping but the gate still off, every path that must
    keep working has to answer `off-seen` before the switch is thrown. It
    reports the verdict, never the value, and tells a caller nothing about its
    own request it did not already know.
    """
    return JSONResponse(
        content={
            "status": "healthy",
            "service": "anyplot-api",
            "version": APP_VERSION,
            "origin_gate": header_verdict(request),
        },
        status_code=200,
    )


@router.get("/health/ready")
async def ready(response: Response, db: AsyncSession | None = Depends(get_db)) -> dict[str, str]:
    """Whether this service can do its job right now: 200 when the database answers, else 503.

    `/health` says that the process is up and stays green with the database gone. The
    catalogue's own routes hide a dead database too: they answer from the in-memory cache,
    and some of them from static metadata. So this is the path an uptime check has to ask
    (`infra/monitoring/`).

    Unlike `/health` it is not exempt from the origin gate. It costs a database round trip,
    so an open copy on the raw `run.app` address would be a way to load the instance past the
    edge. The check asks through `https://api.anyplot.ai`, as a visitor's browser does.

    Both answers are `no-store`: the edge caches this host by rule, and a cached "ready" is
    the one answer that must not outlive the moment it was given.
    """
    response.headers["Cache-Control"] = _NO_STORE
    try:
        if db is None:
            raise RuntimeError("no database session")
        await asyncio.wait_for(db.execute(text("SELECT 1")), READY_TIMEOUT_S)
    except Exception as exc:
        # The type only: a driver's message can carry the host and the user.
        logger.warning("not ready: the database did not answer (%s)", type(exc).__name__)
        # Raised, not returned: `get_db` rolls back on an exception and would
        # commit on a normal return, over a connection that is dead.
        raise HTTPException(503, detail="the database does not answer", headers={"Cache-Control": _NO_STORE}) from exc
    return {"status": "ready"}


@router.get("/hello/{name}")
async def hello(name: str):
    """Simple hello endpoint for testing."""
    return {"message": f"Hello, {name}!", "service": "anyplot"}

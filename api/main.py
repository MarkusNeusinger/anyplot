"""
FastAPI backend for anyplot platform.

AI-powered plotting examples that work with YOUR data.
"""

# Load .env file FIRST, before any other imports that might read env vars.
# The path is explicit: a bare load_dotenv() walks up from this file and, in a
# git worktree under .claude/worktrees/, reaches the main checkout's .env with
# the production credentials.
from pathlib import Path  # noqa: E402, I001

from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

import asyncio  # noqa: E402
import logging  # noqa: E402
from contextlib import asynccontextmanager, suppress  # noqa: E402

from fastapi import FastAPI, HTTPException, Request, Response  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from starlette.middleware.gzip import GZipMiddleware  # noqa: E402

from api import machine_reads, search_misses  # noqa: E402
from api.body_limit import BodyLimitMiddleware, ClientGoneFilter, LargeBodies  # noqa: E402
from api.cache import cache_key, get_or_set_cache  # noqa: E402
from api.exceptions import (  # noqa: E402
    AnyplotException,
    anyplot_exception_handler,
    generic_exception_handler,
    http_exception_handler,
    request_validation_exception_handler,
)
from api.mcp.server import mcp_server  # noqa: E402
from api.origin_gate import OriginSecretMiddleware  # noqa: E402
from api.routers import (  # noqa: E402
    agent_public_router,
    agent_router,
    debug_router,
    download_router,
    feedback_router,
    health_router,
    insights_router,
    languages_router,
    libraries_router,
    og_images_router,
    plots_router,
    preview_router,
    proxy_router,
    search_router,
    seo_router,
    specs_router,
    stats_router,
)
from api.routers.agent import (  # noqa: E402
    BODY_PREFIXES,
    BODY_RULES,
    LARGE_BODY_STALL_S,
    LARGE_BODY_TOTAL_S,
    LOCAL_ORIGIN_REGEX,
    MAX_LARGE_BODIES,
    AgentHTTPError,
    agent_http_error_handler,
)
from api.routers.languages import _refresh_languages  # noqa: E402
from api.routers.libraries import _refresh_libraries  # noqa: E402
from api.routers.plots import _refresh_filter_all  # noqa: E402
from api.routers.specs import _refresh_specs_list, _refresh_specs_map  # noqa: E402
from api.routers.stats import _refresh_stats  # noqa: E402
from api.security_headers import stamp as stamp_security_headers  # noqa: E402
from api.version import APP_VERSION  # noqa: E402
from core.config import settings  # noqa: E402
from core.constants import LANGUAGES_METADATA, LIBRARIES_METADATA  # noqa: E402
from core.database import close_db, init_db, is_db_configured  # noqa: E402
from core.images import has_text_shaping  # noqa: E402
from core.service_logs import keep_content_out_of_logs  # noqa: E402


# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
# Its INFO line names every upstream URL, and the agents service's URLs hold the chat's session id.
logging.getLogger("httpx").setLevel(logging.WARNING)
keep_content_out_of_logs()
logger = logging.getLogger(__name__)


# Create MCP HTTP app (needed for lifespan integration).
# stateless_http is passed EXPLICITLY: the env-var route
# (FASTMCP_STATELESS_HTTP, formerly setdefault'ed in api/mcp/server.py) never
# engaged because fastmcp's Settings are instantiated at import time, before
# that line ran. Without stateless mode every MCP session is pinned to the
# Cloud Run instance that created it — with max-instances=3 and no session
# affinity, a session's second request could land elsewhere and fail with
# "Missing session ID" (verified live).
mcp_http_app = mcp_server.http_app(path="/", stateless_http=True)
# The MCP transport logs a client that goes away mid-body as an error of its
# own, with a traceback. The body bound ends a body it cuts off the same way,
# so without this every refusal on /mcp would be written as a fault of the service.
logging.getLogger("mcp.server.streamable_http").addFilter(ClientGoneFilter())


# Strong reference to the running prewarm task. asyncio keeps only a weak
# reference to a task, so without this the prewarm could be garbage-collected
# mid-flight; it also gives the shutdown path something to cancel before the
# DB engine goes away.
_prewarm_task: asyncio.Task[None] | None = None


async def _prewarm_cache() -> None:
    """Populate the in-memory cache for the endpoints the frontend hits on
    page load: the four AppDataProvider metadata calls (/stats, /libraries,
    /languages, /specs) plus the two heaviest user-facing payloads — the
    gallery (/plots/filter → `filter:all`, the index every filter is computed
    from; the MCP tools read it too) and the /map page (/specs/map) — which
    would otherwise take the full cold-cache DB roundtrip for the first visitor
    of every new instance.

    The cache lives per Cloud Run instance, so every new instance that comes
    up from autoscale or a cold start would otherwise force its first user
    to wait on the full DB roundtrip — which is exactly the user-reported
    "manchmal echt lange" on the NumbersStrip and the /specs page.

    It runs as a BACKGROUND task, scheduled by `_start_prewarm` from the
    lifespan, not awaited there. uvicorn runs the lifespan to completion
    before it binds the socket, so an awaited prewarm sat inside every cold
    start: a stable 2.0–3.6 s of an ~11 s start (197 starts measured on
    2026-09-10), paid by Cloud Run's startup probe and by whichever request
    was already pinned to the starting instance. Each key goes through
    `get_or_set_cache`, so a request that arrives first computes the key
    itself under the per-key lock and the prewarm finds it cached; the two
    never run the same query twice or reset each other's refresh clock.

    Failures here are non-fatal: log and continue. A failed prewarm just
    means the first user request takes the cold-cache path it would have
    taken without this hook.
    """
    # Ordered lightest-first so the cheap metadata endpoints are warm even
    # while the two heavy payloads are still being computed.
    refreshers = (
        ("stats", _refresh_stats),
        ("libraries", _refresh_libraries),
        ("languages", _refresh_languages),
        ("specs_list", _refresh_specs_list),
        ("specs_map", _refresh_specs_map),
        ("filter:all", _refresh_filter_all),
    )
    for key, factory in refreshers:
        try:
            await get_or_set_cache(cache_key(key), factory)
            logger.info("Cache prewarm: %s OK", key)
        except Exception:
            logger.warning("Cache prewarm failed for %s — falling back to lazy load", key, exc_info=True)


def _start_prewarm() -> asyncio.Task[None]:
    """Schedule `_prewarm_cache` as a task and keep the strong reference."""
    global _prewarm_task
    _prewarm_task = asyncio.create_task(_prewarm_cache(), name="cache-prewarm")
    return _prewarm_task


async def _stop_prewarm() -> None:
    """Cancel a prewarm that is still running, so it cannot touch a closed DB engine."""
    global _prewarm_task
    task, _prewarm_task = _prewarm_task, None
    if task is not None and not task.done():
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle."""
    logger.info("Starting anyplot API...")

    # Text shaping decides whether the OG cards carry MonoLisa's italic swashes
    # (`ss01`) and kerning at all — log it once so a degraded image is visible
    # in Cloud Run logs instead of only in a pixel diff of the served PNG.
    if has_text_shaping():
        logger.info("Text shaping (libraqm): available")
    else:
        logger.error("Text shaping (libraqm): MISSING — OG images render unkerned and without MonoLisa swashes")

    # Initialize database connection
    if is_db_configured():
        try:
            await init_db()
            logger.info("Database connection initialized")
            # Scheduled, not awaited: the port opens while the prewarm runs.
            # `init_db()` stays awaited above — a request must never arrive
            # before the engine exists. See `_prewarm_cache` for the numbers.
            _start_prewarm()
            # The search misses' retention delete, once at start and in the
            # background, so it does not wait for a miss (production only).
            search_misses.start_purge()
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")

    # Initialize MCP server lifespan
    async with mcp_http_app.lifespan(app):
        logger.info("MCP server initialized")
        yield

    # Cleanup: stop a prewarm that is still in flight BEFORE the engine it
    # would query is disposed.
    logger.info("Shutting down anyplot API...")
    await _stop_prewarm()
    await close_db()


# Create FastAPI application. Identity fields derive from the package version
# and the canonical registry — the hardcoded "1.0.0" / "9 libraries" pair had
# drifted three releases and six libraries behind reality. `servers` makes the
# spec self-contained: without it, a client handed only openapi.json has no
# base URL to resolve the relative paths against.
app = FastAPI(
    title="anyplot API",
    description=(
        "Backend API for anyplot.ai — the open plot catalogue across "
        f"{len(LIBRARIES_METADATA)} libraries in {len(LANGUAGES_METADATA)} languages."
    ),
    version=APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    servers=[{"url": "https://api.anyplot.ai", "description": "Production"}],
)

# Register exception handlers
app.add_exception_handler(AnyplotException, anyplot_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, request_validation_exception_handler)
# The agent BFF's own error shape, `{"detail": code, "ref": request id}`
# (api/routers/agent.py, docs/reference/api.md § Agent chat).
app.add_exception_handler(AgentHTTPError, agent_http_error_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# The middleware stack, written innermost-first because `add_middleware` and
# `@app.middleware` both wrap what is already there — so reading this file from
# here down gives the order a request actually travels, in reverse:
#
#   security headers → cache headers → CORS → origin gate → machine reads → gzip → body bound → router
#
# (`HeadAsGetMiddleware`, `MCPTrailingSlashMiddleware` and
# `ForwardedProtoMiddleware` wrap the whole app further out still; all three
# only rewrite the scope.)
#
# Three of those positions are load-bearing:
#
# * The body bound inside the origin gate, so a caller that bypasses the edge
#   is refused before a length is even looked at, and inside CORS, so a
#   browser can read the 413. None of the layers outside it reads a body. It
#   sends its refusal itself, so it does not depend on how a layer or an app
#   inside it treats an error.
# * The origin gate directly inside CORS, so a 403 from it still carries the
#   headers a browser needs to read it as a 403 rather than as an opaque
#   network error — and OUTSIDE the machine-read writer, so a refused request
#   can never write a line. A caller on the direct `run.app` URL with a crawler
#   user agent would otherwise turn each of its own refusals into a counted
#   read.
# * The cache-header middleware stays OUTSIDE CORS, because its `setdefault`
#   for the /og/ cards is what keeps CORSMiddleware's own header when the
#   request came from an allowlisted origin — it has to run after CORS on the
#   way out.

# Bound every request body before anything reads it (api/body_limit.py). Every
# path takes the small default. The agent lanes answer a body above it with the
# code the chat page reads from their routes, and two routes of each lane carry
# data, a paste and an uploaded file: those get the body each needs
# (api/routers/agent.py BODY_RULES), and their large bodies are taken a few at
# a time, each with a limit on how long it may take to arrive.
app.add_middleware(
    BodyLimitMiddleware,
    prefixes=BODY_PREFIXES,
    rules=BODY_RULES,
    large=LargeBodies(places=MAX_LARGE_BODIES, stall_s=LARGE_BODY_STALL_S, body_s=LARGE_BODY_TOTAL_S),
)

# Enable GZip compression for responses > 500 bytes
# This significantly reduces payload size for JSON API responses
# (e.g., /plots/filter: 301KB -> ~40KB with gzip)
# Note: GZip must be added before CORS so compression happens before CORS headers are added
app.add_middleware(GZipMiddleware, minimum_size=500)


# Write one content-free line per request a crawler, an AI assistant or the
# site's prerender hop makes (api/machine_reads.py, docs/reference/machine-readers.md).
#
# A middleware rather than a router dependency: a dependency runs BEFORE the
# handler and cannot see the response, so every 404 would be recorded as a
# successful read. The status matters — an assistant asking for a URL that no
# longer exists is a signal worth keeping, it just is not a page view. `/mcp/`
# is skipped here and written per JSON-RPC request by the MCP server's own
# middleware, so nothing is counted twice.
@app.middleware("http")
async def record_machine_read(request: Request, call_next):
    """Write the machine-read line of a request the API answered; a person's request writes nothing.

    Requests, not reads: the status is on the line rather than filtered on, so a
    404 is visible as a miss instead of counted as a page view. Synchronous and
    local: one `logger.info` to stdout, no task and no network call. A handler
    that raises reaches the client as the registered handler's 500, built
    outside this stack, so its line is written here as a 500 before the
    exception travels on.
    """
    try:
        response: Response = await call_next(request)
    except Exception:
        machine_reads.record(request, 500)
        raise
    machine_reads.record(request, response.status_code)
    return response


# Close the direct `*.run.app` door: require the header the Cloudflare edge
# stamps. Dormant until ORIGIN_SECRET is set on the service, which is both the
# rollout order and the rollback (api/origin_gate.py).
app.add_middleware(OriginSecretMiddleware)

# Configure CORS. Origins come from settings.cors_origins (single source of
# truth — a hardcoded list here previously left https://www.anyplot.ai out
# even though config promised it); the regex additionally allows any
# localhost port for local dev servers.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    # Shared with the agent BFF's Origin check, so the two cannot drift.
    allow_origin_regex=LOCAL_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    # Mcp-Session-Id: MCP session tracking. X-Request-Id: the agent BFF's
    # reference id, readable by the chat page when it runs cross-origin (dev).
    # Retry-After: the SPA's apiGet waits as long as a 429/503 asks (it is not
    # CORS-safelisted, so the cross-origin page would not see it otherwise).
    expose_headers=["Mcp-Session-Id", "X-Request-Id", "Retry-After"],
)


# Add cache headers middleware
@app.middleware("http")
async def add_cache_headers(request: Request, call_next):
    """Add Cache-Control headers to API responses for better browser caching."""
    response: Response = await call_next(request)

    path = request.url.path

    # The og cards are public images consumed cross-origin (link previews,
    # chat UIs embedding via fetch). The global CORSMiddleware answers only the
    # site's own origins, so foreign origins received no ACAO header at all —
    # the same in-page-fetch blocker the GCS bucket CORS fix removed (verified
    # live). setdefault keeps CORSMiddleware's own header
    # when the request came from an allowlisted origin. Placed BEFORE the
    # method/status guard: an error response without the header is opaque to a
    # cross-origin caller, which cannot even read that it was a 404.
    if path.startswith("/og/"):
        response.headers.setdefault("Access-Control-Allow-Origin", "*")

    # Skip for non-GET requests or error responses
    if request.method != "GET" or response.status_code >= 400:
        return response

    # Static data — changes only on deploy (10 min cache, 1h stale-while-revalidate)
    if path in ("/libraries", "/languages", "/stats"):
        response.headers["Cache-Control"] = "public, max-age=600, stale-while-revalidate=3600"
    # Specs list (5 min cache, 1h stale-while-revalidate)
    elif path == "/specs":
        response.headers["Cache-Control"] = "public, max-age=300, stale-while-revalidate=3600"
    # Filter endpoint — most dynamic, moderate cache (1 min, 10 min stale)
    elif path == "/plots/filter":
        response.headers["Cache-Control"] = "public, max-age=60, stale-while-revalidate=600"
    # Individual spec details (5 min cache, 1h stale-while-revalidate)
    elif path.startswith("/specs/"):
        response.headers["Cache-Control"] = "public, max-age=300, stale-while-revalidate=3600"
    # Insights endpoints (5 min cache, 1h stale-while-revalidate)
    elif path.startswith("/insights/"):
        response.headers["Cache-Control"] = "public, max-age=300, stale-while-revalidate=3600"

    return response


# Added LAST, so it is the OUTERMOST http middleware and every response that
# leaves through the stack passes back through it — CORS preflights, the origin
# gate's 403, an HTTPException's 4xx.
#
# It cannot be the only place, though. `ServerErrorMiddleware` wraps every user
# middleware, so a route that RAISES makes `await call_next(request)` raise too
# and the registered `Exception` handler's 500 is built outside this stack. That
# path stamps the same headers itself, through the same helper
# (`api/security_headers.py`, `api/exceptions.py::generic_exception_handler`).
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Stamp the baseline security headers the API host was missing.

    Which headers, and why not `X-Frame-Options`: `api/security_headers.py`.
    """
    return stamp_security_headers(await call_next(request))


# Mount MCP server for AI assistant integration
app.mount("/mcp", mcp_http_app)

# Register routers
app.include_router(health_router)
app.include_router(stats_router)
app.include_router(specs_router)
app.include_router(libraries_router)
app.include_router(languages_router)
app.include_router(plots_router)
app.include_router(insights_router)
app.include_router(download_router)
app.include_router(seo_router)
app.include_router(og_images_router)
app.include_router(proxy_router)
app.include_router(preview_router)
app.include_router(debug_router)
app.include_router(agent_router)
app.include_router(agent_public_router)
app.include_router(feedback_router)
app.include_router(search_router)


# ASGI middleware to handle /mcp without trailing slash
# This runs BEFORE FastAPI routing, avoiding the 307 redirect
# MCP clients like Claude CLI don't follow redirects
class MCPTrailingSlashMiddleware:
    """Rewrite /mcp to /mcp/ before routing to avoid 307 redirect."""

    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] == "/mcp":
            scope = scope.copy()
            scope["path"] = "/mcp/"
        await self.asgi_app(scope, receive, send)


class ForwardedProtoMiddleware:
    """Take the scheme from Cloud Run's front end, so redirects stay on https.

    TLS ends at Cloud Run's front end, which forwards plain HTTP and says so in
    `X-Forwarded-Proto: https`. uvicorn trusts that header only from 127.0.0.1
    (`--forwarded-allow-ips`), so the app saw every request as http, and
    Starlette's trailing-slash redirect sent `https://api.anyplot.ai/specs/` to
    `http://api.anyplot.ai/specs`. Only the scheme is taken from the header:
    trusting all proxies in uvicorn would also replace the socket peer with the
    leftmost `X-Forwarded-For` entry, which the client controls and which
    `api/request_context.py` deliberately never trusts.
    """

    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and (b"x-forwarded-proto", b"https") in scope["headers"]:
            scope = {**scope, "scheme": "https"}
        await self.asgi_app(scope, receive, send)


class HeadAsGetMiddleware:
    """Answer HEAD requests with the matching GET route's headers and no body.

    FastAPI's @router.get registers GET-only routes (Starlette's plain Route
    would add HEAD itself), so every HEAD probe — link checkers, agents
    preflighting a page before fetching it — answered 405 across the whole
    API, including the seo-proxy pages and /health. An ASGI rewrite rather
    than adding HEAD to route.methods: the latter would also emit a `head`
    operation per path into openapi.json, doubling the documented surface.
    Content-Length from the GET response is kept — that is what HEAD promises.
    """

    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] == "HEAD":
            scope = {**scope, "method": "GET"}

            # Body chunks are emptied but their more_body sequencing is kept —
            # forcing an early end while a streaming response keeps sending
            # would violate the ASGI message protocol.
            async def send_without_body(message):
                if message["type"] == "http.response.body":
                    message = {**message, "body": b""}
                await send(message)

            await self.asgi_app(scope, receive, send_without_body)
            return
        await self.asgi_app(scope, receive, send)


# Wrap the FastAPI app with the middlewares
# This must be done after all routers are registered
# Keep reference to FastAPI instance for tests
fastapi_app = app
app = HeadAsGetMiddleware(MCPTrailingSlashMiddleware(ForwardedProtoMiddleware(app)))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)

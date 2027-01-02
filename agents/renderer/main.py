"""anyplot-renderer: runs adapted plot code in Cloud Run sandboxes, one at a time.

The agents service (`agents/main.py`) and a developer's `adk web` both reach this
service through the `remote` render backend (`agents/anyplot/render/backends/remote.py`),
so a local run and the deployed service render in the same sandboxes. Nothing in
`agents/renderer/` imports ADK or `agents.anyplot` (whose package import loads ADK),
so the renderer image installs neither; `wire.py` is the JSON contract both sides
read. The directory has no `__init__.py` on purpose: `adk web agents` lists every
subdirectory of `agents/` that has one as an agent, so this is a namespace package,
like `agents/evals/`.

| Route | Body | Result | Errors |
|---|---|---|---|
| `POST /render` | `RenderRequest` (`wire.py`): `{job_id, language, library, source, data_csv, themes, timeout_s}`, and for a JavaScript job an optional `data_json` (the table as typed JSON, written as `data.json`) | `RenderResponse`: per theme the exit code, a timeout flag, the stderr tail, the probe, the PNG as base64, the attempts, a reason with the measured value and the limit; the slot wait and total time; `MemAvailable` | `401 unauthenticated`, `403 forbidden`, `409 job_conflict` (another payload for a `job_id` and themes in flight or just finished), `422 invalid_job`, `499 cancelled` or `499 client_gone` (nobody reads it), `500 internal`, `503 busy` (no slot within `RENDERER_SLOT_WAIT_S`), `503 low_memory`, `503 stuck`, `503 sandbox_unavailable`, `503 volume_missing`, `503 runtime_unavailable` (the toolchain of the job's row is not in this image: its language's, which `GET /status` lists under `languages`, or the row's own, Node for plotly's and bokeh's screenshot step; `executor.serves`), `503 io` |
| `POST /run-data` | `DataRunRequest`: `{job_id, source, timeout_s}` (`timeout_s` at most 30) | `DataRunResponse`: the exit code (`harness.DATA_EXIT`), a timeout flag, a reason with the measured value and the limit, `csv_text` (the `out.csv` the harness wrote, only after exit code 0), the stderr tail, the attempts, the timings, the version, `MemAvailable` | the errors of `POST /render` |
| `POST /convert` | `ConvertRequest`: `{job_id, data_base64, sheet?, timeout_s}` (the file at most 5 MiB, `timeout_s` at most 15) | `ConvertResponse`: the exit code (`harness.CONVERT_EXIT`), a timeout flag, a run reason, `refusal` (`wire.CONVERT_REASONS`) with the measured value and the cap, `text` (CSV, or JSON records for a table with list columns, at most 1 MiB) and `meta` (`{kind, format, rows, columns, sheet, sheets, sheet_count, warnings}`) after exit code 0, the attempts, the timings, the version, `MemAvailable` | the errors of `POST /render` |
| `POST /page` | `PageRequest`: `{job_id, language: "javascript", library, source, data_json, theme, timeout_s}` (a JavaScript version's run form and typed table) | the self-contained page the harness builds for that theme (`ANYPLOT_PAGE_ONLY=1`: no browser starts), as `text/html; charset=utf-8`, at most `wire.MAX_PAGE_BYTES` | the errors of `POST /render`, `422 invalid_job` for another language, and `422 page_failed` with a `PageFailure` body (the exit code, a reason with the measured value and the limit, the stderr tail with the harness's final error line) for a build that left no page |
| `POST /render/{job_id}/cancel` | | `{"cancelled": n}`: the renders, data runs, conversions and page builds of that job it stopped | `401`, `403`, `422 invalid_job` |
| `GET /status` | | `RendererStatus`: name, version, revision, in flight, waiting, stuck launchers, `MemAvailable`, whether the launcher exists, whether the run volume is in place, `languages` (which toolchains of `commands.py` the image carries) | `401`, `403` |

All routes sit behind the caller check (`auth.py`) and Cloud Run IAM. There is no
`/healthz`: Google's front end intercepts that path (spike S), and Cloud Run's
default TCP startup probe is enough for a service with no dependencies.

**One render at a time.** The service holds one render slot, and the themes of a job
render one after the other inside it, so at most one sandbox exists on the instance:
spikes S and S2 showed that one 4 GiB instance serves one sandbox safely and that
many sandboxes crash the whole instance. A request waits at most
`RENDERER_SLOT_WAIT_S` for the slot (`503 busy`), and a render is refused while
`MemAvailable` is below `RENDERER_MIN_MEM_AVAILABLE_MB` (`503 low_memory`), which is
the memory signal S2 asked for because the cgroup's memory counter is unreadable.

**Data runs.** `POST /run-data` (added for `run_data_code`, owner decision of 2026-10-14)
runs a snippet that computes a table with the harness in data mode (`harness.py --data`,
whose audit hook refuses native code, processes, sockets and writes), in the same one
render slot, under the same memory floor, watchdog and kill path, with the same
idempotency rules (its key is the `job_id` and `data`). A renderer deployed before the
route answers it `404`, which the agents side reads as `unavailable`.

**Conversions.** `POST /convert` (drag and drop of binary data files, owner decision of
2026-10-15) reads one file with the harness in convert mode (`harness.py --convert`,
`agents/anyplot/render/convert.py`) under the same guard, slot, memory floor, watchdog, kill
path and idempotency rules (key: the `job_id` and `convert`). Nothing of the file, its text or
its sheet names is logged; the log line carries the kind, the exit code and the refusal.

**Page builds.** `POST /page` (JS-4b, the downloadable `plot.html` of a JavaScript plot)
runs the JavaScript row with `ANYPLOT_PAGE_ONLY=1` under the same sandbox, slot, memory
floor, watchdog, kill path and idempotency rules (key: the `job_id`, `page` and the theme).
The harness builds the page as a render would and starts no browser, so the plot code does
not run here; a build holds the render slot all the same (0.6 s for each of the four
libraries in local Docker, the container's start included; accepted for now). A finished
page is not kept for replays: it can be 24 MiB, and a second build runs no code. A renderer
deployed before the route answers it `404`, which the agents side reads as `PageUnsupported`.

**`job_id` and the themes are the idempotency key.** The `remote` backend and the
deploy smoke replay a `POST /render` after an ambiguous failure (a connection error,
a front-end 429 or 5xx), and the first request may have reached this service all the
same. A replay with the same payload while that render runs joins it and gets the
same answer; a replay after it finished gets the stored answer (the last `DONE_CACHE`
successful renders are kept); a replay with another payload for the same `job_id`
and themes is refused with `409 job_conflict`. The key includes the themes because
the backend sends one request per theme under the job's id (`render/serial.py`).
A job's code never runs twice because of a retry.

**A render stops when its caller does.** uvicorn does not cancel a handler whose
client went away, so the route runs the render as a task and races it against the
connection's `http.disconnect`; the last caller to leave, or a
`POST /render/{job_id}/cancel` from the `remote` backend when its own render was
cancelled or timed out (for a front end that does not pass the disconnect on), cancels
the task, and the executor's kill path stops the sandbox and frees the slot.

**Fail closed on the instance.** On Cloud Run the run directories must sit on the
size-limited volume (`runs_volume_ok`), or every render answers `503 volume_missing`.
A launcher that outlived its kill makes every later render `503 stuck`, so the
service then ends its own process (SIGTERM, after answering), and Cloud Run starts
a fresh instance for the next request.

The service only runs code and returns what the run left: the agents service's host
gates (R1-R3) and probe gates judge it (`agents/anyplot/render/gates.py`). Nothing of
a job (code, data, stderr, PNG) is logged, and an unexpected error is logged by its
class and answered `500 internal`, because its message can hold the job's content;
the log carries ids, exit codes, reasons and timings. A request validation error
answers `invalid_job` without echoing the body, because the body is the user's code
and data.

Run locally (without a launcher every render answers `503 sandbox_unavailable`):
`ENVIRONMENT=development uv run uvicorn agents.renderer.main:app --port 8003`.
"""

import asyncio
import contextlib
import hashlib
import importlib.metadata
import json
import logging
import os
import signal
import time
from collections import OrderedDict
from collections.abc import AsyncIterator, Callable, Coroutine
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Request
from fastapi import Path as PathParam
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response

from core.service_logs import keep_content_out_of_logs

from .auth import CallerRefused, check_caller
from .executor import Executor, ExecutorConfig, SandboxExecutor, Unavailable, mem_available_mb, runs_volume_ok
from .settings import RendererSettings, get_settings
from .wire import (
    JOB_ID_PATTERN,
    ConvertRequest,
    ConvertResponse,
    DataRunRequest,
    DataRunResponse,
    PageFailure,
    PageRequest,
    PageResponse,
    RendererStatus,
    RenderRequest,
    RenderResponse,
    RenderTimings,
    Theme,
    ThemeRun,
)


keep_content_out_of_logs(own=("agents", "uvicorn"))
logger = logging.getLogger("agents.renderer")
VERSION_FILE = Path(__file__).with_name("VERSION")
"""Written by the image build from `pyproject.toml`, because the image does not install the project."""
_NO_STORE = {"Cache-Control": "no-store"}
EXIT_DELAY_S = 1.0
"""How long the service waits after scheduling its own exit, so the answer in progress goes out first."""
DISCONNECT_PAUSE_S = 0.5
"""Pause after a `receive()` message that is not `http.disconnect`, so the watcher never spins."""
CLIENT_GONE = 499
"""The answer to a request that was cancelled or whose client left; nobody reads it."""
DONE_CACHE = 16
"""Finished renders kept by `job_id`, so a replay after the answer was lost gets it instead of a second run."""


class JobConflict(Exception):
    """A `POST /render` whose key is in flight or just finished with another payload; answered `409 job_conflict`."""


type Job = RenderRequest | DataRunRequest | ConvertRequest | PageRequest
type Answer = RenderResponse | DataRunResponse | ConvertResponse | PageResponse
type JobKey = tuple[str, tuple[str, ...]]
"""The idempotency key of a request: its `job_id` and its themes, in order, `("data",)` for a data run,
`("convert",)` for a conversion and `("page", <theme>)` for a page build."""
DATA_KEY = ("data",)
CONVERT_KEY = ("convert",)
PAGE_KEY = "page"
_HTML = "text/html; charset=utf-8"


def job_key(job: Job) -> JobKey:
    if isinstance(job, DataRunRequest):
        return (job.job_id, DATA_KEY)
    if isinstance(job, ConvertRequest):
        return (job.job_id, CONVERT_KEY)
    if isinstance(job, PageRequest):
        return (job.job_id, (PAGE_KEY, job.theme))
    return (job.job_id, tuple(job.themes))


def fingerprint(job: Job) -> str:
    """What makes two requests the same job: the whole request, hashed (the body itself is never kept twice)."""
    return hashlib.sha256(job.model_dump_json().encode("utf-8")).hexdigest()


@dataclass
class RunningJob:
    """A render or data run in flight and the requests waiting for it; the last one to leave may cancel it."""

    fingerprint: str
    task: "asyncio.Task[Answer]"
    waiters: int = 0


def _version() -> str:
    try:
        return importlib.metadata.version("anyplot")
    except importlib.metadata.PackageNotFoundError:
        pass
    try:
        return VERSION_FILE.read_text(encoding="utf-8").strip() or "dev"
    except OSError:
        return "dev"


def _terminate_soon() -> None:
    """End this process shortly (uvicorn shuts down gracefully on SIGTERM); Cloud Run starts a fresh instance."""
    asyncio.get_running_loop().call_later(EXIT_DELAY_S, os.kill, os.getpid(), signal.SIGTERM)


class RenderSlot:
    """The renderer's one render slot: first come, first served, with a bounded wait."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self.waiting = 0

    @property
    def in_flight(self) -> int:
        return 1 if self._lock.locked() else 0

    @contextlib.asynccontextmanager
    async def hold(self, wait_s: float) -> AsyncIterator[None]:
        """Hold the slot; raises `Unavailable("busy")` when it did not come free within `wait_s`."""
        self.waiting += 1
        try:
            async with asyncio.timeout(wait_s):
                await self._lock.acquire()
        except TimeoutError:
            raise Unavailable("busy") from None
        finally:
            self.waiting -= 1
        try:
            yield
        finally:
            self._lock.release()


class Renderer:
    """The settings, the executor, the slot and the running renders of one service instance."""

    def __init__(
        self, settings: RendererSettings, executor: Executor, *, terminate: Callable[[], None] = _terminate_soon
    ) -> None:
        self.settings = settings
        self.executor = executor
        self.slot = RenderSlot()
        self.version = _version()
        self.terminate = terminate
        self.terminating = False
        self.volume: bool | None = None
        if settings.cloud_run_service:
            self.volume = runs_volume_ok(Path(settings.runs_dir), settings.runs_volume_max_mb * 1024 * 1024)
            if not self.volume:
                logger.error(json.dumps({"event": "runs_volume_missing", "runs_dir": settings.runs_dir}))
        self._running: dict[JobKey, RunningJob] = {}
        self._done: OrderedDict[JobKey, tuple[str, Answer]] = OrderedDict()

    def join(self, job: Job) -> "asyncio.Future[Answer]":
        """The render (or data run) of `job`, started now or already there, with this request counted as a waiter.

        `job_id` and the themes are the idempotency key (see the module docstring):
        the same payload joins the render in flight or gets the stored answer of a
        finished one, and another payload under the same key raises `JobConflict`.
        Every `join` is balanced by one `leave`.
        """
        key = job_key(job)
        print_ = fingerprint(job)
        running = self._running.get(key)
        if running is not None:
            if running.fingerprint != print_:
                raise JobConflict
            running.waiters += 1
            logger.info(json.dumps({"event": "render_joined", "job_id": job.job_id, "finished": False}))
            return running.task
        done = self._done.get(key)
        if done is not None:
            if done[0] != print_:
                raise JobConflict
            logger.info(json.dumps({"event": "render_joined", "job_id": job.job_id, "finished": True}))
            answer: asyncio.Future[Answer] = asyncio.get_running_loop().create_future()
            answer.set_result(done[1])
            return answer
        work: Coroutine[Any, Any, Answer]
        if isinstance(job, DataRunRequest):
            work = self.run_data(job)
        elif isinstance(job, ConvertRequest):
            work = self.convert(job)
        elif isinstance(job, PageRequest):
            work = self.page(job)
        else:
            work = self.render(job)
        task: asyncio.Task[Answer] = asyncio.create_task(work)
        self._running[key] = RunningJob(print_, task, waiters=1)
        task.add_done_callback(lambda finished: self._forget(key, print_, finished))
        return task

    def leave(self, job: Job) -> bool:
        """One waiter of `job` is gone; True when its render still runs and nobody waits for it any more."""
        running = self._running.get(job_key(job))
        if running is None or running.waiters == 0:
            return False
        running.waiters -= 1
        return running.waiters == 0 and not running.task.done()

    def _forget(self, key: JobKey, print_: str, task: "asyncio.Task[Answer]") -> None:
        running = self._running.get(key)
        if running is not None and running.task is task:
            del self._running[key]
        if task.cancelled() or task.exception() is not None:
            return  # only an answer is worth replaying; a refusal or an error runs again
        if isinstance(task.result(), PageResponse):
            return  # up to 24 MiB each, and a second build runs no code: a replay builds it again
        self._done[key] = (print_, task.result())
        while len(self._done) > DONE_CACHE:
            self._done.popitem(last=False)

    def cancel(self, job_id: str) -> int:
        """Cancel every running render of `job_id` (one per theme request); the executor's kill path stops its sandbox."""
        tasks = [
            running.task for (id_, _), running in self._running.items() if id_ == job_id and not running.task.done()
        ]
        for task in tasks:
            task.cancel()
        return len(tasks)

    async def render(self, job: RenderRequest) -> RenderResponse:
        started = time.monotonic()
        try:
            return await self._render(job, started)
        finally:
            self._exit_if_stuck()

    async def _render(self, job: RenderRequest, started: float) -> RenderResponse:
        if self.volume is False:
            raise Unavailable("volume_missing")
        if not self.executor.serves(job.language, job.library):
            raise Unavailable("runtime_unavailable")
        async with self.slot.hold(self.settings.slot_wait_s):
            waited = time.monotonic() - started
            floor = self.settings.min_mem_available_mb
            available = mem_available_mb()
            if floor and available is not None and available < floor:
                raise Unavailable("low_memory")
            outputs: dict[Theme, ThemeRun] = {}
            for theme in job.themes:
                outputs[theme] = await self.executor.run_theme(job, theme)
        response = RenderResponse(
            job_id=job.job_id,
            outputs=outputs,
            timings=RenderTimings(slot_wait_s=round(waited, 3), total_s=round(time.monotonic() - started, 3)),
            version=self.version,
            mem_available_mb=mem_available_mb(),
        )
        logger.info(
            json.dumps(
                {
                    "event": "render",
                    "job_id": job.job_id,
                    "library": job.library,
                    "themes": list(job.themes),
                    "exit_codes": {theme: run.exit_code for theme, run in response.outputs.items()},
                    "reasons": {theme: run.reason for theme, run in response.outputs.items()},
                    "attempts": {theme: run.attempts for theme, run in response.outputs.items()},
                    "slot_wait_s": response.timings.slot_wait_s,
                    "total_s": response.timings.total_s,
                    "mem_available_mb_before": available,
                    "mem_available_mb_after": response.mem_available_mb,
                }
            )
        )
        return response

    async def run_data(self, job: DataRunRequest) -> DataRunResponse:
        started = time.monotonic()
        try:
            return await self._run_data(job, started)
        finally:
            self._exit_if_stuck()

    async def _run_data(self, job: DataRunRequest, started: float) -> DataRunResponse:
        """One data snippet in its own sandbox, inside the same single slot as the renders."""
        if self.volume is False:
            raise Unavailable("volume_missing")
        async with self.slot.hold(self.settings.slot_wait_s):
            waited = time.monotonic() - started
            floor = self.settings.min_mem_available_mb
            available = mem_available_mb()
            if floor and available is not None and available < floor:
                raise Unavailable("low_memory")
            run = await self.executor.run_data(job)
        response = DataRunResponse(
            **run.model_dump(),
            job_id=job.job_id,
            timings=RenderTimings(slot_wait_s=round(waited, 3), total_s=round(time.monotonic() - started, 3)),
            version=self.version,
            mem_available_mb=mem_available_mb(),
        )
        logger.info(
            json.dumps(
                {
                    "event": "data_run",
                    "job_id": job.job_id,
                    "exit_code": response.exit_code,
                    "reason": response.reason,
                    "measured": response.measured,
                    "limit": response.limit,
                    "attempts": response.attempts,
                    "csv_bytes": None if response.csv_text is None else len(response.csv_text.encode("utf-8")),
                    "slot_wait_s": response.timings.slot_wait_s,
                    "total_s": response.timings.total_s,
                    "mem_available_mb_before": available,
                    "mem_available_mb_after": response.mem_available_mb,
                }
            )
        )
        return response

    async def convert(self, job: ConvertRequest) -> ConvertResponse:
        started = time.monotonic()
        try:
            return await self._convert(job, started)
        finally:
            self._exit_if_stuck()

    async def _convert(self, job: ConvertRequest, started: float) -> ConvertResponse:
        """One file conversion in its own sandbox, inside the same single slot as the renders."""
        if self.volume is False:
            raise Unavailable("volume_missing")
        async with self.slot.hold(self.settings.slot_wait_s):
            waited = time.monotonic() - started
            floor = self.settings.min_mem_available_mb
            available = mem_available_mb()
            if floor and available is not None and available < floor:
                raise Unavailable("low_memory")
            run = await self.executor.run_convert(job)
        response = ConvertResponse(
            **run.model_dump(),
            job_id=job.job_id,
            timings=RenderTimings(slot_wait_s=round(waited, 3), total_s=round(time.monotonic() - started, 3)),
            version=self.version,
            mem_available_mb=mem_available_mb(),
        )
        logger.info(
            json.dumps(
                {
                    "event": "convert",
                    "job_id": job.job_id,
                    "exit_code": response.exit_code,
                    "reason": response.reason,
                    "refusal": response.refusal,
                    "kind": None if response.meta is None else response.meta.kind,
                    "measured": response.measured,
                    "limit": response.limit,
                    "damage": response.damage,
                    "attempts": response.attempts,
                    "text_bytes": None if response.text is None else len(response.text.encode("utf-8")),
                    "slot_wait_s": response.timings.slot_wait_s,
                    "total_s": response.timings.total_s,
                }
            )
        )
        return response

    async def page(self, job: PageRequest) -> PageResponse:
        started = time.monotonic()
        try:
            return await self._page(job, started)
        finally:
            self._exit_if_stuck()

    async def _page(self, job: PageRequest, started: float) -> PageResponse:
        """One page build in its own sandbox, inside the same single slot as the renders."""
        if self.volume is False:
            raise Unavailable("volume_missing")
        if not self.executor.serves(job.language, job.library):
            raise Unavailable("runtime_unavailable")
        async with self.slot.hold(self.settings.slot_wait_s):
            waited = time.monotonic() - started
            floor = self.settings.min_mem_available_mb
            available = mem_available_mb()
            if floor and available is not None and available < floor:
                raise Unavailable("low_memory")
            run = await self.executor.run_page(job)
        response = PageResponse(
            **run.model_dump(),
            job_id=job.job_id,
            timings=RenderTimings(slot_wait_s=round(waited, 3), total_s=round(time.monotonic() - started, 3)),
            version=self.version,
            mem_available_mb=mem_available_mb(),
        )
        logger.info(
            json.dumps(
                {
                    "event": "page",
                    "job_id": job.job_id,
                    "library": job.library,
                    "theme": job.theme,
                    "exit_code": response.exit_code,
                    "reason": response.reason,
                    "measured": response.measured,
                    "limit": response.limit,
                    "attempts": response.attempts,
                    "page_chars": None if response.html is None else len(response.html),
                    "slot_wait_s": response.timings.slot_wait_s,
                    "total_s": response.timings.total_s,
                }
            )
        )
        return response

    def _exit_if_stuck(self) -> None:
        """On Cloud Run, a stuck launcher ends this instance: no render could run on it again."""
        if self.terminating or not self.settings.cloud_run_service or not self.executor.stuck:
            return
        self.terminating = True
        logger.error(json.dumps({"event": "renderer_exiting", "why": "stuck_launcher", "stuck": self.executor.stuck}))
        self.terminate()

    def status(self) -> RendererStatus:
        return RendererStatus(
            version=self.version,
            revision=self.settings.revision,
            in_flight=self.slot.in_flight,
            waiting=self.slot.waiting,
            stuck=self.executor.stuck,
            mem_available_mb=mem_available_mb(),
            sandbox=self.executor.available,
            volume=self.volume,
            languages=self.executor.languages(),
        )


@lru_cache(maxsize=1)
def get_renderer() -> Renderer:
    """The process-wide renderer; tests override this dependency."""
    settings = get_settings()
    return Renderer(settings, SandboxExecutor(ExecutorConfig.from_settings(settings)))


@contextlib.asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Fail at startup, not at the first render, when the settings are invalid."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    get_renderer()
    yield


app = FastAPI(title="anyplot-renderer", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
RendererDep = Annotated[Renderer, Depends(get_renderer)]
caller_checked = [Depends(check_caller)]


def _internal() -> JSONResponse:
    """The renderer's own 500: a JSON `detail`, so the `remote` backend never mistakes it for the front end's."""
    return JSONResponse(status_code=500, content={"detail": "internal"}, headers=_NO_STORE)


@app.exception_handler(CallerRefused)
async def _caller_refused(_: Request, exc: CallerRefused) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content={"detail": exc.code}, headers=_NO_STORE)


@app.exception_handler(Unavailable)
async def _unavailable(_: Request, exc: Unavailable) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": exc.code}, headers=_NO_STORE)


@app.exception_handler(JobConflict)
async def _job_conflict(_: Request, exc: JobConflict) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": "job_conflict"}, headers=_NO_STORE)


@app.exception_handler(RequestValidationError)
async def _invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
    """A fixed answer: FastAPI's default would echo the body, which is the user's code and data."""
    return JSONResponse(status_code=422, content={"detail": "invalid_job"}, headers=_NO_STORE)


@app.exception_handler(Exception)
async def _unexpected(_: Request, exc: Exception) -> JSONResponse:
    """The last resort outside `/render` (which answers its own errors): the class is logged, never the message.

    Starlette raises the exception again after this answer, so uvicorn logs it with its traceback as well;
    `core.service_logs` keeps the message out of that one.
    """
    logger.error(json.dumps({"event": "renderer_error", "error": type(exc).__name__}))
    return _internal()


async def _client_gone(request: Request) -> None:
    """Return once the server reports the client's disconnect.

    The body has been read by then, so uvicorn's `receive()` blocks until the
    connection closes (or the response is complete, which never happens while the
    render runs) and then answers `http.disconnect`.
    """
    while True:
        message = await request.receive()
        if message.get("type") == "http.disconnect":
            return
        await asyncio.sleep(DISCONNECT_PAUSE_S)


async def _leave(renderer: Renderer, job: Job, task: "asyncio.Future[Answer]") -> None:
    """This request is done with the render; the last one to leave cancels it and waits for its sandbox to stop."""
    if renderer.leave(job):
        task.cancel()
        await asyncio.wait({task})


@app.post("/render", dependencies=caller_checked)
async def render(job: RenderRequest, renderer: RendererDep, request: Request) -> Response:
    """Run every theme of `job` in its own sandbox, one after the other, inside the render slot."""
    return await _serve(job, renderer, request)


@app.post("/run-data", dependencies=caller_checked)
async def run_data(job: DataRunRequest, renderer: RendererDep, request: Request) -> Response:
    """Run one data snippet in its own sandbox with the harness in data mode, inside the same render slot."""
    return await _serve(job, renderer, request)


@app.post("/convert", dependencies=caller_checked)
async def convert(job: ConvertRequest, renderer: RendererDep, request: Request) -> Response:
    """Convert one data file (Excel, OpenDocument, Parquet, Feather, Arrow, NumPy) to CSV text in its own sandbox,
    with the harness in convert mode, inside the same render slot."""
    return await _serve(job, renderer, request)


@app.post("/page", dependencies=caller_checked)
async def page(job: PageRequest, renderer: RendererDep, request: Request) -> Response:
    """Build a JavaScript version's self-contained page in one theme in its own sandbox, with the harness in page-only
    mode, inside the same render slot; answered as the page itself, or `422 page_failed`."""
    return await _serve(job, renderer, request)


def _page_answer(answer: PageResponse) -> Response:
    """A built page as `text/html`; a build without one as `422 page_failed` (`PageFailure`)."""
    if answer.html is not None:
        return Response(
            content=answer.html.encode("utf-8"),
            media_type=_HTML,
            headers={**_NO_STORE, "X-Content-Type-Options": "nosniff"},
        )
    failure = PageFailure.model_validate(answer.model_dump(exclude={"html", "timings", "version", "mem_available_mb"}))
    return JSONResponse(status_code=422, content=failure.model_dump(mode="json"), headers=_NO_STORE)


async def _serve(job: Job, renderer: Renderer, request: Request) -> Response:
    """Join or start the job, race it against the client's disconnect, and answer it (see the module docstring)."""
    task = renderer.join(job)
    gone = asyncio.create_task(_client_gone(request))
    waiting: set[asyncio.Future[Any]] = {task, gone}
    try:
        await asyncio.wait(waiting, return_when=asyncio.FIRST_COMPLETED)
    except asyncio.CancelledError:
        await _leave(renderer, job, task)
        raise
    finally:
        gone.cancel()
    if not task.done():
        await _leave(renderer, job, task)
        logger.info(json.dumps({"event": "render_abandoned", "job_id": job.job_id, "why": "client_gone"}))
        return JSONResponse(status_code=CLIENT_GONE, content={"detail": "client_gone"}, headers=_NO_STORE)
    renderer.leave(job)
    if task.cancelled():
        logger.info(json.dumps({"event": "render_abandoned", "job_id": job.job_id, "why": "cancelled"}))
        return JSONResponse(status_code=CLIENT_GONE, content={"detail": "cancelled"}, headers=_NO_STORE)
    error = task.exception()
    if isinstance(error, Unavailable):
        return await _unavailable(request, error)
    try:
        if error is not None:
            raise error
        answer = task.result()
        if isinstance(answer, PageResponse):
            return _page_answer(answer)
        content = answer.model_dump(mode="json")
        if "damage" in content and content["damage"] is None:
            # Left out while empty: an agents service from before the field forbids unknown keys (deploy order).
            del content["damage"]
        return JSONResponse(content=content, headers=_NO_STORE)
    except Exception as exc:  # the class only: a message can carry the job's code, data or output
        logger.error(json.dumps({"event": "render_error", "job_id": job.job_id, "error": type(exc).__name__}))
        return _internal()


@app.post("/render/{job_id}/cancel", dependencies=caller_checked)
async def cancel(job_id: Annotated[str, PathParam(pattern=JOB_ID_PATTERN)], renderer: RendererDep) -> JSONResponse:
    """Stop the renders of `job_id`: the `remote` backend's call when its own render was cancelled or timed out."""
    cancelled = renderer.cancel(job_id)
    logger.info(json.dumps({"event": "render_cancel", "job_id": job_id, "cancelled": cancelled}))
    return JSONResponse(content={"cancelled": cancelled}, headers=_NO_STORE)


@app.get("/status", dependencies=caller_checked)
async def status(renderer: RendererDep) -> JSONResponse:
    return JSONResponse(content=renderer.status().model_dump(mode="json"), headers=_NO_STORE)

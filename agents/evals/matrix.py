"""The regression matrix: every selected eval case through the real `/v1` flow, in process.

Run it from the repository root. It calls the configured models, so it spends tokens:

    uv run --extra agents python -m agents.evals.matrix --cases smoke --renderer remote --render-url URL
    uv run --extra agents python -m agents.evals.matrix --cases full --provider gemini --renderer remote ...

`--static` calls no model: it runs the static stage of `agents/evals/stress.py` (parse,
profile, eligibility, bindings, loader, prompt sizes and the stand-in renders of the
stress cases) and writes `<date>-static.json` and its Markdown table instead; its
renderer is `fake` unless `--renderer` or `AGENT_RENDERER` names another. `--cases
stress` selects the 23 stress cases of `make_stress.py`, which `full` leaves out.

Each case opens a session on `agents.main:app` through httpx's `ASGITransport`
(`POST /v1/sessions` with the catalogue snapshot, `PUT /language` when the case names
a session language, `/dataset` with `data.csv`, `PUT /bindings` with the case's
bindings, `POST /dataset/confirm` as the user's step-1 confirmation, then `POST
/messages {"action": "create_plot"}`, and a free-text turn when the case has a
`change_request.txt`, the session's first typed message, which sets its language
unless the case chose one), so the run takes the
same path as a user's: the ScopeGuard, Budget and ToolSafety plugins, the run queue,
the data judge, the pipeline and its gates. The models come from the settings, the
render backend from `AGENT_RENDERER`: `remote` renders on a deployed renderer, `local`
in Docker, `fake` returns fixture PNGs (a dry run of everything but the render; the
models are still real). Per run it records the status and reason (a reply the service
withheld or the root never wrote is a status of its own, or `reply_error` beside a plot:
the model's outcome, never an outage, `MODEL_ERRORS`), attempts, gate
failures by gate, validator rejections, edit-apply failures, the reviewer's verdict,
LLM calls, tokens by kind, `model_version`, the cost at list price
(`agents/evals/pricing.py`), the time to the first event, the end-to-end time, and
the render times, read from the stream and from the content-free attribution log
lines of that run's request ids. Since report schema 2 it also records where the run
stopped (`stage`, the pipeline's `Stage`, and `stages` per attempt), the shipped and
the reviewed attempt, an `attempt_log` (per attempt: the adapter's outcome, finish
reason, output tokens and plan shape, the check with its edit-failure kinds, the
render gates and the review verdict), every model call's finish reason and tokens
(`calls`, counted per agent kind in `finish_reasons`), every tool call per turn with the
guards' verdict and whether it came without arguments (`tool_calls`, from the `tool` lines:
the closed tool name and verdict, never an argument), the edit-failure kinds, how
many edits a tolerant matching tier applied (`edit_tolerant`, by tier, also in a plan
that another edit failed), and the module
labels of the banned imports the validator refused (`banned_imports`: the longest
prefix of the path in the validator's closed vocabulary, such as `io` or `pandas.io`,
anything else `?`), so a run shows which modules the adapter reaches for.
Answers that failed their schema are counted by agent kind and outcome
(`answer_outcomes`: `repaired` or `refused`) and by broken rule (`answer_rules`, list
indices written `*`), from the guard's `answer_schema` lines. `language` is the last
`done` event's session language, `{language, source}`, so a report shows which
language each run ended in; it is recorded, never scored. `texts` are the roles of the
drawn texts the shipped result showed the root (`PlotShows.texts`, None without them),
`texts_expected` whether the library's render reports them, `probe_errors` the classes of
probes that failed by count, and `unbacked_quotes` how many passages the root's replies to a
shipped plot quote that no drawn text and no requested text holds (`unbacked_quotes`; the
replies and texts are compared in process and never stored).

A case with `before_view` sets a view of the plot after the confirmation (`store_view`: no
route sets one, so the harness stores it as `prepare_data` does), and with `view_checks.clear`
it clears the view after the plot with the page's `.show_all()` (`{"action":
"show_all_rows"}`, the follow-up turn). Its record's `view` (`view_record`) holds, content-free:
the rows the shipped version drew (`CodeVersion.view_rows`, the fact every adapter and reviewer
request of that run carried), the adapter and reviewer calls and the answered reviews of those
turns, whether a review raised DQ-03, and whether a drawn text names the view in its own words;
the same for the clearing turn under `cleared`; and the case's `checks`. They do not decide a
pass.

Outputs, under `--out` (default `agents/evals/reports/`, git-ignored):

* `<date>-<model>.json`, the report (`-2`, `-3`, ... when the name is taken), and
  `<date>-<model>.md`, its Markdown summary;
* `renders/<case-id>-r<repeat>.png`, the shipped PNG of every run that shipped one;
* `gallery.html`, a blind review page with a random sample of `--gallery-size` (30)
  renders that passed the gates and an accept and reject pair each, exported as JSON
  with one button; `gallery-all.html` lists every run. Both are rewritten by the next
  run in the same directory, so give each run its own `--out` when you keep its
  gallery. `python -m agents.evals.report blind` merges two runs into one gallery that
  hides which arm made a render.

**Before the first case** the harness renders the catalogue file of the first case of
each library in the selection through the configured backend (no model call). A
backend that cannot render (unreachable, the caller refused, a library missing in the
image) ends the run with exit code 2 before any token is spent. **During the run** a
case whose pipeline ended in `RendererUnavailable` (the `error` field of its
`pipeline_result` line), or three runs in a row that ended in an error, stop the run
with exit code 4, so an outage never turns the rest of the matrix into `failed (error)`
runs. `--gcloud-token` mints the renderer's ID token with `gcloud auth
print-identity-token` and mints a new one whenever it is within 10 minutes of its
one-hour expiry, so a full run outlasts a token.

**Promoted cases keep to their route.** A promoted feedback case sent before 2026-11-19,
or without a recorded send time, replays only on Claude through Vertex AI in `eu`, the
one route its sender was told about, unless it comes from the admin lane or holds the
operator's own data (`agents/evals/replay.py`). The case selection
compares that pin with every model route the run resolved (the root, the adapter, the
reviewer and the judge, after the flags, the environment and the defaults, with an
endpoint override the Claude client would take, and matching the agents as they were
built), so a run that would send such a case elsewhere (`--provider gemini`,
`--location global` or `us`, `AGENT_TRANSPORT=claude-cli`, `ANTHROPIC_VERTEX_BASE_URL`)
ends with exit code 2 before the preflight and names each pinned case and each route
that leaves the pin. `--skip-pinned` leaves those cases out instead and prints their ids
to stderr; the stamp records only how many (`pinned_left_out`), and such a run is never
saved as a baseline. Each run record carries the case's `origin`, `sent_at`, `lane`,
`owner_chat`, `earlier_case` and `saved_session`, so `score.py` can apply the same
rule to the renders `--keep-attempts` kept.

With a baseline (`--baseline FILE`, by default `agents/evals/baselines/<pinned model>.json`
when it exists) the run prints the diff table over the cases both reports hold: pass
rate, accept-match rate, cost per successful plot, latency percentiles and every case
that flipped. `--save-baseline` writes the report to
`agents/evals/baselines/<model>.json`; it refuses a run that stopped early, holds
promoted cases, or has any run that ended in an error.

Exit codes: 0 done; 1 the run did not hold: its pass rate on the shared cases fell
below the baseline's minus `--tolerance` (5 percentage points by default), or a run
crashed in the harness; 2 a setup error (settings, renderer, preflight, price, cases);
3 stopped early by `--budget-usd`; 4 stopped by an outage (see above). Ctrl-C writes
the partial report before it stops.

For its own process the harness lifts the run queue's start rate
(`AGENT_RUNS_PER_MINUTE`, `--runs-per-minute`, 60) and the service-wide daily token
budget, and gives every case and repeat its own user id, so the per-user daily
budgets never trip; the per-request limits (12 LLM calls, 160k cost-weighted tokens,
the deadlines) stay at their production values. `--max-attempts` sets the pipeline's
attempt bound (`AGENT_MAX_ATTEMPTS`, 2 by default, recorded in the stamp as
`max_attempts`); a three-attempt run fits the request budget too, at about 117k
weighted tokens for the costliest run simulated on a cold prompt cache with a second
review. `--thinking-budget ROOT,ADAPTER` measures Claude's adaptive thinking for the
root and the adapter: each value (0 to 4,096, 0 off) is added to that agent's output
cap (`AGENT_ROOT_THINKING_BUDGET`, `AGENT_ADAPTER_THINKING_BUDGET`, recorded in the stamp
as `thinking_budget`), and the thinking tokens are priced as output; without the flag
the settings defaults apply (root 1,024 and adapter 2,048 since 2026-10-11).

The harness sets `ENVIRONMENT=development` for the `remote` and `local` renderers unless
it runs on Cloud Run (`K_SERVICE`), because a developer's renderer token is accepted
only in development, and defaults it to `development`
otherwise; it never loads a `.env` file, and leaves the caller check out, because the
requests never leave the process. It turns the footer strip off (`AGENT_WATERMARK=false`)
unless the environment already sets the variable, so `renders/` and the galleries hold
the raw renders the gates and the reviewer judged, comparable with the committed
baselines and with runs made before the strip existed.
"""

import argparse
import asyncio
import base64
import binascii
import codecs
import hashlib
import importlib.metadata
import json
import logging
import os
import platform
import re
import secrets
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Callable, MutableMapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from agents.evals.pricing import LOCATION_SURCHARGE, TOKEN_KINDS, UnknownPrice, call_cost, judge_cost, price_of
from agents.evals.report import (
    GALLERY_SIZE,
    REPORT_SCHEMA,
    SHIPPED,
    SUPPORTED_SCHEMAS,
    Diff,
    compare,
    diff_markdown,
    gallery_all_html,
    gallery_html,
    summarize,
    summary_markdown,
)


if TYPE_CHECKING:  # importing agents.anyplot builds the agents, so the runtime imports wait for `configure`
    from agents.anyplot.plot_view import PlotView
    from agents.anyplot.render.contract import RuntimeAdapter
    from agents.anyplot.services import Services
    from agents.anyplot.settings import AgentSettings
    from agents.evals.cases import EvalCase, FollowUpChecks, ViewChecks
    from agents.main import Runtime


EVALS_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVALS_DIR.parents[1]
DEFAULT_OUT = EVALS_DIR / "reports"
BASELINES_DIR = EVALS_DIR / "baselines"
RENDERERS: tuple[str, ...] = ("remote", "local", "fake")
PROVIDER_DEFAULTS: dict[str, tuple[str, str]] = {
    "anthropic-vertex": ("claude-haiku-5-5", "claude-haiku-5-5"),
    "gemini": ("gemini-3.8-flash", "gemini-3.5-flash-lite"),
}
MODEL_PROVIDERS: dict[str, str] = {"claude-": "anthropic-vertex", "gemini-": "gemini"}
DEFAULT_TOLERANCE = 0.05
EVAL_RUNS_PER_MINUTE = 60
EVAL_GLOBAL_DAILY_TOKENS = 1_000_000_000
MAX_ATTEMPTS_CHOICES: tuple[int, ...] = (1, 2, 3)
"""The values `--max-attempts` takes: 1 to `agents.anyplot.schemas.MAX_ATTEMPTS`, written out because
importing that module builds the agents before `configure` has set the environment (a test keeps them equal)."""
MAX_THINKING_BUDGET = 8_192
"""The largest `--thinking-budget` value: `agents.anyplot.settings.MAX_THINKING_BUDGET`, written out for the
same reason (a test keeps them equal)."""
ATTRIBUTION_LOGGER = "anyplot.agents.attribution"
MODEL_TOKEN_KINDS: tuple[str, ...] = ("prompt", "candidates", "thoughts", "cached", "cache_write", "tool_use_prompt")
EXIT_OK, EXIT_REGRESSION, EXIT_SETUP, EXIT_STOPPED, EXIT_OUTAGE = 0, 1, 2, 3, 4
RENDERER_OUTAGE = "RendererUnavailable"
REFUSAL_STATUSES = frozenset({403, 409, 413, 422})
"""HTTP statuses with which the service refuses a request on its merits (the data, the bindings), the case's own outcome.
Any other failure (a 5xx, a judge outage) is the service's and counts as an error (`is_error`)."""
ERROR_STATUSES = frozenset({"harness_error", "error"})
"""The pipeline's `error` class that means the renderer is down, not that the model failed."""
MAX_ERRORS_IN_A_ROW = 3
"""Runs in a row that ended in an error (pipeline or harness) before the matrix stops as an outage."""
MODEL_ERRORS = frozenset({"unverified_figure", "no_reply"})
"""The `error` codes that are the model's outcome, not an outage: the service withheld the root's reply for a figure
no source held (`unverified_figure`), or the root wrote no reply, also when asked once more (`no_reply`). A run
without a plot takes the code as its status, a run beside a plot keeps the plot's status and the code under
`reply_error`; neither is an error (`is_error`), so neither stops the matrix nor keeps the run out of a baseline."""
DEVELOPER_RENDERERS: tuple[str, ...] = ("remote", "local")
GCLOUD_TOKEN_COMMAND: tuple[str, ...] = ("gcloud", "auth", "print-identity-token")
TOKEN_REFRESH_MARGIN_S = 600.0
"""`--gcloud-token` mints a new token when the current one expires within this many seconds."""
PREFLIGHT_DATA = "x\n1\n"
"""The preflight renders the normalised catalogue file, which makes its own data; this only fills the slot."""

logger = logging.getLogger("anyplot.evals")


class SetupError(Exception):
    """A harness invocation that cannot run: its message says what to change."""


# --- Configuration ---------------------------------------------------------------------------


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m agents.evals.matrix",
        description="Run eval cases through the agent network's /v1 flow and report against a baseline.",
    )
    parser.add_argument("--provider", choices=sorted(PROVIDER_DEFAULTS), help="model family (default: the settings)")
    parser.add_argument("--model", help="model of every agent; the provider's default when only --provider is given")
    parser.add_argument("--judge-model", help="model of the scope and dataset judge; the provider's default")
    parser.add_argument("--location", choices=sorted(LOCATION_SURCHARGE), help="Vertex AI location (default eu)")
    parser.add_argument(
        "--renderer",
        choices=RENDERERS,
        help="render backend (default: AGENT_RENDERER when it is one of these, else remote)",
    )
    parser.add_argument("--render-url", help="the deployed renderer's URL for --renderer remote (AGENT_RENDER_URL)")
    parser.add_argument(
        "--gcloud-token",
        action="store_true",
        help="mint AGENT_RENDER_TOKEN with `gcloud auth print-identity-token` and renew it before it expires",
    )
    parser.add_argument("--no-preflight", action="store_true", help="skip the model-free preflight render")
    parser.add_argument(
        "--keep-attempts",
        action="store_true",
        help="also keep every attempt's PNG, code and data under attempts-<start>/ (for agents.evals.score)",
    )
    parser.add_argument("--cases", default="smoke", help="smoke, full, stress, or comma-separated globs over case ids")
    parser.add_argument(
        "--skip-pinned",
        action="store_true",
        help="leave out the promoted cases that may replay only on Claude through Vertex AI in eu, and run the rest",
    )
    parser.add_argument(
        "--static",
        action="store_true",
        help="run only the model-free static stage (agents/evals/stress.py); no model is called, renderer fake by default",
    )
    parser.add_argument("--repeats", type=int, default=1, help="runs per case (default 1)")
    parser.add_argument(
        "--max-attempts",
        type=int,
        choices=MAX_ATTEMPTS_CHOICES,
        help="adapter attempts per pipeline run, AGENT_MAX_ATTEMPTS (default: the settings, 2)",
    )
    parser.add_argument(
        "--thinking-budget",
        type=thinking_budgets,
        metavar="ROOT,ADAPTER",
        help=(
            "Claude only, for measurements: extra output tokens for adaptive thinking of the root and the adapter, "
            f"0 to {MAX_THINKING_BUDGET} each, 0 off (AGENT_ROOT_THINKING_BUDGET, AGENT_ADAPTER_THINKING_BUDGET)"
        ),
    )
    parser.add_argument(
        "--budget-usd",
        type=float,
        help="stop before a case that could take the estimated list-price cost past this (spent + costliest case)",
    )
    parser.add_argument(
        "--theme",
        choices=("light", "dark"),
        help="the site theme every turn sends (`?theme=`), the theme the plots render in (default: none, light)",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output directory (default agents/evals/reports)")
    parser.add_argument("--baseline", type=Path, help="baseline report (default: baselines/<pinned model>.json)")
    parser.add_argument("--no-baseline", action="store_true", help="do not compare with any baseline")
    parser.add_argument("--tolerance", type=float, default=DEFAULT_TOLERANCE, help="allowed pass-rate drop (0.05)")
    parser.add_argument("--save-baseline", action="store_true", help="write the report as baselines/<model>.json")
    parser.add_argument("--seed", type=int, default=0, help="seed of the gallery sample (default 0)")
    parser.add_argument("--gallery-size", type=int, default=GALLERY_SIZE, help="renders in the gallery (default 30)")
    parser.add_argument(
        "--runs-per-minute", type=int, default=EVAL_RUNS_PER_MINUTE, help="run queue start rate for this process"
    )
    args = parser.parse_args(argv)
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    if args.budget_usd is not None and args.budget_usd <= 0:
        parser.error("--budget-usd must be positive")
    if not 0 <= args.tolerance < 1:
        parser.error("--tolerance is a fraction between 0 and 1")
    if args.gallery_size < 0 or args.runs_per_minute < 1:
        parser.error("--gallery-size must be 0 or more and --runs-per-minute at least 1")
    return args


def thinking_budgets(value: str) -> tuple[int, int]:
    """`--thinking-budget ROOT,ADAPTER`: two whole numbers from 0 to `MAX_THINKING_BUDGET`."""
    parts = value.split(",")
    if len(parts) != 2 or not all(part.strip().isdigit() for part in parts):
        raise argparse.ArgumentTypeError("expected ROOT,ADAPTER, two whole numbers such as 0,2048")
    root, adapter = (int(part) for part in parts)
    if root > MAX_THINKING_BUDGET or adapter > MAX_THINKING_BUDGET:
        raise argparse.ArgumentTypeError(f"each budget is at most {MAX_THINKING_BUDGET}")
    return root, adapter


def configure(args: argparse.Namespace, environ: MutableMapping[str, str]) -> None:
    """Write the flags into the `AGENT_*` environment the settings read; runs before any `agents.anyplot` import.

    `--provider` alone selects that provider's default model and judge; `--model` alone
    implies its provider; `--max-attempts` sets `AGENT_MAX_ATTEMPTS`; `--thinking-budget`
    sets `AGENT_ROOT_THINKING_BUDGET` and `AGENT_ADAPTER_THINKING_BUDGET`. The environment's
    own `AGENT_*` values stay for everything no flag names. With the `remote` or `local`
    renderer the process runs as `ENVIRONMENT=development` (outside Cloud Run), whatever
    the shell exported: only development accepts a developer's renderer token and the
    `local` backend. The footer strip is off unless the environment sets `AGENT_WATERMARK`,
    so the saved renders stay
    the raw ones the baselines were made from.
    """
    environ["PYTHON_DOTENV_DISABLED"] = "1"
    environ["ADK_DISABLE_LOAD_DOTENV"] = "1"
    environ.pop("AGENT_DEV_FIXTURE", None)
    environ.setdefault("AGENT_WATERMARK", "false")
    provider = args.provider
    if provider is None and args.model:
        provider = next((name for prefix, name in MODEL_PROVIDERS.items() if args.model.startswith(prefix)), None)
        if provider is None:
            raise SetupError(f"cannot tell the provider of {args.model!r}; pass --provider")
    if provider is not None:
        default_model, default_judge = PROVIDER_DEFAULTS[provider]
        environ["AGENT_PROVIDER"] = provider
        environ["AGENT_MODEL"] = args.model or default_model
        environ["AGENT_JUDGE_MODEL"] = args.judge_model or default_judge
    elif args.judge_model:
        environ["AGENT_JUDGE_MODEL"] = args.judge_model
    if args.location:
        environ["AGENT_LOCATION"] = args.location
    if args.max_attempts is not None:
        environ["AGENT_MAX_ATTEMPTS"] = str(args.max_attempts)
    if args.thinking_budget is not None:
        root, adapter = args.thinking_budget
        environ["AGENT_ROOT_THINKING_BUDGET"] = str(root)
        environ["AGENT_ADAPTER_THINKING_BUDGET"] = str(adapter)
    configured = environ.get("AGENT_RENDERER")
    fallback = "fake" if getattr(args, "static", False) else "remote"
    renderer = args.renderer or (configured if configured in RENDERERS else fallback)
    environ["AGENT_RENDERER"] = renderer
    if renderer in DEVELOPER_RENDERERS and "K_SERVICE" not in environ:
        environ["ENVIRONMENT"] = "development"
    else:
        environ.setdefault("ENVIRONMENT", "development")
    if args.render_url:
        if renderer != "remote":
            raise SetupError("--render-url needs --renderer remote")
        environ["AGENT_RENDER_URL"] = args.render_url
    if args.gcloud_token and renderer != "remote":
        raise SetupError("--gcloud-token needs --renderer remote")
    environ["AGENT_RUNS_PER_MINUTE"] = str(args.runs_per_minute)
    environ["AGENT_GLOBAL_DAILY_TOKEN_BUDGET"] = str(EVAL_GLOBAL_DAILY_TOKENS)


@dataclass
class MatrixConfig:
    """What one matrix run does besides running the cases."""

    cases: str = "smoke"
    repeats: int = 1
    budget_usd: float | None = None
    out: Path = DEFAULT_OUT
    baseline: dict[str, Any] | None = None
    baseline_path: Path | None = None
    tolerance: float = DEFAULT_TOLERANCE
    seed: int = 0
    gallery_size: int = GALLERY_SIZE
    save_baseline: bool = False
    baselines_dir: Path = BASELINES_DIR
    preflight: bool = True
    render_token: "RenderToken | None" = None
    keep_attempts: bool = False
    theme: str | None = None
    """`--theme`: the site theme every turn sends, as the page does; None sends none, and the plots render light."""
    pinned_left_out: int = 0
    """How many pinned promoted cases `--skip-pinned` left out, the stamp's `pinned_left_out`; never their ids, which
    go to stderr alone."""
    argv: list[str] = field(default_factory=list)


# --- Every attempt's render (--keep-attempts) -------------------------------------------------


@dataclass
class AttemptRecorder:
    """Keeps the PNG, the code and the data of every render a case's runs make (`--keep-attempts`).

    The pipeline keeps only the shipped version; to score the first attempt next to
    it, the harness wraps the render backend (`wrap`) and writes each render the
    pipeline sends while a case runs to `out`, as `<case>-r<repeat>-<turn>-n<k>.png`
    with its run-form code (`.py.txt`) and, once per run, the data the code reads
    (`<case>-r<repeat>.csv`).
    The k-th render of a turn is the k-th attempt that reached the renderer (an
    attempt that failed its check renders nothing); the record lists them under
    `attempt_renders`. Renders outside a case (the preflight) are not kept.
    """

    out: Path
    label: str | None = None
    entries: list[dict[str, Any]] | None = None
    count: int = 0

    def begin(self, label: str, entries: list[dict[str, Any]]) -> None:
        self.label, self.entries, self.count = label, entries, 0

    def end(self) -> None:
        self.label, self.entries = None, None

    def wrap(self, backend: Any) -> "RecordingBackend":
        return RecordingBackend(backend, self)

    def keep(self, job: Any, result: Any) -> None:
        if self.label is None or self.entries is None:
            return
        self.out.mkdir(parents=True, exist_ok=True)
        run = self.label.rsplit("-", 1)[0]
        data = self.out / f"{run}.csv"
        if not data.exists():
            data.write_text(job.data_csv, encoding="utf-8")
        for theme, output in result.outputs.items():
            self.count += 1
            stem = f"{self.label}-n{self.count}"
            # `.py.txt`, so that mypy and pytest, which read every `.py` file under the checkout, skip the kept code.
            (self.out / f"{stem}.py.txt").write_text(job.source, encoding="utf-8")
            png = None
            if output.png:
                (self.out / f"{stem}.png").write_bytes(output.png)
                png = f"{self.out.name}/{stem}.png"
            self.entries.append(
                {
                    "turn": self.label.rsplit("-", 1)[1],
                    "render": self.count,
                    "theme": theme,
                    "exit_code": output.exit_code,
                    "png": png,
                    "code": f"{self.out.name}/{stem}.py.txt",
                    "data": f"{self.out.name}/{data.name}",
                }
            )


@dataclass
class RecordingBackend:
    """A render backend that hands every result to its `AttemptRecorder` before returning it."""

    backend: Any
    recorder: AttemptRecorder
    name: str = ""

    def __post_init__(self) -> None:
        self.name = str(self.backend.name)

    async def render(self, job: Any) -> Any:
        result = await self.backend.render(job)
        self.recorder.keep(job, result)
        return result

    async def run_data(self, job: Any) -> Any:
        """A data run (`run_data_code`) is no plot attempt: passed through unrecorded."""
        return await self.backend.run_data(job)

    async def convert(self, job: Any) -> Any:
        """A file conversion is no plot attempt either: passed through unrecorded."""
        return await self.backend.convert(job)

    async def page(self, job: Any) -> Any:
        """A page build (the `plot.html` download) runs no plot code: passed through unrecorded."""
        return await self.backend.page(job)

    async def aclose(self) -> None:
        close = getattr(self.backend, "aclose", None)
        if close is not None:
            await close()


# --- The renderer: token and preflight -------------------------------------------------------


def token_expiry(token: str) -> float | None:
    """The `exp` claim of a JWT, read without verifying it; None when it has none."""
    parts = token.split(".")
    if len(parts) != 3:
        return None
    try:
        claims = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
    except ValueError, binascii.Error:
        return None
    expiry = claims.get("exp") if isinstance(claims, dict) else None
    return float(expiry) if isinstance(expiry, int | float) and not isinstance(expiry, bool) else None


def gcloud_token() -> str:
    """A fresh ID token of your gcloud account (`gcloud auth print-identity-token`); never printed or logged."""
    try:
        done = subprocess.run(list(GCLOUD_TOKEN_COMMAND), capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise SetupError(f"`gcloud auth print-identity-token` did not run ({type(exc).__name__})") from None
    token = done.stdout.strip()
    if done.returncode != 0 or token.count(".") != 2:
        raise SetupError(
            f"`gcloud auth print-identity-token` failed (exit {done.returncode}); run `gcloud auth login` first"
        )
    return token


def token_note(environ: MutableMapping[str, str], clock: Callable[[], float] = time.time) -> str | None:
    """A warning when a static `AGENT_RENDER_TOKEN` will expire during a long run."""
    token = environ.get("AGENT_RENDER_TOKEN")
    expiry = token_expiry(token) if token else None
    if expiry is None:
        return None
    minutes = max(0, int((expiry - clock()) // 60))
    return (
        f"AGENT_RENDER_TOKEN expires in {minutes} min; a run that outlasts it stops with exit code 4. "
        "Pass --gcloud-token to renew it during the run."
    )


@dataclass
class RenderToken:
    """Keeps `AGENT_RENDER_TOKEN` fresh for a run that outlasts the token's hour (`--gcloud-token`).

    Before each case `renew` checks the token's `exp`; within `margin_s` of it, it mints
    a new one, rebuilds the settings and swaps the backend inside the one
    `SerialRenderer`, so the render semaphore stays the same object.
    """

    environ: MutableMapping[str, str]
    mint: Callable[[], str] = gcloud_token
    clock: Callable[[], float] = time.time
    margin_s: float = TOKEN_REFRESH_MARGIN_S
    renewed: int = 0

    def due(self) -> bool:
        token = self.environ.get("AGENT_RENDER_TOKEN")
        expiry = token_expiry(token) if token else None
        return expiry is None or expiry - self.clock() < self.margin_s

    async def renew(self, services: "Services") -> bool:
        """Mint and install a new token when the current one is due; True when it did."""
        if not self.due():
            return False
        from agents.anyplot.settings import get_settings

        self.environ["AGENT_RENDER_TOKEN"] = await asyncio.to_thread(self.mint)
        get_settings.cache_clear()
        serial = services.backend
        old, serial.backend = serial.backend, services.backend_factory()
        close = getattr(old, "aclose", None)
        if old is not serial.backend and close is not None:
            await close()
        self.renewed += 1
        return True


def _passes_security(case: "EvalCase", runtime: "RuntimeAdapter") -> bool:
    """Whether a case's normalised catalogue file passes the SECURITY profile as it stands (`RuntimeAdapter.security`,
    the profile every working form the chat renders meets). The eligibility scan accepts more: an example dataset in
    the original (scikit-learn's built-in data, or seaborn's `load_dataset`, which downloads), which the chat replaces
    before anything runs, so an eligible file may still fail here and may need the network."""
    return not runtime.security(runtime.normalise(case.snapshot().code, case.library))


def _renders_as_it_stands(case: "EvalCase", runtime: "RuntimeAdapter") -> bool:
    """Whether the preflight may render a case's normalised catalogue file unchanged: it passes the SECURITY profile
    (`_passes_security`), and it imports nothing the image's MUI X lacks (`unavailable-import`, which only the
    JavaScript runtime reports)."""
    from agents.anyplot.render.runtimes.javascript import UNAVAILABLE_IMPORT_RULE

    if not _passes_security(case, runtime):
        return False
    normalised = runtime.normalise(case.snapshot().code, case.library)
    findings = runtime.adaptation(normalised, original_palette=[])
    return not any(finding.rule == UNAVAILABLE_IMPORT_RULE for finding in findings)


async def preflight(cases: list["EvalCase"], services: "Services", echo: Callable[[str], None]) -> None:
    """Render the catalogue file of each library's first case once, before any model call; SetupError if it fails.

    The job is the normalised original (it makes its own data) in the light theme,
    through `services.backend`, the same path as the pipeline's renders. It proves the
    backend renders at all: reachable, the caller accepted, the library in the image; it
    evaluates no case. A catalogue file that imports what the image's MUI X lacks
    (`unavailable-import`, a file written for MUI X 7) fails the bundle step until the adapter
    rewrites it, so it proves nothing about the renderer: the library's first selected case
    whose file has no such import stands in for it, and when no selected case has one (a run of
    `scatter-basic-muix-*` alone, the case that tests the rewrite), the library's smoke case
    from the committed fixtures does (`make_fixtures.LIBRARY_SMOKE`, the `smoke` tag). Only a
    library without such a smoke case renders its first file and fails as before.

    Nothing renders a file the SECURITY profile refuses (`_passes_security`): the chat renders
    only adapted code that passed it, and an eligible original may not: it may load an example
    dataset, seaborn's by download, which the eligibility scan accepts because the chat replaces
    it. Such a file never
    stands in, and when no case and no smoke case can, the run stops with a `SetupError` before
    any render.
    """
    from agents.anyplot.render.contract import RendererUnavailable, RenderJob
    from agents.anyplot.render.runtimes import runtime_for
    from agents.anyplot.settings import get_settings
    from agents.evals.cases import load_cases, select_cases
    from agents.evals.replay import NO_MODEL_CALL

    firsts: dict[str, EvalCase] = {}
    for case in cases:
        firsts.setdefault(case.library, case)
    timeout = float(get_settings().render_timeout_s)
    smoke: list[EvalCase] | None = None
    for library, first in firsts.items():
        runtime = runtime_for(library, cpu_seconds=int(timeout))
        stand_in = next(
            (each for each in cases if each.library == library and _renders_as_it_stands(each, runtime)), None
        )
        if stand_in is None:
            # The stand-in lends only its catalogue file, rendered on `PREFLIGHT_DATA`: no model sees any case.
            smoke = smoke if smoke is not None else select_cases(load_cases(), "smoke", routes=NO_MODEL_CALL)
            stand_in = next(
                (each for each in smoke if each.library == library and _renders_as_it_stands(each, runtime)), None
            )
            if stand_in is not None:
                echo(
                    f"preflight: no selected {library} case's catalogue file renders as it stands (it imports what "
                    f"the image lacks or fails the SECURITY profile); the smoke case {stand_in.case_id} proves the "
                    "renderer instead"
                )
        case = stand_in or first
        if stand_in is None and not _passes_security(first, runtime):
            raise SetupError(
                f"preflight: no {library} case or smoke case has a catalogue file that passes the SECURITY profile as "
                f"it stands, so none is rendered unchanged ({first.spec_id})"
            )
        job = RenderJob(
            job_id=secrets.token_hex(8),
            language=runtime.language,
            library=library,
            source=runtime.normalise(case.snapshot().code, library),
            data_csv=PREFLIGHT_DATA,
            themes=("light",),
            timeout_s=timeout,
        )
        started = time.monotonic()
        try:
            result = await services.backend.render(job)
        except RendererUnavailable as exc:
            raise SetupError(f"preflight render of {case.spec_id} ({library}): {exc}") from None
        except Exception as exc:
            raise SetupError(f"preflight render of {case.spec_id} ({library}) failed: {type(exc).__name__}") from None
        output = result.outputs.get("light")
        if output is None or output.exit_code != 0 or not output.png:
            why = "no output" if output is None else f"exit code {output.exit_code}"
            if output is not None and output.timed_out:
                why += ", timed out"
            if output is not None and output.stderr_tail:
                why += f", {runtime.error_summary(output.stderr_tail)}"
            raise SetupError(f"preflight render of {case.spec_id} ({library}) failed: {why}")
        echo(f"preflight: {case.spec_id} ({library}) rendered in {time.monotonic() - started:.1f} s")


# --- Observation -----------------------------------------------------------------------------


class AttributionCollector(logging.Handler):
    """Collects the attribution log's JSON lines by request id (the harness sets one per request)."""

    def __init__(self) -> None:
        super().__init__(level=logging.INFO)
        self.lines: dict[str, list[dict[str, Any]]] = {}

    def emit(self, record: logging.LogRecord) -> None:
        try:
            data = json.loads(record.getMessage())
        except TypeError, ValueError:
            return
        if isinstance(data, dict) and isinstance(data.get("request_id"), str):
            self.lines.setdefault(data["request_id"], []).append(data)

    def take(self, request_id: str) -> list[dict[str, Any]]:
        return self.lines.pop(request_id, [])


class TimedApp:
    """An ASGI wrapper that timestamps every response body chunk.

    httpx's `ASGITransport` hands the client the whole body at once, so the client
    cannot see when each SSE event left the service; the wrapper can. The harness runs
    one request at a time and clears `chunks` before each streamed turn.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.chunks: list[tuple[float, bytes]] = []

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def timed(message: Message) -> None:
            if message["type"] == "http.response.body" and message.get("body"):
                self.chunks.append((time.monotonic(), message["body"]))
            await send(message)

        await self.app(scope, receive, timed)


Event = tuple[float, str, dict[str, Any]]


def parse_events(chunks: list[tuple[float, bytes]], started: float) -> list[Event]:
    """The SSE events of a stream as `(seconds since started, name, data)`, each timed by the chunk that ended it."""
    decoder = codecs.getincrementaldecoder("utf-8")()
    events: list[Event] = []
    buffer = ""
    for at, body in chunks:
        buffer += decoder.decode(body)
        while "\n\n" in buffer:
            block, buffer = buffer.split("\n\n", 1)
            name, data = None, None
            for line in block.splitlines():
                if line.startswith("event: "):
                    name = line[len("event: ") :]
                elif line.startswith("data: "):
                    data = line[len("data: ") :]
            if name is None or data is None:
                continue
            try:
                payload = json.loads(data)
            except ValueError:
                payload = {}
            events.append((at - started, name, payload if isinstance(payload, dict) else {}))
    return events


# --- One case --------------------------------------------------------------------------------


def base_record(case: "EvalCase", repeat: int) -> dict[str, Any]:
    """A run record before the run: every field the report reads, with its empty value.

    `origin`, `sent_at`, `lane`, `owner_chat`, `earlier_case` and `saved_session` are what `replay.is_pinned`
    reads, so `score.py` can apply the same rule to the renders `--keep-attempts` kept, also after the case itself has
    left `.cases/`.
    """
    from agents.evals.replay import format_sent_at

    return {
        "case_id": case.case_id,
        "repeat": repeat,
        "spec_id": case.spec_id,
        "library": case.library,
        "perturbation": case.perturbation,
        "expected": case.expected,
        "tags": list(case.tags),
        "origin": case.origin,
        "sent_at": format_sent_at(case.sent_at) if case.sent_at is not None else None,
        "lane": case.lane,
        "owner_chat": case.owner_chat,
        "earlier_case": case.earlier_case,
        "saved_session": case.saved_session,
        "status": "harness_error",
        "reason": None,
        "attempts": 0,
        "passed": False,
        "accepted": False,
        "accept_match": None,
        "padded": False,
        "adaptation": [],
        "advisory": [],
        "texts": None,
        "texts_expected": None,
        "probe_errors": {},
        "unbacked_quotes": 0,
        "checks": {},
        "checks_passed": None,
        "view": None,
        "residual_defects": [],
        "gate_failures": {},
        "validator_rejections": {},
        "adapter_outcomes": {},
        "edit_apply_failures": 0,
        "reviewer": {"verdict": None, "defects": []},
        "llm_calls": 0,
        "llm_calls_by_agent": {},
        "tokens": dict.fromkeys(TOKEN_KINDS, 0),
        "model_versions": [],
        "cost_usd": 0.0,
        "ttfe_s": None,
        "e2e_s": None,
        "queue_s": None,
        "render_s": [],
        "render_wall_s": [],
        "turns": 0,
        "png": None,
        "error": None,
        "reply_error": None,
        "pipeline_error": None,
        # Schema 2: where the run stopped, attempt by attempt and call by call (all content-free).
        "stage": None,
        "stages": [],
        "shipped_attempt": None,
        "reviewed_attempt": None,
        "attempt_log": [],
        "calls": [],
        "tool_calls": [],
        "finish_reasons": {},
        "edit_failure_kinds": {},
        "edit_tolerant": {},
        "banned_imports": {},
        "answer_outcomes": {},
        "answer_rules": {},
        "language": None,
    }


def module_path(value: Any) -> str:
    """A logged banned-import label, re-checked against the validator's closed vocabulary, else `?`."""
    from agents.anyplot.code.validate import module_label

    return module_label(str(value))


def _int(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def _number(value: Any) -> float:
    return float(value) if isinstance(value, int | float) and not isinstance(value, bool) else 0.0


def finish_reason(value: Any) -> str:
    """A logged finish reason by its enum name; older lines wrote `FinishReason.MAX_TOKENS`, a missing one is `unknown`."""
    text = str(value).removeprefix("FinishReason.") if value else ""
    return text or "unknown"


def agent_kind(name: Any) -> str:
    """The kind of a logged agent name: `root`, `adapter` (any library) or `reviewer`."""
    text = str(name)
    if text == "anyplot":
        return "root"
    return "adapter" if text.startswith("adapter_") else text


def kind_model(name: Any, settings: "AgentSettings") -> str:
    """The model a logged agent ran on: its kind's model (`models.model_for`), else `AGENT_MODEL`."""
    from agents.anyplot.models import MODEL_KINDS, model_for

    kind = agent_kind(name)
    return model_for(kind, settings) if kind in MODEL_KINDS else settings.model


def _any_index(rule: str) -> str:
    """A logged schema rule (`defects.3.observed:string_too_long`) with its list indices written `*`."""
    location, _, kind = rule.rpartition(":")
    parts = ["*" if part.isdigit() else part for part in location.split(".")]
    return f"{'.'.join(parts)}:{kind}"


def tool_entry(turn: int, line: dict[str, Any]) -> dict[str, Any]:
    """One logged tool call of a turn, content-free: the tool's name (a root tool's, else `other`, since the model
    writes the name), the guards' verdict (`ledger.GuardVerdict`) and whether it came without arguments (a field of its
    own on the line, because the arguments' hash is salted per process). A plot button's turn should open with
    `plot_pipeline` and no arguments."""
    from agents.anyplot.plugins.ledger import guard_verdict
    from agents.anyplot.plugins.tool_safety import recorded_name

    return {
        "turn": turn,
        "tool": recorded_name(str(line.get("tool"))),
        "verdict": guard_verdict(line.get("verdict")),
        "no_args": line.get("no_args") is True,
    }


def _attempt_entry(record: dict[str, Any], attempt: int) -> dict[str, Any]:
    """The `attempt_log` entry of the current turn's attempt, appended on first use (attempts restart per turn)."""
    turn = record["turns"]
    log: list[dict[str, Any]] = record["attempt_log"]
    for entry in log:
        if entry["turn"] == turn and entry["attempt"] == attempt:
            return entry
    entry = {"turn": turn, "attempt": attempt}
    log.append(entry)
    return entry


def _book_attempt(record: dict[str, Any], hook: str, line: dict[str, Any]) -> None:
    """Fold one `pipeline_*` line into its attempt's entry: the per-attempt view the counters lose."""
    entry = _attempt_entry(record, _int(line.get("attempt")))
    if hook == "pipeline_adapt":
        entry["adapter"] = str(line.get("outcome"))
        entry["finish_reason"] = finish_reason(line.get("finish_reason"))
        entry["candidates"], entry["thoughts"] = _int(line.get("candidates")), _int(line.get("thoughts"))
        if line.get("outcome") == "plan":
            entry["edits"], entry["full_code"] = _int(line.get("edits")), bool(line.get("full_code"))
    elif hook == "pipeline_check":
        entry["check"] = str(line.get("outcome"))
        entry["edit_failure_kinds"] = dict(line.get("edit_failure_kinds") or {})
        entry["edit_tolerant"] = dict(line.get("edit_tolerant") or {})
        entry["validator"] = [str(rule) for rule in line.get("validator") or []]
        entry["banned_imports"] = [module_path(module) for module in line.get("banned_imports") or []]
        entry["adaptation"] = [str(rule) for rule in line.get("adaptation") or []]
    elif hook == "pipeline_render":
        entry["render"] = {
            "passed": bool(line.get("passed")),
            "canvas_ok": bool(line.get("canvas_ok")),
            "gates": [str(gate) for gate in line.get("gates") or []],
        }
    elif hook == "pipeline_review":
        entry["review"] = str(line.get("verdict"))
        entry["review_finish_reason"] = finish_reason(line.get("finish_reason"))


def _book_stages(record: dict[str, Any], line: dict[str, Any]) -> None:
    """The run's stage, the stage of each attempt of this turn, and the shipped and reviewed attempts."""
    stages = [str(stage) for stage in line.get("stages") or []]
    record["stage"] = str(line["stage"]) if line.get("stage") else None
    record["stages"] = stages
    record["shipped_attempt"] = _int(line.get("shipped_attempt")) or None
    record["reviewed_attempt"] = _int(line.get("reviewed_attempt")) or None
    for number, stage in enumerate(stages, start=1):
        _attempt_entry(record, number)["stage"] = stage


def book_attribution(record: dict[str, Any], lines: list[dict[str, Any]], settings: "AgentSettings") -> None:
    """Add one request's attribution lines to the run record: calls, tokens, cost, and the pipeline's findings."""
    gates: Counter[str] = Counter(record["gate_failures"])
    validator: Counter[str] = Counter(record["validator_rejections"])
    adapter: Counter[str] = Counter(record["adapter_outcomes"])
    agents: Counter[str] = Counter(record["llm_calls_by_agent"])
    kinds: Counter[str] = Counter(record["edit_failure_kinds"])
    tolerant: Counter[str] = Counter(record["edit_tolerant"])
    modules: Counter[str] = Counter(record["banned_imports"])
    answers: Counter[str] = Counter(record["answer_outcomes"])
    rules: Counter[str] = Counter(record["answer_rules"])
    probe_errors: Counter[str] = Counter(record["probe_errors"])
    finishes = {kind: Counter[str](reasons) for kind, reasons in record["finish_reasons"].items()}
    versions = set(record["model_versions"])
    tokens = record["tokens"]
    for line in lines:
        hook = line.get("hook")
        if hook == "model":
            record["llm_calls"] += 1
            agents[str(line.get("agent"))] += 1
            for kind in MODEL_TOKEN_KINDS:
                tokens[kind] += _int(line.get(kind))
            if line.get("model_version"):
                versions.add(str(line["model_version"]))
            # Priced at the model its agent kind ran on (an experiment may give the adapter another one).
            record["cost_usd"] += call_cost(kind_model(line.get("agent"), settings), settings.location, line)
            reason = finish_reason(line.get("finish_reason"))
            finishes.setdefault(agent_kind(line.get("agent")), Counter())[reason] += 1
            record["calls"].append(
                {
                    "turn": record["turns"],
                    "agent": str(line.get("agent")),
                    "finish_reason": reason,
                    **{kind: _int(line.get(kind)) for kind in ("prompt", "cached", "candidates", "thoughts")},
                }
            )
        elif hook == "tool":
            record["tool_calls"].append(tool_entry(record["turns"], line))
        elif hook in ("data_judge", "notes_judge", "scope_guard"):
            judge_in, judge_out = _int(line.get("judge_input")), _int(line.get("judge_output"))
            if not judge_in and not judge_out:
                judge_in = _int(line.get("judge_tokens"))  # a line without the split prices everything as input
            tokens["judge_input"] += judge_in
            tokens["judge_output"] += judge_out
            record["cost_usd"] += judge_cost(settings.judge_model, settings.location, judge_in, judge_out)
        elif hook == "pipeline_adapt":
            adapter[str(line.get("outcome"))] += 1
            _book_attempt(record, hook, line)
        elif hook == "pipeline_check":
            record["edit_apply_failures"] += _int(line.get("edit_failures"))
            kinds.update({str(kind): _int(count) for kind, count in (line.get("edit_failure_kinds") or {}).items()})
            tolerant.update({str(tier): _int(count) for tier, count in (line.get("edit_tolerant") or {}).items()})
            validator.update(str(rule) for rule in line.get("validator") or [])
            modules.update(module_path(module) for module in line.get("banned_imports") or [])
            if line.get("outcome") == "loader_failed":
                validator["loader"] += 1
            _book_attempt(record, hook, line)
        elif hook == "pipeline_render":
            gates.update(str(gate) for gate in line.get("gates") or [])
            if line.get("probe_error"):
                probe_errors[str(line["probe_error"])] += 1
            record["render_s"].append(_number(line.get("render_s")))
            wall = line.get("wall_s")
            if isinstance(wall, dict):
                record["render_wall_s"] += [_number(value) for value in wall.values()]
            _book_attempt(record, hook, line)
        elif hook == "pipeline_review":
            record["reviewer"] = {"verdict": line.get("verdict"), "defects": list(line.get("defects") or [])}
            _book_attempt(record, hook, line)
        elif hook == "answer_schema":
            kind = agent_kind(line.get("agent"))
            answers[f"{kind} {line.get('outcome')}"] += 1
            rules.update(f"{kind} {_any_index(str(rule))}" for rule in line.get("errors") or [])
        elif hook == "pipeline_result":
            record["padded"] = bool(line.get("padded"))
            record["adaptation"] = [str(rule) for rule in line.get("adaptation") or []]
            record["advisory"] = [str(gate) for gate in line.get("advisory") or []]
            texts = line.get("texts")
            record["texts"] = [str(role) for role in texts] if isinstance(texts, list) else None
            record["texts_expected"] = line.get("texts_expected") is True
            if line.get("error"):
                record["pipeline_error"] = str(line["error"])
            _book_stages(record, line)
        elif hook == "queue":
            record["queue_s"] = (record["queue_s"] or 0.0) + _number(line.get("waited_s"))
    record["gate_failures"] = dict(sorted(gates.items()))
    record["validator_rejections"] = dict(sorted(validator.items()))
    record["adapter_outcomes"] = dict(sorted(adapter.items()))
    record["llm_calls_by_agent"] = dict(sorted(agents.items()))
    record["edit_failure_kinds"] = dict(sorted((kind, count) for kind, count in kinds.items() if count))
    record["edit_tolerant"] = dict(sorted((tier, count) for tier, count in tolerant.items() if count))
    record["banned_imports"] = dict(sorted(modules.items()))
    record["answer_outcomes"] = dict(sorted(answers.items()))
    record["answer_rules"] = dict(sorted(rules.items()))
    record["probe_errors"] = dict(sorted(probe_errors.items()))
    record["finish_reasons"] = {kind: dict(sorted(reasons.items())) for kind, reasons in sorted(finishes.items())}
    record["model_versions"] = sorted(versions)


@dataclass
class Turn:
    """One `/messages` request: its HTTP status, the error detail, and the timed events."""

    status_code: int
    detail: str | None
    events: list[Event]


def _detail(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return f"http {response.status_code}"
    detail = body.get("detail") if isinstance(body, dict) else None
    return detail if isinstance(detail, str) else f"http {response.status_code}"


def book_turn(record: dict[str, Any], turn: Turn) -> dict[str, Any] | None:
    """Read one turn's stream into the record; the `plot` event's data, if there was one."""
    record["turns"] += 1
    if turn.status_code != 200:
        record["status"], record["reason"] = "error", turn.detail
        return None
    plot = refusal = error = None
    first = done = last = None
    for at, name, data in turn.events:
        last = at
        if first is None and name != "ready" and not (name == "status" and data.get("step") == "queued"):
            first = at
        if name == "plot":
            plot = data
        elif name == "refusal":
            refusal = data
        elif name == "error":
            error = data
        elif name == "done":
            done = at
            if isinstance(data.get("language"), dict):
                # A `done` without it (a turn refused before the queue) keeps the earlier turn's value.
                record["language"] = data["language"]
    if record["turns"] == 1:
        record["ttfe_s"] = first
    elapsed = done if done is not None else last
    if elapsed is not None:
        record["e2e_s"] = (record["e2e_s"] or 0.0) + elapsed
    code = error.get("code") if error is not None else None
    if plot is not None:
        record["status"] = plot.get("status")
        record["reason"] = plot.get("reason")
        record["attempts"] = int(plot.get("attempts") or 0)
        record["residual_defects"] = list(plot.get("residual_defects") or [])
        if code in MODEL_ERRORS:
            record["reply_error"] = code  # the plot stands; the reply beside it was the model's miss
        elif error is not None:
            record["error"] = code
    elif refusal is not None:
        record["status"], record["reason"] = "refused", refusal.get("code")
    elif code in MODEL_ERRORS:
        record["status"] = record["reply_error"] = code
    elif error is not None:
        record["status"], record["reason"] = "error", code
    else:
        record["status"], record["reason"] = "error", "no_result"
    return plot


QUOTED_PASSAGE = re.compile(r'[„“"«»]\s*([^„“”"«»\n]{2,200}?)\s*[“”"«»]')
"""A passage the root quotes: in straight or typographic double quotes or guillemets (German „…“, English “…”, French
«…»); backticks name the page's controls and are no quote of the plot."""


def _norm_quote(text: str) -> str:
    return " ".join(text.casefold().split()).strip(".,;:!?…")


def _stands_in(wanted: str, text: str) -> bool:
    """`wanted` stands whole in `text`: `jahrgang` is not in `jahrgangsstufe`, `fach` is in `nach fach und`."""
    before = r"(?<!\w)" if re.match(r"\w", wanted) else ""
    after = r"(?!\w)" if re.search(r"\w$", wanted) else ""
    return re.search(before + re.escape(wanted) + after, text) is not None


def _role_texts(role: Any) -> list[str]:
    """The listed texts of one `PlotShows.texts` role record (`texts`, or `first` and `last`), never its keys."""
    if not isinstance(role, dict):
        return []
    return [str(text) for key in ("texts", "first", "last") for text in role.get(key) or []]


def unbacked_quotes(replies: list[str], shows: dict[str, Any] | None) -> int:
    """How many passages the root's replies to a shipped plot quote that no drawn text and no requested text holds.

    The root may quote a title, a label or a format only from `shows.texts` (root.md), and a requested text from
    `requested_not_found`; a passage that stands in neither was invented or came from elsewhere (a column name, the
    adapter's notes). A quote of whole words of a drawn text counts as backed. Content stays in process: the count
    is all the record keeps.
    """
    shows = shows or {}
    texts = shows.get("texts")
    groups = texts.values() if isinstance(texts, dict) else []
    drawn = [_norm_quote(text) for group in groups for text in _role_texts(group)]
    drawn += [_norm_quote(str(text)) for text in shows.get("requested_not_found") or []]
    count = 0
    for reply in replies:
        for passage in QUOTED_PASSAGE.findall(reply):
            wanted = _norm_quote(passage)
            if wanted and not any(_stands_in(wanted, text) for text in drawn):
                count += 1
    return count


def shipped_shows(sid: str, number: Any) -> dict[str, Any] | None:
    """`PlotShows` of the shipped version `number` (the `plot` event's), from the in-process services the app runs
    on; None for a version it does not hold."""
    from agents.anyplot.services import get_services

    if not isinstance(number, int) or isinstance(number, bool) or number < 1:
        return None
    version = get_services().versions.get(sid, number)
    shows = version.result.shows if version is not None else None
    return shows.model_dump(mode="json") if shows is not None else None


async def store_data_steps(runtime: "Runtime", user: str, sid: str, steps: Sequence[Sequence[dict[str, Any]]]) -> None:
    """Each step's `prepare_data` operations applied to the session's current data and stored as its next version,
    with the change lines the session block shows, as the tool stores one; no model call. A case's data steps in the
    matrix (`EvalCase.before_operations`) and a prep case's earlier changes (`prep.PrepCase.before_operations`) both
    come this way. Their lists passed the `Operation` models already, so a refusal here is a fixture bug and raises."""
    from agents.anyplot.data.prepare import PrepareArgs, apply_and_parse
    from agents.anyplot.dataset_versions import push_version
    from agents.anyplot.services import get_services
    from agents.anyplot.session_state import read_session

    store = get_services().datasets
    for operations in steps:
        session = await runtime.session(user, sid)
        view = read_session(session.state)
        stored = store.get(view.dataset_id, sid) if view is not None and view.dataset_id else None
        if view is None or stored is None:
            raise RuntimeError("the case's session has no data to change")
        args = PrepareArgs.model_validate({"operations": list(operations)})
        prepared, parsed = apply_and_parse(stored.as_parsed(), args.operations, language=view.language)
        version = push_version(
            store,
            sid,
            view,
            parsed,
            view.snapshot,
            converted=prepared.converted,
            row_numbers=prepared.row_numbers,
            splits=prepared.splits,
            changes=prepared.changes,
        )
        await runtime.write_state(session, version.delta)


async def store_view(runtime: "Runtime", user: str, sid: str, operations: Sequence[dict[str, Any]]) -> "PlotView":
    """A view of the plot set on the session's current table as `prepare_data` sets one for the root: the call
    routed and merged into an empty view (`plot_view.route`, `plot_view.merged`), checked against the table
    (`plot_view.view_of`) and stored with `plot_view.settled_delta`; no model call. No route sets a view (the page's
    `.show_all()` only clears one), so a matrix case's `before_view` (`EvalCase.before_view`) and a prep case's
    earlier view (`prep.PrepCase.before_view`) both come this way. Their operations passed the `Operation` models and
    `route` already, so a view that does not fit the table raises here: a fixture bug, never a view the run would
    silently clear."""
    from pydantic import TypeAdapter

    from agents.anyplot.data.prepare import Operation
    from agents.anyplot.plot_view import PlotView, merged, route, settled_delta, view_of
    from agents.anyplot.services import get_services
    from agents.anyplot.session_state import read_session

    session = await runtime.session(user, sid)
    view = read_session(session.state)
    stored = get_services().datasets.get(view.dataset_id, sid) if view is not None and view.dataset_id else None
    if view is None or stored is None:
        raise RuntimeError("the case's session has no data to set a view on")
    held = merged(PlotView(), route(TypeAdapter(list[Operation]).validate_python(list(operations))))
    view_of(stored.as_parsed(), held, view.language)
    await runtime.write_state(session, settled_delta(held))
    return held


def version_facts(sid: str, number: Any) -> dict[str, Any] | None:
    """What `follow_up_checks` and `view_record` read of the shipped version `number`: its code, plot language,
    theme, drawn texts, missed requested texts, and the view it drew with its rows (`CodeVersion.view`,
    `CodeVersion.view_rows`), from the in-process services; None for a version it does not hold."""
    from agents.anyplot.services import get_services

    if not isinstance(number, int) or isinstance(number, bool) or number < 1:
        return None
    version = get_services().versions.get(sid, number)
    if version is None:
        return None
    shows = version.result.shows
    shown = shows.model_dump(mode="json") if shows is not None else None
    return {
        "number": number,
        "code": version.export,
        "language": version.language,
        "theme": version.theme,
        "texts": shown["texts"] if shown is not None else None,
        "requested_not_found": list(shows.requested_not_found) if shows is not None else [],
        "view": version.view,
        "view_rows": version.view_rows.model_dump(mode="json") if version.view_rows is not None else None,
    }


def follow_up_checks(
    checks: "FollowUpChecks", first: dict[str, Any] | None, shipped: dict[str, Any] | None
) -> dict[str, bool]:
    """Each check of a case's follow-up (`case.json` `checks`) against the version it shipped and the first plot.

    `shipped` holds when the follow-up stored a version after the first one; without it every other check fails.
    `language` compares the version's plot language (`same_language`, so `de` is `Deutsch`) and `theme` its
    render theme; `code:<n>` holds when the n-th `code_added` pattern (from 1) matches the shipped code and not
    the first version's, so a line the catalogue already had proves nothing; `kept:<n>` when the n-th
    `code_kept` pattern matches both (a live run of 2026-11-01 asked for "a dark background" in the change
    request as well as the theme, and the adapter wrote the dark colours over the theme tokens); `texts:<role>` when that role
    draws texts that differ from the first version's; `requested_found` when `requested_not_found` is empty,
    so a text the root asked the plot to show is drawn. The results are booleans only: no code or text of the
    run reaches the report.
    """
    from agents.anyplot.language import same_language

    base = first or {}
    ok = shipped is not None and shipped.get("number") != base.get("number")
    found: dict[str, bool] = {"shipped": ok}
    shipped = shipped if ok and shipped is not None else {}
    if checks.language is not None:
        found["language"] = ok and same_language(str(shipped.get("language") or ""), checks.language)
    if checks.theme is not None:
        found["theme"] = ok and shipped.get("theme") == checks.theme
    for index, pattern in enumerate(checks.code_added, 1):
        compiled = re.compile(pattern)
        found[f"code:{index}"] = (
            ok
            and compiled.search(str(shipped.get("code") or "")) is not None
            and compiled.search(str(base.get("code") or "")) is None
        )
    for index, pattern in enumerate(checks.code_kept, 1):
        compiled = re.compile(pattern)
        found[f"kept:{index}"] = (
            ok
            and compiled.search(str(shipped.get("code") or "")) is not None
            and compiled.search(str(base.get("code") or "")) is not None
        )
    for role in checks.texts_changed:
        texts = (shipped.get("texts") or {}).get(role)
        found[f"texts:{role}"] = ok and bool(texts) and texts != (base.get("texts") or {}).get(role)
    found["requested_found"] = ok and not shipped.get("requested_not_found")
    return found


VIEW_TEXT_ROLES: tuple[str, ...] = ("title", "subtitle", "legend", "annotations", "other texts")
"""The drawn-text roles (`PlotShows.texts`) where a label names the rows a figure covers: every role but the axis
labels and the tick labels, which name the bound columns and their values, whatever rows the plot draws."""
_WHOLE_NUMBER = re.compile(r"\d+")


def view_tokens(view: "PlotView") -> list[tuple[str, ...]]:
    """The view's parts as the words its own line writes them (`PlotView.parts`), one tuple per part: the values an
    `eq` or `contains` condition keeps, and the N of the top N. A condition that compares by order (`gt`, `le`) or
    tests for a missing cell has no word of its own a label would repeat, so it is left out."""
    parts: list[tuple[str, ...]] = []
    for where in view.selections:
        for condition in where:
            if condition.test not in ("eq", "contains"):
                continue
            values = [condition.value] if condition.value is not None else list(condition.values or [])
            if values:
                parts.append(tuple(str(value) for value in values))
    if view.top is not None:
        parts.append((str(view.top.n),))
    return parts


def holds_token(text: str, token: str) -> bool:
    """`token` stands whole in `text`, case-folded: a whole number never as part of another number (`4` stands in
    `Top 4` and `n = 4`, not in `45`, `12.4` or `4,5`), any other token never as part of a longer word
    (`_stands_in`: `Nord` stands in `Site Nord`, not in `Nordique`). A number the plot writes as a word is missed."""
    wanted = token.casefold().strip()
    if not wanted:
        return False
    if _WHOLE_NUMBER.fullmatch(wanted):
        return re.search(rf"(?<!\d)(?<!\d[.,]){wanted}(?!\d)(?![.,]\d)", text.casefold()) is not None
    return _stands_in(wanted, text.casefold())


def _view_texts(facts: dict[str, Any] | None) -> list[str] | None:
    """The drawn texts of a version in `VIEW_TEXT_ROLES`, or None when it shipped none to read."""
    texts = (facts or {}).get("texts")
    if facts is None or not isinstance(texts, dict):
        return None
    return [text for role in VIEW_TEXT_ROLES for text in _role_texts(texts.get(role))]


def turn_view_facts(lines: list[dict[str, Any]]) -> dict[str, Any]:
    """What a view case records of its turns, from their attribution lines: the adapter and reviewer model calls,
    the reviews that answered (`pipeline_review` lines `ok` or `defects`; an unreadable answer and its retry are
    none), and whether any of those reviews raised a DQ-03 line, also one a later round repaired."""
    calls = Counter(agent_kind(line.get("agent")) for line in lines if line.get("hook") == "model")
    reviews = [
        line for line in lines if line.get("hook") == "pipeline_review" and line.get("verdict") in ("ok", "defects")
    ]
    return {
        "adapter_calls": calls["adapter"],
        "reviewer_calls": calls["reviewer"],
        "review_rounds": len(reviews),
        "dq03_raised": any("DQ-03" in (line.get("defects") or []) for line in reviews),
    }


def view_record(
    checks: "ViewChecks",
    view: "PlotView",
    drawn: dict[str, Any] | None,
    lines: list[dict[str, Any]],
    cleared: dict[str, Any] | None = None,
    cleared_lines: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """A view case's `view` record: the facts of its turns under the view, of its clearing turn when it ran one, and
    the case's checks, all content-free (counts and booleans; the view's words and the drawn texts stay in process).

    `drawn` is the version the turns under the view shipped (`version_facts`), `lines` their attribution lines;
    `cleared` and `cleared_lines` the same for the `.show_all()` turn, `cleared_lines` None when none ran.

    - `drawn_rows`: the rows that version drew, `{rows, of_rows}` of its `view_rows`, the `DrawnRows` the pipeline
      builds once per run and hands to every adapter and reviewer request of it; None when it stored none.
      `words_hold_view` says whether the server's view words there hold every part of the case's view.
    - `named`: whether every part of the view (`view_tokens`) stands in a listed text of `VIEW_TEXT_ROLES`; None
      when the version shipped no drawn texts (`PlotShows.texts` lists up to 16 annotations, 12 legend entries, 6
      other texts, 3 titles and 2 subtitles, and only both ends above a role's bound, so size a case's marks to fit
      them) or the view has no part a label repeats (`load_case` refuses `named` and `clear` for such a view).
    - `cleared`: `every_row`, the clearing turn shipped a new version that drew no view; `still_named`, a part of
      the view still stands in one of its drawn texts.

    `checks` hold only once the turns under the view shipped, as a follow-up's do: `drawn_rows` (fewer rows than the
    table's, under the view's words) always, and `named`, `no_dq03` (no review of any turn raised DQ-03),
    `cleared_every_row` and `cleared_unnamed` as `checks` asks."""
    parts = view_tokens(view)
    rows = (drawn or {}).get("view_rows")
    # A view without a part a label repeats leaves nothing to read: unknown, never a pass by an empty `all`.
    texts = _view_texts(drawn) if parts else None
    record: dict[str, Any] = {
        "drawn_rows": {"rows": rows["rows"], "of_rows": rows["of_rows"]} if rows else None,
        "words_hold_view": all(any(holds_token(str(rows["view"]), token) for token in part) for part in parts)
        if rows and parts
        else None,
        **turn_view_facts(lines),
        "named": all(any(holds_token(text, token) for text in texts for token in part) for part in parts)
        if texts is not None
        else None,
        "cleared": None,
        "checks": {},
    }
    if cleared_lines is not None:
        after = _view_texts(cleared) if parts else None
        record["cleared"] = {
            "every_row": cleared is not None
            and cleared.get("number") != (drawn or {}).get("number")
            and cleared.get("view") is None,
            **turn_view_facts(cleared_lines),
            "still_named": any(holds_token(text, token) for text in after for part in parts for token in part)
            if after is not None
            else None,
        }
    if drawn is None:
        return record
    # The view's words are checked where the view has a part a label repeats; the counts always.
    found = {
        "drawn_rows": rows is not None and rows["rows"] < rows["of_rows"] and record["words_hold_view"] is not False
    }
    if checks.named:
        found["named"] = record["named"] is True
    if checks.no_dq03:
        found["no_dq03"] = not record["dq03_raised"] and not (record["cleared"] or {}).get("dq03_raised")
    if checks.clear:
        after_clear = record["cleared"] or {}
        found["cleared_every_row"] = after_clear.get("every_row") is True
        found["cleared_unnamed"] = after_clear.get("still_named") is False
    record["checks"] = found
    return record


def finish_record(record: dict[str, Any]) -> None:
    """Derive pass, the harness outcome and the accept match from the booked fields (see `report.py`)."""
    if record["status"] == "harness_error":
        return
    record["accepted"] = record["status"] == "ok"
    record["passed"] = (
        record["status"] in SHIPPED
        and not record["padded"]
        and not record["adaptation"]
        and record.get("checks_passed") is not False
    )
    expected = record["expected"]
    record["accept_match"] = None if expected == "unknown" else record["accepted"] == (expected == "accepted")


@dataclass
class CaseRunner:
    """Runs cases one at a time against the in-process app."""

    client: httpx.AsyncClient
    timed: TimedApp
    collector: AttributionCollector
    settings: "AgentSettings"
    renders_dir: Path
    recorder: AttemptRecorder | None = None
    theme: str | None = None
    runtime: "Runtime | None" = None
    """The app's runtime, whose sessions a case's data steps change (`before_operations`)."""

    async def run(self, case: "EvalCase", repeat: int) -> dict[str, Any]:
        """One case and repeat, from opening the session to deleting it; never raises for a broken case."""
        record = base_record(case, repeat)
        digest = hashlib.sha256(f"{case.case_id}#{repeat}".encode()).hexdigest()
        user = f"eval_{digest[:12]}_{repeat}"
        tag = f"ev-{digest[:10]}-{repeat}"
        opened: list[str] = []

        def headers(step: str) -> dict[str, str]:
            return {"X-Anyplot-User": user, "X-Request-Id": f"{tag}-{step}"}

        try:
            await self._steps(record, case, repeat, user, headers, opened)
        except Exception as exc:  # one broken case must not end the matrix; the type is enough to find it
            logger.warning("case %s failed in the harness: %s", case.case_id, type(exc).__name__)
            record["status"], record["error"] = "harness_error", type(exc).__name__
        finally:
            for sid in opened:
                try:
                    await self.client.delete(f"/v1/sessions/{sid}", headers=headers("x"))
                except Exception as exc:
                    logger.warning("deleting the session of %s failed: %s", case.case_id, type(exc).__name__)
            for step in ("s", "l", "d", "b", "m1", "m2", "a", "x"):
                self.collector.take(f"{tag}-{step}")
        finish_record(record)
        return record

    async def _steps(
        self,
        record: dict[str, Any],
        case: "EvalCase",
        repeat: int,
        user: str,
        headers: Callable[[str], dict[str, str]],
        opened: list[str],
    ) -> None:
        sid = await self._open(record, case, user, headers("s"))
        if sid is None:
            return
        opened.append(sid)
        if case.language is not None and not await self._language(record, case, sid, headers("l")):
            return
        if not await self._dataset(record, case, sid, headers("d")):
            return
        if case.before_operations:
            if self.runtime is None:
                raise RuntimeError("a case with data steps needs the app's runtime")
            await store_data_steps(self.runtime, user, sid, case.before_operations)
        if not await self._bindings(record, case, sid, headers("b")):
            return
        if not await self._confirm(record, sid, headers("c")):
            return
        held = None
        if case.before_view:
            if self.runtime is None:
                raise RuntimeError("a case with a view of the plot needs the app's runtime")
            # After the confirmation, which a view never needs: the user confirms the table, the view only picks rows.
            held = await store_view(self.runtime, user, sid, case.before_view)
        lines: list[dict[str, Any]] = []
        plot = await self._kept_turn(
            record, case, repeat, sid, {"action": "create_plot"}, headers("m1"), "m1", lines=lines
        )
        if case.change_request and record["status"] in SHIPPED:
            first = version_facts(sid, plot.get("version")) if plot is not None else None
            plot = await self._kept_turn(
                record, case, repeat, sid, {"text": case.change_request}, headers("m2"), "m2", lines=lines
            )
            if case.checks is not None:
                shipped = version_facts(sid, plot.get("version")) if plot is not None else None
                record["checks"] = follow_up_checks(case.checks, first, shipped)
                record["checks_passed"] = all(record["checks"].values())
        if held is not None:
            plot = await self._view_turns(record, case, repeat, sid, held, plot, lines, headers("m2"))
        if plot is not None and record["status"] in SHIPPED:
            await self._save_png(record, case, repeat, sid, plot, headers("a"))

    async def _view_turns(
        self,
        record: dict[str, Any],
        case: "EvalCase",
        repeat: int,
        sid: str,
        held: "PlotView",
        plot: dict[str, Any] | None,
        lines: list[dict[str, Any]],
        headers: dict[str, str],
    ) -> dict[str, Any] | None:
        """A view case's `view` record (`view_record`) over the turns under its view, after the `.show_all()` turn
        that clears the view when the case asks for it; the clearing is the case's follow-up, so it takes the
        follow-up's request id. Returns the plot the case ends with, which `_save_png` keeps."""
        from agents.evals.cases import ViewChecks

        checks = case.view_checks or ViewChecks()
        drawn = version_facts(sid, plot.get("version")) if record["status"] in SHIPPED and plot is not None else None
        cleared: dict[str, Any] | None = None
        cleared_lines: list[dict[str, Any]] | None = None
        if checks.clear and drawn is not None:
            cleared_lines = []
            plot = await self._kept_turn(
                record, case, repeat, sid, {"action": "show_all_rows"}, headers, "m2", lines=cleared_lines
            )
            if record["status"] in SHIPPED and plot is not None:
                cleared = version_facts(sid, plot.get("version"))
        record["view"] = view_record(checks, held, drawn, lines, cleared, cleared_lines)
        return plot

    async def _open(self, record: dict[str, Any], case: "EvalCase", user: str, headers: dict[str, str]) -> str | None:
        body = {
            "user": user,
            "spec_id": case.spec_id,
            "library": case.library,
            "locale": case.locale,
            "snapshot": case.snapshot().model_dump(),
        }
        response = await self.client.post("/v1/sessions", headers=headers, json=body)
        if response.status_code != 200:
            detail = _detail(response)
            record["status"] = "not_eligible" if detail == "not_eligible" else "error"
            record["reason"] = detail
            return None
        session_id: str = response.json()["session_id"]
        return session_id

    async def _language(self, record: dict[str, Any], case: "EvalCase", sid: str, headers: dict[str, str]) -> bool:
        """The case's session language, chosen as the chat header's chip would (source `chosen`)."""
        response = await self.client.put(
            f"/v1/sessions/{sid}/language", headers=headers, json={"language": case.language}
        )
        if response.status_code != 200:
            # `load_case` checked the value against the route's pattern, so any refusal is the service's error.
            record["status"], record["reason"] = "error", _detail(response)
            return False
        return True

    async def _dataset(self, record: dict[str, Any], case: "EvalCase", sid: str, headers: dict[str, str]) -> bool:
        response = await self.client.post(f"/v1/sessions/{sid}/dataset", headers=headers, json={"text": case.data_text})
        book_attribution(record, self.collector.take(headers["X-Request-Id"]), self.settings)
        if response.status_code != 200:
            # A refusal of the data (the judge's `403 data_refused`, `413 too_long`,
            # `422 unparseable`) is the case's outcome; anything else, such as the
            # judge's own `503 guard_unavailable`, is the service's error: it counts
            # towards the outage stop and keeps the run out of a baseline.
            kind = "dataset_refused" if response.status_code in REFUSAL_STATUSES else "error"
            record["status"], record["reason"] = kind, _detail(response)
            return False
        return True

    async def _bindings(self, record: dict[str, Any], case: "EvalCase", sid: str, headers: dict[str, str]) -> bool:
        if case.bindings is None:
            return True  # the default bindings the dataset route proposed stay
        payload = [binding.model_dump() for binding in case.bindings]
        response = await self.client.put(f"/v1/sessions/{sid}/bindings", headers=headers, json=payload)
        if response.status_code != 200:
            kind = "bindings_invalid" if response.status_code in REFUSAL_STATUSES else "error"
            record["status"], record["reason"] = kind, _detail(response)
            return False
        answer = response.json()
        if not answer.get("complete"):
            record["status"] = "bindings_invalid"
            record["reason"] = "missing roles: " + ", ".join(answer.get("missing_roles") or [])
            return False
        return True

    async def _confirm(self, record: dict[str, Any], sid: str, headers: dict[str, str]) -> bool:
        """The user's step-1 confirmation of the dataset and its bindings, which every case gives."""
        response = await self.client.post(f"/v1/sessions/{sid}/dataset/confirm", headers=headers)
        if response.status_code != 200:
            record["status"], record["reason"] = "error", _detail(response)
            return False
        return True

    async def _kept_turn(
        self,
        record: dict[str, Any],
        case: "EvalCase",
        repeat: int,
        sid: str,
        body: dict[str, str],
        headers: dict[str, str],
        turn: str,
        *,
        lines: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any] | None:
        """A turn whose renders the recorder keeps (`--keep-attempts`); a plain turn without one."""
        if self.recorder is None:
            return await self._turn(record, sid, body, headers, lines=lines)
        self.recorder.begin(f"{case.case_id}-r{repeat}-{turn}", record.setdefault("attempt_renders", []))
        try:
            return await self._turn(record, sid, body, headers, lines=lines)
        finally:
            self.recorder.end()

    async def _turn(
        self,
        record: dict[str, Any],
        sid: str,
        body: dict[str, str],
        headers: dict[str, str],
        *,
        lines: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any] | None:
        """One `/messages` turn, booked into `record`; its attribution lines also go to `lines` when given, for a
        reading of the turn on its own (`turn_view_facts`)."""
        self.timed.chunks.clear()
        started = time.monotonic()
        params = {"theme": self.theme} if self.theme else None
        response = await self.client.post(f"/v1/sessions/{sid}/messages", headers=headers, json=body, params=params)
        turn = Turn(
            response.status_code,
            None if response.status_code == 200 else _detail(response),
            parse_events(self.timed.chunks, started) if response.status_code == 200 else [],
        )
        plot = book_turn(record, turn)
        taken = self.collector.take(headers["X-Request-Id"])
        book_attribution(record, taken, self.settings)
        if lines is not None:
            lines.extend(taken)
        if plot is not None and record["status"] in SHIPPED:
            replies = [str(data.get("text") or "") for _, name, data in turn.events if name == "message"]
            record["unbacked_quotes"] += unbacked_quotes(replies, shipped_shows(sid, plot.get("version")))
        return plot

    async def _save_png(
        self,
        record: dict[str, Any],
        case: "EvalCase",
        repeat: int,
        sid: str,
        plot: dict[str, Any],
        headers: dict[str, str],
    ) -> None:
        # A shipped result without its PNG is not a pass: the galleries could not
        # show it and a baseline must not count it, so it becomes an error.
        names = [name for name in plot.get("artifacts") or [] if str(name).endswith(".png")]
        if not names:
            record["status"], record["reason"], record["error"] = "error", "no_png", "plot_without_png"
            return
        response = await self.client.get(f"/v1/sessions/{sid}/artifacts/{names[0]}", headers=headers)
        if response.status_code != 200:
            record["status"], record["reason"], record["error"] = (
                "error",
                "no_png",
                f"artifact http {response.status_code}",
            )
            return
        self.renders_dir.mkdir(parents=True, exist_ok=True)
        file_name = f"{case.case_id}-r{repeat}.png"
        (self.renders_dir / file_name).write_bytes(response.content)
        record["png"] = f"{self.renders_dir.name}/{file_name}"


# --- The matrix ------------------------------------------------------------------------------


@dataclass
class MatrixResult:
    """A finished matrix run: the report, where it went, the diff and the exit code."""

    report: dict[str, Any]
    report_path: Path
    summary_path: Path
    gallery_path: Path
    diff: Diff | None
    exit_code: int
    baseline_written: Path | None = None
    notes: list[str] = field(default_factory=list)


def _echo(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


def _git_sha() -> str | None:
    try:
        done = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True, timeout=5, check=False
        )
    except OSError, subprocess.SubprocessError:
        return None
    return done.stdout.strip() or None


def _version(package: str) -> str | None:
    try:
        return importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        return None


def build_stamp(
    settings: "AgentSettings", config: MatrixConfig, cases: list["EvalCase"], started: datetime
) -> dict[str, Any]:
    """What produced the report: the configuration, the versions, the prompts and the prices.

    The thinking budgets are the effective ones: on Gemini they are 0 whatever the
    settings hold, so a Gemini report never claims Claude thinking it did not use.
    """
    from agents import main as service
    from agents.anyplot.models import MODEL_KINDS, model_for, thinking_budget

    return {
        "run_id": hashlib.sha256(f"{started.isoformat()}-{secrets.token_hex(8)}".encode()).hexdigest()[:12],
        "date": started.date().isoformat(),
        "started_at": started.isoformat(timespec="seconds"),
        "finished_at": None,
        "provider": settings.provider,
        "transport": settings.transport,
        "model": settings.model,
        "models_by_kind": {kind: model_for(kind, settings) for kind in ("root", "adapter", "reviewer")},
        "judge_model": settings.judge_model,
        "location": settings.location,
        "max_attempts": settings.max_attempts,
        "thinking_budget": {"root": thinking_budget("root", settings), "adapter": thinking_budget("adapter", settings)},
        "renderer": settings.renderer,
        "render_url": getattr(settings, "render_url", None),
        "adk_version": _version("google-adk"),
        "anthropic_version": _version("anthropic"),
        "service_version": _version("anyplot"),
        "python": platform.python_version(),
        "git_sha": _git_sha(),
        "prompt_hashes": service._prompt_hashes(),
        "prices_usd_per_mtok": {
            model: {"input": price_of(model).input, "output": price_of(model).output}
            for model in sorted(
                {settings.model, settings.judge_model, *(model_for(kind, settings) for kind in MODEL_KINDS)}
            )
        },
        "location_surcharge": LOCATION_SURCHARGE.get(settings.location, 0.0),
        "cases": config.cases,
        "case_count": len(cases),
        "repeats": config.repeats,
        "budget_usd": config.budget_usd,
        "tolerance": config.tolerance,
        "gallery_seed": config.seed,
        "baseline": str(config.baseline_path) if config.baseline_path else None,
        "theme": config.theme,
        "pinned_left_out": config.pinned_left_out,
        "argv": list(config.argv),
    }


def _unique(path: Path) -> Path:
    if not path.exists():
        return path
    for index in range(2, 1000):
        candidate = path.with_name(f"{path.stem}-{index}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise SetupError(f"too many reports named {path.stem} in {path.parent}")


def is_error(run: dict[str, Any]) -> bool:
    """A run that ended in an error, which measures an outage or a bug rather than the model.

    The harness's own crash (`harness_error`), the service's refusal of a request
    (`status == "error"`: a session that could not open, a judge outage, a turn that
    ended with `capacity` or without a result, a shipped plot without its PNG), the
    pipeline's `failed (error)`, and an `error` event that came with a plot all count.
    A withheld or missing reply (`MODEL_ERRORS`) is the model's outcome and does not.
    """
    return (
        run.get("status") in ERROR_STATUSES
        or run.get("reason") == "error"
        or bool(run.get("error"))
        or bool(run.get("pipeline_error"))
    )


def write_baseline(report: dict[str, Any], baselines_dir: Path) -> tuple[Path | None, str | None]:
    """Write the report as `<baselines_dir>/<model>.json`; refused for a partial run, errors or users' cases."""
    runs = report.get("runs") or []
    if report.get("stopped"):
        return None, f"not saved as a baseline: the run stopped early ({report['stopped']})"
    if any(run.get("origin") != "fixtures" for run in runs):
        return None, "not saved as a baseline: the run includes promoted cases, which hold users' data"
    left_out = (report.get("stamp") or {}).get("pinned_left_out")
    if left_out:
        # A committed file must not even count the promoted cases a selection held.
        return None, f"not saved as a baseline: --skip-pinned left out {left_out} promoted cases of its selection"
    errors = sorted({str(run.get("case_id")) for run in runs if is_error(run)})
    if errors:
        return None, (
            f"not saved as a baseline: {len(errors)} cases ended in an error ({', '.join(errors[:5])}"
            + (", ..." if len(errors) > 5 else "")
            + "); rerun once the cause is fixed"
        )
    baselines_dir.mkdir(parents=True, exist_ok=True)
    path = baselines_dir / f"{report['stamp']['model']}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path, None


async def run_matrix(
    cases: list["EvalCase"],
    config: MatrixConfig,
    *,
    services: "Services | None" = None,
    runtime: "Runtime | None" = None,
    echo: Callable[[str], None] = _echo,
) -> MatrixResult:
    """Run every case `config.repeats` times, write the report, the summary and the galleries, compare and decide.

    Every usage-telemetry line of the run is tagged `harness` (the views count live sessions only,
    docs/reference/agent-telemetry.md), and the process's source is restored on every exit.
    """
    from agents.anyplot import telemetry

    with telemetry.harness():
        return await _run_matrix(cases, config, services=services, runtime=runtime, echo=echo)


async def _run_matrix(
    cases: list["EvalCase"],
    config: MatrixConfig,
    *,
    services: "Services | None",
    runtime: "Runtime | None",
    echo: Callable[[str], None],
) -> MatrixResult:
    from agents import main as service
    from agents.anyplot.services import Services, set_services
    from agents.anyplot.settings import get_settings

    settings = get_settings()
    services = services or Services()
    recorder: AttemptRecorder | None = None
    if config.keep_attempts:
        # Before the first render: the backend property builds its SerialRenderer from the factory once,
        # and a token renewal builds the next backend from the same (wrapped) factory. One directory per
        # run, so a second run into the same --out never overwrites what an earlier report points to.
        recorder = AttemptRecorder(_unique(config.out / f"attempts-{datetime.now(UTC):%Y%m%dT%H%M%S}"))
        inner_factory = services.backend_factory
        services.backend_factory = lambda: recorder.wrap(inner_factory())
    set_services(services)
    if config.render_token is not None:
        await config.render_token.renew(services)
    if config.preflight:
        await preflight(cases, services, echo)
    runtime = runtime or service.Runtime()
    saved_overrides = dict(service.app.dependency_overrides)
    service.app.dependency_overrides[service.get_runtime] = lambda: runtime
    service.app.dependency_overrides[service.check_caller] = lambda: None  # in process: there is no caller to check
    collector = AttributionCollector()
    attribution_logger = logging.getLogger(ATTRIBUTION_LOGGER)
    saved_level = attribution_logger.level
    attribution_logger.setLevel(logging.INFO)
    attribution_logger.addHandler(collector)
    config.out.mkdir(parents=True, exist_ok=True)
    started = datetime.now(UTC)
    stamp = build_stamp(settings, config, cases, started)
    timed = TimedApp(service.app)
    runs: list[dict[str, Any]] = []
    stopped: str | None = None
    total = costliest = 0.0
    errors_in_a_row = 0
    plan = [(case, repeat) for repeat in range(1, config.repeats + 1) for case in cases]
    try:
        transport = httpx.ASGITransport(app=timed)
        async with httpx.AsyncClient(transport=transport, base_url="http://agents", timeout=None) as client:
            runner = CaseRunner(
                client, timed, collector, settings, config.out / "renders", recorder, config.theme, runtime
            )
            for index, (case, repeat) in enumerate(plan, start=1):
                if config.budget_usd is not None and runs and total + costliest > config.budget_usd:
                    stopped = "budget"
                    echo(
                        f"stopped: ${total:.4f} spent, and the costliest case so far (${costliest:.4f}) "
                        f"could pass --budget-usd {config.budget_usd}"
                    )
                    break
                if config.render_token is not None:
                    try:
                        if await config.render_token.renew(services):
                            echo("renewed the renderer token")
                    except SetupError as exc:
                        stopped = "outage"
                        echo(f"stopped: the renderer token could not be renewed: {exc}")
                        break
                record = await runner.run(case, repeat)
                runs.append(record)
                total += record["cost_usd"]
                costliest = max(costliest, record["cost_usd"])
                echo(
                    f"[{index}/{len(plan)}] {case.case_id} r{repeat}: {record['status']}"
                    + (f" ({record['reason']})" if record["reason"] else "")
                    + (f" [{record['stage']}]" if record.get("stage") else "")
                    + f", {'pass' if record['passed'] else 'fail'}, attempts {record['attempts']}, "
                    f"${record['cost_usd']:.4f}, {record['e2e_s'] or 0:.1f} s (total ${total:.4f})"
                )
                errors_in_a_row = errors_in_a_row + 1 if is_error(record) else 0
                if record.get("pipeline_error") == RENDERER_OUTAGE:
                    stopped = "outage"
                    echo(
                        f"stopped: the renderer became unavailable during {case.case_id} ({RENDERER_OUTAGE}); "
                        "check its URL and your token (AGENT_RENDER_TOKEN lasts one hour; --gcloud-token renews it)"
                    )
                    break
                if errors_in_a_row >= MAX_ERRORS_IN_A_ROW:
                    stopped = "outage"
                    echo(
                        f"stopped: {errors_in_a_row} runs in a row ended in an error "
                        f"(last: {record.get('pipeline_error') or record.get('error') or record.get('reason')}); "
                        "check the models' quota and the renderer before you rerun"
                    )
                    break
                if config.budget_usd is not None and total > config.budget_usd and index < len(plan):
                    stopped = "budget"
                    echo(f"stopped: the estimated cost ${total:.4f} passed --budget-usd {config.budget_usd}")
                    break
    except asyncio.CancelledError:
        stopped = "interrupted"
    finally:
        service.app.dependency_overrides.clear()
        service.app.dependency_overrides.update(saved_overrides)
        attribution_logger.removeHandler(collector)
        attribution_logger.setLevel(saved_level)
    stamp["finished_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    summary = summarize(runs)
    report = {"schema": REPORT_SCHEMA, "stamp": stamp, "summary": summary, "runs": runs, "stopped": stopped}
    diff = compare(config.baseline, report, tolerance=config.tolerance) if config.baseline is not None else None
    result = write_outputs(report, config, diff)
    if stopped == "interrupted":
        echo(f"interrupted: the partial report is {result.report_path}")
        raise asyncio.CancelledError
    if config.save_baseline:
        result.baseline_written, note = write_baseline(report, config.baselines_dir)
        if note:
            result.notes.append(note)
    harness_errors = summary["harness_errors"]
    if harness_errors:
        result.notes.append(
            f"{harness_errors} runs crashed in the harness (the `error` field of each run names the class); "
            "they count as failures"
        )
    if summary.get("untexted"):
        libraries = ", ".join(f"{library} {count}" for library, count in summary["untexted_by_library"].items())
        result.notes.append(
            f"{summary['untexted']} shipped runs reported no drawn texts, so the closing reply had none to quote "
            f"({libraries}); every library's probe should report them"
        )
    if summary.get("unbacked_quotes"):
        result.notes.append(
            f"{summary['unbacked_quotes']} quoted passages in replies to a shipped plot stand in no drawn text "
            f"({', '.join(summary['unbacked_quote_runs'])}): check that the reply quoted only what the plot shows"
        )
    if summary.get("check_failures"):
        result.notes.append(
            f"{len(summary['check_failures'])} follow-up checks failed ({'; '.join(summary['check_failures'])}): "
            "a part of the follow-up did not reach the shipped plot"
        )
    if summary.get("view_check_failures"):
        result.notes.append(
            f"{len(summary['view_check_failures'])} view checks failed "
            f"({'; '.join(summary['view_check_failures'])}): compare the renders of these runs with their view"
        )
    if stopped == "outage":
        result.exit_code = EXIT_OUTAGE
    elif stopped:
        result.exit_code = EXIT_STOPPED
    elif (diff is not None and diff.regression) or harness_errors:
        result.exit_code = EXIT_REGRESSION
    return result


def write_outputs(report: dict[str, Any], config: MatrixConfig, diff: Diff | None) -> MatrixResult:
    """Write the JSON report, its Markdown summary and the two gallery pages under `config.out`."""
    stamp = report["stamp"]
    report_path = _unique(config.out / f"{stamp['date']}-{stamp['model']}.json")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    summary_path = report_path.with_suffix(".md")
    summary_path.write_text(summary_markdown(report, diff), encoding="utf-8")
    gallery_path = config.out / "gallery.html"
    gallery_path.write_text(
        gallery_html(report, config.out, size=config.gallery_size, seed=config.seed), encoding="utf-8"
    )
    (config.out / "gallery-all.html").write_text(gallery_all_html(report), encoding="utf-8")
    return MatrixResult(report, report_path, summary_path, gallery_path, diff, EXIT_OK)


def load_baseline(path: Path) -> dict[str, Any]:
    """A saved report to compare against; refuses a schema version the diff cannot read (`SUPPORTED_SCHEMAS`)."""
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SetupError(f"cannot read the baseline {path} ({type(exc).__name__})") from exc
    if not isinstance(baseline, dict) or baseline.get("schema") not in SUPPORTED_SCHEMAS or "summary" not in baseline:
        supported = ", ".join(str(schema) for schema in sorted(SUPPORTED_SCHEMAS))
        raise SetupError(f"{path} is not a report of schema {supported}")
    return baseline


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        configure(args, os.environ)
        if args.gcloud_token:
            os.environ["AGENT_RENDER_TOKEN"] = gcloud_token()
    except SetupError as exc:
        _echo(f"setup: {exc}")
        return EXIT_SETUP
    from pydantic import ValidationError

    from agents.anyplot.settings import get_settings

    get_settings.cache_clear()
    try:
        settings = get_settings()
    except ValidationError as exc:
        _echo(f"settings: {exc}")
        return EXIT_SETUP
    if args.static:
        try:
            return _run_static(args, settings)
        except SetupError as exc:
            _echo(f"setup: {exc}")
            return EXIT_SETUP
    try:
        result = _prepare_and_run(args, settings, argv)
    except (SetupError, UnknownPrice) as exc:
        _echo(f"setup: {exc}")
        return EXIT_SETUP
    except KeyboardInterrupt:
        return 130
    stamp_model = result.report["stamp"]["model"]
    summary = result.report["summary"]
    print(f"Report: {result.report_path}")
    print(f"Summary: {result.summary_path}")
    print(f"Gallery: {result.gallery_path}")
    if result.baseline_written:
        print(f"Baseline: {result.baseline_written}")
    for note in result.notes:
        print(note)
    rate = summary.get("pass_rate")
    print(
        f"{stamp_model}: {summary['passed']} of {summary['runs']} runs passed"
        + (f" ({rate * 100:.1f} %)" if rate is not None else "")
        + f", ${summary['cost_total_usd']:.4f} at list price"
        + (
            " (claude-cli: an equivalent, not spent, except the root's Vertex AI calls)"
            if settings.transport == "claude-cli"
            else ""
        )
    )
    if result.diff is not None:
        print(diff_markdown(result.diff))
    if result.exit_code == EXIT_STOPPED:
        print("Stopped early by --budget-usd: the report covers the runs that finished.")
    if result.exit_code == EXIT_OUTAGE:
        print("Stopped by an outage: the report covers the runs that finished; fix the cause and rerun.")
    return result.exit_code


def _run_static(args: argparse.Namespace, settings: "AgentSettings") -> int:
    """`--static`: the model-free static stage (`agents/evals/stress.py`) over the selected cases.

    1 when a case's expectations did not hold; 4 when the renderer became unavailable
    during a stand-in render, which stops the run like an outage stops the matrix, so
    an outage never reads as broken bounds.
    """
    from agents.anyplot.render import make_backend
    from agents.anyplot.render.contract import RendererUnavailable
    from agents.evals.cases import CaseError, load_cases, select_cases
    from agents.evals.replay import NO_MODEL_CALL
    from agents.evals.stress import StaticContext, StaticResult, run_static

    try:
        backend = make_backend(settings)
    except RendererUnavailable as exc:
        raise SetupError(f"renderer {settings.renderer}: {exc}") from exc
    try:
        # The static stage calls no model; its stand-in renders go to the renderer alone.
        cases = select_cases(load_cases(), args.cases, routes=NO_MODEL_CALL)
    except CaseError as exc:
        raise SetupError(str(exc)) from exc
    if not cases:
        raise SetupError(f"no case matches --cases {args.cases!r}")

    async def run() -> StaticResult:
        try:
            context = StaticContext(settings, backend, settings.renderer)
            return await run_static(cases, context, args.out, selector=args.cases, git_sha=_git_sha())
        finally:
            close = getattr(backend, "aclose", None)
            if close is not None:
                await close()

    try:
        result = asyncio.run(run())
    except RendererUnavailable as exc:
        _echo(f"renderer {settings.renderer} unavailable during a stand-in render: {exc}")
        return EXIT_OUTAGE
    summary = result.report["summary"]
    print(f"Report: {result.report_path}")
    print(f"Summary: {result.summary_path}")
    print(f"static ({settings.renderer}): {summary['held']} of {summary['judged']} cases held their expectations")
    for case_id in [*summary["broken"], *summary["errors"]]:
        print(f"did not hold: {case_id}")
    if summary["model_pending"]:
        print(f"needs a model run: {', '.join(summary['model_pending'])}")
    return EXIT_REGRESSION if result.exit_code else EXIT_OK


def _prepare_and_run(args: argparse.Namespace, settings: "AgentSettings", argv: list[str] | None) -> MatrixResult:
    """The checks that need the settings, then the run."""
    from agents.anyplot.render import make_backend
    from agents.anyplot.render.contract import RendererUnavailable
    from agents.anyplot.settings import AgentSettings

    price_of(settings.model)
    price_of(settings.judge_model)
    if args.render_url and "render_url" not in AgentSettings.model_fields:
        raise SetupError(
            "this checkout's AgentSettings has no render_url, so the remote renderer is not built here; "
            "merge the renderer change first"
        )
    try:
        make_backend(settings)
    except RendererUnavailable as exc:
        raise SetupError(f"renderer {settings.renderer}: {exc}") from exc
    cases, left_out = select_for_run(args.cases, settings, skip_pinned=args.skip_pinned)
    # The smoke set holds a plotnine and an altair case (since 2026-10-25), a pygal and a lets-plot case (since
    # 2026-10-26), a ggplot2 case (since 2026-10-29), a makie case and a chartjs, d3, echarts and highcharts case
    # (since 2026-10-30) and a muix, a plotly and a bokeh case (since 2026-10-31), which the default `AGENT_LIBRARIES`
    # (matplotlib and seaborn) blocks as `library-disabled`; the readiness scan reads the settings, not the case. A
    # smoke or full run needs all fifteen libraries enabled.
    disabled = sorted({case.library for case in cases} - set(settings.libraries))
    if disabled:
        _echo(
            f"settings: AGENT_LIBRARIES does not enable {', '.join(disabled)}; their cases will be blocked as "
            f"library-disabled (export AGENT_LIBRARIES={','.join([*settings.libraries, *disabled])})"
        )
    baseline_path: Path | None = None
    if not args.no_baseline:
        pinned = BASELINES_DIR / f"{AgentSettings.model_fields['model'].default}.json"
        baseline_path = args.baseline or (pinned if pinned.is_file() else None)
    if settings.renderer == "remote" and not args.gcloud_token and (note := token_note(os.environ)):
        _echo(note)
    config = MatrixConfig(
        cases=args.cases,
        repeats=args.repeats,
        budget_usd=args.budget_usd,
        out=args.out,
        baseline=load_baseline(baseline_path) if baseline_path else None,
        baseline_path=baseline_path,
        tolerance=args.tolerance,
        seed=args.seed,
        gallery_size=args.gallery_size,
        save_baseline=args.save_baseline,
        preflight=not args.no_preflight,
        keep_attempts=args.keep_attempts,
        theme=args.theme,
        render_token=RenderToken(os.environ) if args.gcloud_token else None,
        pinned_left_out=left_out,
        argv=list(sys.argv[1:] if argv is None else argv),
    )
    return asyncio.run(run_matrix(cases, config))


def select_for_run(
    selector: str,
    settings: "AgentSettings",
    *,
    skip_pinned: bool = False,
    load: "Callable[[], list[EvalCase]] | None" = None,
    echo: Callable[[str], None] = _echo,
) -> tuple[list["EvalCase"], int]:
    """The cases of `--cases` for a run on `settings`, and how many pinned ones `--skip-pinned` left out.

    The selection checks every model route the run resolved (`replay.checked_routes`: after the flags, the
    environment and the defaults, with an endpoint override, and matching the agents as they were built) before the
    preflight and before any model call. A pinned promoted case on another route stops the run with the refusal's
    message; with `skip_pinned` the run goes on without those cases and prints their ids to stderr, and the stamp
    records their count alone, because a synced case's id names the second its feedback was sent.
    """
    from agents.evals.cases import CaseError, load_cases, select_cases
    from agents.evals.replay import ReplayRefused, RoutesDiffer, checked_routes

    try:
        routes = checked_routes(settings)
    except RoutesDiffer as exc:
        raise SetupError(str(exc)) from None
    try:
        every = (load or load_cases)()
        try:
            return _nonempty(select_cases(every, selector, routes=routes), selector), 0
        except ReplayRefused as refused:
            if not skip_pinned:
                raise SetupError(str(refused)) from None
            left_out = {case.case_id for case in refused.cases}
            echo(refused.left_out())
            rest = select_cases([case for case in every if case.case_id not in left_out], selector, routes=routes)
            if not rest:
                raise SetupError(
                    f"--skip-pinned left out every case --cases {selector!r} selects ({len(left_out)} pinned); "
                    "nothing is left to run"
                ) from None
            return rest, len(left_out)
    except CaseError as exc:
        raise SetupError(str(exc)) from exc


def _nonempty(cases: list["EvalCase"], selector: str) -> list["EvalCase"]:
    if not cases:
        raise SetupError(f"no case matches --cases {selector!r}")
    return cases


if __name__ == "__main__":
    raise SystemExit(main())

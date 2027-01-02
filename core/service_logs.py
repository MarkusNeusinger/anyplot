"""Keep what a visitor sent in the chat out of the server logs of anyplot-api, anyplot-agents and anyplot-renderer.

Cloud Run turns every line a process writes to stdout or stderr into a log line that is kept for 30 days. The
services choose their own lines so that none carries a message, a data value, a column name or code, but the
text of an exception is not theirs to choose: `KeyError`, pandas, pydantic, SQLAlchemy and the model SDKs all
quote their input, and uvicorn, ADK, asyncio and the logging module's last-resort handler print that text with
the traceback, beside the service's own line.

`keep_content_out_of_logs` closes that path where every log record is made, so it holds for every logger and
handler, also for one a library adds later:

* **Tracebacks** keep the exception classes, their numeric codes and the frames (file, line, function, source
  line) over causes, contexts and groups. They lose the messages and the notes.
* **Messages of other people's loggers** (`own` names the service's) are withheld where a service holds content,
  because a library may format an exception into its message. The line keeps the level, the logger and the place
  that logged, so the failure stays visible and can be looked up. `asyncio` always counts as such a logger: it
  writes the `repr` of a failed task, and with it the exception's.
* **Python warnings** name their category and place. A `SyntaxWarning` is dropped, because it quotes the code it was
  raised for, and the services parse pasted literals and plot code.
* **Exceptions Python itself reports** (a thread's, one raised in a destructor) go the same way, and so does a log
  call that cannot be written, which the logging module would print with its arguments.

It only acts on Cloud Run (`K_SERVICE`), where stderr is a log. On a developer's machine it changes nothing.

Two kinds of text pass it. A handler that renders `exc_info` on its own instead of through a `logging.Formatter`
prints the message; fastmcp's console handler is one, so `api/Dockerfile` turns it off. And a failure while a service
starts or stops reaches uvicorn as finished text, which stays whole, because no request is part of it.

Standard library only: the renderer's image carries this module and nothing else of `core/`.
"""

import contextlib
import logging
import os
import re
import sys
import threading
import traceback
import warnings
from collections.abc import Callable, Iterator, Mapping
from pathlib import PurePath
from typing import Any, TextIO


logger = logging.getLogger(__name__)

ALWAYS_WITHHELD = ("asyncio",)
MAX_FRAMES = 25
"""The innermost frames kept per exception; a request passes about 40 frames of middleware before its route."""
OWN_CODE = f"{PurePath(__file__).parents[1]}{os.sep}"
MAX_CHAIN = 10
MAX_GROUP = 5
SQLSTATE = re.compile(r"[0-9A-Z]{5}")


def _headline(exc: BaseException) -> str:
    """The exception's class and the codes that say what failed without quoting anything: never its message."""
    cls = type(exc)
    name = cls.__qualname__ if cls.__module__ == "builtins" else f"{cls.__module__}.{cls.__qualname__}"
    codes = [
        f"{field}={value}"
        for field in ("errno", "status_code", "code")
        if isinstance(value := getattr(exc, field, None), int) and not isinstance(value, bool)
    ]
    sqlstate = getattr(exc, "sqlstate", None)
    if isinstance(sqlstate, str) and SQLSTATE.fullmatch(sqlstate):
        codes.append(f"sqlstate={sqlstate}")
    return f"{name} [{', '.join(codes)}]" if codes else name


def _chain(exc: BaseException, seen: set[int]) -> Iterator[tuple[BaseException, str]]:
    """`exc` and what led to it, newest first, each with the words that join it to the one before.

    An exception in `seen` ends the walk, and so does a `seen` of `MAX_CHAIN`."""
    link = ""
    current: BaseException | None = exc
    while current is not None and id(current) not in seen and len(seen) < MAX_CHAIN:
        seen.add(id(current))
        yield current, link
        if current.__cause__ is not None:
            current, link = current.__cause__, "caused by"
        elif not current.__suppress_context__:
            current, link = current.__context__, "raised while handling"
        else:
            current = None


def _frames(exc: BaseException) -> list[str]:
    """The innermost `MAX_FRAMES` frames, led by the innermost one of the service's own code if they hold none.

    A connection to the database, for one, fails more than `MAX_FRAMES` library frames below the query."""
    frames = traceback.extract_tb(exc.__traceback__)
    kept = frames[-MAX_FRAMES:]
    own = [frame for frame in frames if frame.filename.startswith(OWN_CODE) and "site-packages" not in frame.filename]
    if own and own[-1] not in kept:
        kept = [own[-1], *kept]
    return traceback.format_list(kept)


def content_free_traceback(exc: BaseException, seen: set[int] | None = None) -> str:
    """The traceback of `exc` without any text an exception carries; the newest exception comes first.

    `seen` holds the exceptions written so far and is shared with the walk through a group's member, because a group
    can lead back to itself: behind two `BaseHTTPMiddleware`, Starlette raises a route's exception from the group
    that contains it.
    """
    seen = set() if seen is None else seen
    lines: list[str] = []
    for current, link in _chain(exc, seen):
        lines.append(f"{link} {_headline(current)}".lstrip())
        lines += (frame.rstrip("\n") for frame in _frames(current))
        if isinstance(current, BaseExceptionGroup):
            for member in current.exceptions[:MAX_GROUP]:
                # Empty for a member that is written already, or once `MAX_CHAIN` are: its class stays.
                text = content_free_traceback(member, seen) or _headline(member)
                lines += (f"  | {line}" for line in text.splitlines())
            if len(current.exceptions) > MAX_GROUP:
                lines.append(f"  | and {len(current.exceptions) - MAX_GROUP} more")
    return "\n".join(lines)


def _safely(exc: BaseException) -> str:
    """`content_free_traceback` for a log call, which must never raise, nor bring the text back through a failure."""
    try:
        return content_free_traceback(exc)
    except Exception as failure:
        return f"traceback withheld ({type(failure).__name__})"


def _origin(record: logging.LogRecord) -> str:
    return f"{record.levelname} {record.name} at {record.filename}:{record.lineno}"


def _under(name: str, parents: tuple[str, ...]) -> bool:
    return any(name == parent or name.startswith(f"{parent}.") for parent in parents)


class _ContentFreeRecords:
    """A log record factory whose records never print an exception's text, nor the message of a withheld logger.

    The text goes into `exc_text`, which `logging.Formatter.format` prints instead of formatting `exc_info`. The
    exception itself stays on the record, because a filter may ask for its class (`api.body_limit.ClientGoneFilter`).
    """

    def __init__(self, own: tuple[str, ...] | None) -> None:
        self.own = own
        self.make = logging.getLogRecordFactory()
        self.make_from = logging.makeLogRecord

    def __call__(self, *args: Any, **kwargs: Any) -> logging.LogRecord:
        return self.cleaned(self.make(*args, **kwargs))

    def from_attributes(self, dict: Mapping[str, object]) -> logging.LogRecord:
        """`logging.makeLogRecord`, which asks the factory for an empty record and fills it in afterwards.

        It takes that function's place, so it keeps the name of its parameter."""
        return self.cleaned(self.make_from(dict))

    def withholds(self, name: str | None) -> bool:
        if name is None:  # the empty record of `from_attributes`
            return False
        return _under(name, ALWAYS_WITHHELD) or (self.own is not None and not _under(name, self.own))

    def cleaned(self, record: logging.LogRecord) -> logging.LogRecord:
        if isinstance(record.exc_info, tuple) and record.exc_info[1] is not None:
            record.exc_text = _safely(record.exc_info[1])
        elif record.exc_text:  # a record made from another process's brings the text without its exception
            record.exc_text = "traceback withheld"
        if self.withholds(record.name):
            record.msg = f"{_origin(record)}: message withheld"
            record.args = None
        return record


def _unwritten(handler: logging.Handler, record: logging.LogRecord) -> None:
    """`logging.Handler.handleError`, which prints the message and the arguments of a record it cannot write.

    It writes to stderr itself, because the handler that failed may be the one a log call would reach."""
    exc = sys.exception()
    if logging.raiseExceptions and sys.stderr and exc is not None:
        with contextlib.suppress(OSError):
            sys.stderr.write(f"{_origin(record)}: not written by {type(handler).__name__}\n{_safely(exc)}\n")


def _show_warning(
    message: Warning | str,
    category: type[Warning],
    filename: str,
    lineno: int,
    file: TextIO | None = None,
    line: str | None = None,
) -> None:
    logger.warning("%s at %s:%d", category.__name__, PurePath(filename).name, lineno)


def _unraisable(report: "sys.UnraisableHookArgs") -> None:
    exc = report.exc_value
    logger.error("exception ignored", exc_info=(type(exc), exc, report.exc_traceback) if exc is not None else None)


def _thread_failed(report: threading.ExceptHookArgs) -> None:
    exc = report.exc_value
    if exc is not None and not isinstance(exc, SystemExit):
        logger.error("thread failed", exc_info=(type(exc), exc, report.exc_traceback))


HOOKS: tuple[tuple[object, str, Callable[..., None]], ...] = (
    (logging.Handler, "handleError", _unwritten),
    (warnings, "showwarning", _show_warning),
    (sys, "unraisablehook", _unraisable),
    (threading, "excepthook", _thread_failed),
)
"""What Python calls to report a failure outside any log call, and what replaces it."""


def keep_content_out_of_logs(*, own: tuple[str, ...] | None = None) -> None:
    """Install the rules of this module for the whole process; a no-op off Cloud Run and on a second call.

    `own` are the loggers (with everything below them) whose messages the service vouches for; the message of any
    other logger is withheld. None vouches for every logger but `asyncio`: for a service whose libraries log no
    content of their own.
    """
    if not os.environ.get("K_SERVICE") or isinstance(logging.getLogRecordFactory(), _ContentFreeRecords):
        return
    records = _ContentFreeRecords(own if own is None else (*own, __name__))
    logging.setLogRecordFactory(records)
    logging.makeLogRecord = records.from_attributes
    warnings.filterwarnings("ignore", category=SyntaxWarning)
    for owner, name, hook in HOOKS:
        setattr(owner, name, hook)

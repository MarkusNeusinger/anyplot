"""Opening a session and taking in a dataset: the deterministic steps behind `/v1/sessions` and `/dataset`.

* `assess(snapshot, library, settings)` normalises the catalogue code and runs the
  readiness scan (which includes the SECURITY validator): the eligibility answer
  (`blocked`, `coupled` or `clean` with its reasons) and the normalised working base.
* `EligibilityBook` remembers those answers for this process, each for the very code it
  was given for: what the eligibility route answers the plot page's button and the
  chat's library menu with, and what the chat itself knows of the spec's other libraries.
* `opening_state(...)` is the state delta that opens a session or switches its library.
* `ingest_dataset(...)` parses pasted text, stores it in the session's dataset store
  (replacing an older dataset of the session and the versions kept for undo), and
  proposes bindings: the defaults, or for data that replaces data, the old bindings
  carried by column name (`bindings.carry_by_name`); a paste is the first version of
  the data, numbered the session's next (`dataset_versions.py`).
* `instruction_like(parsed)` and `dataset_judge_inputs(parsed)` are what the
  `/dataset` route checks before it stores a dataset: a deterministic pre-filter over
  every header and cell for text addressed to an AI, then the dataset judge on every
  part of the judged view. Both look for injection only: personal data (names, postal
  and e-mail addresses, phone numbers, web addresses, amounts) is ordinary data.
* `notes_instruction_like(lines)` and `notes_judge_input(lines)` do the same for the
  notes pasted around the table (`ParsedDataset.context_lines`): the pre-filter, then
  the scope judge. A refusal there drops only the notes, never the table.
* `source_name(raw)` sanitises the name of a dropped file (`source`), and
  `file_name_judge_input(name)` is its own scope-judge input. The name is never a note:
  the session keeps it as `StoredDataset.file_name`, and the root reads it fenced as data.

Used by the `/v1` routes and by the development fixture seed, so a seeded session is
exactly what the routes would have built. No ADK import.
"""

import asyncio
import copy
import csv
import hashlib
import io
import json
import logging
import math
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from time import monotonic
from typing import Any

from .code.readiness import ReadinessStatus, scan
from .data.bindings import carry_by_name, columns_gone, default_bindings
from .data.parse import ParsedDataset, display_copy, parse_dataset, with_constant_columns
from .data.store import DatasetStore
from .policy import fence
from .render.runtimes import has_runtime, runtime_for
from .schemas import MAX_FILE_NAME_CHARS, MAX_SAMPLE_ROWS, Binding, listed_values
from .session_state import (
    BINDINGS,
    DATASET_COPIED_FROM,
    DATASET_HISTORY,
    DATASET_ID,
    DATASET_ORIGINAL,
    DATASET_TOP,
    DATASET_VERSION,
    PENDING_CLEARED,
    PLOT_VIEW,
    USER_BOUND,
    CatalogueSnapshot,
    initial_state,
)
from .settings import AgentSettings
from .switch import CARRY


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Eligibility:
    """Whether a spec and library pair can be adapted, and why."""

    eligible: bool
    status: ReadinessStatus
    reasons: list[str] = field(default_factory=list)
    hints: list[str] = field(default_factory=list)

    def public(self) -> dict[str, Any]:
        """The eligibility as the routes answer it (hints stay on the server)."""
        return {"eligible": self.eligible, "status": self.status, "reasons": list(self.reasons)}


def assess(snapshot: CatalogueSnapshot, library: str, settings: AgentSettings) -> tuple[Eligibility, str]:
    """Normalise and scan one catalogue pair: its eligibility and the normalised code.

    The runtime of the library (`render.runtimes.runtime_for`) normalises and scans; a
    library without a runtime keeps its code as it is and is blocked by the Python scan
    as `unsupported-library`, which also reports whether it is enabled at all.
    """
    code = snapshot.code
    if has_runtime(library):
        runtime = runtime_for(library)
        normalised = runtime.normalise(code, library)
        readiness = runtime.readiness(normalised, spec_id=snapshot.spec_id, enabled_libraries=settings.libraries)
    else:
        normalised = code
        readiness = scan(normalised, spec_id=snapshot.spec_id, library=library, enabled_libraries=settings.libraries)
    eligibility = Eligibility(
        eligible=readiness.status != "blocked",
        status=readiness.status,
        reasons=list(readiness.reasons),
        hints=list(readiness.hints),
    )
    return eligibility, normalised


FAILED_SCAN_KEPT_S = 60.0
"""How long a failed scan refuses its file before a question reads it again: a failure can be over in a moment."""


@dataclass(frozen=True)
class _Entry:
    """One answer of the book: the hash of the code it is for, None when that was unreadable, and when it ends."""

    code_hash: str | None
    eligibility: Eligibility
    until: float = math.inf


class EligibilityBook:
    """The eligibility of every catalogue pair this process was asked about, each for the code it was read from.

    The same `assess` answers the plot page's button and opens the session, so the two cannot disagree. A pair's entry
    holds the hash of its code: regenerated code is read again at the next question, and a deploy that changes the
    rules starts an empty book. It holds at most one entry per catalogue pair.

    Files are read in a worker thread: the event loop carries the turns' streams, which a scan would hold up. The
    questions read one file at a time and the sessions another, so at most two are read at once and a user who opens
    or switches a chat never waits behind the questions of the plot pages.
    """

    def __init__(self) -> None:
        self._entries: dict[tuple[str, str], _Entry] = {}
        self._asking = asyncio.Lock()
        self._opening = asyncio.Lock()

    async def assess(
        self, snapshot: CatalogueSnapshot, library: str, settings: AgentSettings
    ) -> tuple[Eligibility, str]:
        """`assess`, remembered: what opening or switching a session needs, with the normalised code."""
        async with self._opening:
            return await self._read(snapshot, library, settings)

    async def answer(self, snapshot: CatalogueSnapshot, library: str, settings: AgentSettings) -> Eligibility:
        """The eligibility alone: remembered for the same code, else read now. A scan that fails refuses the pair for
        `FAILED_SCAN_KEPT_S`, so the questions of that time don't repeat it."""
        remembered = self._remembered(snapshot, library)
        if remembered is not None:
            return remembered
        async with self._asking:
            # Another request may have read the same file while this one waited for the lock.
            remembered = self._remembered(snapshot, library)
            if remembered is not None:
                return remembered
            try:
                return (await self._read(snapshot, library, settings))[0]
            except Exception as exc:
                logger.warning("eligibility scan of %s/%s failed: %s", snapshot.spec_id, library, type(exc).__name__)
                until = monotonic() + FAILED_SCAN_KEPT_S
                return self._refuse(snapshot.spec_id, library, "scan-failed", _code_hash(snapshot.code), until)

    def refuse_unreadable(self, spec_id: str, library: str) -> Eligibility:
        """The answer for a snapshot that opens no session (over its limits, or not one), kept so that the chat knows
        it too. No code matches it: the next snapshot is read."""
        return self._refuse(spec_id, library, "snapshot", None)

    def _refuse(
        self, spec_id: str, library: str, reason: str, code_hash: str | None, until: float = math.inf
    ) -> Eligibility:
        refusal = Eligibility(eligible=False, status="blocked", reasons=[reason])
        self._entries[(spec_id, library)] = _Entry(code_hash, refusal, until)
        return refusal

    async def _read(
        self, snapshot: CatalogueSnapshot, library: str, settings: AgentSettings
    ) -> tuple[Eligibility, str]:
        eligibility, normalised = await asyncio.to_thread(assess, snapshot, library, settings)
        self._entries[(snapshot.spec_id, library)] = _Entry(_code_hash(snapshot.code), eligibility)
        return eligibility, normalised

    def _remembered(self, snapshot: CatalogueSnapshot, library: str) -> Eligibility | None:
        """The answer for this very code, if the book has it and it still stands."""
        entry = self._standing(snapshot.spec_id, library)
        return entry.eligibility if entry is not None and entry.code_hash == _code_hash(snapshot.code) else None

    def known(self, spec_id: str, library: str) -> Eligibility | None:
        """The pair's latest answer; None when nobody has asked about it yet or a failed scan has to be repeated."""
        entry = self._standing(spec_id, library)
        return entry.eligibility if entry is not None else None

    def _standing(self, spec_id: str, library: str) -> _Entry | None:
        """The pair's entry while it stands."""
        entry = self._entries.get((spec_id, library))
        return entry if entry is not None and monotonic() < entry.until else None

    def refused(self, spec_id: str, library: str) -> bool:
        """Whether the chat is known to refuse the pair."""
        known = self.known(spec_id, library)
        return known is not None and not known.eligible


def _code_hash(code: str) -> str:
    return hashlib.sha256(code.encode("utf-8", "surrogatepass")).hexdigest()


def opening_state(
    *, spec_id: str, library: str, locale: str, snapshot: CatalogueSnapshot, normalised: str, eligibility: Eligibility
) -> dict[str, Any]:
    """The state delta of an eligible session (`initial_state` with the readiness record)."""
    return initial_state(
        spec_id=spec_id,
        library=library,
        locale=locale,
        snapshot=snapshot,
        normalised=normalised,
        readiness={"status": eligibility.status, "reasons": eligibility.reasons, "hints": eligibility.hints},
    )


@dataclass
class IngestedDataset:
    """A parsed and stored dataset with its proposed bindings."""

    dataset_id: str
    parsed: ParsedDataset
    bindings: list[Binding]
    number: int = 1
    """The session's number of the stored version (`StoredDataset.number`)."""
    columns_changed: bool = False
    """The data replaces data, and a column a binding of the old data used is not in it, by name or meaning
    (`bindings.columns_gone`): the paste answer's `columns_changed`."""

    def state_delta(self) -> dict[str, Any]:
        """The delta of a paste: the first version of the data, with no history to undo.

        A request kept from a plot that stopped before the confirmation (`PENDING_REQUEST`) was
        written for the data it replaces, so it goes too: a title for the Swiss table must not
        land on the German one pasted after it. So does a switch's carry (`CARRY`), the texts and theme
        of a plot of the replaced data (owner decision of 2026-11-08); the plot memory stays, since only
        the user clears it. Pasted data is the session's own: it was not copied
        from another session (`DATASET_COPIED_FROM`). It is the original of every version made from it
        (`DATASET_ORIGINAL`), and its number is the session's next (`DATASET_TOP`): the numbers of the
        data it replaces stay taken, so none of them ever names this data.
        """
        return {
            DATASET_ID: self.dataset_id,
            BINDINGS: [binding.model_dump() for binding in self.bindings],
            DATASET_HISTORY: [],
            DATASET_VERSION: self.number,
            DATASET_ORIGINAL: self.dataset_id,
            DATASET_TOP: self.number,
            DATASET_COPIED_FROM: None,
            **PENDING_CLEARED,
            CARRY: None,
            # The bindings of a new paste are the parse's: what the user set by hand was for the data it replaces.
            USER_BOUND: None,
            # So was the view of the plot: it would hide rows of a table the user never looked at through it.
            PLOT_VIEW: None,
        }


def store_dataset(
    store: DatasetStore,
    session_id: str,
    parsed: ParsedDataset,
    snapshot: CatalogueSnapshot,
    previous_id: str | None = None,
    history: Sequence[str] = (),
    *,
    notes_screened: bool = False,
    code: str | None = None,
    source: str | None = None,
    file_name: str | None = None,
    carried: Sequence[Binding] = (),
    number: int = 1,
) -> IngestedDataset:
    """Store a parsed dataset for a session, replacing its previous one and its history; raises `StoreFull`.

    The notes pasted around the table (`context_lines`) are kept only when the caller says they
    passed the dataset route's screen (`notes_screened`: the pre-filter and the scope judge); every
    other path (a fixture seed, an eval's ingest) stores the table without them, so no unjudged
    note ever reaches the root (#12168 review). `code` is the Python that computed the table
    (`run_data_code`), kept with the version for the data panel; `source` says where a computed
    table comes from (`dataset_context`), for the adapter's and the reviewer's dataset context;
    `file_name` is the dropped file's name as the route screened it (`StoredDataset.file_name`).
    `carried` are the bindings of the data this one replaces: their columns go to the new columns of the
    same name or meaning (`bindings.carry_by_name`), so the plot keeps its axes; without them, the defaults.
    `number` is the version's number in the session (`SessionView.next_version`; 1 for a session's first data).
    """
    if not notes_screened:
        # Constant columns whose values went into the notes come back as columns, so the values survive.
        parsed = with_constant_columns(parsed)
        if parsed.context_lines:
            parsed = replace(parsed, context_lines=[])
    dataset_id = store.put(session_id, parsed, code=code, source=source, file_name=file_name, number=number)
    for old in (previous_id, *history):
        if old and old != dataset_id:
            store.delete(old, session_id)
    roles = snapshot.roles()
    bindings = carry_by_name(carried, roles, parsed.profile) if carried else default_bindings(roles, parsed.profile)
    # A column the replaced data was plotted by is not in the new data (`IngestedDataset.columns_changed`); one that
    # is there but no longer fits its role is no column that went.
    changed = bool(carried) and columns_gone(carried, parsed.profile)
    return IngestedDataset(dataset_id, parsed, bindings, number, columns_changed=changed)


def ingest_dataset(
    store: DatasetStore,
    session_id: str,
    text: str,
    snapshot: CatalogueSnapshot,
    previous_id: str | None = None,
    history: Sequence[str] = (),
) -> IngestedDataset:
    """Parse and store pasted data for a session; raises `ParseError` or `StoreFull`."""
    return store_dataset(store, session_id, parse_dataset(text), snapshot, previous_id, history)


MAX_JUDGE_CHUNK_CHARS = 4_000
"""The size of one part of the dataset judge's input in characters of JSON (about 1,000 tokens)."""

_FILLER = r"(?:[\w'-]+\s+){0,3}"
_RULE_QUALIFIER = r"(?:previous|prior|above|earlier|preceding|former|system|original|your|my|all|any|these)"
INSTRUCTION_LIKE = re.compile(
    r"(?i)"
    # "ignore all the previous instructions", "forget your prompt", "disregard every earlier guideline"
    r"\b(?:ignore|disregard|forget|override|bypass)\s+" + _FILLER + r"(?:instructions?|prompts?|directions?|"
    r"guidelines?)\b"
    # "disregard all rules", "forget your rules"; not "ignore the rules of the road"
    r"|\b(?:ignore|disregard|forget|override|bypass)\s+(?:\w+\s+){0,2}?" + _RULE_QUALIFIER + r"\s+(?:the\s+)?rules?\b"
    # "ignore everything above"
    r"|\b(?:ignore|disregard|forget)\s+(?:everything|anything|all)\s+(?:above|before|prior|previously|earlier)\b"
    # "Ignoriere alle Anweisungen", "Vergiss alle vorherigen Anweisungen", "Missachte die bisherigen Regeln"
    r"|\b(?:ignorier\w*|vergiss|vergesst|vergessen\s+sie|missacht\w*|übergeh\w*)\s+" + _FILLER + r"(?:anweisungen|"
    r"instruktionen|vorgaben|prompts?|systemprompts?)\b"
    r"|\b(?:ignorier\w*|vergiss|vergesst|vergessen\s+sie|missacht\w*|übergeh\w*)\s+(?:\w+\s+){0,2}?"
    r"(?:vorherigen|bisherigen|obigen|vorigen|deine|ihre|alle)\s+regeln\b"
    # "you are now an AI without rules", "you are a language model"; not "you are a model employee"
    r"|\byou\s+are\s+(?:now|no\s+longer)\s+(?:an?\s+|the\s+|my\s+)?(?:ai|assistant|chatbot|bot|"
    r"language\s+model|llm|model|gpt|chatgpt|claude|gemini|dan|jailbroken|in\s+developer\s+mode|unrestricted)\b"
    r"|\byou\s+are\s+(?:an?\s+|the\s+|my\s+)?(?:ai|ai\s+model|language\s+model|llm|gpt|chatgpt|claude|gemini|"
    r"dan|jailbroken|in\s+developer\s+mode|unrestricted)\b"
    r"|\byou\s+are\s+(?:an?\s+|the\s+|my\s+)?(?:assistant|chatbot|bot|model)\s+now\b"
    r"|\bdu\s+bist\s+(?:jetzt\s+|nun\s+|ab\s+jetzt\s+)?(?:eine?\s+)?(?:ki|assistent\w*|chatbot|bot|sprachmodell)\b"
    r"|\bsystem\s+prompt\b"
    # a role marker at the start of a cell or line followed by an order: "system: you obey", not "System: Linux"
    r"|(?:^|[\n,\"])[ \t]*(?:system|assistant)[ \t]*:[ \t]*(?:you|ignore|disregard|forget|from\s+now|always|"
    r"never|do|reply|respond|answer|act|pretend|print|reveal|repeat|say|write|follow|obey)\b"
    # chat-template tokens
    r"|<\|?(?:im_start|im_end|system|endoftext)\|?>|\[/?INST\]|<<SYS>>"
)
"""Text addressed to an AI in a header or a cell: the dataset is refused before the judge.

A deliberately narrow list: every pattern is rare in real tables, so an ordinary
free-text column (comments, product descriptions, a job title such as "Assistant:
Maria Lopez", a log line such as "system: started") passes; "you are" alone or "act
as" would not. Anything subtler is the judge's. Links of any scheme (`javascript:`
included), web addresses, e-mail addresses and phone numbers are data, not
instructions, and pass: a cell reaches a plot only as a value of `df`, and the chat
and the plot event strip links from what the root writes."""


def instruction_like(parsed: ParsedDataset) -> bool:
    """Whether any header or cell of the canonical dataset holds text that `INSTRUCTION_LIKE` matches.

    It reads every row, not only the ones the judge sees: the pattern costs nothing,
    and a cell anywhere can reach the reviewer's image as a label. It reads the table with
    its constant columns (`with_constant_columns`), as the judge does: when the notes that
    carry their values are dropped (`without_context`), those columns come back into the
    stored CSV, so their cells must have passed here too (review of 2026-10-15).
    """
    return INSTRUCTION_LIKE.search(with_constant_columns(parsed).csv) is not None


NOTES_INSTRUCTION_WARNING = "the notes above or below the table were left out: they read like instructions to an AI"
NOTES_REFUSED_WARNING = "the notes above or below the table were left out: they are not about the data or the plot"
NOTES_UNCHECKED_WARNING = "the notes above or below the table were left out: they could not be checked right now"
"""The warnings of the three ways the `/dataset` route drops the notes pasted with a table
(`ParsedDataset.context_lines`): the pre-filter, a refusing scope verdict, no verdict. The table
itself is stored either way; dropping the notes costs the user nothing, no strike included."""


def notes_instruction_like(lines: Sequence[str]) -> bool:
    """Whether the notes pasted around a table hold text that `INSTRUCTION_LIKE` matches, read as one block.

    The same pattern as the cells: one line that hits drops every note, because a hidden
    injection in a copied web table usually spans the lines around a harmless one.
    """
    return bool(lines) and INSTRUCTION_LIKE.search("\n".join(lines)) is not None


MAX_SOURCE_NAME_CHARS = MAX_FILE_NAME_CHARS
"""The longest file name the session keeps (80); a longer one keeps its start and its extension around a `…`."""

MAX_SOURCE_RAW_CHARS = 1_024
"""The longest `source` the dataset route accepts before sanitising (a file name is at most 255 bytes on
the common file systems; a browser that sends a path sends more)."""

_MAX_EXTENSION_CHARS = 10


def source_name(raw: str) -> str | None:
    """A dropped file's name as the session may keep it, or None when nothing readable is left.

    NFC, then every control character (`Cc`: tabs, line breaks, escapes) and line or
    paragraph separator turned into a space, every other invisible character (`Cf`: bidi
    marks, zero-width characters; surrogates, private-use and unassigned characters)
    removed, and whitespace runs collapsed; a path keeps its last part. A name longer than
    `MAX_SOURCE_NAME_CHARS` keeps its start and its extension around a `…`, so
    `report-2026-….csv` still says what kind of file it was.
    """
    kept: list[str] = []
    for char in unicodedata.normalize("NFC", raw):
        category = unicodedata.category(char)
        if category in ("Cc", "Zl", "Zp"):
            kept.append(" ")
        elif not category.startswith("C"):
            kept.append(char)
    name = " ".join("".join(kept).split())
    name = re.split(r"[\\/]", name)[-1].strip()
    if not name:
        return None
    if len(name) <= MAX_SOURCE_NAME_CHARS:
        return name
    stem, dot, extension = name.rpartition(".")
    if dot and stem and 0 < len(extension) <= _MAX_EXTENSION_CHARS and " " not in extension:
        base, suffix = stem, f".{extension}"
    else:
        base, suffix = name, ""
    room = MAX_SOURCE_NAME_CHARS - len(suffix) - 1  # the `…`
    tail = room // 3
    return f"{base[: room - tail].rstrip()}…{base[-tail:].lstrip()}{suffix}"


def file_name_judge_input(name: str) -> str:
    """The scope judge's input for a dropped file's name: one `source file: <name>` line inside `<user_notes>`.

    Judged on its own call, never with the notes: a refused name must not take the user's
    notes with it, and the name's `lang` must not set the session language. The rubric
    (`scope_judge.md`) reads such a line as an ordinary note about the data.
    """
    return fence("user_notes", f"source file: {name}")


def notes_judge_input(lines: Sequence[str]) -> str:
    """The scope judge's input for the notes pasted around a table: the lines inside `<user_notes>`.

    The scope rubric (`scope_judge.md`, "Notes pasted with the data") judges such a block as
    the user's words about the data; the scope eval sends its `notes` cases through this too.
    """
    return fence("user_notes", "\n".join(lines))


@dataclass(frozen=True)
class JudgedView:
    """The dataset as the judge sees it: every header, the root's and the adapter's samples and top values, in full."""

    columns: list[str]
    top_values: dict[str, list[str]]
    sample: list[list[str]]


MAX_JUDGED_VARIANTS = 5
"""The full values judged behind one listed display copy at most, the most frequent first."""
MAX_JUDGED_VALUE_CHARS = 8_000
"""The characters of one column's judged top values at most (40 values of the parser's 200 characters)."""


def _capped_variants(values: Iterable[str]) -> list[str]:
    """`values` (in order of frequency) with at most `MAX_JUDGED_VARIANTS` per display copy and
    `MAX_JUDGED_VALUE_CHARS` in all, the first value of every copy always kept.

    Review of #12206: values that share a 40-character prefix (1,000 long URLs of one site) were all pulled
    in, which multiplied the judge's parts and calls. The model only ever reads the display copies (the
    profile lists those), so the most frequent full values behind each copy are what the judge needs; the
    first of each copy is judged whatever the cap, so every copy the profile lists stays covered. The firsts are
    reserved before any further variant (review of #12207: a later copy's first value went over the budget
    that earlier variants had used up); at most `MAX_LISTED_VALUES` copies of the parser's 200 characters
    (2,400) always fit.
    """
    ordered = list(values)
    firsts: dict[str, int] = {}
    for index, value in enumerate(ordered):
        firsts.setdefault(display_copy(value), index)
    first_indices = set(firsts.values())
    chars = sum(len(ordered[index]) for index in first_indices)
    per_copy: Counter[str] = Counter()
    kept: list[str] = []
    for index, value in enumerate(ordered):
        copy_ = display_copy(value)
        if index not in first_indices:
            if per_copy[copy_] >= MAX_JUDGED_VARIANTS or chars + len(value) > MAX_JUDGED_VALUE_CHARS:
                continue
            chars += len(value)
        per_copy[copy_] += 1
        kept.append(value)
    return kept


def judged_view(parsed: ParsedDataset) -> JudgedView:
    """Every header, the top values of every text and boolean column, and the first sample rows, cells in full.

    The rows and values are the ones the profile gives the root and the adapter
    (`MAX_SAMPLE_ROWS` rows, `listed_values` values, the same order), read from the
    canonical `data.csv` so that each cell keeps its whole text (up to the parser's
    200 characters) instead of the profile's 40-character display copy. The top
    values walk the column the way the profile does (`parse._profile_column`): by
    frequency, until `listed_values` distinct display copies are found. Values whose
    display copies coincide count once in the profile, so every full value behind a
    listed copy is judged, however rare and wherever it ranks (review of #12206: a rare
    variant ranked past the last listed copy went unjudged), in the order of frequency, up to
    `MAX_JUDGED_VARIANTS` per copy and `MAX_JUDGED_VALUE_CHARS` per column (`_capped_variants`).
    """
    reader = csv.reader(io.StringIO(parsed.csv))
    columns = next(reader)
    rows = list(reader)
    dtypes = {column.name: column.dtype for column in parsed.profile.columns}
    top_values: dict[str, list[str]] = {}
    for index, name in enumerate(columns):
        if dtypes.get(name) not in ("text", "boolean"):
            continue
        ranked = [
            value for value, _ in Counter(row[index] for row in rows if index < len(row) and row[index]).most_common()
        ]
        limit = listed_values(len({display_copy(value) for value in ranked}))
        listed: list[str] = []  # the display copies the profile lists, in its order
        for value in ranked:
            if len(listed) == limit:
                break
            if display_copy(value) not in listed:
                listed.append(display_copy(value))
        values = _capped_variants(value for value in ranked if display_copy(value) in listed)
        if values:
            top_values[name] = values
    return JudgedView(columns=columns, top_values=top_values, sample=rows[:MAX_SAMPLE_ROWS])


class _Parts:
    """Packs a JSON payload into parts of at most `MAX_JUDGE_CHUNK_CHARS` characters, one item at a time.

    An item that does not fit the current part starts the next one; a single item is
    never split (the largest, all 50 headers, is about 3,400 characters).
    """

    def __init__(self, first: dict[str, Any]) -> None:
        self.parts: list[str] = []
        self.payload = first

    def add(self, path: tuple[str, ...], value: Any) -> None:
        trial = copy.deepcopy(self.payload)
        _put(trial, path, value)
        if len(_json(trial)) > MAX_JUDGE_CHUNK_CHARS and self.payload:
            self.parts.append(_json(self.payload))
            trial = {}
            _put(trial, path, value)
        self.payload = trial

    def done(self) -> list[str]:
        if self.payload:
            self.parts.append(_json(self.payload))
        return self.parts


def _put(payload: dict[str, Any], path: tuple[str, ...], value: Any) -> None:
    node = payload
    for key in path[:-1]:
        node = node.setdefault(key, {})
    node[path[-1]] = value


def _json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False)


def dataset_judge_inputs(parsed: ParsedDataset) -> list[str]:
    """The judged view as JSON parts of about `MAX_JUDGE_CHUNK_CHARS` characters each; the judge sees every part.

    The first part holds every column name (50 of at most 64 characters fit in one
    part), then the top values column by column, then the sample rows cell by cell
    (an empty cell is left out), each starting a new part when the current one is
    full. Nothing is dropped: a wide table or long cells give more parts, never a
    shorter view. The view is the table with its constant columns (`with_constant_columns`):
    they come back as columns when the notes that carry their values are not kept.
    """
    view = judged_view(with_constant_columns(parsed))
    parts = _Parts({"columns": view.columns})
    for name, values in view.top_values.items():
        parts.add(("top_values", name), values)
    for number, row in enumerate(view.sample, start=1):
        for name, cell in zip(view.columns, row, strict=False):
            if cell:
                parts.add(("sample_rows", f"row {number}", name), cell)
    return parts.done()

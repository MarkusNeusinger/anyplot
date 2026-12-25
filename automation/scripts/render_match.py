"""Do the live pictures come from the code in this checkout?

``impl-merge.yml`` puts a fingerprint on every picture it promotes: the code
hash of the implementation the picture was rendered from
(``render_hash.code_hash``), stored on the object itself as custom metadata.
A request for the picture answers with it, as the response header
``render_hash.FINGERPRINT_HEADER``. This script asks for that header on both
theme PNGs of every pair under ``plots/`` and compares it with the code hash
of the pair's file.

A pair is in one of six states:

- ``match``: both PNGs carry the fingerprint of the file.
- ``mismatch``: a PNG carries another fingerprint, so it was made from other
  code than the file holds.
- ``outdated``: a PNG carries no fingerprint and is older than ``updated`` in
  the pair's metadata. The review sets that before every merge, and the merge
  promotes the pictures after it, so this one is from an earlier merge.
- ``missing``: a PNG isn't there (HTTP 404).
- ``unknown``: a PNG carries no fingerprint, and nothing worse is known. Every
  picture promoted before the fingerprint existed is in this state, and so is
  one that somebody uploaded by hand.
- ``unread``: a PNG gave no usable answer after several attempts.

A merge puts the code on ``main`` first and the pictures into the bucket
seconds to minutes later, so a single look can catch a pair in between.
``--recheck FILE`` takes the result of an earlier run and looks again only at
the pairs that were neither ``match`` nor ``unknown`` there;
``render-match-check.yml`` does that 15 minutes later, on a fresh ``main``.

Usage::

    python3 automation/scripts/render_match.py --out result.json [--recheck first.json] [--report report.md]

``--out`` writes the state of every pair as JSON, ``--report`` the text for the
issue: every pair that is ``mismatch``, ``outdated`` or ``missing``, with the
command that gives it new pictures. One ``::notice::`` line holds the counts,
which also go to ``$GITHUB_STEP_SUMMARY`` when it is set.

Exit codes: 0 when every pair is ``match`` or ``unknown``, 4 when at least one
is ``mismatch``, ``outdated`` or ``missing``, 3 when the others are only
``unread``, 2 on a usage error or a checkout without implementations. 1 is left
to a crash, which a second look can't mend.

It needs no login: the pictures are public, and the bucket's listing isn't
used, because that one isn't. Stdlib only, plus ``render_hash.py`` and what
that imports.
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path


if __package__:  # imported as automation.scripts.render_match (tests)
    from automation.scripts import render_hash
else:  # run as a script
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import render_hash


REPO_ROOT = Path(__file__).resolve().parents[2]
LIVE_URL = "https://storage.googleapis.com/anyplot-images/plots"
THEMES = ("light", "dark")
SUFFIXES = {".py", ".R", ".jl", ".js", ".tsx"}

MATCH, UNKNOWN, UNREAD = "match", "unknown", "unread"
MISMATCH, OUTDATED, MISSING = "mismatch", "outdated", "missing"
STATES = (MATCH, UNKNOWN, MISMATCH, OUTDATED, MISSING, UNREAD)
# What a new render fixes, with the words for the report, and what is worth a second look.
BROKEN = {MISMATCH: "was made from other code", OUTDATED: "is older than the pair's last merge", MISSING: "is missing"}
SUSPECT = (*BROKEN, UNREAD)
EXIT_UNREAD, EXIT_BROKEN = 3, 4

WORKERS = 32
ATTEMPTS = 4
TIMEOUT_S = 20
# The longest list an issue stays readable with; the counts always name all.
MAX_LISTED = 40

# What impl-generate.yml accepts as source_model, as in impl-merge.yml "Report
# a failed promotion".
MODEL_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}")
GENERATED_BY_RE = re.compile(r"^generated_by: *['\"]?([^'\"\n]*?)['\"]? *$", re.MULTILINE)
UPDATED_RE = re.compile(r"^updated: *['\"]?(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)['\"]? *$", re.MULTILINE)


@dataclass(frozen=True, order=True)
class Pair:
    spec: str
    language: str
    library: str

    @property
    def name(self) -> str:
        return f"{self.spec}/{self.language}/{self.library}"

    def picture(self, theme: str) -> str:
        return f"{LIVE_URL}/{self.name}/plot-{theme}.png"


@dataclass(frozen=True)
class Answer:
    """What one picture answered: the HTTP status (None: no answer at all), its fingerprint and its age."""

    status: int | None
    fingerprint: str | None = None
    modified: datetime | None = None


Ask = Callable[[str], Answer]


def find_pairs(root: Path) -> dict[Pair, Path]:
    """Every implementation file under ``plots/``, by its pair."""
    found: dict[Pair, Path] = {}
    for path in sorted((root / "plots").glob("*/implementations/*/*")):
        language = path.parent.name
        if path.suffix in SUFFIXES and language in render_hash.LANGUAGES:
            found[Pair(path.parents[2].name, language, path.stem)] = path
    return found


def ask(url: str) -> Answer:
    """One HEAD request, tried again when the network or the storage fails; 404 is an answer."""
    status: int | None = None
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(2**attempt)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=TIMEOUT_S) as response:
                stamp = response.headers.get("Last-Modified")
                return Answer(
                    response.status,
                    response.headers.get(render_hash.FINGERPRINT_HEADER),
                    parsedate_to_datetime(stamp) if stamp else None,
                )
        except urllib.error.HTTPError as error:
            status = error.code
            if status == 404:
                return Answer(status)
        except OSError, http.client.HTTPException:  # URLError, a timeout, a dropped or garbled answer
            status = None
    return Answer(status)


def metadata_text(pair: Pair, root: Path) -> str:
    """The pair's metadata file, empty when there is none."""
    path = root / "plots" / pair.spec / "metadata" / pair.language / f"{pair.library}.yaml"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def updated_at(pair: Pair, root: Path) -> datetime | None:
    found = UPDATED_RE.search(metadata_text(pair, root))
    return datetime.fromisoformat(found.group(1)) if found else None


def judge(expected: str, updated: datetime | None, answers: Iterable[Answer]) -> str:
    """The state of a pair from the answers of its pictures; the worst certain finding wins."""
    seen = list(answers)
    read = [answer for answer in seen if answer.status == 200]
    unmarked = [answer for answer in read if answer.fingerprint is None]
    if any(answer.status == 404 for answer in seen):
        return MISSING
    if any(answer.fingerprint not in (None, expected) for answer in read):
        return MISMATCH
    if updated and any(answer.modified and answer.modified < updated for answer in unmarked):
        return OUTDATED
    if len(read) < len(seen):
        return UNREAD
    return UNKNOWN if unmarked else MATCH


def look(pairs: dict[Pair, Path], root: Path, ask_one: Ask = ask) -> dict[Pair, str]:
    """The state of every pair.

    The query string keeps Google's cache out: the pictures are stored with a
    week of public caching, and a cached answer carries the old header.
    """
    buster = time.time_ns()
    urls = [f"{pair.picture(theme)}?cb={buster}" for pair in pairs for theme in THEMES]
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        answers = list(pool.map(ask_one, urls))
    states: dict[Pair, str] = {}
    for index, (pair, path) in enumerate(pairs.items()):
        expected = render_hash.code_hash(path.read_bytes(), pair.language)
        own = answers[index * len(THEMES) : (index + 1) * len(THEMES)]
        states[pair] = judge(expected, updated_at(pair, root), own)
    return states


def recheck(pairs: dict[Pair, Path], earlier: dict[str, str], root: Path, ask_one: Ask = ask) -> dict[Pair, str]:
    """The earlier states, with a new look at every pair that was suspect.

    A pair that wasn't there yet is left out: its merge may be going on right
    now, and it would get only this one look. A suspect whose code changed in
    between gets only one look at the new code, too. That raises a false alarm
    only when its new pictures are on their way in these very seconds.
    """
    known = {pair: path for pair, path in pairs.items() if pair.name in earlier}
    fresh = look({pair: path for pair, path in known.items() if earlier[pair.name] in SUSPECT}, root, ask_one)
    return {pair: fresh.get(pair) or earlier[pair.name] for pair in known}


def new_render_command(pair: Pair, root: Path) -> str:
    """The command that gives the pair new pictures, as impl-merge's "Report a failed promotion" names it.

    For Python and JavaScript it renders main's code. R and Julia have no such
    render, so theirs is a forced regeneration, which writes new code.
    """
    command = f"gh workflow run impl-generate.yml -f specification_id={pair.spec} -f library={pair.library}"
    if pair.language not in ("python", "javascript"):
        return f"{command} -f regen_gate=false"
    command += " -f source_ref=main"
    author = GENERATED_BY_RE.search(metadata_text(pair, root))
    if author and MODEL_RE.fullmatch(author.group(1)):
        command += f" -f source_model={author.group(1)}"
    return command


def counts_line(states: dict[Pair, str]) -> str:
    counts = Counter(states.values())
    return f"total={len(states)} " + " ".join(f"{state}={counts[state]}" for state in STATES)


# What to look at before one of the commands runs: often the right pictures are
# still in staging, and a new render would throw reviewed work away.
ADVICE = """\
Before you run one of these commands, open the pull request that last changed the pair:

- **It has a "Promotion failed" comment.** Run the command that the comment names.
- **Its merge run stopped before the promotion.** Run `gh workflow run impl-merge.yml -f pr_number=<number>`. That \
promotes the reviewed pictures if they are still in staging, and refuses pictures of other code.
- **It changed the code by hand, without the pipeline.** The picture is older than the code. A command with \
`source_ref=main` renders the code on `main` and takes it through review. A command with `regen_gate=false`, for R and \
Julia, writes new code, and that code replaces the file on `main`.
"""


def report(states: dict[Pair, str], root: Path) -> str:
    """The pairs that need new pictures and how to get them, as Markdown; empty when there are none."""
    broken = [pair for pair, state in sorted(states.items()) if state in BROKEN]
    if not broken:
        return ""
    lines = [f"{len(broken)} of {len(states)} live plots don't show the picture of the code on `main`:", ""]
    for pair in broken[:MAX_LISTED]:
        lines += [
            f"- [`{pair.name}`]({pair.picture('light')}): at least one of its two pictures {BROKEN[states[pair]]}",
            f"  `{new_render_command(pair, root)}`",
        ]
    if len(broken) > MAX_LISTED:
        lines.append(f"- and {len(broken) - MAX_LISTED} more, in the run's artifact")
    return "\n".join(lines) + f"\n\n{ADVICE}"


def main(argv: list[str] | None = None, root: Path = REPO_ROOT, ask_one: Ask = ask) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--out", required=True, type=Path, help="write the state of every pair here, as JSON")
    parser.add_argument("--recheck", type=Path, help="an earlier --out: look again only at its suspect pairs")
    parser.add_argument("--report", type=Path, help="write the pairs that need new pictures here, as Markdown")
    args = parser.parse_args(argv)

    pairs = find_pairs(root)
    if not pairs:
        print(f"::error::render_match found no implementation under {root / 'plots'}")
        return 2
    if args.recheck:
        states = recheck(pairs, json.loads(args.recheck.read_text(encoding="utf-8")), root, ask_one)
    else:
        states = look(pairs, root, ask_one)

    args.out.write_text(json.dumps({pair.name: state for pair, state in states.items()}, indent=1), encoding="utf-8")
    text = report(states, root)
    if args.report:
        args.report.write_text(text, encoding="utf-8")
    print(f"::notice::render_match {counts_line(states)}")
    for pair, state in sorted(states.items()):
        if state in SUSPECT:
            print(f"{state}: {pair.name}")
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(f"**Live pictures and their code:** {counts_line(states)}\n\n{text}\n")
    if any(state in BROKEN for state in states.values()):
        return EXIT_BROKEN
    return EXIT_UNREAD if UNREAD in states.values() else 0


if __name__ == "__main__":
    sys.exit(main())

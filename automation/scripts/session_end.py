#!/usr/bin/env python3
"""Say in one line what a generation session left behind and with which words it ended.

A session that ends without a push fails impl-generate later, at "the
implementation was never pushed", and by then nothing says why: the action hides
the session's output, and a session that decided to change nothing, one that
stopped halfway and one whose push failed look the same. This prints the facts
that tell them apart, for every generation, so that the ones that went well are
there to compare with::

    session-end pushed=no commits=0 file=unchanged renders=none turns=10 last_tool=Read end="..."

- ``pushed``: the branch's remote-tracking ref exists and holds ``HEAD``. The
  workflow deletes the branch before the session, so an older one isn't counted
  unless that deletion failed.
- ``commits``: how many commits ``HEAD`` has over the base.
- ``file``: the implementation in the workspace against the base: ``missing``,
  ``new``, ``unchanged`` or ``changed``.
- ``renders``: which of ``plot-light.png`` and ``plot-dark.png`` are there.
- ``turns``, ``last_tool`` and ``end`` come from the action's execution file:
  the number of turns, the last tool the session called, and its last words, cut
  and reduced to plain characters. ``n/a`` where the file doesn't say.

It decides nothing, writes nothing and always exits 0. Run it from the workflow's
own commit, because the session can change the workspace's copy::

    git show "$GITHUB_SHA:automation/scripts/session_end.py" | python3 -I - --base origin/main ...

Stdlib only, a single file.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


END_LIMIT = 400


def git(*args: str) -> tuple[int, str]:
    try:
        result = subprocess.run(["git", *args], capture_output=True, text=True, timeout=60)
    except Exception:  # no git, a path it can't take, a timeout: each is "no answer"
        return 128, ""
    return result.returncode, result.stdout.strip()


def plain(value: object, limit: int) -> str:
    """One line of at most ``limit`` plain characters, so that no text can look like a workflow command."""
    if not isinstance(value, str):
        return "n/a"
    # Cut from the end: the last words say why a session stopped.
    line = re.sub(r"\s+", " ", value[-limit:]).strip()
    return re.sub(r"[^A-Za-z0-9 .,;()/_'+=-]", "?", line) or "n/a"


def messages(path: str) -> list[dict[str, Any]]:
    """The session's messages: a JSON array, ``{"messages": [...]}`` or JSONL, as ``review_provenance`` reads them."""
    try:
        text = Path(path).read_text(encoding="utf-8")
        try:
            data = json.loads(text)
        except ValueError:
            data = [parsed for line in text.splitlines() for parsed in json_line(line)]
    except Exception:  # no file, not UTF-8, deeper than the parser goes
        return []
    if isinstance(data, dict):
        inner = data.get("messages")
        data = inner if isinstance(inner, list) else [data]
    return [m for m in data if isinstance(m, dict)] if isinstance(data, list) else []


def json_line(line: str) -> list[Any]:
    """The value of one JSONL line, or nothing."""
    try:
        return [json.loads(line)]
    except ValueError:
        return []


def content(message: dict[str, Any]) -> list[dict[str, Any]]:
    inner = message.get("message")
    blocks = inner.get("content") if isinstance(inner, dict) else None
    return [b for b in blocks if isinstance(b, dict)] if isinstance(blocks, list) else []


def session(path: str) -> dict[str, str]:
    """``turns``, ``last_tool`` and ``end`` of the execution file."""
    found = {"turns": "n/a", "last_tool": "n/a", "end": "n/a"}
    for message in messages(path):
        for block in content(message) if message.get("type") == "assistant" else []:
            if block.get("type") == "tool_use":
                found["last_tool"] = plain(block.get("name"), 60).replace(" ", "")
            elif block.get("type") == "text" and str(block.get("text") or "").strip():
                found["end"] = plain(block["text"], END_LIMIT)
        if message.get("type") == "result":
            turns = message.get("num_turns")
            found["turns"] = str(turns) if type(turns) is int else "n/a"
            if isinstance(message.get("result"), str) and message["result"].strip():
                found["end"] = plain(message["result"], END_LIMIT)
    return found


def file_state(base: str, path: str) -> str:
    in_base = git("cat-file", "-e", f"{base}:{path}")[0] == 0
    if not Path(path).is_file():
        return "missing"
    if not in_base:
        return "new"
    code, _ = git("diff", "--no-ext-diff", "--quiet", base, "--", path)
    return {0: "unchanged", 1: "changed"}.get(code, "n/a")


def workspace(base: str, branch: str, path: str) -> dict[str, str]:
    """What the session left in the checkout."""
    _, head = git("rev-parse", "HEAD")
    code, remote = git("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}")
    _, commits = git("rev-list", "--count", f"{base}..HEAD")
    renders = [theme for theme in ("light", "dark") if (Path(path).parent / f"plot-{theme}.png").is_file()]
    return {
        "pushed": "yes" if code == 0 and head and remote == head else "no",
        "commits": commits or "n/a",
        "file": file_state(base, path),
        "renders": ",".join(renders) or "none",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--base", required=True, help="what the branch was created from, such as origin/main")
    parser.add_argument("--branch", required=True, help="the implementation branch")
    parser.add_argument("--impl", required=True, help="the implementation file")
    parser.add_argument("--execution-file", default="", help="the action's execution file")
    args = parser.parse_args(argv)
    facts = workspace(args.base, args.branch, args.impl) | session(args.execution_file)
    end = facts.pop("end")
    print("session-end " + " ".join(f"{key}={value}" for key, value in facts.items()) + f' end="{end}"')
    return 0


if __name__ == "__main__":
    sys.exit(main())

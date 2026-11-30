#!/usr/bin/env python3
"""Give a workspace that has a pull request's head checked out every other file of the workflow's own ref.

impl-review and impl-repair check out an implementation pull request's head.
``pr_tree_check.py`` makes sure that the head changes only its pair's two files
against the point it branched from, but that point can be an older ``main``, and
the checkout then brings that ``main``'s version of everything else: the prompts
and the settings of the session, the actions, the lock files, and the Python
packages a step imports. This script replaces all of it, outside ``plots/``, by
the version of the ref the workflow itself runs from. The head's own files under
``plots/`` stay, and so does ``HEAD``, so a later step can still commit to the
branch.

What it changes is hidden from git, because a commit on the branch must hold the
pair's files only, also from a session that stages everything: a replaced or
removed file gets the ``skip-worktree`` bit, and a file the head doesn't have is
listed in ``.git/info/exclude``. It compares the result with the ref before it
hides anything, and fails closed: exit 1 with one ``::error::`` line when the
workspace can't be made equal, 2 on a usage error.

Run it from a copy the head can't change, in isolated mode, with the checkout as
the working directory::

    python3 -I "$RUNNER_TEMP/regen-tools/workspace_overlay.py" --ref "$GITHUB_SHA"

Stdlib only, a single file.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple


# The pull request's side of the workspace. Everything else comes from the ref.
KEPT = "plots"
OUTSIDE = [".", f":(top,exclude){KEPT}"]
ABSENT = "000000"
SUBMODULE = "160000"
SHA_RE = re.compile(r"[0-9a-f]{40}")
# Only the ref's attributes may convert line endings, not a setting of the machine.
GIT = ["git", "-c", "core.autocrlf=false"]


class OverlayError(Exception):
    """The workspace could not be made equal to the ref; the text goes into the error line."""


class Change(NamedTuple):
    """A path whose entry in the head differs from the ref's."""

    path: bytes
    in_head: bool
    in_ref: bool


def git(*args: str, paths: list[bytes] | None = None, env: dict[str, str] | None = None) -> bytes:
    """Run git here; ``paths`` go in as literal path names, one per NUL."""
    command = [*GIT, "--literal-pathspecs", *args] if paths is not None else [*GIT, *args]
    if paths is not None:
        command += ["--pathspec-from-file=-", "--pathspec-file-nul"]
    stdin = b"\0".join(paths) if paths is not None else b""
    result = subprocess.run(command, input=stdin, capture_output=True, env=env)
    if result.returncode != 0:
        raise OverlayError(f"git {args[0]} failed with exit {result.returncode}")
    return result.stdout


def changes(ref: str) -> list[Change]:
    """Every path outside ``plots/`` that the head and the ref have differently."""
    raw = git("diff", "--no-renames", "--no-ext-diff", "--raw", "-z", "HEAD", ref, "--", *OUTSIDE)
    fields = raw.split(b"\0")[:-1]
    if len(fields) % 2:
        raise OverlayError("unparseable raw diff")
    found = []
    for meta, path in zip(fields[0::2], fields[1::2], strict=True):
        parts = meta.lstrip(b":").decode("ascii").split(" ")
        if not meta.startswith(b":") or len(parts) != 5:
            raise OverlayError("unparseable raw diff entry")
        old_mode, new_mode = parts[0], parts[1]
        if SUBMODULE in (old_mode, new_mode):
            raise OverlayError("a submodule differs, and the overlay handles files only")
        found.append(Change(path, old_mode != ABSENT, new_mode != ABSENT))
    return found


def check_equal(ref: str) -> None:
    """Outside ``plots/``, the files on disk are exactly the ref's, and nothing lies beside them."""
    # The checkout's index answers from file times for what it knows already. An
    # index of the ref alone has none, so git reads every file, and a file that
    # only the head has counts as one it doesn't know.
    with tempfile.TemporaryDirectory() as fresh:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(fresh) / "index")}
        git("read-tree", ref, env=env)
        diff = [*GIT, "diff", "--no-ext-diff", "--quiet", "--", *OUTSIDE]
        if subprocess.run(diff, capture_output=True, env=env).returncode != 0:
            raise OverlayError(f"the workspace still differs from {ref[:12]}")
        if git("ls-files", "--others", "--exclude-standard", "-z", "--", *OUTSIDE, env=env):
            raise OverlayError("files that git doesn't know lie outside plots/")


def exclude_line(path: bytes) -> bytes:
    """The ``info/exclude`` line that names exactly this path."""
    if b"\n" in path:
        raise OverlayError("a file name holds a line break")
    return b"/" + re.sub(rb"([\\*?\[\] #!])", rb"\\\1", path)


def hide(found: list[Change]) -> None:
    """Back to the head's index, with the overlay out of every ``git add`` and ``git status``."""
    tracked = [change.path for change in found if change.in_head]
    added = [change.path for change in found if not change.in_head]
    git("reset", "-q", "HEAD", paths=[change.path for change in found])
    if tracked:
        result = subprocess.run(
            [*GIT, "update-index", "--skip-worktree", "-z", "--stdin"], input=b"\0".join(tracked), capture_output=True
        )
        if result.returncode != 0:
            raise OverlayError(f"git update-index failed with exit {result.returncode}")
    if added:
        target = Path(git("rev-parse", "--git-path", "info/exclude").decode().rstrip("\n"))
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("ab") as handle:
            handle.write(b"\n" + b"\n".join(exclude_line(path) for path in added) + b"\n")
    if git("status", "--porcelain", "-z", "--untracked-files=all", "--", *OUTSIDE):
        raise OverlayError("the overlay shows in git status, so a commit could pick it up")


def overlay(ref: str) -> int:
    """Put the ref's files into the workspace; returns how many paths it changed."""
    found = changes(ref)
    removed = [change.path for change in found if not change.in_ref]
    written = [change.path for change in found if change.in_ref]
    # Removed first: a file of the head can stand where the ref has a directory.
    if removed:
        git("rm", "-q", "-f", paths=removed)
    if written:
        git("checkout", "-q", ref, paths=written)
    check_equal(ref)
    if found:
        hide(found)
    return len(found)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--ref", required=True, help="the commit the workflow runs from, as a full SHA ($GITHUB_SHA)")
    args = parser.parse_args(argv)
    if not SHA_RE.fullmatch(args.ref):
        print("::error::workspace_overlay: --ref must be a full commit SHA")
        return 2
    try:
        top = git("rev-parse", "--show-toplevel").decode().rstrip("\n")
        if Path(top).resolve() != Path.cwd().resolve():
            raise OverlayError("not at the top of the checkout")
        git("cat-file", "-e", f"{args.ref}^{{commit}}")
        count = overlay(args.ref)
    except (OverlayError, OSError, ValueError) as error:
        reason = str(error) if isinstance(error, OverlayError) else type(error).__name__
        print(f"::error::workspace_overlay: {reason}; the workspace is not the one this workflow expects")
        return 1
    print(f"::notice::workspace_overlay: {count} file(s) outside {KEPT}/ are now those of {args.ref[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

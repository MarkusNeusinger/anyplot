"""The render hash and the repair and generate gates (P2a) in impl-generate, impl-repair and impl-review.

The catalogue audit of 2026-11-08 traced 50 findings to renders that do not
come from the merged code: repairs that pushed renders without a code change,
a missing-PNG branch that exited 0, and a generation that checked out
origin/main under cached renders when the branch was never pushed. Now
impl-repair fails unless it pushed a change to the implementation and the
workspace holds that file, and fails without both renders; impl-generate fails
unless the pushed branch carries the file in the workspace. Both stage
`render.sha256` with two hashes (the file with its score reset, and its code
without the header) in a step of its own, last and fatal, and impl-review
compares it with the file at the PR head. Only a match lets the review run:
every other result sets `stop=true` and names its cause (rule P2b; what the
workflow does with it is in test_render_stop_steps.py). Both also record,
warn-only, whether a render is older than the implementation file.

The step scripts run here under `bash -e` (the Actions default) and
`bash -eo pipefail`, against a scratch origin whose workflow-ref commit carries
the real render_hash.py, regen_gate.py and impl_header.py, with a stub `gsutil`
over a directory that stands in for the bucket and the stub `gh` of
test_pipeline_retry_gaps.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from automation.scripts.render_hash import code_hash, read_hash, read_hashes, render_hash
from tests.unit.workflows.test_pipeline_retry_gaps import _calls, _code_only, _run, _step, _steps


TOOLS = Path(__file__).resolve().parents[3] / "automation" / "scripts"
SPEC, LANG, LIB, EXT = "scatter-basic", "python", "matplotlib", ".py"
BRANCH = f"implementation/{SPEC}/{LIB}"
IMPL = f"plots/{SPEC}/implementations/{LANG}/{LIB}{EXT}"
STAGING = f"anyplot-images/staging/{SPEC}/{LANG}/{LIB}"
SHELLS = [["bash", "-e", "-c"], ["bash", "-eo", "pipefail", "-c"]]
SHELL_IDS = ["bash-e", "pipefail"]
CODE = '""" anyplot.ai\nscatter-basic: Basic Scatter Plot\nQuality: {score} | Created: 2026-11-09\n"""\n\nx = {x}\n'
# The modules the hash writer needs beside it: generate and repair extract
# them from the workflow ref, impl-review copies them into regen-tools.
HASH_TOOLS = ("render_hash.py", "regen_gate.py", "impl_header.py")
# A JavaScript pair: the file the generate job hashes has no extension, and
# its `//#` directive is part of the code hash.
JS_LIB, JS_EXT = "d3", ".js"
JS_IMPL = f"plots/{SPEC}/implementations/javascript/{JS_LIB}{JS_EXT}"
JS_STAGING = f"anyplot-images/staging/{SPEC}/javascript/{JS_LIB}"
JS_CODE = (
    "// anyplot.ai\n// scatter-basic: Basic Scatter Plot\n// Quality: pending | Created: 2026-11-09\n"
    "//# anyplot-orientation: square\n\nconst t = window.ANYPLOT_TOKENS;\n"
)

# A bucket in $FAKE_GCS. `cp gs://… LOCAL` fails like gsutil on a missing
# object, or with a 503 when GSUTIL_FAIL=1 or for the first
# $GSUTIL_FAIL_DOWNLOADS downloads; `cp LOCAL gs://…/render.sha256` stores the
# file, after failing the first $GSUTIL_FAIL_HASH_UPLOADS times; every other
# `cp` (the renders) is accepted and dropped; `rm` deletes, and fails like gsutil
# when there is no such object. A missing object reads "No URLs matched", or
# with GSUTIL_SHIM=1 the wording of the gcloud storage shim. Every call goes to
# $GSUTIL_LOG, one line each.
FAKE_GSUTIL = r"""#!/bin/bash
printf '%s\n' "$*" >> "$GSUTIL_LOG"
while [ $# -gt 0 ]; do
  case "$1" in -m) shift ;; -h) shift 2 ;; *) break ;; esac
done
nth() { n=$(( $(cat "$GSUTIL_LOG.$1" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$GSUTIL_LOG.$1"; echo "$n"; }
cmd="$1"; shift
case "$cmd" in
  cp)
    dst="${@: -1}"
    if [[ "$1" == gs://* ]]; then
      if [ "${GSUTIL_FAIL:-0}" = "1" ] || [ "$(nth downloads)" -le "${GSUTIL_FAIL_DOWNLOADS:-0}" ]; then
        echo "ServiceException: 503 Backend Error" >&2; exit 1
      fi
      if [ ! -f "$FAKE_GCS/${1#gs://}" ]; then
        if [ "${GSUTIL_SHIM:-0}" = "1" ]; then
          echo "ERROR: (gcloud.storage.cp) The following URLs matched no objects or files:" >&2; echo "$1" >&2
        else
          echo "CommandException: No URLs matched: $1" >&2
        fi
        exit 1
      fi
      cp "$FAKE_GCS/${1#gs://}" "$dst"
    elif [[ "$dst" == gs://*render.sha256 ]]; then
      if [ "$(nth hash-uploads)" -le "${GSUTIL_FAIL_HASH_UPLOADS:-0}" ]; then
        echo "ServiceException: 503 Backend Error" >&2; exit 1
      fi
      mkdir -p "$(dirname "$FAKE_GCS/${dst#gs://}")"
      cp "$1" "$FAKE_GCS/${dst#gs://}"
    fi ;;
  rm)
    [ -f "$FAKE_GCS/${1#gs://}" ] || { echo "CommandException: No URLs matched: $1" >&2; exit 1; }
    rm "$FAKE_GCS/${1#gs://}" ;;
esac
exit 0
"""

# Logs every call like test_pipeline_retry_gaps' stub. `api` prints the file
# $GH_HEADS (the PR comments' first lines; fails with GH_FAIL_API=1), and
# `pr comment` exits $GH_COMMENT_RC.
FAKE_GH = r"""#!/bin/sh
for arg in "$@"; do printf '%s\n' "$arg"; done >> "$GH_LOG"
echo "--END--" >> "$GH_LOG"
case "$1 $2" in
  "api "*) [ "${GH_FAIL_API:-0}" = "1" ] && { echo "HTTP 502" >&2; exit 1; }
           [ -n "${GH_HEADS:-}" ] && cat "$GH_HEADS"
           exit 0 ;;
  "pr comment") exit "${GH_COMMENT_RC:-0}" ;;
esac
exit 0
"""


def _git_env(tmp: Path) -> dict[str, str]:
    """No user or system git config and no inherited GIT_* or GH_* state."""
    empty = tmp / "gitconfig"
    empty.touch()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GH_"))}
    env.update(GIT_CONFIG_GLOBAL=str(empty), GIT_CONFIG_NOSYSTEM="1")
    return env


class Repo:
    """A bare origin whose main is the workflow ref (with the real tools) and a workspace on the PR branch.

    The branch head (`start_sha`) holds the implementation with the header
    impl-review commits (`Quality: 72/100`); main holds it as generated.
    """

    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.origin, self.ws = tmp / "origin.git", tmp / "ws"
        self.gcs, self.runner, self.bin = tmp / "gcs", tmp / "runner", tmp / "bin"
        for path in (self.ws, self.gcs, self.runner, self.bin):
            path.mkdir()
        for name, body in (("gsutil", FAKE_GSUTIL), ("gh", FAKE_GH), ("sleep", "#!/bin/sh\n")):
            (self.bin / name).write_text(body, encoding="utf-8")
            (self.bin / name).chmod(0o755)
        self.git("init", "-q", "-b", "main")
        (self.ws / "automation" / "scripts").mkdir(parents=True)
        for name in HASH_TOOLS:
            shutil.copy(TOOLS / name, self.ws / "automation" / "scripts" / name)
        self.commit({IMPL: CODE.format(score="pending", x=1)}, "workflow ref")
        self.workflow_sha = self.git("rev-parse", "HEAD")
        subprocess.run(["git", "clone", "-q", "--bare", str(self.ws), str(self.origin)], check=True, env=_git_env(tmp))
        self.git("remote", "add", "origin", str(self.origin))
        self.git("checkout", "-q", "-b", BRANCH)
        self.commit({IMPL: CODE.format(score="72/100", x=1)}, "chore: store the review")
        self.push()
        self.start_sha = self.git("rev-parse", "HEAD")

    def git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(self.ws), "-c", "user.name=t", "-c", "user.email=t@t", *args],
            capture_output=True,
            text=True,
            env=_git_env(self.tmp),
            check=True,
        )
        return result.stdout.strip()

    def commit(self, files: dict[str, str], message: str) -> None:
        for path, text in files.items():
            (self.ws / path).parent.mkdir(parents=True, exist_ok=True)
            (self.ws / path).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def push(self) -> None:
        self.git("push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")

    def run(self, script: str, shell: list[str], **env: str) -> subprocess.CompletedProcess[str]:
        assert "${{" not in script
        return subprocess.run(
            [*shell, script],
            cwd=self.ws,
            env={
                **_git_env(self.tmp),
                "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
                "FAKE_GCS": str(self.gcs),
                "GSUTIL_LOG": str(self.tmp / "gsutil.log"),
                "GH_LOG": str(self.tmp / "gh.log"),
                "GITHUB_OUTPUT": str(self.tmp / "output"),
                "GITHUB_STEP_SUMMARY": str(self.tmp / "summary"),
                "RUNNER_TEMP": str(self.runner),
                "GITHUB_SHA": self.workflow_sha,
                "SPEC_ID": SPEC,
                "LIBRARY": LIB,
                "LANGUAGE": LANG,
                "EXT": EXT,
                "BRANCH": BRANCH,
                "REPOSITORY": "o/r",
                **env,
            },
            capture_output=True,
            text=True,
        )

    def read(self, name: str) -> str:
        path = self.tmp / name
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def gh_calls(self) -> list[list[str]]:
        return [c.splitlines() for c in self.read("gh.log").split("--END--\n") if c]

    def staged_hash(self) -> str | None:
        path = self.gcs / STAGING / "render.sha256"
        return read_hash(path) if path.exists() else None

    def staged_hashes(self, staging: str = STAGING) -> tuple[str | None, str | None]:
        """(render hash, code hash) of the staged file; (None, None) when nothing is staged."""
        path = self.gcs / staging / "render.sha256"
        return read_hashes(path) if path.exists() else (None, None)


def _names(workflow: str) -> list[str]:
    return [str(s.get("name")) for s in _steps(workflow)]


# --- impl-repair: the push gate, the renders, the crash comment ---------------------------------


@pytest.mark.parametrize("shell", SHELLS, ids=SHELL_IDS)
class TestRepairPushGate:
    SCRIPT = str(_step("impl-repair.yml", "Check the repair's push")["run"])

    def _gate(self, repo: Repo, shell: list[str], **env: str) -> subprocess.CompletedProcess[str]:
        return repo.run(self.SCRIPT, shell, **{"START_SHA": repo.start_sha, **env})

    def test_a_pushed_change_in_a_clean_workspace_passes(self, tmp_path, shell):
        repo = Repo(tmp_path)
        repo.commit({IMPL: CODE.format(score="72/100", x=2)}, "fix: repair")
        repo.push()
        result = self._gate(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::notice::The repair pushed" in result.stdout and repo.read("output") == ""

    @pytest.mark.parametrize("other_commit", [False, True], ids=["nothing-pushed", "other-file-pushed"])
    def test_no_change_to_the_implementation_fails(self, tmp_path, shell, other_commit):
        repo = Repo(tmp_path)
        if other_commit:
            repo.commit({"notes.txt": "x\n"}, "chore: other file")
            repo.push()
        result = self._gate(repo, shell)
        assert result.returncode == 1
        assert repo.read("output") == (
            f"gate=the repair pushed no change to {IMPL} since {repo.start_sha[:7]}"
            " (a retry after a run whose push landed has to change the file again)\n"
        )

    def test_a_change_committed_but_not_pushed_fails(self, tmp_path, shell):
        repo = Repo(tmp_path)
        repo.commit({IMPL: CODE.format(score="72/100", x=2)}, "fix: repair")
        result = self._gate(repo, shell)
        assert result.returncode == 1 and "pushed no change" in repo.read("output")

    def test_a_workspace_that_differs_from_the_push_fails(self, tmp_path, shell):
        repo = Repo(tmp_path)
        repo.commit({IMPL: CODE.format(score="72/100", x=2)}, "fix: repair")
        repo.push()
        (repo.ws / IMPL).write_text(CODE.format(score="72/100", x=3), encoding="utf-8")
        result = self._gate(repo, shell)
        assert result.returncode == 1
        assert repo.read("output").startswith(f"gate={IMPL} in the workspace is not the pushed file")

    @staticmethod
    def _push_elsewhere(repo: Repo, files: dict[str, str], base: str = "") -> None:
        """Another run or a person pushes to the branch (from `base`, force, when given)."""
        other = repo.tmp / "other"
        env = _git_env(repo.tmp)
        subprocess.run(["git", "clone", "-q", "-b", BRANCH, str(repo.origin), str(other)], check=True, env=env)

        def git(*args: str) -> None:
            subprocess.run(
                ["git", "-C", str(other), "-c", "user.name=o", "-c", "user.email=o@o", *args], check=True, env=env
            )

        if base:
            git("reset", "-q", "--hard", base)
        for path, text in files.items():
            (other / path).parent.mkdir(parents=True, exist_ok=True)
            (other / path).write_text(text, encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", "pushed meanwhile")
        git("push", "-q", *(["-f"] if base else []), "origin", f"HEAD:refs/heads/{BRANCH}")

    def test_a_push_refused_because_the_branch_moved_fails(self, tmp_path, shell):
        """Even when the commit that landed meanwhile holds the very same file."""
        repo = Repo(tmp_path)
        repaired = CODE.format(score="72/100", x=2)
        repo.commit({IMPL: repaired}, "fix: repair")
        self._push_elsewhere(repo, {IMPL: repaired})
        result = self._gate(repo, shell)
        assert result.returncode == 1
        assert repo.read("output").startswith(f"gate={BRANCH} is at ")
        assert "the repair's push did not land" in repo.read("output")

    def test_a_branch_rewritten_under_the_repair_fails(self, tmp_path, shell):
        repo = Repo(tmp_path)
        repaired = CODE.format(score="72/100", x=2)
        repo.commit({IMPL: repaired}, "fix: repair")
        self._push_elsewhere(repo, {IMPL: repaired}, base=repo.workflow_sha)
        repo.git("fetch", "-q", "origin")
        repo.git("reset", "-q", "--hard", f"origin/{BRANCH}")
        result = self._gate(repo, shell)
        assert result.returncode == 1
        assert repo.read("output") == (
            f"gate={BRANCH} no longer descends from {repo.start_sha[:7]}, the commit the repair started from\n"
        )

    def test_an_unknown_start_fails_closed(self, tmp_path, shell):
        repo = Repo(tmp_path)
        repo.commit({IMPL: CODE.format(score="72/100", x=2)}, "fix: repair")
        repo.push()
        result = self._gate(repo, shell, START_SHA="")
        assert result.returncode == 1 and repo.read("output").startswith("gate=could not compare")


@pytest.mark.parametrize("shell", SHELLS, ids=SHELL_IDS)
def test_repair_fails_without_both_renders(tmp_path, shell):
    repo = Repo(tmp_path)
    (repo.ws / IMPL).parent.joinpath("plot-light.png").write_bytes(b"png")
    result = repo.run(str(_step("impl-repair.yml", "Process repaired image")["run"]), shell)
    assert result.returncode == 1
    assert "::error::Missing plot-{light,dark}.png after repair" in result.stdout
    assert repo.read("output") == "gate=the repair left no plot-light.png and plot-dark.png\n"


def _age_renders(repo: Repo, light: int, dark: int) -> None:
    """Write each render that many seconds after the implementation file was last written (negative: before it)."""
    impl = repo.ws / IMPL
    written = impl.stat().st_mtime
    for theme, seconds in (("light", light), ("dark", dark)):
        png = impl.parent / f"plot-{theme}.png"
        png.write_bytes(b"png")
        os.utime(png, (written + seconds, written + seconds))


# The renders' age against the file (light, dark), and what the job summary says.
FRESHNESS = [
    ((60, 60), "fresh"),
    ((-60, -60), f"stale (plot-light.png, plot-dark.png older than {LIB}{EXT})"),
    ((-60, 60), f"stale (plot-light.png older than {LIB}{EXT})"),
    ((60, -60), f"stale (plot-dark.png older than {LIB}{EXT})"),
]
FRESHNESS_IDS = ["rendered-last", "written-after-both", "light-stale", "dark-stale"]


def _assert_freshness(result: subprocess.CompletedProcess[str], repo: Repo, expected: str) -> None:
    """The summary line, the warning only when stale, and never a failure."""
    assert result.returncode == 0, result.stdout + result.stderr
    assert repo.read("summary") == f"**Render freshness:** {expected}\n"
    if expected == "fresh":
        assert "render_freshness" not in result.stdout
    else:
        assert f"::warning::render_freshness status=stale: {expected[len('stale (') : -1]}" in result.stdout


# `python -m core.images …` rewrites the PNGs in place, as the real module does.
FAKE_PYTHON = '#!/bin/sh\nfor arg in "$@"; do [ -f "$arg" ] && touch "$arg"; done\nexit 0\n'


@pytest.mark.parametrize("shell", SHELLS, ids=SHELL_IDS)
@pytest.mark.parametrize(("ages", "expected"), FRESHNESS, ids=FRESHNESS_IDS)
def test_repair_records_render_freshness_without_failing(tmp_path, shell, ages, expected):
    """The whole step runs: freshness is read before the processing rewrites the PNGs, and gates nothing."""
    repo = Repo(tmp_path)
    _age_renders(repo, *ages)
    (repo.ws / ".venv" / "bin").mkdir(parents=True)
    (repo.ws / ".venv" / "bin" / "activate").touch()
    (repo.bin / "python").write_text(FAKE_PYTHON, encoding="utf-8")
    (repo.bin / "python").chmod(0o755)
    step = _step("impl-repair.yml", "Process repaired image")
    assert step["env"]["EXT"] == "${{ steps.lang.outputs.ext }}"  # without it every repair reads fresh
    result = repo.run(str(step["run"]), shell)
    _assert_freshness(result, repo, expected)
    assert repo.read("output") == ""  # never a gate
    assert "::notice::Processed both themes after repair" in result.stdout
    # The stub rewrote both PNGs, so a block placed after the processing would read `fresh`.
    assert all(
        (repo.ws / IMPL).parent.joinpath(f"plot-{t}.png").stat().st_mtime > (repo.ws / IMPL).stat().st_mtime
        for t in ("light", "dark")
    )


@pytest.mark.parametrize(
    ("markers", "expected"),
    [
        ("0", "The repair failed a gate: G1. Automatically"),
        ("1", "After its one auto-retry, the repair failed a gate: G1."),
    ],
    ids=["auto-retry", "exhausted"],
)
def test_a_failed_gate_is_named_in_the_crash_comment(tmp_path, markers, expected):
    env = {"PR_NUM": "7", "SPEC_ID": "spec-a", "LIBRARY": "plotly", "ATTEMPT": "2", "MODEL": "sonnet"}
    env["GUARD_ALLOWED"] = "true"  # the guard step passed the pull request
    script = str(_step("impl-repair.yml", "Handle repair failure")["run"])
    result, calls = _run(script, tmp_path, tmp_path, REPOSITORY="o/r", RUN_ID="1", GH_MARKERS=markers, GATE="G1", **env)
    assert result.returncode == 0, result.stdout + result.stderr
    (comment,) = _calls(calls, "pr", "comment")
    assert expected in "\n".join(comment)
    assert "Claude Code Action" not in "\n".join(comment)


@pytest.mark.parametrize(
    ("env", "named"),
    [
        ({"RENDER_HASH_OUTCOME": "failure"}, True),
        # The gate that failed first keeps its name, and a hash step that never ran names nothing.
        ({"RENDER_HASH_OUTCOME": "failure", "GATE": "G1"}, False),
        ({"RENDER_HASH_OUTCOME": "skipped"}, False),
        ({"RENDER_HASH_OUTCOME": ""}, False),
    ],
    ids=["hash-failed", "gate-failed-first", "hash-skipped", "no-outcome"],
)
def test_a_failed_hash_write_is_named_in_the_crash_comment(tmp_path, env, named):
    """ "Stage the render hash" failed after every gate passed: the comment says so instead of blaming Claude."""
    base = {"PR_NUM": "7", "SPEC_ID": "spec-a", "LIBRARY": "plotly", "ATTEMPT": "2", "MODEL": "sonnet", "GATE": ""}
    base["GUARD_ALLOWED"] = "true"  # the guard step passed the pull request
    script = str(_step("impl-repair.yml", "Handle repair failure")["run"])
    result, calls = _run(script, tmp_path, tmp_path, REPOSITORY="o/r", RUN_ID="1", GH_MARKERS="0", **{**base, **env})
    assert result.returncode == 0, result.stdout + result.stderr
    (comment,) = _calls(calls, "pr", "comment")
    text = "\n".join(comment)
    assert ("render.sha256 could not be staged beside the repaired renders" in text) == named
    if named:
        assert "Claude Code Action" not in text
        assert len(_calls(calls, "workflow", "run")) == 1  # the one auto-retry


# --- impl-generate: the branch gate and the render source ---------------------------------------

GENERATE = str(_step("impl-generate.yml", "Create library metadata file")["run"])
CACHE = GENERATE[GENERATE.index("# The file those renders came from") : GENERATE.index("# Configure git auth")]
BRANCH_GATE = GENERATE[
    GENERATE.index("# The generator (or the adopt step) pushes the branch.") : GENERATE.index(
        "# An implementation PR never changes dependency files"
    )
]


@pytest.mark.parametrize("shell", SHELLS, ids=SHELL_IDS)
class TestGenerateBranchGate:
    def _metadata(self, repo: Repo, shell: list[str]) -> subprocess.CompletedProcess[str]:
        """The step from the render cache to the checkout, without the token line and the bare fetch between."""
        script = 'IMPL_DIR="plots/${SPEC_ID}/implementations/${LANGUAGE}"\n' + CACHE
        return repo.run(script + BRANCH_GATE, shell)

    def test_an_unreachable_origin_fails_with_its_own_message(self, tmp_path, shell):
        repo = Repo(tmp_path)
        repo.git("remote", "set-url", "origin", str(tmp_path / "gone.git"))
        result = self._metadata(repo, shell)
        assert result.returncode == 1
        assert f"::error::Could not look up {BRANCH} on origin (git ls-remote exit 128)" in result.stdout
        assert repo.git("rev-parse", "HEAD") == repo.start_sha

    def test_a_branch_that_was_never_pushed_fails_instead_of_taking_main(self, tmp_path, shell):
        repo = Repo(tmp_path)
        repo.git("push", "-q", "origin", "--delete", BRANCH)
        result = self._metadata(repo, shell)
        assert result.returncode == 1
        assert f"::error::Remote branch {BRANCH} not found" in result.stdout
        assert repo.git("rev-parse", "HEAD") == repo.start_sha  # nothing was checked out
        assert 'git checkout -B "$BRANCH" origin/main' not in GENERATE

    def test_the_pushed_file_passes_and_is_the_render_source(self, tmp_path, shell):
        repo = Repo(tmp_path)
        rendered = CODE.format(score="87/100", x=9)
        repo.commit({IMPL: rendered}, "feat: implement")
        repo.push()
        # The gate fetches the branch itself: no tracking ref is left from the push.
        repo.git("update-ref", "-d", f"refs/remotes/origin/{BRANCH}")
        # Another tracked file changed in the workspace: only the implementation is compared.
        other = repo.ws / "automation" / "scripts" / "render_hash.py"
        other.write_text(other.read_text(encoding="utf-8") + "# a local edit\n", encoding="utf-8")
        result = self._metadata(repo, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert (repo.runner / "render-source").read_text(encoding="utf-8") == rendered
        assert (repo.ws / IMPL).read_text(encoding="utf-8") == rendered
        assert repo.git("rev-parse", f"origin/{BRANCH}") == repo.git("rev-parse", "HEAD")
        assert repo.read("summary") == ""  # no renders here, so no freshness line

    @pytest.mark.parametrize("case", ["unpushed-commit", "uncommitted-edit", "stale-branch"])
    def test_a_branch_that_does_not_carry_the_rendered_file_fails(self, tmp_path, shell, case):
        """The ref exists, but it holds other code than the renders came from.

        `stale-branch` is a ref an earlier run left behind: this run cut its
        branch from main again, and its own push never landed.
        """
        repo = Repo(tmp_path)
        rendered = CODE.format(score="87/100", x=9)
        if case == "stale-branch":
            repo.git("checkout", "-q", "-B", BRANCH, "main")
        if case == "uncommitted-edit":
            (repo.ws / IMPL).write_text(rendered, encoding="utf-8")
        else:
            repo.commit({IMPL: rendered}, "feat: implement (the push never landed)")
        head = repo.git("rev-parse", "HEAD")
        result = self._metadata(repo, shell)
        assert result.returncode == 1
        assert f"::error::{IMPL} in the workspace is not the file on origin/{BRANCH} (git diff exit 1)" in result.stdout
        assert (repo.runner / "render-source").read_text(encoding="utf-8") == rendered
        # Nothing was checked out: the workspace still holds this run's file.
        assert repo.git("rev-parse", "HEAD") == head
        assert (repo.ws / IMPL).read_text(encoding="utf-8") == rendered

    def test_a_pushed_branch_without_the_implementation_fails(self, tmp_path, shell):
        repo = Repo(tmp_path)
        rendered = (repo.ws / IMPL).read_text(encoding="utf-8")
        repo.git("rm", "-q", "--cached", IMPL)
        repo.git("commit", "-q", "-m", "chore: the branch loses the file")
        repo.push()
        result = self._metadata(repo, shell)
        assert result.returncode == 1
        assert f"::error::{IMPL} is not on origin/{BRANCH}" in result.stdout
        assert (repo.ws / IMPL).read_text(encoding="utf-8") == rendered

    @pytest.mark.parametrize(("ages", "expected"), FRESHNESS, ids=FRESHNESS_IDS)
    def test_render_freshness_is_recorded_without_failing(self, tmp_path, shell, ages, expected):
        repo = Repo(tmp_path)
        _age_renders(repo, *ages)
        _assert_freshness(self._metadata(repo, shell), repo, expected)

    def test_one_render_alone_is_still_compared(self, tmp_path, shell):
        repo = Repo(tmp_path)
        _age_renders(repo, -60, 60)
        (repo.ws / IMPL).parent.joinpath("plot-dark.png").unlink()
        _assert_freshness(self._metadata(repo, shell), repo, f"stale (plot-light.png older than {LIB}{EXT})")


# --- the upload steps stage render.sha256 ---------------------------------------------------------

HASH_STEP = "Stage the render hash"
UPLOADS = [
    ("impl-generate.yml", "Upload to GCS Staging", "render-source"),
    ("impl-repair.yml", "Upload repaired plot to GCS staging", IMPL),
]


@pytest.mark.parametrize("shell", SHELLS, ids=SHELL_IDS)
@pytest.mark.parametrize(("workflow", "step", "source"), UPLOADS, ids=["generate", "repair"])
class TestUploadStagesTheHash:
    """The upload step stages the renders; the step after it stages their hash, last, and is fatal."""

    def _upload(self, repo: Repo, workflow: str, step: str, source: str, shell, **env: str):
        """The upload step, then the hash step when the upload succeeded (as the workflow runs them)."""
        for theme in ("light", "dark"):
            (repo.ws / IMPL).parent.joinpath(f"plot-{theme}.png").write_bytes(b"png")
        path = repo.runner / source if source == "render-source" else repo.ws / source
        path.write_text(CODE.format(score="87/100", x=5), encoding="utf-8")
        upload = repo.run(str(_step(workflow, step)["run"]), shell, **env)
        assert upload.returncode == 0, upload.stdout + upload.stderr
        assert "render_hash.py" not in str(_step(workflow, step)["run"])  # the write is the next step's alone
        return repo.run(str(_step(workflow, HASH_STEP)["run"]), shell, **env)

    def test_the_hash_of_the_rendered_file_is_staged_without_an_acl_call(self, tmp_path, shell, workflow, step, source):
        repo = Repo(tmp_path)
        result = self._upload(repo, workflow, step, source, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert repo.staged_hash() == render_hash(CODE.format(score="pending", x=5).encode())
        calls = repo.read("gsutil.log").splitlines()
        (upload,) = [c for c in calls if " cp " in c and c.endswith(f"gs://{STAGING}/render.sha256")]
        assert upload.startswith("-h Cache-Control:no-store cp ")
        assert not [c for c in calls if "acl" in c and "render.sha256" in c]

    def test_both_hashes_are_staged(self, tmp_path, shell, workflow, step, source):
        """A one-line file would read the review's own header commit as a mismatch: the code hash is line two."""
        repo = Repo(tmp_path)
        result = self._upload(repo, workflow, step, source, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        rendered = CODE.format(score="87/100", x=5).encode()
        assert repo.staged_hashes() == (render_hash(rendered), code_hash(rendered, "python"))
        assert "language=python" in result.stdout

    def test_a_javascript_file_is_hashed_with_its_directive(self, tmp_path, shell, workflow, step, source):
        """The language comes from the step's env: the copy the generate job hashes has no extension."""
        repo = Repo(tmp_path)
        (repo.ws / JS_IMPL).parent.mkdir(parents=True)
        path = repo.runner / source if source == "render-source" else repo.ws / JS_IMPL
        path.write_text(JS_CODE, encoding="utf-8")
        script = str(_step(workflow, HASH_STEP)["run"])
        result = repo.run(script, shell, LANGUAGE="javascript", LIBRARY=JS_LIB, EXT=JS_EXT)
        assert result.returncode == 0, result.stdout + result.stderr
        staged, code = repo.staged_hashes(JS_STAGING)
        assert (staged, code) == (render_hash(JS_CODE.encode()), code_hash(JS_CODE.encode(), "javascript"))
        assert code != code_hash(JS_CODE.replace("square", "landscape").encode(), "javascript")

    def test_without_a_known_language_the_run_fails_and_no_hash_is_staged(
        self, tmp_path, shell, workflow, step, source
    ):
        """Half a file must never be staged, and a run without a hash must not reach the review."""
        repo = Repo(tmp_path)
        cobol = (repo.ws / f"plots/{SPEC}/implementations/cobol").resolve()
        cobol.mkdir(parents=True)
        path = repo.runner / source if source == "render-source" else cobol / f"{LIB}{EXT}"
        path.write_text(CODE.format(score="87/100", x=5), encoding="utf-8")
        result = repo.run(str(_step(workflow, HASH_STEP)["run"]), shell, LANGUAGE="cobol")
        assert result.returncode == 1, result.stdout + result.stderr
        assert "::error::render.sha256 not staged (the hash could not be computed)" in result.stdout
        assert not list(repo.gcs.rglob("render.sha256"))

    def test_an_earlier_hash_goes_before_the_renders_arrive(self, tmp_path, shell, workflow, step, source):
        """A hash of other code never sits beside this run's renders, whatever happens to the write."""
        repo = Repo(tmp_path)
        (repo.gcs / STAGING).mkdir(parents=True)
        (repo.gcs / STAGING / "render.sha256").write_text("f" * 64 + "\n", encoding="utf-8")
        result = self._upload(repo, workflow, step, source, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        calls = repo.read("gsutil.log").splitlines()
        removed = calls.index(f"rm gs://{STAGING}/render.sha256")
        renders = next(i for i, c in enumerate(calls) if " cp " in c and "plot-light" in c)
        written = next(i for i, c in enumerate(calls) if " cp " in c and c.endswith("/render.sha256"))
        assert removed < renders < written
        # Written last: nothing is staged after the hash.
        assert not [c for c in calls[written + 1 :] if " cp " in c or "rsync" in c]
        assert repo.staged_hash() == render_hash(CODE.format(score="pending", x=5).encode())

    @pytest.mark.parametrize(("failures", "staged"), [(4, True), (5, False)], ids=["fifth-attempt", "all-fail"])
    def test_the_hash_upload_gets_five_attempts_and_then_fails_the_run(
        self, tmp_path, shell, workflow, step, source, failures, staged
    ):
        """One small object, and the alternative is a whole generation or repair: it tries longer than the renders."""
        repo = Repo(tmp_path)
        result = self._upload(repo, workflow, step, source, shell, GSUTIL_FAIL_HASH_UPLOADS=str(failures))
        assert result.returncode == (0 if staged else 1), result.stdout + result.stderr
        attempts = [c for c in repo.read("gsutil.log").splitlines() if " cp " in c and c.endswith("/render.sha256")]
        assert len(attempts) == 5
        assert result.stdout.count("::warning::render.sha256 upload failed (attempt ") == failures
        assert ("::notice::Staged render.sha256" in result.stdout) == staged
        assert ("::error::render.sha256 not staged (the upload failed five times)" in result.stdout) == (not staged)
        assert (repo.staged_hash() is not None) == staged

    def test_without_the_tools_the_run_fails_and_a_stale_hash_goes(self, tmp_path, shell, workflow, step, source):
        repo = Repo(tmp_path)
        (repo.gcs / STAGING).mkdir(parents=True)
        (repo.gcs / STAGING / "render.sha256").write_text("f" * 64 + "\n", encoding="utf-8")
        result = self._upload(repo, workflow, step, source, shell, GITHUB_SHA="0" * 40)
        assert result.returncode == 1, result.stdout + result.stderr
        assert "::error::render.sha256 not staged (the hash could not be computed)" in result.stdout
        assert repo.staged_hash() is None

    def test_a_failed_write_never_leaves_another_hash_behind(self, tmp_path, shell, workflow, step, source):
        """Even when the upload step's own removal was lost, the hash step removes what is there before it fails."""
        repo = Repo(tmp_path)
        (repo.gcs / STAGING).mkdir(parents=True)
        path = repo.runner / source if source == "render-source" else repo.ws / source
        path.write_text(CODE.format(score="87/100", x=5), encoding="utf-8")
        (repo.gcs / STAGING / "render.sha256").write_text("f" * 64 + "\n", encoding="utf-8")
        result = repo.run(str(_step(workflow, HASH_STEP)["run"]), shell, GSUTIL_FAIL_HASH_UPLOADS="5")
        assert result.returncode == 1 and repo.staged_hash() is None


class TestTheHashStepIsFatalAndNamed:
    """Wiring no local run reaches: where the step sits, and what each failure handler reads."""

    @pytest.mark.parametrize(("workflow", "step", "source"), UPLOADS, ids=["generate", "repair"])
    def test_it_follows_the_upload_and_precedes_the_review_dispatch(self, workflow, step, source):
        names = _names(workflow)
        assert names[names.index(step) + 1] == HASH_STEP
        hash_step = _step(workflow, HASH_STEP)
        assert hash_step["id"] == "render_hash"
        # Fatal: a failure must skip everything that hands the PR to the review.
        assert "continue-on-error" not in hash_step
        dispatch = "Trigger review workflow" if workflow == "impl-generate.yml" else "Re-trigger review"
        assert names.index(HASH_STEP) < names.index(dispatch)
        for later in names[names.index(HASH_STEP) + 1 : names.index(dispatch) + 1]:
            condition = str(_step(workflow, later).get("if", ""))
            assert not re.search(r"always\(\)|failure\(\)|cancelled\(\)", condition), later

    def test_it_runs_only_for_a_pr_whose_renders_were_staged(self):
        # Like the upload step: no status function, so a failed upload skips it.
        assert _step("impl-generate.yml", HASH_STEP)["if"] == "steps.pr.outputs.pr_exists == 'true'"
        assert _step("impl-repair.yml", HASH_STEP)["if"] == "success()"

    def test_it_is_handed_the_pair_it_hashes(self):
        """The step tests inject these values themselves, and the step is fatal.

        A name that doesn't exist reads as an empty string: the writer would
        then refuse the language, or the hash would land in another folder,
        and every run of the workflow would fail or stage nothing the review
        finds.
        """
        generate = _step("impl-generate.yml", HASH_STEP)["env"]
        assert generate == {
            "SPEC_ID": "${{ steps.inputs.outputs.specification_id }}",
            "LANGUAGE": "${{ steps.inputs.outputs.language }}",
            "LIBRARY": "${{ steps.inputs.outputs.library }}",
        }
        repair = _step("impl-repair.yml", HASH_STEP)["env"]
        assert repair == {
            "SPEC_ID": "${{ inputs.specification_id }}",
            "LIBRARY": "${{ inputs.library }}",
            "LANGUAGE": "${{ steps.lang.outputs.language }}",
            "EXT": "${{ steps.lang.outputs.ext }}",
        }
        # The same names the upload step before it stages the renders under.
        for workflow, upload, _ in UPLOADS:
            staged = _step(workflow, upload)["env"]
            hashed = _step(workflow, HASH_STEP)["env"]
            for key in ("SPEC_ID", "LANGUAGE", "LIBRARY"):
                assert staged[key] == hashed[key], (workflow, key)

    @pytest.mark.parametrize(("workflow", "step", "source"), UPLOADS, ids=["generate", "repair"])
    def test_it_stages_where_the_review_reads(self, workflow, step, source):
        script = _code_only(str(_step(workflow, HASH_STEP)["run"]))
        assert 'STAGING_PATH="gs://anyplot-images/staging/${SPEC_ID}/${LANGUAGE}/${LIBRARY}"' in script
        assert '--language "$LANGUAGE"' in script
        if workflow == "impl-repair.yml":
            assert 'IMPL_DIR="plots/${SPEC_ID}/implementations/${LANGUAGE}"' in script
            assert '--source "$IMPL_DIR/${LIBRARY}${EXT}"' in script
        else:
            assert '--source "$RUNNER_TEMP/render-source"' in script

    def test_generate_treats_the_failure_as_infrastructure(self):
        """A storage failure must not spend the pair's three attempts or mark the library as failed."""
        handler = _step("impl-generate.yml", "Handle generation failure")
        assert handler["env"]["RENDER_HASH_OUTCOME"] == "${{ steps.render_hash.outcome }}"
        script = _code_only(str(handler["run"]))
        classified = script[script.index('INFRA_CAUSE=""') : script.index('if [ -n "${INFRA_CAUSE}" ]')]
        assert 'elif [ "${RENDER_HASH_OUTCOME}" = "failure" ]; then' in classified
        assert 'INFRA_CAUSE="render.sha256 could not be staged beside the renders"' in classified

    def test_repair_names_the_failure_in_its_crash_comment(self):
        handler = _step("impl-repair.yml", "Handle repair failure")
        assert handler["env"]["RENDER_HASH_OUTCOME"] == "${{ steps.render_hash.outcome }}"
        script = _code_only(str(handler["run"]))
        named = 'if [ -z "$GATE" ] && [ "$RENDER_HASH_OUTCOME" = "failure" ]; then'
        assert named in script
        # Before the handler's first use of the gate's name.
        assert script.index(named) < script.index('if [ -n "$GATE" ]')


# --- impl-review: the check ---------------------------------------------------------------------

REVIEW_STEP = "Check the render hash"
# What the check writes to $GITHUB_OUTPUT for a match: every key, cause and keep code empty.
MATCH_OUTPUT = "status=match\nstop=false\ncause=\nretry=false\ncode=\n"


def _outputs(text: str) -> dict[str, str]:
    return dict(line.split("=", 1) for line in text.splitlines())


# The file as the generator committed it, before impl-review's header commit
# gave it the header of CODE: other header lines, the same code.
GENERATED = '"""anyplot.ai\nscatter-basic: Basic Scatter Plot\nLibrary: matplotlib | Python 3.14\n"""\n\nx = 1\n'


def _review_tools(repo: Repo) -> None:
    tools = repo.runner / "regen-tools"
    tools.mkdir()
    for name in HASH_TOOLS:
        shutil.copy(TOOLS / name, tools / name)


def _stage(repo: Repo, staged: str, code: str | None = None, staging: str = STAGING) -> None:
    """Stage a render.sha256: both hashes, or the render hash alone (a file from before the code hash)."""
    (repo.gcs / staging).mkdir(parents=True)
    text = f"{staged}  x\n" + (f"{code}  code\n" if code is not None else "")
    (repo.gcs / staging / "render.sha256").write_text(text, encoding="utf-8")


@pytest.mark.parametrize("shell", SHELLS, ids=SHELL_IDS)
class TestReviewCheck:
    def _review(self, tmp_path: Path, shell, staged: str | None, code: str | None = None, **env: str):
        repo = Repo(tmp_path)
        _review_tools(repo)
        if staged is not None:
            _stage(repo, staged, code)
        # "Hide the previous review" rewrites the workspace copy; the check reads the head.
        (repo.ws / IMPL).write_text("rewritten\n", encoding="utf-8")
        script = str(_step("impl-review.yml", REVIEW_STEP)["run"])
        result = repo.run(script, shell, PR_NUM="7", HEAD_SHA=repo.start_sha, RUN_URL="https://run/1", **env)
        return result, repo

    def test_renders_of_the_head_post_nothing(self, tmp_path, shell):
        # Generated with `Quality: pending`, reviewed at the head that stores 72/100.
        pending = CODE.format(score="pending", x=1).encode()
        result, repo = self._review(tmp_path, shell, render_hash(pending), code_hash(pending, "python"))
        assert result.returncode == 0, result.stdout + result.stderr
        assert not _calls(repo.gh_calls(), "pr", "comment")
        assert repo.read("output") == MATCH_OUTPUT
        assert "**Render hash:** match" in repo.read("summary")
        assert "via=file form=two-line" in result.stdout

    def test_the_head_after_the_reviews_header_commit_still_matches(self, tmp_path, shell):
        """A manual re-review: the head's header is the review's, and its code is the staged one."""
        generated = GENERATED.encode()
        result, repo = self._review(tmp_path, shell, render_hash(generated), code_hash(generated, "python"))
        assert result.returncode == 0, result.stdout + result.stderr
        assert repo.read("output") == MATCH_OUTPUT
        assert not _calls(repo.gh_calls(), "pr", "comment")
        assert "only the file header differs" in repo.read("summary")
        assert "via=code form=two-line" in result.stdout

    @pytest.mark.parametrize(
        ("staged", "code", "env", "status", "cause", "retry", "keep_code"),
        [
            ("f" * 64, "e" * 64, {}, "mismatch", "mismatch", "false", "render_mismatch"),
            # A one-line file is left from a run before the code hash existed.
            ("f" * 64, None, {}, "mismatch", "mismatch", "false", "render_mismatch"),
            (None, None, {}, "missing", "missing", "false", "render_unverified"),
            ("f" * 64, "e" * 64, {"GSUTIL_FAIL": "1"}, "unreadable", "fetch", "true", "render_unverified"),
        ],
        ids=["mismatch", "one-line-mismatch", "missing", "download-failed"],
    )
    def test_anything_but_a_match_asks_for_a_stop_and_comments_once(
        self, tmp_path, shell, staged, code, env, status, cause, retry, keep_code
    ):
        """Every other result stops the review and names its cause; the step itself never fails."""
        result, repo = self._review(tmp_path, shell, staged, code, **env)
        assert result.returncode == 0, result.stdout + result.stderr
        (comment,) = _calls(repo.gh_calls(), "pr", "comment")
        assert comment[:4] == ["pr", "comment", "7", "--body-file"]
        marker = f"<!-- render-hash:v2 status={status} cause={cause} head={repo.start_sha} -->"
        assert Path(comment[4]).read_text().splitlines()[0] == marker
        assert _outputs(repo.read("output")) == {
            "status": status,
            "stop": "true",
            "cause": cause,
            "retry": retry,
            "code": keep_code,
        }
        assert f"::warning::render_hash status={status}" in result.stdout

    @pytest.mark.parametrize(
        ("regen", "has", "lacks"),
        [
            (
                "false",
                ["labels this PR `ai-render-unverified`", f"-f specification_id={SPEC} -f library={LIB}"],
                "render_mismatch",
            ),
            ("true", ["The regen gate keeps the live implementation (`render_mismatch`)"], "ai-render-unverified"),
        ],
        ids=["first-generation", "regeneration"],
    )
    def test_the_stop_comment_says_what_happens_next(self, tmp_path, shell, regen, has, lacks):
        result, repo = self._review(tmp_path, shell, "f" * 64, "e" * 64, IS_REGEN=regen)
        assert result.returncode == 0, result.stdout + result.stderr
        (comment,) = _calls(repo.gh_calls(), "pr", "comment")
        body = Path(comment[4]).read_text(encoding="utf-8")
        assert "The review did not run" in body and lacks not in body
        assert all(text in body for text in has)

    def test_the_output_is_written_before_the_comment_is_posted(self, tmp_path, shell):
        """A stop must survive a comment that cannot be posted or a listing that fails."""
        result, repo = self._review(tmp_path, shell, "f" * 64, "e" * 64, GH_COMMENT_RC="1", GH_FAIL_API="1")
        assert result.returncode == 0, result.stdout + result.stderr
        outputs = _outputs(repo.read("output"))
        assert (outputs["status"], outputs["stop"], outputs["code"]) == ("mismatch", "true", "render_mismatch")
        assert "::warning::render-hash comment not posted on PR #7" in result.stdout

    @pytest.mark.parametrize(
        ("head", "status", "stop"),
        [("square", "match", "false"), ("landscape", "mismatch", "true")],
        ids=["header-commit", "other-directive"],
    )
    def test_a_javascript_head_is_read_with_its_directive(self, tmp_path, shell, head, status, stop):
        """The step passes the language: the head's copy has no extension to read it from."""
        repo = Repo(tmp_path)
        _review_tools(repo)
        reviewed = (
            "// anyplot.ai\n// scatter-basic: Basic Scatter Plot\n// Library: d3 7.9.0 | JavaScript 22.23.3\n"
            f"// Quality: 91/100 | Updated: 2026-11-15\n//# anyplot-orientation: {head}\n\n"
            "const t = window.ANYPLOT_TOKENS;\n"
        )
        repo.commit({JS_IMPL: reviewed}, "chore: store the review")
        repo.push()
        _stage(repo, render_hash(JS_CODE.encode()), code_hash(JS_CODE.encode(), "javascript"), JS_STAGING)
        script = str(_step("impl-review.yml", REVIEW_STEP)["run"])
        env = {"LANGUAGE": "javascript", "LIBRARY": JS_LIB, "EXT": JS_EXT}
        result = repo.run(script, shell, PR_NUM="7", HEAD_SHA=repo.git("rev-parse", "HEAD"), **env)
        assert result.returncode == 0, result.stdout + result.stderr
        outputs = _outputs(repo.read("output"))
        assert (outputs["status"], outputs["stop"]) == (status, stop)

    @staticmethod
    def _downloads(repo: Repo) -> list[str]:
        return [c for c in repo.read("gsutil.log").splitlines() if c.startswith("cp gs://")]

    def test_a_failed_download_is_retried_before_it_reads_unreadable(self, tmp_path, shell):
        staged = render_hash(CODE.format(score="pending", x=1).encode())
        result, repo = self._review(tmp_path, shell, staged, GSUTIL_FAIL_DOWNLOADS="2")
        assert result.returncode == 0, result.stdout + result.stderr
        assert repo.read("output") == MATCH_OUTPUT
        assert result.stdout.count("::warning::render.sha256 download failed (attempt ") == 2
        assert len(self._downloads(repo)) == 3
        assert not _calls(repo.gh_calls(), "pr", "comment")

    def test_only_three_failed_downloads_read_unreadable_and_ask_for_another_run(self, tmp_path, shell):
        result, repo = self._review(tmp_path, shell, "f" * 64, "e" * 64, GSUTIL_FAIL="1")
        assert result.returncode == 0, result.stdout + result.stderr
        # The review does not run on renders it could not tie to the code, but
        # the storage failed, so it is not the renders' fault: `retry`.
        outputs = _outputs(repo.read("output"))
        assert (outputs["status"], outputs["stop"], outputs["cause"], outputs["retry"]) == (
            "unreadable",
            "true",
            "fetch",
            "true",
        )
        assert len(self._downloads(repo)) == 3

    @pytest.mark.parametrize("shim", ["0", "1"], ids=["gsutil", "gcloud-storage-shim"])
    def test_a_missing_hash_is_an_answer_and_is_not_retried(self, tmp_path, shell, shim):
        """In either wording of "no such object": read as a download failure, it would be retried, not parked."""
        result, repo = self._review(tmp_path, shell, None, GSUTIL_SHIM=shim)
        assert result.returncode == 0, result.stdout + result.stderr
        outputs = _outputs(repo.read("output"))
        assert (outputs["status"], outputs["stop"], outputs["cause"], outputs["retry"]) == (
            "missing",
            "true",
            "missing",
            "false",
        )
        assert len(self._downloads(repo)) == 1
        assert "download failed" not in result.stdout

    def test_a_lost_comment_only_warns(self, tmp_path, shell):
        result, _ = self._review(tmp_path, shell, None, GH_COMMENT_RC="1")
        assert result.returncode == 0
        assert "::warning::render-hash comment not posted on PR #7" in result.stdout

    @pytest.mark.parametrize(
        ("heads", "env", "posted"),
        [
            ("same", {}, False),  # a re-review or a resumed review of the same head
            ("other-head", {}, True),
            ("other-status", {}, True),
            ("same", {"GH_FAIL_API": "1"}, True),  # an unreadable list posts it
        ],
    )
    def test_one_comment_per_status_and_head(self, tmp_path, shell, heads, env, posted):
        """A resumed review of the same head adds no comment, so the pause stays the PR's last bot comment.

        The review's pause dedupe compares that last comment's first line with
        its marker; a hash comment posted on every run would sit in between.
        """
        listing = tmp_path / "heads"
        result, repo = self._review(tmp_path, shell, None, GH_HEADS=str(listing), **env)
        assert result.returncode == 0  # first run: posts
        marker = {
            "same": f"<!-- render-hash:v2 status=missing cause=missing head={repo.start_sha} -->",
            "other-head": f"<!-- render-hash:v2 status=missing cause=missing head={'e' * 40} -->",
            "other-status": f"<!-- render-hash:v2 status=mismatch cause=mismatch head={repo.start_sha} -->",
        }[heads]
        listing.write_text(f"## :robot: AI Review\n{marker}\n", encoding="utf-8")
        (tmp_path / "gh.log").unlink()
        script = str(_step("impl-review.yml", REVIEW_STEP)["run"])
        again = repo.run(script, shell, PR_NUM="7", HEAD_SHA=repo.start_sha, GH_HEADS=str(listing), **env)
        assert again.returncode == 0, again.stdout + again.stderr
        assert bool(_calls(repo.gh_calls(), "pr", "comment")) == posted
        assert ("already carries this render-hash comment" in again.stdout) == (not posted)


# --- wiring ----------------------------------------------------------------------------------------


def test_the_review_checks_after_the_download_and_before_the_review():
    names = _names("impl-review.yml")
    step = _step("impl-review.yml", REVIEW_STEP)
    assert names.index("Download plot images from staging") + 1 == names.index(REVIEW_STEP)
    assert names.index(REVIEW_STEP) < names.index("Hide the previous review") < names.index("Run AI Quality Review")
    assert step["continue-on-error"] is True and step["if"] == "steps.gcs.outcome == 'success'"
    # Its `stop` output is what "Stop on the render hash" keys on.
    assert step["id"] == "render_hash"
    # Either wording of a missing object counts as "no hash", as in impl-merge's listing.
    assert "grep -qE 'matched no objects|No URLs matched'" in str(step["run"])
    assert step["env"]["LANGUAGE"] == "${{ steps.lang.outputs.language }}"
    assert '--language "$LANGUAGE"' in str(step["run"])


def test_the_repair_gate_sits_between_claude_and_the_renders():
    names = _names("impl-repair.yml")
    gate = names.index("Check the repair's push")
    assert names[gate - 1] == "Stop when Claude stopped the session"
    assert names[gate + 1] == "Process repaired image"
    checkout = str(_step("impl-repair.yml", "Checkout PR branch")["run"])
    assert checkout.index('git checkout "$BRANCH"') < checkout.index('echo "start_sha=$(git rev-parse HEAD)"')


def test_the_hash_file_never_reaches_production():
    """Review and merge copy `plot-*` objects only, and render.sha256 is not one. Its code hash travels as metadata of
    the pictures (`test_merge_promotion.py`)."""
    promote = str(_step("impl-merge.yml", "Promote GCS images to production")["run"])
    assert 'cp "${STAGING}/plot-*" "${PRODUCTION}/"' in promote
    download = str(_step("impl-review.yml", "Download plot images from staging")["run"])
    assert "/${LIBRARY}/plot-*" in download and "render.sha256" not in download

"""impl-merge's promotion fails loudly instead of passing a stale pair.

PR #12800 (waterfall-basic/muix) merged while "Promote GCS images to
production" passed: the copy from staging failed with its stderr thrown away,
the step printed "No staging files to promote", deleted staging anyway and
announced "Promoted images to production". Production kept the previous
renders under the new code and review.

The step now lists staging first. Missing theme renders fail the step when
the PR changed its implementation, a failed listing or copy fails it with
staging kept, and the notice names the number of files copied. "Report a
failed promotion" then comments the command that fixes the pair. Both scripts
run here under `bash -eo pipefail` against a directory that stands in for the
bucket, with a fake `gsutil`, a fake `gh` and a no-op `sleep` on PATH.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from automation.scripts import render_hash


REPO_ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "impl-merge.yml"
SCRIPTS = REPO_ROOT / "automation" / "scripts"
TOOLS = ("render_hash.py", "regen_gate.py", "impl_header.py")
PROMOTE = "Promote GCS images to production"
REPORT = "Report a failed promotion"
COMPLETE = "Post success to issue"
SPEC, LANG, LIB = "waterfall-basic", "javascript", "muix"
STAGING = f"anyplot-images/staging/{SPEC}/{LANG}/{LIB}"
PRODUCTION = f"anyplot-images/plots/{SPEC}/{LANG}/{LIB}"
IMPL = f"plots/{SPEC}/implementations/{LANG}/{LIB}.tsx"
META = f"plots/{SPEC}/metadata/{LANG}/{LIB}.yaml"
RENDERS = ["plot-light.png", "plot-dark.png", "plot-light_400.webp", "plot-dark.html"]

# A bucket in $FAKE_GCS: `ls` and `cp` expand the glob like gsutil (one `*`
# stays inside one level), `cat` prints an object, `rm -r` removes a prefix. GSUTIL_FAIL_<CMD>=N fails
# the first N calls of that command with a 503 on stderr. Every call is
# recorded, NUL-separated, as one file in $CALLS.
FAKE_GSUTIL = r"""#!/bin/bash
n=$(ls "$CALLS" | wc -l)
printf '%s\0' gsutil "$@" > "$CALLS/$n"
while [ $# -gt 0 ]; do
  case "$1" in
    -m) shift ;;
    -h) shift 2 ;;
    *) break ;;
  esac
done
cmd="$1"; shift
upper=$(echo "$cmd" | tr a-z A-Z)
limit_var="GSUTIL_FAIL_${upper}"
limit="${!limit_var:-0}"
counter="$CALLS/../fail-$cmd"
done_count=$(cat "$counter" 2>/dev/null || echo 0)
if [ "$done_count" -lt "$limit" ]; then
  echo $((done_count + 1)) > "$counter"
  echo "ServiceException: 503 Backend Error" >&2
  exit 1
fi
local_path() { echo "$FAKE_GCS/${1#gs://}"; }
shopt -s nullglob
case "$cmd" in
  ls)
    # shellcheck disable=SC2206
    matches=( $(local_path "$1") )
    files=()
    for m in "${matches[@]}"; do [ -f "$m" ] && files+=("$m"); done
    if [ ${#files[@]} -eq 0 ]; then
      echo "CommandException: One or more URLs matched no objects." >&2
      exit 1
    fi
    for m in "${files[@]}"; do echo "gs://${m#"$FAKE_GCS"/}"; done ;;
  cp)
    # shellcheck disable=SC2206
    matches=( $(local_path "$1") )
    dst=$(local_path "$2")
    if [ ${#matches[@]} -eq 0 ]; then
      echo "CommandException: No URLs matched: $1" >&2
      exit 1
    fi
    mkdir -p "$dst"
    for m in "${matches[@]}"; do [ -f "$m" ] && cp "$m" "$dst/"; done
    echo "Operation completed over ${#matches[@]} objects." >&2 ;;
  cat)
    if [ ! -f "$(local_path "$1")" ]; then
      echo "CommandException: No URLs matched: $1" >&2
      exit 1
    fi
    cat "$(local_path "$1")" ;;
  rm)
    [ "$1" = "-r" ] && shift
    target=$(local_path "$1")
    if [ ! -e "$target" ]; then
      echo "CommandException: 1 files/objects could not be removed." >&2
      exit 1
    fi
    rm -rf "$target" ;;
  *)
    echo "fake gsutil: unexpected command $cmd" >&2
    exit 2 ;;
esac
"""

# `pr view --json files` prints $GH_FILES (fails with GH_FAIL_FILES=1),
# `pr comment` and `issue comment` exit $GH_COMMENT_RC. Every call is recorded
# like gsutil's.
FAKE_GH = r"""#!/bin/bash
n=$(ls "$CALLS" | wc -l)
printf '%s\0' gh "$@" > "$CALLS/$n"
case "$1 $2" in
  "pr view")
    [ "${GH_FAIL_FILES:-0}" = "1" ] && { echo "HTTP 502" >&2; exit 1; }
    printf '%s\n' $GH_FILES ;;
  "pr comment" | "issue comment") exit "${GH_COMMENT_RC:-0}" ;;
esac
exit 0
"""


def _steps() -> list[dict[str, Any]]:
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return list(workflow["jobs"]["merge"]["steps"])


def _step(name: str) -> dict[str, Any]:
    (step,) = [s for s in _steps() if s.get("name") == name]
    return step


def _code(script: str) -> str:
    return "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("#"))


def _git_env(tmp: Path) -> dict[str, str]:
    """No user or system git config (signing, hooks) and no inherited GIT_* state."""
    empty = tmp / "gitconfig"
    empty.touch()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "GH_"))}
    # The ceiling keeps git from finding a repository above the test's own.
    env.update(GIT_CONFIG_GLOBAL=str(empty), GIT_CONFIG_NOSYSTEM="1", GIT_CEILING_DIRECTORIES=str(tmp))
    return env


class Runner:
    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.gcs = tmp / "gcs"
        self.calls_dir = tmp / "calls"
        self.calls_dir.mkdir()
        self.bin = tmp / "bin"
        self.bin.mkdir()
        fakes = {
            "gsutil": FAKE_GSUTIL,
            "gh": FAKE_GH,
            "sleep": '#!/bin/sh\n[ -z "$ON_SLEEP" ] || sh -c "$ON_SLEEP"\n',
            # "Set up Python"'s interpreter: the tools don't parse on an older python3.
            "python3": f'#!/bin/sh\nexec "{sys.executable}" "$@"\n',
        }
        for name, body in fakes.items():
            (self.bin / name).write_text(body, encoding="utf-8")
            (self.bin / name).chmod(0o755)
        self.runner_temp = tmp / "runner-temp"
        self.runner_temp.mkdir()
        self.output = tmp / "github-output"
        self.summary = tmp / "step-summary"
        self.ws = tmp / "workspace"
        self.ws.mkdir()
        self.put(PRODUCTION, {"plot-light.png": "old", "plot-dark.png": "old"})

    def put(self, prefix: str, files: dict[str, str]) -> None:
        for name, text in files.items():
            path = self.gcs / prefix / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def stage(self, names: list[str]) -> None:
        self.put(STAGING, dict.fromkeys(names, "new"))
        self.put(f"{STAGING}/adapt", {"new-smoke.json": "{}"})

    def read(self, prefix: str, name: str) -> str:
        return (self.gcs / prefix / name).read_text(encoding="utf-8")

    def _commit(self, files: dict[str, str]) -> None:
        for name, text in files.items():
            path = self.tmp / "seed" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(self.tmp / "seed")]
        subprocess.run([*git, "add", "-A"], check=True, env=_git_env(self.tmp))
        subprocess.run([*git, "commit", "-q", "-m", "merged"], check=True, env=_git_env(self.tmp))

    def origin_main(self, metadata: str, source: str = "") -> None:
        """A bare origin whose main holds the merged pair and the tools, cloned into the workspace."""
        seed, origin, env = self.tmp / "seed", self.tmp / "origin.git", _git_env(self.tmp)
        subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True, env=env)
        tools = {f"automation/scripts/{name}": (SCRIPTS / name).read_text(encoding="utf-8") for name in TOOLS}
        self._commit({META: metadata, IMPL: source, **tools})
        subprocess.run(["git", "clone", "-q", "--bare", str(seed), str(origin)], check=True, env=env)
        self.ws.rmdir()
        subprocess.run(["git", "clone", "-q", str(origin), str(self.ws)], check=True, env=env)

    def late_merge(self, source: str) -> str:
        """Commit the merged code; returns the command that makes origin show it."""
        self._commit({IMPL: source})
        return f"git -C '{self.tmp / 'seed'}' push -q '{self.tmp / 'origin.git'}' main"

    def run(self, name: str, **env: str) -> subprocess.CompletedProcess[str]:
        script = _step(name)["run"]
        assert "${{" not in script
        values = {
            "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}",
            "CALLS": str(self.calls_dir),
            "FAKE_GCS": str(self.gcs),
            "RUNNER_TEMP": str(self.runner_temp),
            "GITHUB_OUTPUT": str(self.output),
            "GITHUB_STEP_SUMMARY": str(self.summary),
            "GH_TOKEN": "unused",
            "GH_REPO": "o/r",
            "PR_NUM": "12800",
            "SPEC_ID": SPEC,
            "LANGUAGE": LANG,
            "LIBRARY": LIB,
            "EXT": ".tsx",
            "TOOLS_REF": "origin/main",
            "RUN_URL": "https://github.com/o/r/actions/runs/1",
            "GH_FILES": f"{IMPL} {META}",
            **env,
        }
        # As Actions runs a `run:` step (it adds no pipefail; this is stricter).
        return subprocess.run(
            ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
            cwd=self.ws,
            env={**_git_env(self.tmp), **values},
            capture_output=True,
            text=True,
        )

    def calls(self, tool: str, *prefix: str) -> list[list[str]]:
        files = sorted(self.calls_dir.iterdir(), key=lambda p: int(p.name))
        calls = [p.read_bytes().decode().split("\0")[:-1] for p in files]
        wanted = [tool, *prefix]
        return [c[1:] for c in calls if c[: len(wanted)] == wanted]

    def outputs(self) -> dict[str, str]:
        if not self.output.exists():
            return {}
        return dict(line.split("=", 1) for line in self.output.read_text(encoding="utf-8").splitlines())


@pytest.fixture
def runner(tmp_path: Path) -> Runner:
    return Runner(tmp_path)


# --- Promote GCS images to production ---------------------------------------


def test_promotes_the_renders_with_their_count_and_cleans_staging(runner: Runner) -> None:
    runner.stage(RENDERS)
    result = runner.run(PROMOTE)
    assert result.returncode == 0, result.stdout + result.stderr
    assert f"::notice::Promoted images to production: 4 file(s) of {SPEC}/{LANG}/{LIB}" in result.stdout
    for name in RENDERS:
        assert runner.read(PRODUCTION, name) == "new"
    assert not (runner.gcs / PRODUCTION / "adapt").exists()  # the records stay out
    assert not (runner.gcs / STAGING).exists()
    assert runner.outputs() == {}
    assert runner.calls("gh") == []  # complete staging needs no file list


def test_empty_staging_fails_when_the_pr_changed_its_implementation(runner: Runner) -> None:
    result = runner.run(PROMOTE)
    assert result.returncode == 1
    assert "::error::Staging lacks plot-light.png plot-dark.png" in result.stdout
    assert "merged PR #12800 changed its implementation" in result.stdout
    assert "Promoted images to production" not in result.stdout
    assert runner.outputs() == {"failure": "missing"}
    assert runner.read(PRODUCTION, "plot-light.png") == "old"
    assert runner.calls("gsutil", "-m") == []  # neither a copy nor a cleanup ran


def test_empty_staging_passes_a_pr_that_changed_no_implementation(runner: Runner) -> None:
    result = runner.run(PROMOTE, GH_FILES=META)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "::notice::Nothing promoted: staging lacks plot-light.png plot-dark.png" in result.stdout
    assert "Promoted images to production" not in result.stdout
    assert runner.outputs() == {}
    (view,) = runner.calls("gh", "pr", "view")
    assert view == ["pr", "view", "12800", "--repo", "o/r", "--json", "files", "-q", ".files[].path"]


def test_an_unreadable_file_list_counts_as_a_changed_implementation(runner: Runner) -> None:
    result = runner.run(PROMOTE, GH_FAIL_FILES="1")
    assert result.returncode == 1
    assert result.stdout.count("::warning::gh pr view (files) failed") == 3
    assert runner.outputs() == {"failure": "missing"}


def test_half_a_pair_is_not_promoted(runner: Runner) -> None:
    runner.stage(["plot-light.png", "plot-light_400.webp"])
    result = runner.run(PROMOTE)
    assert result.returncode == 1
    assert "::error::Staging lacks plot-dark.png" in result.stdout
    assert "(2 plot-* object(s) staged)" in result.stdout
    assert runner.read(PRODUCTION, "plot-light.png") == "old"
    assert (runner.gcs / STAGING / "plot-light.png").exists()
    assert runner.outputs() == {"failure": "missing"}


def test_a_failed_copy_keeps_staging_for_a_re_dispatch(runner: Runner) -> None:
    runner.stage(RENDERS)
    result = runner.run(PROMOTE, GSUTIL_FAIL_CP="3")
    assert result.returncode == 1
    assert result.stdout.count("::warning::Copying") == 3
    assert "503 Backend Error" in result.stdout  # gsutil's own words reach the log
    assert "Staging is kept: re-dispatch impl-merge.yml -f pr_number=12800" in result.stdout
    assert "Promoted images to production" not in result.stdout
    assert runner.outputs() == {"failure": "transfer"}
    assert (runner.gcs / STAGING / "plot-light.png").exists()
    assert runner.calls("gsutil", "-m", "rm") == []


def test_a_transient_copy_failure_is_retried(runner: Runner) -> None:
    runner.stage(RENDERS)
    result = runner.run(PROMOTE, GSUTIL_FAIL_CP="1")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "::notice::Promoted images to production: 4 file(s)" in result.stdout
    assert len(runner.calls("gsutil", "-m", "-h")) == 2


def test_a_listing_error_is_retried_and_then_reported_as_a_transfer_failure(runner: Runner) -> None:
    runner.stage(RENDERS)
    result = runner.run(PROMOTE, GSUTIL_FAIL_LS="3")
    assert result.returncode == 1
    assert result.stdout.count("::warning::Listing") == 3
    assert runner.outputs() == {"failure": "transfer"}
    assert (runner.gcs / STAGING / "plot-light.png").exists()


def test_a_listing_error_that_clears_promotes_as_usual(runner: Runner) -> None:
    runner.stage(RENDERS)
    result = runner.run(PROMOTE, GSUTIL_FAIL_LS="1")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "::notice::Promoted images to production: 4 file(s)" in result.stdout


def test_a_failed_cleanup_only_warns(runner: Runner) -> None:
    runner.stage(RENDERS)
    result = runner.run(PROMOTE, GSUTIL_FAIL_RM="1")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "::warning::Could not remove" in result.stdout
    assert "::notice::Promoted images to production: 4 file(s)" in result.stdout


# --- the fingerprint on the promoted pictures ----------------------------------

SOURCE = "// anyplot.ai\n// Quality: 87/100\n\nconst x = 1;\n"


def _stage_hash(runner: Runner, text: str | None = None) -> str:
    """Stage render.sha256 as the generate and repair runs write it; returns its code hash."""
    if text is None:
        source, out = runner.tmp / "muix.tsx", runner.tmp / "render.sha256"
        source.write_text(SOURCE, encoding="utf-8")
        assert render_hash.main(["write", "--source", str(source), "--language", LANG, "--out", str(out)]) == 0
        text = out.read_text(encoding="utf-8")
    runner.put(STAGING, {"render.sha256": text})
    return render_hash.code_hash(SOURCE.encode(), LANG)


def _headers(runner: Runner) -> list[list[str]]:
    """The headers of each copy into production."""
    copies = [call for call in runner.calls("gsutil", "-m") if "cp" in call]
    return [[call[i + 1] for i, arg in enumerate(call) if arg == "-h"] for call in copies]


CACHE = "Cache-Control:public, max-age=604800"


def test_the_pictures_carry_the_hash_of_the_code_they_were_made_from(runner: Runner) -> None:
    """Main's file has the score that the review wrote into its header after the render: still the same code."""
    runner.origin_main("library: muix\n", SOURCE.replace("87/100", "91/100"))
    runner.stage(RENDERS)
    code = _stage_hash(runner)
    result = runner.run(PROMOTE)
    assert result.returncode == 0, result.stdout + result.stderr
    assert _headers(runner) == [[CACHE, f"{render_hash.FINGERPRINT_HEADER}:{code}"]]
    assert f"4 file(s) of {SPEC}/{LANG}/{LIB}, code {code[:12]}" in result.stdout
    assert "::warning::" not in result.stdout
    assert not (runner.gcs / PRODUCTION / "render.sha256").exists()  # the file itself stays out


@pytest.mark.parametrize(
    "text",
    [
        None,
        "",
        f"{'a' * 64}  muix.tsx\n",
        f"{'a' * 64}  muix.tsx\nnot-a-hash  code\n",
        f"{'a' * 64}  muix.tsx\n{'b' * 63}  code\n",
    ],
    ids=["no file", "empty", "the render hash alone", "no hash", "a hash too short"],
)
def test_without_a_code_hash_the_pictures_go_live_unmarked(runner: Runner, text: str | None) -> None:
    runner.stage(RENDERS)
    if text is not None:
        _stage_hash(runner, text)
    result = runner.run(PROMOTE)
    assert result.returncode == 0, result.stdout + result.stderr
    assert _headers(runner) == [[CACHE]]
    assert "go live without a fingerprint" in result.stdout
    assert runner.read(PRODUCTION, "plot-light.png") == "new"


def test_a_hash_that_reads_on_the_second_try_still_marks_the_pictures(runner: Runner) -> None:
    runner.stage(RENDERS)
    code = _stage_hash(runner)
    result = runner.run(PROMOTE, GSUTIL_FAIL_CAT="1")
    assert result.returncode == 0, result.stdout + result.stderr
    assert _headers(runner) == [[CACHE, f"{render_hash.FINGERPRINT_HEADER}:{code}"]]


def test_a_hash_that_cannot_be_read_costs_only_the_mark(runner: Runner) -> None:
    runner.stage(RENDERS)
    _stage_hash(runner)
    result = runner.run(PROMOTE, GSUTIL_FAIL_CAT="3")
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.count("render.sha256 failed (attempt") == 3
    assert _headers(runner) == [[CACHE]]
    assert runner.outputs() == {}


def test_a_repeated_copy_carries_the_mark_again(runner: Runner) -> None:
    runner.stage(RENDERS)
    code = _stage_hash(runner)
    assert runner.run(PROMOTE, GSUTIL_FAIL_CP="1").returncode == 0
    assert _headers(runner) == [[CACHE, f"{render_hash.FINGERPRINT_HEADER}:{code}"]] * 2


# --- only main's code goes live -------------------------------------------------


def test_the_renders_of_another_run_are_not_promoted(runner: Runner) -> None:
    """A re-dispatch for a merged PR finds what a later run of the pair staged, even one the gate refused."""
    runner.origin_main("library: muix\n", SOURCE.replace("x = 1", "x = 2"))
    runner.stage(RENDERS)
    _stage_hash(runner)
    result = runner.run(PROMOTE)
    assert result.returncode == 1
    assert "made from other code" in result.stdout and "Nothing was promoted or deleted" in result.stdout
    assert "Promoted images to production" not in result.stdout
    assert runner.outputs() == {"failure": "stale"}
    assert runner.read(PRODUCTION, "plot-light.png") == "old"
    assert runner.read(STAGING, "plot-light.png") == "new"  # the other run may still need them
    assert runner.calls("gsutil", "-m") == []


def test_a_main_that_shows_the_merge_a_moment_late_does_not_stop_the_promotion(runner: Runner) -> None:
    runner.origin_main("library: muix\n", SOURCE.replace("x = 1", "x = 0"))
    runner.stage(RENDERS)
    code = _stage_hash(runner)
    result = runner.run(PROMOTE, ON_SLEEP=runner.late_merge(SOURCE))
    assert result.returncode == 0, result.stdout + result.stderr
    assert _headers(runner) == [[CACHE, f"{render_hash.FINGERPRINT_HEADER}:{code}"]]


def test_an_old_look_at_main_does_not_decide_when_the_later_ones_fail(runner: Runner) -> None:
    """The first look can come before main shows the merge, so it may not stand in for a look that failed."""
    runner.origin_main("library: muix\n", SOURCE.replace("x = 1", "x = 0"))
    runner.stage(RENDERS)
    _stage_hash(runner)
    result = runner.run(PROMOTE, ON_SLEEP=f"rm -rf '{runner.tmp / 'origin.git'}'")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "promoting them as they are" in result.stdout


def test_a_comparison_that_cannot_run_does_not_stop_the_promotion(runner: Runner) -> None:
    runner.stage(RENDERS)
    code = _stage_hash(runner)
    result = runner.run(PROMOTE)  # no git checkout at all
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.count("Hashing main's code of") == 3
    assert "promoting them as they are" in result.stdout
    assert _headers(runner) == [[CACHE, f"{render_hash.FINGERPRINT_HEADER}:{code}"]]


def test_the_comparison_runs_the_workflows_own_tools_on_the_repositorys_python() -> None:
    steps = {step.get("name"): step for step in _steps()}
    names = list(steps)
    assert names.index("Set up Python") < names.index(PROMOTE)
    assert steps["Set up Python"]["with"] == {"python-version-file": ".python-version"}
    assert steps["Set up Python"]["continue-on-error"] is True
    env = steps[PROMOTE]["env"]
    assert env["TOOLS_REF"] == "${{ github.event_name == 'pull_request' && 'origin/main' || github.sha }}"
    assert env["EXT"] == "${{ steps.extract.outputs.ext }}"


def test_the_step_swallows_no_gsutil_error() -> None:
    code = _code(_step(PROMOTE)["run"])
    assert "/dev/null" not in code
    assert "|| true" not in code
    assert "|| echo" not in code
    assert "acl ch" not in code  # uniform bucket-level access: IAM makes the objects public


# --- Report a failed promotion -----------------------------------------------


def test_missing_renders_get_an_adopt_from_main_command_with_the_author(runner: Runner) -> None:
    runner.origin_main("library: muix\ngenerated_by: claude-opus-5-5\nquality_score: 87\n")
    result = runner.run(REPORT, FAILURE="missing")
    assert result.returncode == 0, result.stdout + result.stderr
    command = (
        f"gh workflow run impl-generate.yml -f specification_id={SPEC} -f library={LIB}"
        " -f source_ref=main -f source_model=claude-opus-5-5"
    )
    (comment,) = runner.calls("gh", "pr", "comment")
    assert comment[:5] == ["pr", "comment", "12800", "--repo", "o/r"]
    body = comment[6]
    opening = f"**Promotion failed:** staging lacked this PR's renders of `{SPEC}/{LANG}/{LIB}`"
    assert body.startswith(opening)
    assert "(both theme PNGs are needed)" in body
    assert f"```bash\n{command}\n```" in body
    assert "(https://github.com/o/r/actions/runs/1)" in body
    assert command in runner.summary.read_text(encoding="utf-8")
    assert f"::error::Promotion of {SPEC}/{LANG}/{LIB} failed (missing); to fix it: {command}" in result.stdout


@pytest.mark.parametrize("author", ["'adopted:gemini/muix-9'", ".hidden-model", "a" * 41])
def test_an_author_impl_generate_would_refuse_is_left_out(runner: Runner, author: str) -> None:
    runner.origin_main(f"library: muix\ngenerated_by: {author}\n")
    result = runner.run(REPORT, FAILURE="missing")
    assert result.returncode == 0, result.stdout + result.stderr
    body = runner.calls("gh", "pr", "comment")[0][6]
    assert f"-f library={LIB} -f source_ref=main\n" in body
    assert "source_model" not in body


def test_without_the_merged_metadata_the_command_has_no_author(runner: Runner) -> None:
    result = runner.run(REPORT, FAILURE="missing")  # no git checkout at all
    assert result.returncode == 0, result.stdout + result.stderr
    body = runner.calls("gh", "pr", "comment")[0][6]
    assert "-f source_ref=main\n" in body


@pytest.mark.parametrize(("language", "library"), [("r", "ggplot2"), ("julia", "makie")])
def test_r_and_julia_get_a_forced_regeneration(runner: Runner, language: str, library: str) -> None:
    result = runner.run(REPORT, FAILURE="missing", LANGUAGE=language, LIBRARY=library)
    assert result.returncode == 0, result.stdout + result.stderr
    body = runner.calls("gh", "pr", "comment")[0][6]
    command = f"gh workflow run impl-generate.yml -f specification_id={SPEC} -f library={library} -f regen_gate=false"
    assert command in body
    assert "source_ref" not in body
    assert "Adopt mode renders Python and JavaScript only, so this is a forced regeneration" in body


def test_stale_renders_send_the_reader_to_the_other_run_first(runner: Runner) -> None:
    result = runner.run(REPORT, FAILURE="stale")
    assert result.returncode == 0, result.stdout + result.stderr
    body = runner.calls("gh", "pr", "comment")[0][6]
    assert "made from other code than the code on main" in body
    assert "or the code was changed by hand after the render" in body
    assert "If another run's pull request is still open, let it finish." in body
    assert "-f source_ref=main\n" in body
    assert "staging lacked" not in body and "impl-merge.yml -f" not in body


def test_a_failed_transfer_gets_a_merge_re_dispatch(runner: Runner) -> None:
    result = runner.run(REPORT, FAILURE="transfer")
    assert result.returncode == 0, result.stdout + result.stderr
    body = runner.calls("gh", "pr", "comment")[0][6]
    assert "Staging is kept, and a re-dispatch promotes it:" in body
    assert "```bash\ngh workflow run impl-merge.yml -f pr_number=12800\n```" in body
    assert "impl-generate" not in body


def test_a_lost_comment_leaves_the_command_in_the_summary(runner: Runner) -> None:
    result = runner.run(REPORT, FAILURE="transfer", GH_COMMENT_RC="1")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "::warning::Could not comment on PR #12800" in result.stdout
    assert "gh workflow run impl-merge.yml -f pr_number=12800" in runner.summary.read_text(encoding="utf-8")


# --- Post success to issue ----------------------------------------------------


def test_the_complete_comment_names_the_pr_the_scores_and_the_run(runner: Runner) -> None:
    result = runner.run(COMPLETE, ISSUE="4557", QUALITY_SCORE="85", PREV_QUALITY="91")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "::warning::" not in result.stdout
    (comment,) = runner.calls("gh", "issue", "comment")
    assert comment[:4] == ["issue", "comment", "4557", "--body"]
    assert "**PR:** #12800" in comment[4]
    assert "**Regen:** previous 91 → 85 (stored scores)" in comment[4]
    assert "[impl-merge](https://github.com/o/r/actions/runs/1)" in comment[4]


def test_a_lost_complete_comment_only_warns(runner: Runner) -> None:
    # A red step here would skip the issue close and the sync of a pair that is
    # merged and promoted.
    result = runner.run(COMPLETE, ISSUE="4557", QUALITY_SCORE="85", PREV_QUALITY="", GH_COMMENT_RC="1")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "::warning::Could not comment on issue #4557; PR #12800 is merged" in result.stdout


# --- Wiring --------------------------------------------------------------------


def test_the_report_follows_the_promotion_and_the_bookkeeping_waits_for_success() -> None:
    names = [s.get("name") for s in _steps()]
    promote = names.index(PROMOTE)
    assert names[promote + 1] == REPORT
    assert _step(PROMOTE)["id"] == "promote"
    assert _step(REPORT)["if"] == "failure() && steps.promote.outputs.failure != ''"
    # A failed promotion skips the "done" label, the "Complete" comment with its
    # preview links, the issue close, the sync dispatch and the follow-up
    # dispatch. Only the follow-up steps run whatever the bookkeeping did, and
    # only after a promotion that succeeded.
    for step in _steps()[promote + 2 :]:
        condition = step.get("if", "")
        # Both run after a failed step too, so both need the promotion's success.
        if "always()" in condition or "cancelled()" in condition:
            assert "steps.promote.outcome == 'success'" in condition, step["name"]
        assert "failure()" not in condition, step["name"]

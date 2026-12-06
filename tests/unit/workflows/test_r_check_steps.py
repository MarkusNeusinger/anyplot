"""impl-generate's R checks: "Prepare the R checks" and "Adaptability smoke run (R, record-only)".

Both steps run here for real, under `bash -e` (the Actions default) and `bash -eo pipefail`, against a
scratch origin whose workflow ref holds stub R check modules, a stub grammar fetcher and a stub `uv` on
the PATH, so nothing is downloaded and no R runs. The implementation branch carries a different stub
(the generator could have written it); the steps must never run that one.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml


REPO_ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "impl-generate.yml"
PROMPT = REPO_ROOT / "prompts" / "workflow-prompts" / "impl-generate-claude.md"
PREPARE = "Prepare the R checks"
SMOKE_R = "Adaptability smoke run (R, record-only)"
SMOKE_PY = "Adaptability smoke run (record-only)"
SPEC, LIB = "line-basic", "ggplot2"
IMPL = f"plots/{SPEC}/implementations/r/{LIB}.R"
SPEC_FILE = f"plots/{SPEC}/specification.md"
SHELLS = [["bash", "-e", "-c"], ["bash", "-eo", "pipefail", "-c"]]

STUB_MODULE = '''"""Stub R check module: logs its call, writes --out and the pair renders, exits with STUB_EXIT."""
import json
import os
import pathlib
import sys

args = sys.argv[1:]
call = {
    "args": args,
    "module": __file__,
    "pythonpath": os.environ.get("PYTHONPATH"),
    "grammars": os.environ.get("TREE_SITTER_LANGUAGE_PACK_LIBS_DIR"),
    "oidc": [os.environ.get(k) for k in ("ACTIONS_ID_TOKEN_REQUEST_URL", "ACTIONS_ID_TOKEN_REQUEST_TOKEN")],
}
if "--prev" in args:
    call["prev_text"] = pathlib.Path(args[args.index("--prev") + 1]).read_text()
with open(os.environ["STUB_LOG"], "a") as handle:
    handle.write(json.dumps(call) + "\\n")
if "--out" in args:
    pathlib.Path(args[args.index("--out") + 1]).write_text(json.dumps({"stub": args[0]}))
if args and args[0] == "pair":
    root = pathlib.Path(args[args.index("--out-dir") + 1])
    for side in ("new", "prev"):
        (root / side).mkdir(parents=True, exist_ok=True)
        (root / side / "plot-light.png").write_bytes(b"png")
sys.exit(int(os.environ.get("STUB_EXIT", "0")))
'''
BRANCH_MODULE = """import os, sys
open(os.environ["STUB_LOG"], "a").write('{"args": ["BRANCH-TREE"]}\\n')
sys.exit(0)
"""
STUB_GRAMMARS = """import os, pathlib
target = pathlib.Path(os.environ["XDG_CACHE_HOME"]) / "anyplot" / "tree-sitter-grammars-9.9.9"
target.mkdir(parents=True)
(target / "libtree_sitter_r.so").write_bytes(b"so")
"""
# uv sync with UV_PROJECT_ENVIRONMENT: a venv whose python is this interpreter.
FAKE_UV = f"""#!/bin/sh
printf '%s\\n' "$*" >> "$UV_LOG"
[ -n "$UV_FAIL" ] && exit 1
mkdir -p "$UV_PROJECT_ENVIRONMENT/bin"
printf '#!/bin/sh\\nexec "{sys.executable}" "$@"\\n' > "$UV_PROJECT_ENVIRONMENT/bin/python"
chmod +x "$UV_PROJECT_ENVIRONMENT/bin/python"
"""
# As in the repository, agents/ and agents/anyplot/ are regular packages, so without `-P` the workspace's own
# agents/ (the session's) would win the import over the bare tree's.
REF_FILES = {
    "agents/__init__.py": "",
    "agents/anyplot/__init__.py": "",
    "agents/anyplot/code/__init__.py": "",
    "agents/anyplot/code/profiles/__init__.py": "",
    "agents/anyplot/code/profiles/r/__init__.py": "",
    "agents/anyplot/code/profiles/r/form.py": STUB_MODULE,
    "agents/anyplot/code/profiles/r/smoke.py": STUB_MODULE,
    "agents/anyplot/data/__init__.py": "",
    "agents/anyplot/schemas.py": "",
    "agents/anyplot/language.py": "",
    "core/__init__.py": "",
    "tools/__init__.py": "",
    "tools/tree_sitter_grammars.py": STUB_GRAMMARS,
    "pyproject.toml": "[project]\nname = 'ref'\n",
    "uv.lock": (
        'version = 1\n\n[[package]]\nname = "tree-sitter"\nversion = "0.26.1"\n\n'
        '[[package]]\nname = "tree-sitter-language-pack"\nversion = "1.25.0"\n'
    ),
    SPEC_FILE: "# spec\n",
}


def _steps() -> list[dict[str, Any]]:
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return [step for job in workflow["jobs"].values() for step in job.get("steps", [])]


def _step(name: str) -> dict[str, Any]:
    (step,) = [step for step in _steps() if step.get("name") == name]
    return step


def _names() -> list[str]:
    return [str(step.get("name")) for step in _steps()]


def _env(**extra: str) -> dict[str, str]:
    """No user git config and no inherited GIT_* or PYTHONPATH state."""
    env = {key: value for key, value in os.environ.items() if not key.startswith(("GIT_", "PYTHONPATH"))}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, **extra)
    return env


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
        capture_output=True,
        text=True,
        env=_env(),
        check=True,
    )
    return result.stdout.strip()


def _write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")


class Job:
    """A workspace on the implementation branch over an origin/main, and the scratch paths the steps use."""

    def __init__(self, tmp: Path, *, regeneration: bool) -> None:
        self.tmp = tmp
        seed = tmp / "seed"
        seed.mkdir()
        _git(seed, "init", "-q", "-b", "main")
        _write(seed, {**REF_FILES, **({IMPL: "PREDECESSOR\n"} if regeneration else {})})
        _git(seed, "add", "-A")
        _git(seed, "commit", "-q", "-m", "main")
        self.sha = _git(seed, "rev-parse", "HEAD")
        origin = tmp / "origin.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(seed), str(origin)], check=True, env=_env())
        self.ws = tmp / "ws"
        subprocess.run(["git", "clone", "-q", str(origin), str(self.ws)], check=True, env=_env())
        _git(self.ws, "checkout", "-q", "-b", f"implementation/{SPEC}/{LIB}")
        _write(
            self.ws,
            {
                IMPL: "GENERATED\n",
                "agents/anyplot/code/profiles/r/smoke.py": BRANCH_MODULE,
                "agents/anyplot/code/profiles/r/form.py": BRANCH_MODULE,
            },
        )
        _git(self.ws, "add", "-A")
        _git(self.ws, "commit", "-q", "-m", "feat: implement")
        self.rc = tmp / "anyplot-r-checks"
        self.runner_temp = tmp / "runner"
        self.runner_temp.mkdir()
        self.bin = tmp / "bin"
        self.bin.mkdir()
        (self.bin / "uv").write_text(FAKE_UV, encoding="utf-8")
        (self.bin / "uv").chmod(0o755)
        self.log = tmp / "stub.jsonl"
        self.uv_log = tmp / "uv.log"
        self.selfcheck = tmp / "anyplot-selfcheck.jsonl"

    @property
    def out(self) -> Path:
        return self.runner_temp / "adapt"

    def calls(self) -> list[dict[str, Any]]:
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def run(self, name: str, shell: list[str], *, sha: str | None = None, **extra: str):
        script = str(_step(name)["run"])
        assert "${{" not in script
        script = script.replace("/tmp/anyplot-selfcheck.jsonl", str(self.selfcheck))
        return subprocess.run(
            [*shell, script],
            cwd=self.ws,
            env=_env(
                PATH=f"{self.bin}:{os.environ['PATH']}",
                RC=str(self.rc),
                RUNNER_TEMP=str(self.runner_temp),
                GITHUB_SHA=sha or self.sha,
                SPEC_ID=SPEC,
                LIBRARY=LIB,
                STUB_LOG=str(self.log),
                UV_LOG=str(self.uv_log),
                ACTIONS_ID_TOKEN_REQUEST_URL="https://token.example",
                ACTIONS_ID_TOKEN_REQUEST_TOKEN="t",
                **extra,
            ),
            capture_output=True,
            text=True,
        )

    def prepare(self, shell: list[str]) -> None:
        result = self.run(PREPARE, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert (self.rc / "r-check").is_file(), result.stdout


@pytest.fixture(params=SHELLS, ids=["bash-e", "pipefail"])
def shell(request: pytest.FixtureRequest) -> list[str]:
    return list(request.param)


class TestPrepare:
    def test_it_builds_the_venv_from_the_lock_the_grammars_and_the_launcher(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=False)
        job.prepare(shell)
        assert job.uv_log.read_text(encoding="utf-8").splitlines() == [
            f"sync --frozen --no-install-project --only-group r-checks --project {job.rc}/project --quiet"
        ]
        # The project copy is the workflow ref's, never the branch's.
        assert (job.rc / "project" / "pyproject.toml").read_text(encoding="utf-8") == REF_FILES["pyproject.toml"]
        assert (job.rc / "project" / "uv.lock").read_text(encoding="utf-8") == REF_FILES["uv.lock"]
        assert (job.rc / "tree" / "agents" / "__init__.py").read_text(encoding="utf-8") == ""
        grammars = job.rc / "cache" / "anyplot" / "tree-sitter-grammars-9.9.9"
        assert (grammars / "libtree_sitter_r.so").is_file()

        for kind in ("form", "smoke"):
            launched = subprocess.run(
                [str(job.rc / "r-check"), kind, "check", IMPL], cwd=job.ws, env=_env(STUB_LOG=str(job.log))
            )
            assert launched.returncode == 0
        form, smoke = job.calls()
        assert form["module"] == f"{job.rc}/tree/agents/anyplot/code/profiles/r/form.py"
        assert smoke["module"] == f"{job.rc}/tree/agents/anyplot/code/profiles/r/smoke.py"  # never the branch's
        assert form["args"] == ["check", IMPL]
        assert form["pythonpath"] == f"{job.rc}/tree"
        assert form["grammars"] == str(grammars)
        refused = subprocess.run([str(job.rc / "r-check"), "julia"], capture_output=True, text=True, env=_env())
        assert refused.returncode == 2 and "usage: r-check form|smoke" in refused.stderr

    def test_without_the_workflow_ref_nothing_is_left(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=False)
        result = job.run(PREPARE, shell, sha="0" * 40)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::the R checks could not copy their tree" in result.stdout
        assert not job.rc.exists()

    def test_a_failed_install_leaves_no_launcher(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=False)
        result = job.run(PREPARE, shell, UV_FAIL="1")
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::the R checks' venv or grammars are not ready" in result.stdout
        assert not job.rc.exists()


class TestSmokeRun:
    def test_a_regeneration_runs_new_pair_and_predecessor_from_a_fresh_tree(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=True)
        job.prepare(shell)
        # The session could have changed the prepared tree: the step never runs it.
        (job.rc / "tree" / "agents" / "anyplot" / "code" / "profiles" / "r" / "smoke.py").write_text(
            BRANCH_MODULE, encoding="utf-8"
        )
        job.selfcheck.write_text('{"attempt": 1}\n', encoding="utf-8")
        result = job.run(SMOKE_R, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        calls = job.calls()
        assert [call["args"][0] for call in calls] == ["run", "pair", "run"]
        tools = str(job.runner_temp / "r-smoke-tools")
        assert all(call["pythonpath"] == tools for call in calls)
        assert all(call["module"] == f"{tools}/agents/anyplot/code/profiles/r/smoke.py" for call in calls)
        assert all(call["grammars"] == f"{job.rc}/cache/anyplot/tree-sitter-grammars-9.9.9" for call in calls)
        assert all(call["oidc"] == [None, None] for call in calls)  # model-written code mints no token
        out = str(job.out)
        new, pair, prev = (call["args"] for call in calls)
        assert new == [
            "run",
            IMPL,
            "--spec",
            SPEC_FILE,
            "--spec-id",
            SPEC,
            "--library",
            LIB,
            "--out",
            f"{out}/new-smoke.json",
        ]
        assert pair == [
            "pair", "--new", IMPL, "--prev", f"{out}/prev-src/{LIB}.R", "--library", LIB,
            "--out-dir", out, "--out", f"{out}/pair.json",
        ]  # fmt: skip
        assert calls[1]["prev_text"] == "PREDECESSOR\n"  # origin/main's file, not the generated one
        assert prev == [
            "run", f"{out}/prev-src/{LIB}.R", "--spec", SPEC_FILE, "--spec-id", SPEC, "--library", LIB,
            "--skip-if-static-fails", "--out", f"{out}/prev-smoke.json",
        ]  # fmt: skip
        staged = sorted(str(path.relative_to(job.out)) for path in job.out.rglob("*") if path.is_file())
        assert staged == [
            "new-smoke.json",
            "new/plot-light.png",
            "pair.json",
            "prev-smoke.json",
            "prev/plot-light.png",
            "selfcheck.jsonl",
        ]
        assert "::notice::adapt_smoke_r spec=line-basic lib=ggplot2 staged=" in result.stdout

    def test_a_first_generation_runs_only_the_new_source(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=False)
        job.prepare(shell)
        result = job.run(SMOKE_R, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert [call["args"][0] for call in job.calls()] == ["run"]
        assert sorted(path.name for path in job.out.iterdir()) == ["new-smoke.json"]

    @pytest.mark.parametrize("stub_exit", ["1", "2"])
    def test_a_failing_or_erroring_run_never_fails_the_step(self, tmp_path, shell, stub_exit):
        job = Job(tmp_path, regeneration=True)
        job.prepare(shell)
        result = job.run(SMOKE_R, shell, STUB_EXIT=stub_exit)
        assert result.returncode == 0, result.stdout + result.stderr
        assert len(job.calls()) == 3
        assert not (job.out / "prev-src").exists()

    def test_without_the_prepared_venv_nothing_runs(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=True)
        result = job.run(SMOKE_R, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::adapt_smoke_r has no prepared venv" in result.stdout
        assert job.calls() == [] and not job.out.exists()

    def test_without_the_workflow_ref_nothing_runs(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=True)
        job.prepare(shell)
        result = job.run(SMOKE_R, shell, sha="0" * 40)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::adapt_smoke_r could not copy the R smoke run" in result.stdout
        assert job.calls() == [] and not job.out.exists()


REVIEW_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "impl-review.yml"
PREPARE_REVIEW = "Prepare the R form check"
# `python3 -I -m venv DIR` makes a venv whose python logs `-m pip` calls (PIP_FAIL makes them fail) and runs this
# interpreter for anything else; every other `python3` call is this interpreter.
FAKE_PYTHON3 = f"""#!/bin/sh
if [ "$2" = "-m" ] && [ "$3" = "venv" ]; then
  [ -n "$VENV_FAIL" ] && exit 1
  mkdir -p "$4/bin"
  cat > "$4/bin/python" <<'VENV'
#!/bin/sh
case " $* " in
  *" -m pip "*) printf '%s\\n' "$*" >> "$PIP_LOG"; [ -n "$PIP_FAIL" ] && exit 1; exit 0 ;;
esac
exec "{sys.executable}" "$@"
VENV
  chmod +x "$4/bin/python"
  exit 0
fi
exec "{sys.executable}" "$@"
"""


class TestReviewPrepare:
    """impl-review's "Prepare the R form check", run for real with a stub venv, pip and grammar fetcher."""

    @staticmethod
    def run(job: Job, shell: list[str], *, sha: str | None = None, **extra: str):
        workflow = yaml.safe_load(REVIEW_WORKFLOW.read_text(encoding="utf-8"))
        (step,) = [s for j in workflow["jobs"].values() for s in j.get("steps", []) if s.get("name") == PREPARE_REVIEW]
        script = str(step["run"])
        assert "${{" not in script
        (job.bin / "python3").write_text(FAKE_PYTHON3, encoding="utf-8")
        (job.bin / "python3").chmod(0o755)
        return subprocess.run(
            [*shell, script],
            cwd=job.ws,
            env=_env(
                PATH=f"{job.bin}:{os.environ['PATH']}",
                RUNNER_TEMP=str(job.runner_temp),
                GITHUB_SHA=sha or job.sha,
                PIP_LOG=str(job.tmp / "pip.log"),
                **extra,
            ),
            capture_output=True,
            text=True,
        )

    def test_it_builds_the_tree_installs_the_two_locked_pins_and_fetches_the_grammars(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=True)
        result = self.run(job, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        form = job.runner_temp / "r-form"
        for rel in ("core/__init__.py", "agents/anyplot/code/profiles/r/form.py", "tools/tree_sitter_grammars.py"):
            assert (form / "tree" / rel).is_file(), rel
        # The workflow ref's form.py, never the branch's; and empty package files, so no agent runtime loads.
        assert (form / "tree" / "agents/anyplot/code/profiles/r/form.py").read_text(encoding="utf-8") == STUB_MODULE
        for rel in ("agents/__init__.py", "agents/anyplot/__init__.py"):
            assert (form / "tree" / rel).read_text(encoding="utf-8") == ""
        (pip,) = (job.tmp / "pip.log").read_text(encoding="utf-8").splitlines()
        assert pip.endswith(
            "-I -m pip install --isolated --only-binary :all: --quiet --disable-pip-version-check "
            "tree-sitter==0.26.1 tree-sitter-language-pack==1.25.0"
        )
        assert (form / "cache" / "anyplot" / "tree-sitter-grammars-9.9.9" / "libtree_sitter_r.so").is_file()

    @pytest.mark.parametrize(
        ("extra", "warning"),
        [
            ({"PIP_FAIL": "1"}, "the R form check's interpreter or grammars are not ready"),
            ({"VENV_FAIL": "1"}, "the R form check's interpreter or grammars are not ready"),
            ({"sha": "0" * 40}, "the R form check could not copy its tree or pins"),
        ],
        ids=["pip", "venv", "no-ref"],
    )
    def test_a_failure_leaves_no_interpreter(self, tmp_path, shell, extra, warning):
        job = Job(tmp_path, regeneration=True)
        result = self.run(job, shell, **extra)
        assert result.returncode == 0, result.stdout + result.stderr
        assert f"::warning::{warning}" in result.stdout
        assert not (job.runner_temp / "r-form").exists()


class TestWiring:
    def test_r_gets_readr_and_the_checks_before_the_session(self):
        names = _names()
        setup = _step("Setup R + ggplot2")
        assert setup["with"] == {"readr": "true"}
        prepare = _step(PREPARE)
        assert prepare["if"] == "steps.inputs.outputs.language == 'r'"
        assert prepare["continue-on-error"] is True and prepare["timeout-minutes"] == 5
        assert prepare["env"] == {"RC": "/tmp/anyplot-r-checks"}
        session = names.index("Run Claude Code to generate implementation")
        assert names.index("Setup R + ggplot2") < names.index(PREPARE) < session
        # The readiness copy stays the last step before the session.
        assert names[session - 1] == "Prepare the readiness self-check"

    def test_the_smoke_run_is_r_only_record_only_and_follows_pythons(self):
        step = _step(SMOKE_R)
        assert step["id"] == "adapt_smoke_r"
        assert step["if"] == "steps.inputs.outputs.language == 'r'"
        assert step["continue-on-error"] is True and step["timeout-minutes"] == 20
        assert step["env"]["RC"] == _step(PREPARE)["env"]["RC"]
        assert "exit 1" not in str(step["run"])
        names = _names()
        assert names.index(SMOKE_R) == names.index(SMOKE_PY) + 1
        assert names.index(SMOKE_R) < names.index("Upload to GCS Staging")

    def test_the_prompt_names_the_launcher_the_step_writes(self):
        launcher = f"{_step(PREPARE)['env']['RC']}/r-check"
        prompt = PROMPT.read_text(encoding="utf-8")
        assert f"{launcher} smoke selfcheck plots/{{SPEC_ID}}/implementations/r/{{LIBRARY}}.R" in prompt
        assert f"{launcher} form check plots/{{SPEC_ID}}/implementations/r/{{LIBRARY}}.R" in prompt

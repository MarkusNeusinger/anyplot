"""The Julia checks: impl-generate's "Prepare the Julia checks" and "Adaptability smoke run (Julia, record-only)",
and impl-review's "Prepare the Julia form check".

All three run here for real, under `bash -e` (the Actions default) and `bash -eo pipefail`, against a scratch origin
whose workflow ref holds stub Julia check modules, a stub grammar fetcher, `Project.toml` and `Manifest.toml`, with a
stub `uv` (and, for the review step, a stub `python3`) on the PATH, so nothing is downloaded and no Julia runs, as in
`test_r_check_steps.py`. The implementation branch carries different stubs and a different Julia project (the
generator could have written them); the steps must never run or resolve those.

The Julia smoke run's default Julia project is the root of the tree it runs from (`DEFAULT_PROJECT`, the
`REPO_ROOT` of `agents/anyplot/code/profiles/julia/form.py`), so the stub logs the `Project.toml` and
`Manifest.toml` it finds there: that pins both the prepared tree and the smoke step's fresh tree to the workflow
ref's Julia project.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from tests.unit.workflows.test_r_check_steps import (
    BRANCH_MODULE,
    FAKE_PYTHON3,
    FAKE_UV,
    PROMPT,
    REPO_ROOT,
    SHELLS,
    _env,
    _git,
    _names,
    _step,
    _write,
)


PREPARE = "Prepare the Julia checks"
SMOKE_JULIA = "Adaptability smoke run (Julia, record-only)"
SMOKE_R = "Adaptability smoke run (R, record-only)"
PREPARE_R = "Prepare the R checks"
SESSION = "Run Claude Code to generate implementation"
REVIEW_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "impl-review.yml"
PREPARE_REVIEW = "Prepare the Julia form check"
SPEC, LIB = "line-basic", "makie"
IMPL = f"plots/{SPEC}/implementations/julia/{LIB}.jl"
SPEC_FILE = f"plots/{SPEC}/specification.md"
JULIA_PROJECT = ("Project.toml", "Manifest.toml")

STUB_MODULE = '''"""Stub Julia check module: logs its call and the Julia project at the tree's root, writes --out and the
pair renders, exits with STUB_EXIT."""
import json
import os
import pathlib
import sys

args = sys.argv[1:]
root = pathlib.Path(__file__).resolve().parents[5]  # the real modules' REPO_ROOT, the default Julia project
call = {
    "args": args,
    "module": __file__,
    "pythonpath": os.environ.get("PYTHONPATH"),
    "grammars": os.environ.get("TREE_SITTER_LANGUAGE_PACK_LIBS_DIR"),
    "oidc": [os.environ.get(k) for k in ("ACTIONS_ID_TOKEN_REQUEST_URL", "ACTIONS_ID_TOKEN_REQUEST_TOKEN")],
    "project": {
        name: (root / name).read_text() if (root / name).is_file() else None
        for name in ("Project.toml", "Manifest.toml")
    },
}
if "--prev" in args:
    call["prev_text"] = pathlib.Path(args[args.index("--prev") + 1]).read_text()
with open(os.environ["STUB_LOG"], "a") as handle:
    handle.write(json.dumps(call) + "\\n")
if "--out" in args:
    pathlib.Path(args[args.index("--out") + 1]).write_text(json.dumps({"stub": args[0]}))
if args and args[0] == "pair":
    out_dir = pathlib.Path(args[args.index("--out-dir") + 1])
    for side in ("new", "prev"):
        (out_dir / side).mkdir(parents=True, exist_ok=True)
        (out_dir / side / "plot-light.png").write_bytes(b"png")
sys.exit(int(os.environ.get("STUB_EXIT", "0")))
'''
# GRAMMARS_FAIL makes the fetch fail; GRAMMARS_NONE makes it succeed without writing a grammar directory.
STUB_GRAMMARS = """import os, pathlib, sys
if os.environ.get("GRAMMARS_FAIL"):
    sys.exit(1)
if not os.environ.get("GRAMMARS_NONE"):
    target = pathlib.Path(os.environ["XDG_CACHE_HOME"]) / "anyplot" / "tree-sitter-grammars-9.9.9"
    target.mkdir(parents=True)
    (target / "libtree_sitter_julia.so").write_bytes(b"so")
"""
REF_PROJECT = {
    "Project.toml": '[deps]\nCairoMakie = "13f3f980-e62b-5c42-98c6-ff1f3baf88f0"\n',
    "Manifest.toml": 'julia_version = "1.13.4"\nmanifest_format = "2.0"\n',
}
# As in the repository, agents/ and agents/anyplot/ are regular packages, so without `-P` the workspace's own
# agents/ (the session's) would win the import over the bare tree's.
REF_FILES = {
    "agents/__init__.py": "",
    "agents/anyplot/__init__.py": "",
    "agents/anyplot/code/__init__.py": "",
    "agents/anyplot/code/profiles/__init__.py": "",
    "agents/anyplot/code/profiles/julia/__init__.py": "",
    "agents/anyplot/code/profiles/julia/form.py": STUB_MODULE,
    "agents/anyplot/code/profiles/julia/smoke.py": STUB_MODULE,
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
GRAMMARS = "cache/anyplot/tree-sitter-grammars-9.9.9"


class Job:
    """A workspace on the implementation branch over an origin/main, and the scratch paths the steps use.

    origin/main has two commits: `sha_without_project` holds everything but the Julia project, and `sha`, its
    child, adds `Project.toml` and `Manifest.toml`. The branch changes the Julia check modules and the Julia project.
    """

    def __init__(self, tmp: Path, *, regeneration: bool) -> None:
        self.tmp = tmp
        seed = tmp / "seed"
        seed.mkdir()
        _git(seed, "init", "-q", "-b", "main")
        _write(seed, {**REF_FILES, **({IMPL: "PREDECESSOR\n"} if regeneration else {})})
        _git(seed, "add", "-A")
        _git(seed, "commit", "-q", "-m", "main without the Julia project")
        self.sha_without_project = _git(seed, "rev-parse", "HEAD")
        _write(seed, REF_PROJECT)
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
                "agents/anyplot/code/profiles/julia/smoke.py": BRANCH_MODULE,
                "agents/anyplot/code/profiles/julia/form.py": BRANCH_MODULE,
                "Project.toml": "BRANCH PROJECT\n",
                "Manifest.toml": "BRANCH MANIFEST\n",
            },
        )
        _git(self.ws, "add", "-A")
        _git(self.ws, "commit", "-q", "-m", "feat: implement")
        self.jc = tmp / "anyplot-julia-checks"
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
                JC=str(self.jc),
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
        assert (self.jc / "julia-check").is_file(), result.stdout


@pytest.fixture(params=SHELLS, ids=["bash-e", "pipefail"])
def shell(request: pytest.FixtureRequest) -> list[str]:
    return list(request.param)


class TestPrepare:
    def test_it_builds_the_venv_from_the_lock_the_grammars_and_the_launcher(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=False)
        job.prepare(shell)
        assert job.uv_log.read_text(encoding="utf-8").splitlines() == [
            f"sync --frozen --no-install-project --only-group r-checks --project {job.jc}/project --quiet"
        ]
        # The project copy is the workflow ref's, never the branch's; so is the Julia project in the tree.
        assert (job.jc / "project" / "pyproject.toml").read_text(encoding="utf-8") == REF_FILES["pyproject.toml"]
        assert (job.jc / "project" / "uv.lock").read_text(encoding="utf-8") == REF_FILES["uv.lock"]
        for name in JULIA_PROJECT:
            assert (job.jc / "tree" / name).read_text(encoding="utf-8") == REF_PROJECT[name], name
        assert (job.jc / "tree" / "agents" / "__init__.py").read_text(encoding="utf-8") == ""
        grammars = job.jc / GRAMMARS
        assert (grammars / "libtree_sitter_julia.so").is_file()

        for kind in ("form", "smoke"):
            launched = subprocess.run(
                [str(job.jc / "julia-check"), kind, "check", IMPL], cwd=job.ws, env=_env(STUB_LOG=str(job.log))
            )
            assert launched.returncode == 0
        form, smoke = job.calls()
        assert form["module"] == f"{job.jc}/tree/agents/anyplot/code/profiles/julia/form.py"
        assert smoke["module"] == f"{job.jc}/tree/agents/anyplot/code/profiles/julia/smoke.py"  # never the branch's
        assert form["args"] == ["check", IMPL]
        assert form["pythonpath"] == f"{job.jc}/tree"
        assert form["grammars"] == str(grammars)
        # The smoke run from the launcher resolves the workflow ref's Julia project, not the workspace's.
        assert smoke["project"] == REF_PROJECT
        refused = subprocess.run([str(job.jc / "julia-check"), "r"], capture_output=True, text=True, env=_env())
        assert refused.returncode == 2 and "usage: julia-check form|smoke" in refused.stderr

    def test_without_the_workflow_ref_nothing_is_left(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=False)
        result = job.run(PREPARE, shell, sha="0" * 40)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::the Julia checks could not copy their tree" in result.stdout
        assert not job.jc.exists()

    def test_a_ref_without_the_julia_project_leaves_nothing(self, tmp_path, shell):
        """`git archive` names Project.toml and Manifest.toml: a ref without them fails the copy under both shells."""
        job = Job(tmp_path, regeneration=False)
        result = job.run(PREPARE, shell, sha=job.sha_without_project)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::the Julia checks could not copy their tree" in result.stdout
        assert not job.jc.exists() and not job.uv_log.exists()

    @pytest.mark.parametrize(
        ("extra", "warning"),
        [
            ({"UV_FAIL": "1"}, "the Julia checks' venv or grammars are not ready"),
            ({"GRAMMARS_FAIL": "1"}, "the Julia checks' venv or grammars are not ready"),
            ({"GRAMMARS_NONE": "1"}, "the Julia checks found no grammar directory"),
        ],
        ids=["install", "grammars", "no-grammar-directory"],
    )
    def test_a_failed_install_leaves_no_launcher(self, tmp_path, shell, extra, warning):
        job = Job(tmp_path, regeneration=False)
        result = job.run(PREPARE, shell, **extra)
        assert result.returncode == 0, result.stdout + result.stderr
        assert f"::warning::{warning}" in result.stdout
        assert not job.jc.exists()


class TestSmokeRun:
    def test_a_regeneration_runs_new_pair_and_predecessor_from_a_fresh_tree(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=True)
        job.prepare(shell)
        # The session could have changed the prepared tree, its Julia project included: the step uses neither.
        (job.jc / "tree" / "agents" / "anyplot" / "code" / "profiles" / "julia" / "smoke.py").write_text(
            BRANCH_MODULE, encoding="utf-8"
        )
        (job.jc / "tree" / "Project.toml").write_text("SESSION PROJECT\n", encoding="utf-8")
        job.selfcheck.write_text('{"attempt": 1}\n', encoding="utf-8")
        result = job.run(SMOKE_JULIA, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        calls = job.calls()
        assert [call["args"][0] for call in calls] == ["run", "pair", "run"]
        tools = str(job.runner_temp / "julia-smoke-tools")
        assert all(call["pythonpath"] == tools for call in calls)
        assert all(call["module"] == f"{tools}/agents/anyplot/code/profiles/julia/smoke.py" for call in calls)
        assert all(call["grammars"] == f"{job.jc}/{GRAMMARS}" for call in calls)
        assert all(call["oidc"] == [None, None] for call in calls)  # model-written code mints no token
        # Each run resolves the workflow ref's Julia project, never the branch's or the session's.
        assert all(call["project"] == REF_PROJECT for call in calls)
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
            "pair", "--new", IMPL, "--prev", f"{out}/prev-src/{LIB}.jl", "--library", LIB,
            "--out-dir", out, "--out", f"{out}/pair.json",
        ]  # fmt: skip
        assert calls[1]["prev_text"] == "PREDECESSOR\n"  # origin/main's file, not the generated one
        assert prev == [
            "run", f"{out}/prev-src/{LIB}.jl", "--spec", SPEC_FILE, "--spec-id", SPEC, "--library", LIB,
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
        assert f"::notice::adapt_smoke_julia spec={SPEC} lib={LIB} staged=" in result.stdout

    def test_a_first_generation_runs_only_the_new_source(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=False)
        job.prepare(shell)
        result = job.run(SMOKE_JULIA, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert [call["args"][0] for call in job.calls()] == ["run"]
        assert sorted(path.name for path in job.out.iterdir()) == ["new-smoke.json"]

    @pytest.mark.parametrize("stub_exit", ["1", "2"])
    def test_a_failing_or_erroring_run_never_fails_the_step(self, tmp_path, shell, stub_exit):
        job = Job(tmp_path, regeneration=True)
        job.prepare(shell)
        result = job.run(SMOKE_JULIA, shell, STUB_EXIT=stub_exit)
        assert result.returncode == 0, result.stdout + result.stderr
        assert len(job.calls()) == 3
        assert not (job.out / "prev-src").exists()

    def test_without_the_prepared_venv_nothing_runs(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=True)
        result = job.run(SMOKE_JULIA, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::adapt_smoke_julia has no prepared venv" in result.stdout
        assert job.calls() == [] and not job.out.exists()

    @pytest.mark.parametrize("ref", ["missing", "without-project"])
    def test_without_the_workflow_refs_tree_nothing_runs(self, tmp_path, shell, ref):
        job = Job(tmp_path, regeneration=True)
        job.prepare(shell)
        sha = "0" * 40 if ref == "missing" else job.sha_without_project
        result = job.run(SMOKE_JULIA, shell, sha=sha)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::adapt_smoke_julia could not copy the Julia smoke run" in result.stdout
        assert job.calls() == [] and not job.out.exists()


class TestReviewPrepare:
    """impl-review's "Prepare the Julia form check", run for real with a stub venv, pip and grammar fetcher."""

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
        form = job.runner_temp / "julia-form"
        for rel in ("core/__init__.py", "agents/anyplot/code/profiles/julia/form.py", "tools/tree_sitter_grammars.py"):
            assert (form / "tree" / rel).is_file(), rel
        # The workflow ref's form.py, never the branch's; and empty package files, so no agent runtime loads.
        assert (form / "tree" / "agents/anyplot/code/profiles/julia/form.py").read_text(encoding="utf-8") == (
            STUB_MODULE
        )
        for rel in ("agents/__init__.py", "agents/anyplot/__init__.py"):
            assert (form / "tree" / rel).read_text(encoding="utf-8") == ""
        (pip,) = (job.tmp / "pip.log").read_text(encoding="utf-8").splitlines()
        assert pip.endswith(
            "-I -m pip install --isolated --only-binary :all: --quiet --disable-pip-version-check "
            "tree-sitter==0.26.1 tree-sitter-language-pack==1.25.0"
        )
        assert (form / GRAMMARS / "libtree_sitter_julia.so").is_file()
        # Its own directory: the R form check's stays untouched.
        assert not (job.runner_temp / "r-form").exists()

    @pytest.mark.parametrize(
        ("extra", "warning"),
        [
            ({"PIP_FAIL": "1"}, "the Julia form check's interpreter or grammars are not ready"),
            ({"VENV_FAIL": "1"}, "the Julia form check's interpreter or grammars are not ready"),
            ({"GRAMMARS_FAIL": "1"}, "the Julia form check's interpreter or grammars are not ready"),
            ({"sha": "0" * 40}, "the Julia form check could not copy its tree or pins"),
        ],
        ids=["pip", "venv", "grammars", "no-ref"],
    )
    def test_a_failure_leaves_no_interpreter(self, tmp_path, shell, extra, warning):
        job = Job(tmp_path, regeneration=True)
        result = self.run(job, shell, **extra)
        assert result.returncode == 0, result.stdout + result.stderr
        assert f"::warning::{warning}" in result.stdout
        assert not (job.runner_temp / "julia-form").exists()


class TestWiring:
    def test_julia_gets_the_checks_before_the_session(self):
        names = _names()
        prepare = _step(PREPARE)
        assert prepare["if"] == "steps.inputs.outputs.language == 'julia'"
        assert prepare["continue-on-error"] is True and prepare["timeout-minutes"] == 5
        assert prepare["env"] == {"JC": "/tmp/anyplot-julia-checks"}
        session = names.index(SESSION)
        assert names.index("Setup Julia + Makie") < names.index(PREPARE) < session
        assert names.index(PREPARE) == names.index(PREPARE_R) + 1
        # The readiness copy stays the last step before the session.
        assert names[session - 1] == "Prepare the readiness self-check"

    def test_the_smoke_run_is_julia_only_record_only_and_follows_rs(self):
        step = _step(SMOKE_JULIA)
        assert step["id"] == "adapt_smoke_julia"
        assert step["if"] == "steps.inputs.outputs.language == 'julia'"
        assert step["continue-on-error"] is True and step["timeout-minutes"] == 20
        assert step["env"]["JC"] == _step(PREPARE)["env"]["JC"]
        assert "exit 1" not in str(step["run"])
        names = _names()
        assert names.index("Setup Julia + Makie") < names.index(SMOKE_JULIA)
        assert names.index(SMOKE_JULIA) == names.index(SMOKE_R) + 1
        # Google Cloud is authenticated only after the step that runs model-written code.
        assert names.index(SMOKE_JULIA) < names.index("Authenticate to GCP") < names.index("Upload to GCS Staging")

    def test_the_prompt_names_the_launcher_the_step_writes(self):
        launcher = f"{_step(PREPARE)['env']['JC']}/julia-check"
        prompt = PROMPT.read_text(encoding="utf-8")
        source = "plots/{SPEC_ID}/implementations/julia/{LIBRARY}.jl"
        assert f"{launcher} smoke selfcheck {source} --log /tmp/anyplot-selfcheck.jsonl" in prompt
        assert f"{launcher} smoke selfcheck {source} --log /tmp/anyplot-selfcheck-final.jsonl" in prompt
        assert f"{launcher} form check {source}" in prompt
        assert f"{launcher} smoke pair --new {source}" in prompt

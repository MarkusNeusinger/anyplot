"""The JavaScript checks: impl-generate's "Prepare the JavaScript checks" and "Adaptability smoke run (JavaScript,
record-only)", and impl-review's "Prepare the JavaScript form check".

All three run here for real, under `bash -e` (the Actions default) and `bash -eo pipefail`, against a scratch origin
whose workflow ref holds stub JavaScript check modules, a stub grammar fetcher and a stub render harness, with a stub
`uv` (and, for the review step, a stub `python3`) on the PATH, so nothing is downloaded and no browser runs, as in
`test_r_check_steps.py` and `test_julia_check_steps.py`. The implementation branch carries different stubs and a
different harness (the generator could have written them); the steps must never run those.

The JavaScript smoke run renders through `automation/js-render/render.mjs` under the root of the tree it runs from
(the `REPO_ROOT` of `agents/anyplot/code/profiles/javascript/form.py`), and the harness resolves its packages from
`node_modules` beside it. So the stub logs the harness and the `node_modules` it finds at that root: that pins both
the prepared tree and the smoke step's fresh tree to the workflow ref's harness and the installed packages.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from core.constants import LIBRARY_LANGUAGES, library_file_extension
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


PREPARE = "Prepare the JavaScript checks"
SMOKE_JS = "Adaptability smoke run (JavaScript, record-only)"
SMOKE_JULIA = "Adaptability smoke run (Julia, record-only)"
PREPARE_JULIA = "Prepare the Julia checks"
SETUP_NODE = "Setup Node + browser render harness"
SESSION = "Run Claude Code to generate implementation"
REVIEW_WORKFLOW = REPO_ROOT / ".github" / "workflows" / "impl-review.yml"
PREPARE_REVIEW = "Prepare the JavaScript form check"
SPEC = "line-basic"
SPEC_FILE = f"plots/{SPEC}/specification.md"
HARNESS = "automation/js-render/render.mjs"
JAVASCRIPT_LIBRARIES = sorted(lib for lib, language in LIBRARY_LANGUAGES.items() if language == "javascript")
"""The five JavaScript libraries, from the catalogue's one list of libraries and their languages."""
LIBRARIES = [pytest.param("d3", ".js", id="d3"), pytest.param("muix", ".tsx", id="muix")]

STUB_MODULE = '''"""Stub JavaScript check module: logs its call, the render harness and the node_modules at the tree's root,
writes --out and the pair renders, exits with STUB_EXIT."""
import json
import os
import pathlib
import sys

args = sys.argv[1:]
root = pathlib.Path(__file__).resolve().parents[5]  # the real modules' REPO_ROOT, where the harness sits
harness = root / "automation" / "js-render" / "render.mjs"
packages = root / "node_modules"
call = {
    "args": args,
    "module": __file__,
    "pythonpath": os.environ.get("PYTHONPATH"),
    "grammars": os.environ.get("TREE_SITTER_LANGUAGE_PACK_LIBS_DIR"),
    "oidc": [os.environ.get(k) for k in ("ACTIONS_ID_TOKEN_REQUEST_URL", "ACTIONS_ID_TOKEN_REQUEST_TOKEN")],
    "harness": harness.read_text() if harness.is_file() else None,
    "node_modules": os.path.realpath(packages) if packages.exists() else None,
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
    (target / "libtree_sitter_javascript.so").write_bytes(b"so")
    (target / "libtree_sitter_tsx.so").write_bytes(b"so")
"""
REF_HARNESS = "// the workflow ref's render harness\n"
# As in the repository, agents/ and agents/anyplot/ are regular packages, so without `-P` the workspace's own
# agents/ (the session's) would win the import over the bare tree's.
REF_BASE = {
    "agents/__init__.py": "",
    "agents/anyplot/__init__.py": "",
    "agents/anyplot/code/__init__.py": "",
    "agents/anyplot/code/profiles/__init__.py": "",
    "agents/anyplot/code/profiles/javascript/__init__.py": "",
    "agents/anyplot/code/profiles/javascript/form.py": STUB_MODULE,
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
    HARNESS: REF_HARNESS,
    SPEC_FILE: "# spec\n",
}
"""A ref before the smoke run exists: the form check, the harness and the rest of the tree."""
SMOKE_MODULE = {"agents/anyplot/code/profiles/javascript/smoke.py": STUB_MODULE}
GRAMMARS = "cache/anyplot/tree-sitter-grammars-9.9.9"


class Job:
    """A workspace on the implementation branch over an origin/main, and the scratch paths the steps use.

    origin/main has two commits: `sha_without_smoke` holds everything but the JavaScript smoke module, and `sha`,
    its child, adds it. The branch changes the check modules and the render harness. The workspace holds the
    installed packages under `node_modules/`, as "Setup Node + browser render harness" leaves them.
    """

    def __init__(self, tmp: Path, *, regeneration: bool, library: str = "d3", ext: str = ".js") -> None:
        self.tmp = tmp
        self.library, self.ext = library, ext
        self.impl = f"plots/{SPEC}/implementations/javascript/{library}{ext}"
        seed = tmp / "seed"
        seed.mkdir()
        _git(seed, "init", "-q", "-b", "main")
        _write(seed, {**REF_BASE, **({self.impl: "PREDECESSOR\n"} if regeneration else {})})
        _git(seed, "add", "-A")
        _git(seed, "commit", "-q", "-m", "main without the smoke run")
        self.sha_without_smoke = _git(seed, "rev-parse", "HEAD")
        _write(seed, SMOKE_MODULE)
        _git(seed, "add", "-A")
        _git(seed, "commit", "-q", "-m", "main")
        self.sha = _git(seed, "rev-parse", "HEAD")
        origin = tmp / "origin.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(seed), str(origin)], check=True, env=_env())
        self.ws = tmp / "ws"
        subprocess.run(["git", "clone", "-q", str(origin), str(self.ws)], check=True, env=_env())
        _git(self.ws, "checkout", "-q", "-b", f"implementation/{SPEC}/{library}")
        _write(
            self.ws,
            {
                self.impl: "GENERATED\n",
                "agents/anyplot/code/profiles/javascript/smoke.py": BRANCH_MODULE,
                "agents/anyplot/code/profiles/javascript/form.py": BRANCH_MODULE,
                HARNESS: "// BRANCH HARNESS\n",
            },
        )
        _git(self.ws, "add", "-A")
        _git(self.ws, "commit", "-q", "-m", "feat: implement")
        # The installed packages, untracked as `npm ci` leaves them.
        self.node_modules = self.ws / "node_modules"
        (self.node_modules / "playwright").mkdir(parents=True)
        self.jsc = tmp / "anyplot-js-checks"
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
                JSC=str(self.jsc),
                RUNNER_TEMP=str(self.runner_temp),
                GITHUB_WORKSPACE=str(self.ws),
                GITHUB_SHA=sha or self.sha,
                SPEC_ID=SPEC,
                LIBRARY=self.library,
                EXT=self.ext,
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
        assert (self.jsc / "js-check").is_file(), result.stdout


@pytest.fixture(params=SHELLS, ids=["bash-e", "pipefail"])
def shell(request: pytest.FixtureRequest) -> list[str]:
    return list(request.param)


class TestPrepare:
    def test_it_builds_the_venv_the_grammars_the_harness_and_the_launcher(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=False)
        job.prepare(shell)
        assert job.uv_log.read_text(encoding="utf-8").splitlines() == [
            f"sync --frozen --no-install-project --only-group r-checks --project {job.jsc}/project --quiet"
        ]
        # The project copy and the render harness are the workflow ref's, never the branch's.
        assert (job.jsc / "project" / "pyproject.toml").read_text(encoding="utf-8") == REF_BASE["pyproject.toml"]
        assert (job.jsc / "project" / "uv.lock").read_text(encoding="utf-8") == REF_BASE["uv.lock"]
        assert (job.jsc / "tree" / HARNESS).read_text(encoding="utf-8") == REF_HARNESS
        assert (job.jsc / "tree" / "node_modules").resolve() == job.node_modules.resolve()
        assert (job.jsc / "tree" / "agents" / "__init__.py").read_text(encoding="utf-8") == ""
        grammars = job.jsc / GRAMMARS
        assert (grammars / "libtree_sitter_javascript.so").is_file()
        assert (grammars / "libtree_sitter_tsx.so").is_file()

        for kind in ("form", "smoke"):
            launched = subprocess.run(
                [str(job.jsc / "js-check"), kind, "check", job.impl], cwd=job.ws, env=_env(STUB_LOG=str(job.log))
            )
            assert launched.returncode == 0
        form, smoke = job.calls()
        assert form["module"] == f"{job.jsc}/tree/agents/anyplot/code/profiles/javascript/form.py"
        assert smoke["module"] == f"{job.jsc}/tree/agents/anyplot/code/profiles/javascript/smoke.py"  # not the branch's
        assert form["args"] == ["check", job.impl]
        assert form["pythonpath"] == f"{job.jsc}/tree"
        assert form["grammars"] == str(grammars)
        # The smoke run from the launcher renders with the workflow ref's harness and the installed packages.
        assert smoke["harness"] == REF_HARNESS
        assert smoke["node_modules"] == str(job.node_modules.resolve())
        refused = subprocess.run([str(job.jsc / "js-check"), "julia"], capture_output=True, text=True, env=_env())
        assert refused.returncode == 2 and "usage: js-check form|smoke" in refused.stderr

    def test_a_ref_without_the_smoke_run_gets_exit_2_for_it(self, tmp_path, shell):
        """Step 3c reads exit 2 as "cannot run"; Python's import error would exit 1, which reads as "fix the file"."""
        job = Job(tmp_path, regeneration=False)
        result = job.run(PREPARE, shell, sha=job.sha_without_smoke)
        assert result.returncode == 0, result.stdout + result.stderr
        smoke = subprocess.run(
            [str(job.jsc / "js-check"), "smoke", "selfcheck", job.impl],
            cwd=job.ws,
            env=_env(STUB_LOG=str(job.log)),
            capture_output=True,
            text=True,
        )
        assert smoke.returncode == 2
        assert f"js-check: {job.sha_without_smoke} has no JavaScript smoke check; it cannot run" in smoke.stderr
        form = subprocess.run(
            [str(job.jsc / "js-check"), "form", "check", job.impl], cwd=job.ws, env=_env(STUB_LOG=str(job.log))
        )
        assert form.returncode == 0
        assert [call["args"] for call in job.calls()] == [["check", job.impl]]

    def test_without_the_workflow_ref_nothing_is_left(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=False)
        result = job.run(PREPARE, shell, sha="0" * 40)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::the JavaScript checks could not copy their tree" in result.stdout
        assert not job.jsc.exists()

    def test_without_the_installed_packages_nothing_is_left(self, tmp_path, shell):
        """A failed "Setup Node + browser render harness" leaves no packages: no launcher, so Step 3c reads exit 2."""
        job = Job(tmp_path, regeneration=False)
        (job.node_modules / "playwright").rmdir()
        result = job.run(PREPARE, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::the JavaScript checks found no installed render harness packages" in result.stdout
        assert not job.jsc.exists() and not job.uv_log.exists()

    @pytest.mark.parametrize(
        ("extra", "warning"),
        [
            ({"UV_FAIL": "1"}, "the JavaScript checks' venv or grammars are not ready"),
            ({"GRAMMARS_FAIL": "1"}, "the JavaScript checks' venv or grammars are not ready"),
            ({"GRAMMARS_NONE": "1"}, "the JavaScript checks found no grammar directory"),
        ],
        ids=["install", "grammars", "no-grammar-directory"],
    )
    def test_a_failed_install_leaves_no_launcher(self, tmp_path, shell, extra, warning):
        job = Job(tmp_path, regeneration=False)
        result = job.run(PREPARE, shell, **extra)
        assert result.returncode == 0, result.stdout + result.stderr
        assert f"::warning::{warning}" in result.stdout
        assert not job.jsc.exists()


class TestSmokeRun:
    @pytest.mark.parametrize(("library", "ext"), LIBRARIES)
    def test_a_regeneration_runs_new_pair_and_predecessor_from_a_fresh_tree(self, tmp_path, shell, library, ext):
        job = Job(tmp_path, regeneration=True, library=library, ext=ext)
        job.prepare(shell)
        # The session could have changed the prepared tree, its harness included: the step uses neither.
        (job.jsc / "tree" / "agents" / "anyplot" / "code" / "profiles" / "javascript" / "smoke.py").write_text(
            BRANCH_MODULE, encoding="utf-8"
        )
        (job.jsc / "tree" / HARNESS).write_text("// SESSION HARNESS\n", encoding="utf-8")
        job.selfcheck.write_text('{"attempt": 1}\n', encoding="utf-8")
        result = job.run(SMOKE_JS, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        calls = job.calls()
        assert [call["args"][0] for call in calls] == ["run", "pair", "run"]
        tools = str(job.runner_temp / "js-smoke-tools")
        assert all(call["pythonpath"] == tools for call in calls)
        assert all(call["module"] == f"{tools}/agents/anyplot/code/profiles/javascript/smoke.py" for call in calls)
        assert all(call["grammars"] == f"{job.jsc}/{GRAMMARS}" for call in calls)
        assert all(call["oidc"] == [None, None] for call in calls)  # model-written code mints no token
        # Each run renders with the workflow ref's harness, never the branch's or the session's, and the
        # packages the implementation's own render used.
        assert all(call["harness"] == REF_HARNESS for call in calls)
        assert all(call["node_modules"] == str(job.node_modules.resolve()) for call in calls)
        out = str(job.out)
        new, pair, prev = (call["args"] for call in calls)
        assert new == [
            "run", job.impl, "--spec", SPEC_FILE, "--spec-id", SPEC, "--library", library,
            "--out", f"{out}/new-smoke.json",
        ]  # fmt: skip
        assert pair == [
            "pair", "--new", job.impl, "--prev", f"{out}/prev-src/{library}{ext}", "--library", library,
            "--out-dir", out, "--out", f"{out}/pair.json",
        ]  # fmt: skip
        assert calls[1]["prev_text"] == "PREDECESSOR\n"  # origin/main's file, not the generated one
        assert prev == [
            "run", f"{out}/prev-src/{library}{ext}", "--spec", SPEC_FILE, "--spec-id", SPEC, "--library", library,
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
        assert f"::notice::adapt_smoke_javascript spec={SPEC} lib={library} staged=" in result.stdout

    def test_a_first_generation_runs_only_the_new_source(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=False)
        job.prepare(shell)
        result = job.run(SMOKE_JS, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert [call["args"][0] for call in job.calls()] == ["run"]
        assert sorted(path.name for path in job.out.iterdir()) == ["new-smoke.json"]

    @pytest.mark.parametrize("stub_exit", ["1", "2"])
    def test_a_failing_or_erroring_run_never_fails_the_step(self, tmp_path, shell, stub_exit):
        job = Job(tmp_path, regeneration=True)
        job.prepare(shell)
        result = job.run(SMOKE_JS, shell, STUB_EXIT=stub_exit)
        assert result.returncode == 0, result.stdout + result.stderr
        assert len(job.calls()) == 3
        assert not (job.out / "prev-src").exists()

    def test_without_the_prepared_venv_nothing_runs(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=True)
        result = job.run(SMOKE_JS, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::adapt_smoke_javascript has no prepared venv" in result.stdout
        assert job.calls() == [] and not job.out.exists()

    @pytest.mark.parametrize("ref", ["missing", "without-smoke-run"])
    def test_without_the_workflow_refs_smoke_run_nothing_runs(self, tmp_path, shell, ref):
        """A ref without the smoke module, as main is until the smoke run merges, stages no record."""
        job = Job(tmp_path, regeneration=True)
        job.prepare(shell)
        sha = "0" * 40 if ref == "missing" else job.sha_without_smoke
        result = job.run(SMOKE_JS, shell, sha=sha)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::adapt_smoke_javascript could not copy the JavaScript smoke run" in result.stdout
        assert job.calls() == [] and not job.out.exists()

    def test_without_the_installed_packages_nothing_runs(self, tmp_path, shell):
        job = Job(tmp_path, regeneration=True)
        job.prepare(shell)
        (job.node_modules / "playwright").rmdir()
        result = job.run(SMOKE_JS, shell)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "::warning::adapt_smoke_javascript found no installed render harness packages" in result.stdout
        assert job.calls() == [] and not job.out.exists()


class TestReviewPrepare:
    """impl-review's "Prepare the JavaScript form check", run for real with a stub venv, pip and grammar fetcher."""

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
        form = job.runner_temp / "javascript-form"
        for rel in (
            "core/__init__.py",
            "agents/anyplot/code/profiles/javascript/form.py",
            "tools/tree_sitter_grammars.py",
        ):
            assert (form / "tree" / rel).is_file(), rel
        # The workflow ref's form.py, never the branch's; and empty package files, so no agent runtime loads.
        assert (form / "tree" / "agents/anyplot/code/profiles/javascript/form.py").read_text(encoding="utf-8") == (
            STUB_MODULE
        )
        for rel in ("agents/__init__.py", "agents/anyplot/__init__.py"):
            assert (form / "tree" / rel).read_text(encoding="utf-8") == ""
        # The static check renders nothing: no harness and no packages in its tree.
        assert not (form / "tree" / "automation").exists() and not (form / "tree" / "node_modules").exists()
        (pip,) = (job.tmp / "pip.log").read_text(encoding="utf-8").splitlines()
        assert pip.endswith(
            "-I -m pip install --isolated --only-binary :all: --quiet --disable-pip-version-check "
            "tree-sitter==0.26.1 tree-sitter-language-pack==1.25.0"
        )
        assert (form / GRAMMARS / "libtree_sitter_tsx.so").is_file()
        # Its own directory: the R and Julia form checks' stay untouched.
        assert not (job.runner_temp / "r-form").exists() and not (job.runner_temp / "julia-form").exists()

    @pytest.mark.parametrize(
        ("extra", "warning"),
        [
            ({"PIP_FAIL": "1"}, "the JavaScript form check's interpreter or grammars are not ready"),
            ({"VENV_FAIL": "1"}, "the JavaScript form check's interpreter or grammars are not ready"),
            ({"GRAMMARS_FAIL": "1"}, "the JavaScript form check's interpreter or grammars are not ready"),
            ({"sha": "0" * 40}, "the JavaScript form check could not copy its tree or pins"),
        ],
        ids=["pip", "venv", "grammars", "no-ref"],
    )
    def test_a_failure_leaves_no_interpreter(self, tmp_path, shell, extra, warning):
        job = Job(tmp_path, regeneration=True)
        result = self.run(job, shell, **extra)
        assert result.returncode == 0, result.stdout + result.stderr
        assert f"::warning::{warning}" in result.stdout
        assert not (job.runner_temp / "javascript-form").exists()


class TestWiring:
    def test_javascript_gets_the_checks_before_the_session(self):
        names = _names()
        prepare = _step(PREPARE)
        assert prepare["if"] == "steps.inputs.outputs.language == 'javascript'"
        assert prepare["continue-on-error"] is True and prepare["timeout-minutes"] == 5
        assert prepare["env"] == {"JSC": "/tmp/anyplot-js-checks"}
        session = names.index(SESSION)
        assert names.index(SETUP_NODE) < names.index(PREPARE) < session
        assert names.index(PREPARE) == names.index(PREPARE_JULIA) + 1
        # The readiness copy stays the last step before the session.
        assert names[session - 1] == "Prepare the readiness self-check"

    def test_the_smoke_run_is_javascript_only_record_only_and_follows_julias(self):
        step = _step(SMOKE_JS)
        assert step["id"] == "adapt_smoke_javascript"
        assert step["if"] == "steps.inputs.outputs.language == 'javascript'"
        assert step["continue-on-error"] is True and step["timeout-minutes"] == 15
        assert step["env"]["JSC"] == _step(PREPARE)["env"]["JSC"]
        assert step["env"]["EXT"] == "${{ steps.inputs.outputs.ext }}"
        assert "exit 1" not in str(step["run"])
        names = _names()
        assert names.index(SETUP_NODE) < names.index(SMOKE_JS)
        assert names.index(SMOKE_JS) == names.index(SMOKE_JULIA) + 1
        # Google Cloud is authenticated only after the step that runs model-written code.
        assert names.index(SMOKE_JS) < names.index("Authenticate to GCP") < names.index("Upload to GCS Staging")

    def test_the_libraries_come_from_one_place(self):
        """The steps key on the language "Extract inputs" derives and on its extension, so no step keeps a list of
        the JavaScript libraries of its own; the one list in "Extract inputs" names all five."""
        extract = str(_step("Extract inputs")["run"])
        listed = re.findall(r"^\s*([a-z0-9|]+)\)$", extract, flags=re.M)
        javascript_cases = [case for case in listed if set(case.split("|")) & set(JAVASCRIPT_LIBRARIES)]
        assert sorted(lib for case in javascript_cases for lib in case.split("|")) == JAVASCRIPT_LIBRARIES
        assert sorted({library_file_extension(lib) for lib in JAVASCRIPT_LIBRARIES}) == [".js", ".tsx"]
        review = yaml.safe_load(REVIEW_WORKFLOW.read_text(encoding="utf-8"))
        (review_step,) = [
            s for j in review["jobs"].values() for s in j.get("steps", []) if s.get("name") == PREPARE_REVIEW
        ]
        assert review_step["if"] == "steps.lang.outputs.language == 'javascript'"
        for step in (_step(PREPARE), _step(SMOKE_JS), review_step):
            text = f"{step['if']}\n{step['run']}"
            assert not [lib for lib in JAVASCRIPT_LIBRARIES if re.search(rf"\b{lib}\b", text)], step["name"]

    def test_ci_runs_the_javascript_tests_with_node_on_javascript_paths_only(self, tmp_path):
        ci = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "ci-tests.yml").read_text(encoding="utf-8"))
        job = ci["jobs"]["test-javascript"]
        assert job["name"] == "Run JavaScript Tests"
        steps = {step.get("name"): step for step in job["steps"]}
        assert steps["Set up Node and the render harness"]["uses"] == "./.github/actions/setup-node"
        run = steps["Run the JavaScript checks' tests"]
        assert run["env"] == {"ANYPLOT_REQUIRE_NODE": "1"}
        (pattern,) = re.findall(r"grep -E '([^']+)'", steps["Check for JavaScript check changes"]["run"])
        for path in (
            "agents/anyplot/code/profiles/javascript/smoke.py",
            "automation/js-render/render.mjs",
            "package-lock.json",
            "tests/unit/agents/code/test_profile_javascript_smoke.py",
            "core/perturbation.py",
        ):
            assert re.search(pattern, path), path
        for path in ("agents/anyplot/code/profiles/julia/smoke.py", "app/src/main.tsx", "plots/x/specification.md"):
            assert not re.search(pattern, path), path
        # Without the smoke run's test file, the step runs the form check's tests alone instead of failing.
        tree = tmp_path / "tree"
        _write(tree, {"tests/unit/agents/code/test_profile_javascript_form.py": ""})
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        (bin_dir / "uv").write_text('#!/bin/sh\nprintf \'%s\\n\' "$*" > "$UV_LOG"\n', encoding="utf-8")
        (bin_dir / "uv").chmod(0o755)
        uv_log = tmp_path / "uv.log"
        result = subprocess.run(
            ["bash", "-e", "-c", run["run"]],
            cwd=tree,
            env=_env(PATH=f"{bin_dir}:{os.environ['PATH']}", UV_LOG=str(uv_log)),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert "test_profile_javascript_smoke.py is not in this tree" in result.stdout
        assert uv_log.read_text(encoding="utf-8").split() == [
            "run", "--no-sync", "pytest", "tests/unit/agents/code/test_profile_javascript_form.py",
            "-v", "--tb=short", "--durations=10",
        ]  # fmt: skip

    def test_the_prompt_names_the_launcher_the_step_writes(self):
        launcher = f"{_step(PREPARE)['env']['JSC']}/js-check"
        prompt = PROMPT.read_text(encoding="utf-8")
        source = "plots/{SPEC_ID}/implementations/javascript/{LIBRARY}{EXT}"
        assert f"{launcher} smoke selfcheck {source} --log /tmp/anyplot-selfcheck.jsonl" in prompt
        assert f"{launcher} smoke selfcheck {source} --log /tmp/anyplot-selfcheck-final.jsonl" in prompt
        assert f"{launcher} form check {source}" in prompt
        assert f"{launcher} smoke pair --new {source}" in prompt

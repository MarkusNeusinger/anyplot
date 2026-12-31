"""The page check's copy in impl-generate.yml and impl-repair.yml.

"Prepare the page check" puts `automation/scripts/page_check.mjs` from the
workflow's own ref at the path the prompts name, next to a link to the
installed packages it imports. The session runs it (Step 3d of
impl-generate-claude.md, Step 5c of impl-repair-claude.md). Neither the copy
nor the Node setup it needs may fail the job: the check then only reads as
"cannot run".
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from core.constants import INTERACTIVE_LIBRARIES, LIBRARY_LANGUAGES
from tests.unit.workflows.test_adapt_generate_steps import SHELLS, _env, _git, _names, _step


ROOT = Path(__file__).resolve().parents[3]
PREPARE = "Prepare the page check"
SETUP = "Setup Node for the page check"
SESSION_COPY = "/tmp/anyplot-page-check"
SCRIPT = Path("automation/scripts/page_check.mjs")
SESSIONS = {
    "impl-generate.yml": "Run Claude Code to generate implementation",
    "impl-repair.yml": "Run Claude Code to repair implementation",
}
PROMPTS = {
    "impl-generate.yml": ROOT / "prompts" / "workflow-prompts" / "impl-generate-claude.md",
    "impl-repair.yml": ROOT / "prompts" / "workflow-prompts" / "impl-repair-claude.md",
}
WORKFLOWS = sorted(SESSIONS)


def _libraries(condition: str) -> set[str]:
    """The libraries of a step's `contains(fromJSON('[…]'), …)` condition."""
    match = re.search(r"fromJSON\('(\[.+?\])'\)", condition)
    assert match, condition
    return set(json.loads(match.group(1)))


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_every_interactive_library_gets_the_check_before_its_session(workflow: str) -> None:
    names = _names(workflow)
    assert names.index(SETUP) < names.index(PREPARE) < names.index(SESSIONS[workflow])
    assert _libraries(_step(workflow, PREPARE)["if"]) == set(INTERACTIVE_LIBRARIES)
    python = {library for library in INTERACTIVE_LIBRARIES if LIBRARY_LANGUAGES[library] == "python"}
    assert _libraries(_step(workflow, SETUP)["if"]) == python


@pytest.mark.parametrize("workflow", WORKFLOWS)
@pytest.mark.parametrize("name", [SETUP, PREPARE])
def test_the_check_never_costs_the_run(workflow: str, name: str) -> None:
    step = _step(workflow, name)
    assert step["continue-on-error"] is True and step["timeout-minutes"] <= 8
    assert "id" not in step  # no later step can key a decision on it
    assert "exit 1" not in str(step.get("run", ""))


def test_adopt_mode_starts_no_session_and_needs_no_check() -> None:
    for name in (SETUP, PREPARE):
        assert "steps.inputs.outputs.source_ref == ''" in _step("impl-generate.yml", name)["if"]


@pytest.mark.parametrize("workflow", WORKFLOWS)
def test_the_prompt_runs_the_copy_at_its_path(workflow: str) -> None:
    assert _step(workflow, PREPARE)["env"]["PAGE"] == SESSION_COPY
    text = PROMPTS[workflow].read_text(encoding="utf-8")
    assert f"node {SESSION_COPY}/{SCRIPT}" in text
    assert "--library={LIBRARY}" in text


@pytest.mark.parametrize("shell", SHELLS, ids=["bash-e", "pipefail"])
@pytest.mark.parametrize("workflow", WORKFLOWS)
class TestPrepare:
    def _run(self, tmp_path: Path, workflow: str, shell: list[str], *, sha: str | None = None, packages: bool = True):
        workspace, copy = tmp_path / "workspace", tmp_path / "page-check"
        (workspace / SCRIPT).parent.mkdir(parents=True)
        (workspace / SCRIPT).write_text("// the ref's script\n", encoding="utf-8")
        _git(workspace, "init", "-q", "-b", "main")
        _git(workspace, "add", "-A")
        _git(workspace, "commit", "-q", "-m", "one")
        head = _git(workspace, "rev-parse", "HEAD")
        # The pull request branch may carry an older or a changed script; the copy never comes from it.
        (workspace / SCRIPT).write_text("// the workspace's script\n", encoding="utf-8")
        if packages:
            (workspace / "node_modules" / "playwright").mkdir(parents=True)
        (copy / "stale").mkdir(parents=True)
        done = subprocess.run(
            [*shell, str(_step(workflow, PREPARE)["run"])],
            cwd=workspace,
            env=_env(PAGE=str(copy), GITHUB_WORKSPACE=str(workspace), GITHUB_SHA=sha or head),
            capture_output=True,
            text=True,
        )
        assert done.returncode == 0, done.stdout + done.stderr
        return done, workspace, copy

    def test_the_copy_is_the_refs_script_beside_the_installed_packages(self, tmp_path, workflow, shell):
        done, workspace, copy = self._run(tmp_path, workflow, shell)
        assert "::notice::page check" in done.stdout
        assert (copy / SCRIPT).read_text(encoding="utf-8") == "// the ref's script\n"
        assert (copy / "node_modules").resolve() == (workspace / "node_modules").resolve()
        assert not (copy / "stale").exists()

    @pytest.mark.parametrize("missing", [{"sha": "0" * 40}, {"packages": False}], ids=["ref", "packages"])
    def test_without_the_script_or_the_packages_nothing_is_left(self, tmp_path, workflow, shell, missing):
        done, _, copy = self._run(tmp_path, workflow, shell, **missing)
        assert "::warning::the page check found no script" in done.stdout
        assert not copy.exists()

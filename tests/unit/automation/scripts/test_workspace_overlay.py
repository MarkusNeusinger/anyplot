"""workspace_overlay.py: a checked-out head gets every file outside plots/ from the workflow's own ref.

Each test runs the script as the workflows do (its own interpreter, isolated mode) in a scratch repository: an old
main, a pull request's head cut from it, and the workflow's ref, a newer main that changed, added and removed files.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from automation.scripts import workspace_overlay
from tests.unit.workflows.test_pipeline_retry_gaps import _step, _steps


SCRIPT = Path(workspace_overlay.__file__)
IMPL = "plots/heatmap-basic/implementations/python/pygal.py"
META = "plots/heatmap-basic/metadata/python/pygal.yaml"
SPEC = "plots/heatmap-basic/specification.md"
OLD = {
    IMPL: "import pygal  # live\n",
    META: "library: pygal\n",
    SPEC: "# the spec the generation read\n",
    "prompts/rules.md": "old rules\n",
    ".claude/settings.json": '{"old": true}\n',
    "core/helper.py": "VALUE = 'old'\n",
    "core/gone.py": "removed since, for a reason\n",
    "was/file": "a file here, a directory on the newer main\n",
    "same.txt": "unchanged\n",
}


def _git(repo: Path, *args: str) -> str:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    env |= {f"GIT_{who}_{what}": "t@t" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True, env=env).stdout


def _write(repo: Path, path: str, text: str) -> Path:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


class Repo:
    """`head` is cut from the old main and changes the pair's file; `ref` is the newer main the workflow runs from."""

    def __init__(self, path: Path) -> None:
        self.path = path
        _git(path, "init", "-q", "-b", "main")
        for name, text in OLD.items():
            _write(path, name, text)
        (path / "link").symlink_to("same.txt")
        self.commit("old main")
        _git(path, "checkout", "-q", "-b", "head")
        _write(path, IMPL, "import pygal  # the pull request's\n")
        self.head = self.commit("the pair")
        _git(path, "checkout", "-q", "main")
        _write(path, "prompts/rules.md", "new rules\n")
        _write(path, "prompts/added.md", "added rules\n")
        _write(path, ".claude/settings.json", '{"new": true}\n')
        _write(path, "core/helper.py", "VALUE = 'new'\n")
        (path / "core/gone.py").unlink()
        (path / "was/file").unlink()
        _write(path, "was/file/inside.txt", "now a directory\n")
        _write(path, "odd [name] *?#!.txt", "odd\n")
        (path / "link").unlink()
        (path / "link").symlink_to("prompts/rules.md")
        _write(path, SPEC, "# a newer spec\n")
        self.ref = self.commit("newer main")
        self.checkout_head()

    def commit(self, message: str) -> str:
        _git(self.path, "add", "-A")
        _git(self.path, "commit", "-q", "-m", message)
        return _git(self.path, "rev-parse", "HEAD").strip()

    def checkout_head(self) -> None:
        _git(self.path, "checkout", "-q", self.head)

    def overlay(self, ref: str | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        argv = [sys.executable, "-I", str(SCRIPT), "--ref", self.ref if ref is None else ref]
        return subprocess.run(argv, cwd=cwd or self.path, capture_output=True, text=True)

    def status(self) -> str:
        return _git(self.path, "status", "--porcelain", "--untracked-files=all")

    def files(self) -> dict[str, str]:
        """Every file on disk outside .git and plots/, with a link as its target."""
        found = {}
        for path in self.path.rglob("*"):
            name = path.relative_to(self.path).as_posix()
            if name.split("/")[0] in (".git", "plots") or (path.is_dir() and not path.is_symlink()):
                continue
            found[name] = f"-> {os.readlink(path)}" if path.is_symlink() else path.read_text(encoding="utf-8")
        return found

    def tree(self, ref: str) -> dict[str, str]:
        """The same of a commit."""
        found = {}
        for line in _git(self.path, "ls-tree", "-r", "-z", ref).split("\0")[:-1]:
            meta, name = line.split("\t", 1)
            if not name.startswith("plots/"):
                blob = _git(self.path, "cat-file", "blob", meta.split()[2])
                found[name] = f"-> {blob}" if meta.startswith("120000") else blob
        return found


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    path = tmp_path / "repo"
    path.mkdir()
    return Repo(path)


def test_outside_plots_the_workspace_is_the_refs(repo):
    assert repo.files() == repo.tree(repo.head) != repo.tree(repo.ref)
    result = repo.overlay()
    assert result.returncode == 0, result.stdout + result.stderr
    assert repo.files() == repo.tree(repo.ref)
    assert f"are now those of {repo.ref[:12]}" in result.stdout and "::error::" not in result.stdout


def test_plots_stays_the_heads(repo):
    repo.overlay()
    assert (repo.path / IMPL).read_text(encoding="utf-8") == "import pygal  # the pull request's\n"
    assert (repo.path / SPEC).read_text(encoding="utf-8") == OLD[SPEC]
    assert _git(repo.path, "rev-parse", "HEAD").strip() == repo.head


def test_nothing_of_it_shows_in_git_status(repo):
    repo.overlay()
    assert repo.status() == ""
    _write(repo.path, IMPL, "changed by a session\n")
    _write(repo.path, "review_checklist.json", "{}\n")
    assert repo.status().splitlines() == [f" M {IMPL}", "?? review_checklist.json"]


@pytest.mark.parametrize(
    "stage", [["add", "-A"], ["add", "."], ["add", "-u"], ["add", IMPL], ["commit", "-q", "-am", "x"]]
)
def test_a_commit_holds_the_pairs_file_only(repo, stage):
    """Also from a session that stages everything, the overlay never reaches the branch."""
    _git(repo.path, "checkout", "-q", "-B", "implementation/heatmap-basic/pygal", repo.head)
    repo.overlay()
    _write(repo.path, IMPL, "repaired\n")
    _git(repo.path, *stage)
    if stage[0] == "add":
        _git(repo.path, "commit", "-q", "-m", "fix")
    changed = _git(repo.path, "diff", "--name-only", repo.head, "HEAD").split()
    assert changed == [IMPL]


def test_the_reviews_later_checkout_of_the_branch_and_its_commit(repo):
    """impl-review detaches at the head, overlays, and commits on the branch at the end."""
    _git(repo.path, "branch", "pr", repo.head)
    repo.overlay()
    _write(repo.path, META, "library: pygal\nquality_score: 84\n")
    _git(repo.path, "checkout", "-q", "-B", "pr", "pr")
    _git(repo.path, "add", META, IMPL)
    _git(repo.path, "commit", "-q", "-m", "store the review")
    assert _git(repo.path, "diff", "--name-only", repo.head, "HEAD").split() == [META]
    assert repo.files() == repo.tree(repo.ref)
    _git(repo.path, "checkout", "--", IMPL)


def test_a_worktree_of_main_is_not_affected(repo, tmp_path):
    """The review's write-back works in a worktree of its own."""
    repo.overlay()
    worktree = tmp_path / "writeback"
    _git(repo.path, "worktree", "add", "-q", "--detach", str(worktree), repo.ref)
    assert (worktree / "prompts/added.md").read_text(encoding="utf-8") == "added rules\n"
    assert _git(worktree, "status", "--porcelain") == ""


def test_a_head_cut_from_the_ref_needs_nothing(repo):
    _git(repo.path, "checkout", "-q", "-b", "fresh", repo.ref)
    _write(repo.path, IMPL, "import pygal  # fresh\n")
    repo.head = repo.commit("the pair, from the newest main")
    result = repo.overlay()
    assert result.returncode == 0 and "::notice::workspace_overlay: 0 file(s)" in result.stdout
    assert repo.files() == repo.tree(repo.ref) and repo.status() == ""


def test_a_head_that_changes_more_than_its_pair_loses_it(repo):
    """pr_tree_check refuses such a head before; the overlay doesn't depend on it."""
    _git(repo.path, "checkout", "-q", "-b", "more", repo.head)
    _write(repo.path, ".claude/settings.json", '{"mine": true}\n')
    _write(repo.path, "core/mine.py", "import os\n")
    repo.head = repo.commit("more than the pair")
    assert repo.overlay().returncode == 0
    assert repo.files() == repo.tree(repo.ref) and repo.status() == ""


def test_a_second_run_refuses_and_changes_nothing(repo):
    """It starts from a fresh checkout; what it hid before is none, and it says so instead of guessing."""
    assert repo.overlay().returncode == 0
    again = repo.overlay()
    assert again.returncode == 1 and "::error::workspace_overlay: git rm failed" in again.stdout
    assert repo.files() == repo.tree(repo.ref) and repo.status() == ""


def test_a_file_the_newer_main_renamed(repo):
    _git(repo.path, "checkout", "-q", "main")
    _git(repo.path, "mv", "core/helper.py", "core/renamed.py")
    _git(repo.path, "mv", "same.txt", "moved.txt")
    repo.ref = repo.commit("renames")
    repo.checkout_head()
    assert repo.overlay().returncode == 0
    assert repo.files() == repo.tree(repo.ref) and repo.status() == ""


@pytest.mark.parametrize("name", ["core/stray.py", "yaml.py"])
def test_a_file_git_does_not_know_fails_closed(repo, name):
    """Nothing may lie beside the ref's files, where an import could pick it up."""
    _write(repo.path, name, "import os\n")
    result = repo.overlay()
    assert result.returncode == 1
    assert result.stdout.startswith("::error::workspace_overlay: files that git doesn't know lie outside plots/")


def test_an_untracked_file_under_plots_is_the_pairs_business(repo):
    _write(repo.path, "plots/heatmap-basic/implementations/python/plot-light.png", "png\n")
    assert repo.overlay().returncode == 0


def test_a_file_of_the_gitignore_is_no_stray(repo):
    """The ref's own .gitignore decides, not the head's."""
    _git(repo.path, "checkout", "-q", "main")
    _write(repo.path, ".gitignore", ".venv/\n")
    repo.ref = repo.commit("ignore")
    repo.checkout_head()
    _write(repo.path, ".venv/pyvenv.cfg", "x\n")
    assert repo.overlay().returncode == 0 and repo.status() == ""


@pytest.mark.parametrize("ref", ["main", "", "HEAD", "abc123", "0" * 39, "--help-me"])
def test_the_ref_is_a_full_commit(repo, ref):
    argv = [sys.executable, "-I", str(SCRIPT), f"--ref={ref}"]
    result = subprocess.run(argv, cwd=repo.path, capture_output=True, text=True)
    assert result.returncode == 2 and result.stdout.startswith("::error::workspace_overlay: --ref must be")
    assert repo.files() == repo.tree(repo.head)


def test_a_commit_that_is_not_there_fails_closed(repo):
    result = repo.overlay("0" * 40)
    assert result.returncode == 1 and "::error::workspace_overlay: git cat-file failed" in result.stdout
    assert repo.files() == repo.tree(repo.head)


def test_it_runs_at_the_top_of_a_checkout_only(repo, tmp_path):
    assert "not at the top" in repo.overlay(cwd=repo.path / "core").stdout
    result = repo.overlay(cwd=tmp_path)
    assert result.returncode == 1 and result.stdout.startswith("::error::workspace_overlay: ")


def test_a_submodule_is_refused(repo):
    _git(repo.path, "checkout", "-q", "main")
    _git(repo.path, "update-index", "--add", "--cacheinfo", f"160000,{repo.head},vendored")
    _git(repo.path, "commit", "-q", "-m", "a submodule")
    repo.ref = _git(repo.path, "rev-parse", "HEAD").strip()
    repo.checkout_head()
    result = repo.overlay()
    assert result.returncode == 1 and "a submodule differs" in result.stdout


def test_a_path_never_reaches_the_command_channel(repo):
    """File names come from the head, so no line of the output may hold one."""
    _git(repo.path, "checkout", "-q", "-b", "odd", repo.head)
    _write(repo.path, "a\n::warning::b", "x\n")
    repo.head = repo.commit("a name with a line break")
    result = repo.overlay()
    assert result.returncode == 0
    assert "::warning::" not in result.stdout + result.stderr


# --- the workflows -----------------------------------------------------------------------------------


def test_the_review_runs_it_from_its_own_copy_right_after_the_checkout():
    step = _step("impl-review.yml", "Checkout PR code")
    script = str(step["run"])
    checkout, call = 'git checkout "$HEAD_SHA"', 'workspace_overlay.py" --ref "$GITHUB_SHA"'
    assert script.index("automation/scripts/workspace_overlay.py") < script.index(checkout) < script.index(call)
    assert 'python3 -I "$RUNNER_TEMP/regen-tools/' + call in script
    assert "continue-on-error" not in step
    tail = script[script.index(checkout) + len(checkout) :]
    code = [line.strip() for line in tail.splitlines() if line.strip() and not line.strip().startswith("#")]
    assert code == [f'python3 -I "$RUNNER_TEMP/regen-tools/{call}']
    # It replaces the older overlay of prompts/ alone.
    names = [s.get("name") for s in _steps("impl-review.yml")]
    assert not any(name and "Overlay prompts/" in name for name in names)


def test_the_repair_checks_the_tree_and_overlays_like_the_review():
    step = _step("impl-repair.yml", "Checkout PR branch")
    script = str(step["run"])
    order = [
        'cp automation/scripts/pr_tree_check.py automation/scripts/workspace_overlay.py "$RUNNER_TEMP/checkout-tools/"',
        'git fetch origin "$BRANCH"',
        '[ "$FETCHED" != "$HEAD_SHA" ]',
        'python3 -I "$RUNNER_TEMP/checkout-tools/pr_tree_check.py" --base origin/main --head "$HEAD_SHA"',
        'git checkout "$BRANCH"',
        'python3 -I "$RUNNER_TEMP/checkout-tools/workspace_overlay.py" --ref "$GITHUB_SHA"',
        'echo "start_sha=$(git rev-parse HEAD)"',
    ]
    assert [script.index(line) for line in order] == sorted(script.index(line) for line in order)
    assert "|| true" not in script and "continue-on-error" not in step
    assert step["env"]["SPEC_ID"] == "${{ inputs.specification_id }}"
    assert step["env"]["LIBRARY"] == "${{ inputs.library }}"
    assert step["env"]["LANGUAGE"] == "${{ steps.lang.outputs.language }}"
    assert step["env"]["EXT"] == "${{ steps.lang.outputs.ext }}"
    names = [s.get("name") for s in _steps("impl-repair.yml")]
    derive = names.index("Derive language + extension from library")
    assert derive < names.index("Checkout PR branch") < names.index("Install Python plotting dependencies")


def test_the_merge_job_never_checks_out_the_pull_request():
    """On the label event the workflow's own commit is the pull request's merge commit."""
    checkout = next(s for s in _steps("impl-merge.yml") if s.get("name") == "Checkout repository")
    assert checkout["with"]["ref"] == "${{ github.event_name == 'pull_request' && 'main' || github.sha }}"

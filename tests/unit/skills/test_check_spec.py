"""The collector and the workflow script that check a new spec after its first full run.

No test opens the bucket or runs a form checker: the renders are small invented pictures, and the catalogue is a
throwaway repository under `tmp_path`.
"""

from __future__ import annotations

import importlib
import json
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from PIL import Image

from core.constants import LIBRARIES_METADATA


REPO_ROOT = Path(__file__).resolve().parents[3]
SKILL_DIR = REPO_ROOT / ".claude" / "skills" / "audit-catalogue"
LIBRARIES = {str(library["id"]) for library in LIBRARIES_METADATA}
FRESH = datetime(2026, 12, 22, 21, 0, tzinfo=UTC)
METADATA = """\
quality_score: 88
generated_by: claude-opus
updated: '2026-12-22T20:59:00Z'
review:
  criteria_checklist:
    visual: {items: [{id: VQ-01, score: 6, max: 8}, {id: VQ-02, score: 6, max: 6}]}
  weaknesses: ['A cut title', 'Suggestion: a softer grid']
"""


@pytest.fixture(scope="module")
def check_spec():
    sys.path.insert(0, str(SKILL_DIR))
    try:
        yield importlib.import_module("check_spec")
    finally:
        sys.path.remove(str(SKILL_DIR))


@pytest.fixture
def catalogue_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, check_spec) -> Path:
    """A repository that holds the spec in matplotlib and muix, with the bucket and the form check replaced."""
    repo = tmp_path / "repo"
    files = {
        "plots/a-spec/specification.md": "# a-spec\n",
        "plots/a-spec/implementations/python/matplotlib.py": "x = 1\ny = 2\n",
        "plots/a-spec/metadata/python/matplotlib.yaml": METADATA,
        "plots/a-spec/implementations/javascript/muix.tsx": "const x = 1;\n",
        "plots/a-spec/metadata/javascript/muix.yaml": METADATA,
    }
    for path, text in files.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text, encoding="utf-8")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    for command in (["init", "-q", "-b", "main"], ["add", "."], ["commit", "-q", "-m", "one"]):
        subprocess.run([*git, *command], check=True)

    def picture(url: str, target: Path) -> bool:
        Image.new("RGB", (320, 180), "#009E73").save(target)
        return True

    monkeypatch.setattr(check_spec.catalogue, "REPO_ROOT", repo)
    monkeypatch.setattr(check_spec, "form_record", lambda pair, code, specification: ("pass", []))
    monkeypatch.setattr(check_spec, "download", picture)
    names = ("plot-light.png", "plot-dark.png", "plot-light_800.webp", "plot-dark_800.webp")
    monkeypatch.setattr(
        check_spec, "check_renders", lambda pairs, _: {pair: dict.fromkeys(names, (200, FRESH)) for pair in pairs}
    )
    return repo


def test_a_check_covers_every_registered_library(check_spec) -> None:
    pairs = check_spec.all_pairs("a-spec")

    assert {pair.library for pair in pairs} == LIBRARIES
    assert len(pairs) == len(LIBRARIES)
    assert set(check_spec.FORM_CHECKERS) == {pair.language for pair in pairs}


def test_the_workflow_script_names_the_registered_libraries() -> None:
    script = (SKILL_DIR / "check_spec.js").read_text(encoding="utf-8")
    groups = script[script.index("const GROUPS = [") : script.index("const known")]

    named = re.findall(r"'([a-z0-9]+)'", groups)
    assert sorted(named) == sorted(LIBRARIES)


def test_the_collector_writes_the_files_and_reports_the_gap(
    check_spec, catalogue_repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "check"

    assert check_spec.main(["a-spec", "--out", str(out), "--ref", "main"]) == 1  # 13 libraries are missing

    rows = {row["library"]: row for row in json.loads((out / "table.json").read_text(encoding="utf-8"))}
    assert set(rows) == LIBRARIES
    assert rows["matplotlib"]["score"] == 88
    assert rows["matplotlib"]["lost"] == ["VQ-01 6/8"]
    assert rows["matplotlib"]["defects"] == ["A cut title"]
    assert rows["matplotlib"]["stale"] == []
    assert rows["seaborn"] == {"library": "seaborn", "language": "python", "missing": True}
    assert (out / "code" / "muix.tsx").read_text(encoding="utf-8") == "const x = 1;\n"
    assert (out / "specification.md").exists() and (out / "sheet-light.png").exists()
    printed = capsys.readouterr().out
    assert "matplotlib  88 form=pass lines=2 lost=VQ-01 6/8 stale=-" in printed
    assert re.search(r"^seaborn +MISSING$", printed, re.MULTILINE)


def test_a_second_run_leaves_no_file_of_a_library_that_is_gone(
    check_spec, catalogue_repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "check"
    present = [check_spec.Pair.parse("a-spec/matplotlib"), check_spec.Pair.parse("a-spec/muix")]
    monkeypatch.setattr(check_spec, "all_pairs", lambda spec: present)
    assert check_spec.main(["a-spec", "--out", str(out), "--ref", "main"]) == 0
    assert (out / "img" / "muix-dark.png").exists()

    git = ["git", "-C", str(catalogue_repo), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run([*git, "rm", "-q", "-r", "plots/a-spec/metadata/javascript"], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "two"], check=True)

    assert check_spec.main(["a-spec", "--out", str(out), "--ref", "main"]) == 1
    assert not list(out.glob("*/muix*"))
    assert (out / "img" / "matplotlib-dark.png").exists()


def test_an_old_or_missing_render_is_named(check_spec, catalogue_repo: Path, tmp_path: Path) -> None:
    pair = check_spec.Pair.parse("a-spec/matplotlib")
    for name in ("code", "meta", "img"):
        (tmp_path / name).mkdir()
    old = datetime(2026, 12, 1, tzinfo=UTC)
    heads = {"plot-light.png": (200, old), "plot-dark.png": (404, None)}

    row = check_spec.gather(pair, "x = 1\n", METADATA, heads, tmp_path)

    assert any(entry.startswith("plot-light.png modified 2026-12-01") for entry in row["stale"])
    assert "plot-dark.png: HTTP 404" in row["stale"]


def test_the_collector_refuses_a_checkout_and_an_unknown_spec(
    check_spec, catalogue_repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert check_spec.main(["a-spec", "--out", str(catalogue_repo / "check"), "--ref", "main"]) == 2
    assert "inside a git checkout" in capsys.readouterr().err
    assert not (catalogue_repo / "check").exists()

    assert check_spec.main(["no-such-spec", "--out", str(tmp_path / "check"), "--ref", "main"]) == 2
    assert "no spec no-such-spec" in capsys.readouterr().err

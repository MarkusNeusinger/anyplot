"""The agents tests read a pair's pinned catalogue snapshot where its fixture case pins one (`conftest.py`)."""

import json

from agents.anyplot.dev_fixture import CASES_DIR, REPO_ROOT, snapshot_from_repo


def test_a_pinned_pair_reads_its_case_snapshot() -> None:
    pinned = json.loads((CASES_DIR / "scatter-basic-matplotlib" / "snapshot.json").read_text(encoding="utf-8"))
    assert snapshot_from_repo("scatter-basic", "matplotlib").model_dump() == pinned


def test_a_pair_without_a_pinned_case_reads_the_catalogue_file() -> None:
    code = (REPO_ROOT / "plots" / "scatter-basic" / "implementations" / "r" / "ggplot2.R").read_text(encoding="utf-8")
    assert snapshot_from_repo("scatter-basic", "ggplot2").code.strip() in code

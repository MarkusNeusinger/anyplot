"""The weekly regen review's collector: rows, flags, sample and digest, without GitHub."""

from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from automation.scripts import review_retest_metrics as metrics
from automation.scripts.regen_gate import render_record_marker


REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = REPO_ROOT / ".claude" / "skills" / "review-regen-week" / "collect_week.py"


@pytest.fixture(scope="module")
def cw():
    spec = importlib.util.spec_from_file_location("collect_week", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _record(**overrides: Any) -> dict[str, Any]:
    record = {
        "v": 1,
        "pr": 100,
        "spec": "bar-basic",
        "lib": "matplotlib",
        "model": "claude-opus-5",
        "prev_model": "claude-opus-5",
        "prev_stored": 88,
        "prev_rescored": 85,
        "new": 87,
        "verdict": "merge",
        "code": "merge",
        "improvements": {"total": 1, "visible": 1, "carriers": 1, "carriers_pn": 0, "unverified": 0, "code": 0},
        "regressions": 0,
        "at": "2026-10-07T03:00:00Z",
    }
    record.update(overrides)
    return record


def _review_body(score: int, deduct: str | None = None, defect: bool = True) -> str:
    items = []
    for cid in metrics.CRITERIA_IDS:
        top = 4
        value = top - 1 if cid == deduct else top
        items.append(f"- [x] {cid}: item ({value}/{top})")
    weakness = f"- {deduct} (both): too small → larger." if deduct and defect else "- Suggestion: none."
    return (
        f"## AI Review - Attempt 1/3\n\n### Score: {score}/100\n\n"
        + "\n".join(items)
        + f"\n\n### Weaknesses\n{weakness}\n\n### Verdict\n"
    )


def _comments(record: dict[str, Any] | None, review: str | None) -> list[dict[str, Any]]:
    comments = []
    if review:
        comments.append({"login": "claude[bot]", "at": "2026-10-07T03:00:00Z", "body": review})
    if record:
        body = "## Regeneration\n[impl-review](https://github.com/o/r/actions/runs/4242)\n\n" + render_record_marker(
            record
        )
        comments.append({"login": "github-actions[bot]", "at": "2026-10-07T03:01:00Z", "body": body})
    return comments


def _pull(
    number: int = 100, lib: str = "matplotlib", labels: tuple[str, ...] = ("regen", "regen:improved"), state="MERGED"
):
    return {
        "number": number,
        "headRefName": f"implementation/bar-basic/{lib}",
        "labels": [{"name": name} for name in labels],
        "state": state,
        "createdAt": "2026-10-07T02:30:00Z",
    }


PAIR = [{"name": "regen-pair-100-1", "expired": False}]


class TestRows:
    def test_merge_with_a_carrier_has_no_flags(self, cw):
        row = cw.build_row(_pull(), _comments(_record(), _review_body(87)), None, PAIR)
        assert row["verdict"] == "merge" and row["review_run"] == 4242
        assert row["flags"] == []
        assert row["renders"]["light"].endswith("/plots/bar-basic/python/matplotlib/plot-light.png")

    def test_render_url_uses_the_library_language(self, cw):
        assert "/plots/bar-basic/r/ggplot2/" in cw.render_urls("bar-basic", "ggplot2")["dark"]

    def test_merge_without_carrier_or_code_fix_is_flagged(self, cw):
        record = _record(improvements={"carriers": 0, "carriers_pn": 0, "code": 0})
        row = cw.build_row(_pull(), _comments(record, None), None, PAIR)
        assert "merge_without_carrier" in row["flags"]

    def test_code_path_merge_is_not_flagged(self, cw):
        record = _record(improvements={"carriers": 0, "carriers_pn": 0, "code": 1})
        row = cw.build_row(_pull(), _comments(record, None), None, PAIR)
        assert "merge_without_carrier" not in row["flags"]

    @pytest.mark.parametrize("code", ["adapt_identity", "adapt_form", "change_request_identity", "score_floor"])
    def test_a_merge_whose_code_names_its_path_is_not_flagged(self, cw, code):
        record = _record(code=code, improvements={"carriers": 0, "carriers_pn": 0, "code": 0})
        row = cw.build_row(_pull(), _comments(record, None), None, PAIR)
        assert row["code"] == code and "merge_without_carrier" not in row["flags"]

    def test_merge_carried_only_by_p_items(self, cw):
        record = _record(improvements={"carriers": 2, "carriers_pn": 2, "code": 0})
        assert "merge_pn_only" in cw.build_row(_pull(), _comments(record, None), None, PAIR)["flags"]

    def test_silent_deduction_from_the_review_comment(self, cw):
        silent = cw.build_row(_pull(), _comments(_record(), _review_body(87, "VQ-01", defect=False)), None, PAIR)
        named = cw.build_row(_pull(), _comments(_record(), _review_body(87, "VQ-01", defect=True)), None, PAIR)
        assert silent["silent"] == ["VQ-01"] and "silent" in silent["flags"]
        assert named["silent"] == [] and "silent" not in named["flags"]

    def test_keep_with_a_big_drop_and_a_stranded_writeback(self, cw):
        record = _record(
            verdict="keep", code="no_defect_improvement", prev_stored=96, prev_rescored=81, writeback="opened"
        )
        pull = _pull(labels=("regen", "regen:kept"), state="CLOSED")
        stranded = cw.build_row(pull, _comments(record, None), {"number": 5, "merged": False}, PAIR)
        merged = cw.build_row(pull, _comments(record, None), {"number": 5, "merged": True}, PAIR)
        assert {"big_drop", "writeback_stranded"} <= set(stranded["flags"])
        assert "writeback_stranded" not in merged["flags"]

    @pytest.mark.parametrize(
        ("prev_model", "stored", "flagged"),
        [
            ("claude-opus-5", 85, True),  # same judge: 4 points is a real change
            ("claude-sonnet-4-6", 90, False),  # the Opus offset alone
            ("claude-sonnet-4-6", 96, True),  # far past the offset
            ("n/a", 90, False),
        ],
    )
    def test_big_drop_depends_on_the_judge(self, cw, prev_model, stored, flagged):
        record = _record(
            verdict="keep", code="no_defect_improvement", prev_model=prev_model, prev_stored=stored, prev_rescored=81
        )
        row = cw.build_row(_pull(labels=("regen", "regen:kept")), _comments(record, None), None, PAIR)
        assert ("big_drop" in row["flags"]) is flagged

    def test_writeback_failure_codes_are_flagged(self, cw):
        record = _record(verdict="keep", code="no_visible_improvement", writeback="invalid")
        row = cw.build_row(_pull(labels=("regen", "regen:kept")), _comments(record, None), None, PAIR)
        assert "writeback_invalid" in row["flags"]

    def test_no_rescore_is_not_a_writeback_failure(self, cw):
        record = _record(verdict="keep", code="regen_json_invalid", writeback="no_rescore")
        row = cw.build_row(_pull(labels=("regen", "regen:kept")), _comments(record, None), None, PAIR)
        assert "regen_json_invalid" in row["flags"]
        assert not [f for f in row["flags"] if f.startswith("writeback_")]

    def test_a_note_writeback_is_no_failure_but_can_strand(self, cw):
        """A kept repair round's note-only write-back is opened like a re-score's: unmerged, it is stranded."""
        record = _record(
            verdict="keep", code="regression", writeback="note", follow_up_of=11900, follow_up_kind="repair"
        )
        row = cw.build_row(_pull(labels=("regen", "regen:kept")), _comments(record, None), None, PAIR)
        assert "writeback_note" not in row["flags"]
        assert "writeback_stranded" in row["flags"]

    def test_open_pr_without_record_is_stuck_and_forced_is_not(self, cw):
        stuck = cw.build_row(_pull(labels=("regen",), state="OPEN"), [], None, [])
        forced = cw.build_row(_pull(labels=("regen:forced",), state="OPEN"), [], None, [])
        assert "stuck" in stuck["flags"]
        assert forced["forced"] and forced["flags"] == []

    def test_a_fresh_open_pr_is_pending_not_stuck(self, cw):
        now = datetime(2026, 10, 7, 4, 0, tzinfo=timezone.utc)  # 90 minutes after createdAt
        row = cw.build_row(_pull(labels=("regen",), state="OPEN"), [], None, [], now=now)
        assert row["flags"] == ["pending"]

    def test_a_record_from_before_carriers_is_not_a_merge_without_carrier(self, cw):
        record = _record(improvements={"total": 1, "visible": 1})
        row = cw.build_row(_pull(), _comments(record, None), None, PAIR)
        assert "merge_without_carrier" not in row["flags"]

    def test_a_merged_writeback_wins_over_a_closed_attempt(self, cw):
        listed = [
            {"number": 12, "headRefName": "review-writeback/bar-basic/d3/100", "state": "MERGED", "mergedAt": "x"},
            {"number": 11, "headRefName": "review-writeback/bar-basic/d3/100", "state": "CLOSED", "mergedAt": None},
            {"number": 13, "headRefName": "feature/other", "state": "OPEN", "mergedAt": None},
        ]
        assert cw.map_writebacks(listed) == {100: {"number": 12, "state": "MERGED", "merged": True}}

    def test_a_marker_posted_by_someone_else_is_ignored(self, cw):
        comments = [{"login": "someone", "at": "1", "body": render_record_marker(_record())}]
        assert cw.gate_record(comments) == (None, None)

    def test_missing_pair_artifact_is_flagged(self, cw):
        assert "no_pair_artifact" in cw.build_row(_pull(), _comments(_record(), None), None, [])["flags"]

    @pytest.mark.parametrize("code", ["render_mismatch", "render_unverified"])
    def test_a_render_hash_keep_has_no_pair_to_miss(self, cw, code):
        """The review never ran, so nothing was staged for the pair: that is the design, not a miss."""
        record = _record(verdict="keep", code=code)
        pull = _pull(labels=("regen", "regen:kept"), state="CLOSED")
        assert "no_pair_artifact" not in cw.build_row(pull, _comments(record, None), None, [])["flags"]


class TestFollowUps:
    """Follow-up regenerations: each row names its predecessor, and the summary counts both kinds."""

    def _marker(self, kind: str, pr: int) -> dict[str, Any]:
        from automation.scripts.regen_follow_up import render_marker

        return {
            "login": "github-actions[bot]",
            "at": "2026-10-07T04:00:00Z",
            "body": render_marker(kind, pr, "bar-basic", "altair"),
        }

    def _rows(self, cw):
        winner = _record(pr=300, lib="altair", defect_lines=2, follow_up_trigger="repair")
        follow_up = _record(
            pr=301,
            lib="altair",
            verdict="keep",
            code="no_defect_improvement",
            writeback="follow_up",
            defect_lines=1,
            follow_up_trigger="none",
            follow_up_of=300,
            follow_up_kind="repair",
        )
        kept = _record(
            pr=302, lib="bokeh", verdict="keep", code="regression", writeback="opened", follow_up_trigger="retry"
        )
        return [
            cw.build_row(_pull(300, "altair"), [*_comments(winner, None), self._marker("repair", 300)], None, PAIR),
            cw.build_row(
                _pull(301, "altair", ("regen", "regen:kept"), "CLOSED"), _comments(follow_up, None), None, PAIR
            ),
            cw.build_row(_pull(302, "bokeh", ("regen", "regen:kept"), "CLOSED"), _comments(kept, None), None, PAIR),
        ]

    def test_rows_pair_each_follow_up_with_its_predecessor(self, cw):
        winner, follow_up, kept = self._rows(cw)
        assert (winner["follow_up_trigger"], winner["follow_up_marked"], winner["defect_lines"]) == ("repair", True, 2)
        assert (follow_up["follow_up_of"], follow_up["follow_up_kind"]) == (300, "repair")
        assert not any(f.startswith("writeback_") for f in follow_up["flags"])  # a follow-up never writes back
        assert (kept["follow_up_trigger"], kept["follow_up_marked"]) == ("retry", False)

    def test_summary_and_digest(self, cw):
        rows = self._rows(cw)
        summary = cw.summarize(rows, {}, None)
        assert summary["follow_ups"] == {
            "repair": {"triggered": 1, "marked": 1, "decided": 1, "merged": 0},
            "retry": {"triggered": 1, "marked": 0, "decided": 0, "merged": 0},
        }
        text = cw.render_markdown(summary, rows, [], None)
        assert "| Repair rounds: triggered / marked / decided / merged | – | 1 / 1 / 1 / 0 |" in text
        assert "keep (no_defect_improvement), repair of #300" in text

    def test_follow_ups_stay_out_of_merge_rate_and_drift(self, cw):
        """A follow-up re-scores a file reviewed hours before: a test-retest, not the gate's population."""
        rows = self._rows(cw)
        summary = cw.summarize(rows, {}, None)
        # Two primaries: the winner (merge) and the kept bokeh (keep); the follow-up is apart.
        assert (summary["decisions"], summary["follow_up_decisions"]) == (3, 1)
        assert (summary["merges"], summary["keeps"], summary["merge_rate"]) == (1, 1, 0.5)
        follow_up = cw.build_row(
            _pull(303, "d3", ("regen", "regen:kept"), "CLOSED"),
            _comments(
                _record(
                    pr=303,
                    lib="d3",
                    prev_stored=80,
                    prev_rescored=80,
                    verdict="keep",
                    code="regression",
                    writeback="follow_up",
                    follow_up_of=299,
                    follow_up_kind="retry",
                    follow_up_trigger="none",
                ),
                None,
            ),
            None,
            PAIR,
        )
        assert cw.summarize([*rows, follow_up], {}, None)["rescore_drift_mean"] == summary["rescore_drift_mean"]

    def test_only_the_workflows_marker_counts_as_marked(self, cw):
        pasted = {**self._marker("repair", 300), "login": "someone"}
        winner = _record(pr=300, lib="altair", defect_lines=2, follow_up_trigger="repair")
        row = cw.build_row(_pull(300, "altair"), [*_comments(winner, None), pasted], None, PAIR)
        assert row["follow_up_marked"] is False


SWAP_PATCH = """@@ -1,6 +1,4 @@
 import matplotlib.pyplot as plt
-import numpy as np
-np.random.seed(42)
-tips = np.random.gamma(2.0, 3.0, 200)
+import seaborn as sns
+tips = sns.load_dataset("tips")
 fig, ax = plt.subplots(figsize=(16, 9))"""


class TestDataSource:
    """A regeneration that adds an example-dataset loader has changed its data source."""

    @pytest.mark.parametrize(
        ("line", "loader"),
        [
            ('tips = sns.load_dataset("tips")', "seaborn load_dataset"),
            ("X, y = load_iris(return_X_y=True)", "scikit-learn dataset"),
            ("housing = fetch_california_housing()", "scikit-learn dataset"),
            ("df = px.data.gapminder()", "plotly data"),
            ("from vega_datasets import data", "vega_datasets"),
            ("from bokeh.sampledata.iris import flowers", "bokeh sampledata"),
            ("df = sm.datasets.get_rdataset('Duncan').data", "statsmodels datasets"),
            ("data(mtcars)", "R data()"),
            ('data("iris", package = "datasets")', "R data()"),
            ("df <- datasets::airquality", "R dataset package"),
            ("library(palmerpenguins)", "R dataset package"),
            ("df <- gapminder::gapminder", "R dataset package"),
            ('iris = RDatasets.dataset("datasets", "iris")', "RDatasets"),
            ('d3.csv("https://example.org/flights.csv")', "remote data file"),
            ("const url = `https://example.org/us-states.geojson`;", "remote data file"),
            ('topo = "https://cdn.example.org/world-110m.topojson?v=2"', "remote data file"),
            ("using VegaDatasets", "vega_datasets"),
            ("covtype = fetch_covtype()", "scikit-learn dataset"),
        ],
    )
    def test_each_loader_is_recognised_when_added(self, cw, line, loader):
        language = "r" if loader in cw.R_ONLY_LOADERS else "python"
        assert cw.added_loaders(f"@@ -1 +1 @@\n-x = 1\n+{line}", language) == [loader]

    @pytest.mark.parametrize("language", ["python", "javascript", "julia", None])
    def test_r_syntax_counts_in_r_only(self, cw, language):
        """A ``data(rows)`` helper or a ``library(gapminder)`` line outside R loads no R dataset."""
        patch = "@@ -1 +1,2 @@\n-x = 1\n+values = data(rows)\n+library(gapminder)"
        assert cw.added_loaders(patch, language) == []
        assert cw.added_loaders(patch, "r") == ["R data()", "R dataset package"]

    @pytest.mark.parametrize(
        "line",
        [
            "X, y = make_blobs(n_samples=300, random_state=42)",  # drawn in memory, like invented data
            "df = pd.DataFrame(data={'x': x})",
            "svg.selectAll('rect').data(rows)",
            "chart.data(values)",
            'title = "scatter-basic · matplotlib · anyplot.ai"',
            # pdp-basic bokeh and pygal (#13838, #13841): a legend label, not R's data().
            '    legend_label="Training data (rug)",',
            "prices = fetch_prices(ticker)",  # a helper of the plot's own, not scikit-learn
            '  "$schema": "https://vega.github.io/schema/vega-lite/v5.json",',
            '# df = sns.load_dataset("tips") would download; the data below is invented',
            "// see https://example.org/flights.csv for the real series",
            " * from vega_datasets import data",
        ],
    )
    def test_invented_data_and_lookalikes_are_no_loader(self, cw, line):
        assert cw.added_loaders(f"@@ -1 +1 @@\n-x = 1\n+{line}", "python") == []
        # A legend label is no R data() in R either.
        if "Training data" in line:
            assert cw.added_loaders(f"@@ -1 +1 @@\n-x = 1\n+{line}", "r") == []

    def test_a_loader_the_predecessor_had_is_no_change(self, cw):
        reworded = '@@ -1 +1 @@\n-tips = sns.load_dataset("tips")\n+data = sns.load_dataset("tips")'
        assert cw.added_loaders(reworded, "python") == []
        in_context = '@@ -1,2 +1,3 @@\n tips = sns.load_dataset("tips")\n+penguins = sns.load_dataset("penguins")'
        assert cw.added_loaders(in_context, "python") == []

    def test_a_removed_line_starting_with_two_dashes_is_read(self, cw):
        # GitHub's patch has no file headers: `---` is a removed R or SQL comment line's diff.
        assert cw.added_loaders("@@ -1,2 +1,1 @@\n--- data(mtcars) --\n+data(mtcars)", "r") == []

    def test_the_patch_is_the_new_implementation_file(self, cw, monkeypatch, capsys):
        files = [
            {"filename": "plots/bar-basic/implementations/matplotlib.py", "status": "removed", "patch": "-x = 1"},
            {"filename": "plots/bar-basic/metadata/python/matplotlib.yaml", "status": "modified", "patch": "+a: 1"},
            {"filename": "plots/bar-basic/implementations/python/matplotlib.py", "status": "added", "patch": "+y = 2"},
        ]
        monkeypatch.setattr(cw, "_gh", lambda args: "\n".join(json.dumps(f) for f in files))
        assert cw.implementation_patch(100, "bar-basic", "matplotlib") == "+y = 2"
        files[2].pop("patch")  # GitHub omits the diff of a very large file
        assert cw.implementation_patch(100, "bar-basic", "matplotlib") is None
        assert "GitHub shows no diff" in capsys.readouterr().err

    def test_a_failed_files_call_leaves_the_source_unknown(self, cw, monkeypatch, capsys):
        def fail(args):
            raise cw.subprocess.CalledProcessError(1, ["gh", *args])

        monkeypatch.setattr(cw, "_gh", fail)
        assert cw.implementation_patch(100, "bar-basic", "matplotlib") is None
        assert "#100: the changed files could not be read" in capsys.readouterr().err

    def test_no_patch_is_unknown_not_zero(self, cw):
        assert cw.added_loaders(None, "python") is None
        row = cw.build_row(_pull(), _comments(_record(), _review_body(87)), None, PAIR)
        assert row["data_source_added"] is None and "data_source_added" not in row["flags"]

    def test_the_row_flags_it_and_the_metric_counts_it(self, cw):
        swapped = cw.build_row(_pull(), _comments(_record(), _review_body(87)), None, PAIR, patch=SWAP_PATCH)
        assert swapped["data_source_added"] == ["seaborn load_dataset"]
        assert "data_source_added" in swapped["flags"]
        kept = cw.build_row(_pull(101), _comments(_record(pr=101), _review_body(87)), None, PAIR, patch="")
        assert kept["data_source_added"] == [] and kept["flags"] == []
        summary = cw.summarize([swapped, kept], {}, None)
        assert summary["flags"]["data_source_added"] == 1
        text = cw.render_markdown(summary, [swapped, kept], [], None)
        assert "| Data source changed (example-dataset loader added) | 0 | 1 |" in text


class TestAggregate:
    def _rows(self, cw):
        rows = []
        for i, (lib, new) in enumerate([("altair", 91), ("bokeh", 84), ("d3", 84)]):
            record = _record(pr=200 + i, lib=lib, new=new)
            rows.append(cw.build_row(_pull(200 + i, lib), _comments(record, _review_body(new)), None, PAIR))
        return rows

    def test_identical_vectors_within_a_spec(self, cw):
        groups = cw.identical_vectors(self._rows(cw))
        assert groups == [{"spec": "bar-basic", "libs": ["altair", "bokeh", "d3"]}]

    def test_summary_counts(self, cw):
        summary = cw.summarize(self._rows(cw), {"daily-regen.yml": {"success": 1}}, None)
        assert summary["merges"] == 3 and summary["merge_rate"] == 1.0
        assert summary["at_or_above_90"] == 1 and summary["flags"]["high_score"] == 1
        assert summary["rescore_drift_mean"] == -3.0

    def test_sample_is_seeded_and_includes_every_suspicious_row(self, cw):
        rows = self._rows(cw)
        rows[1]["flags"].append("merge_pn_only")  # a merge carried only by P items is always opened
        first, second = cw.render_sample(rows, "2026-10-01"), cw.render_sample(rows, "2026-10-01")
        assert first == second
        assert 201 in first[0] and first[1] == []

    @staticmethod
    def _decided(pr: int, flags: list[str], artifact: bool = True) -> dict[str, Any]:
        return {"pr": pr, "verdict": "merge", "flags": flags, "pair_artifacts": [f"regen-pair-{pr}-1"] * artifact}

    def test_suspicious_rows_come_first_then_random_fill_to_the_cap(self, cw):
        rows = [self._decided(1, ["big_drop"]), self._decided(2, ["merge_pn_only"])]
        rows += [self._decided(pr, []) for pr in range(10, 40)]
        sample, not_opened = cw.render_sample(rows, "2026-10-07")
        assert len(sample) == cw.SAMPLE_CAP and sample[:2] == [2, 1]  # tier order, not PR order
        assert sample[2:] == sorted(sample[2:]) and not_opened == []

    def test_over_the_cap_the_highest_tiers_win_and_the_rest_is_listed(self, cw):
        rows = [self._decided(pr, ["high_score"]) for pr in range(100, 110)]  # lowest tier
        rows += [self._decided(pr, ["merge_without_carrier"]) for pr in range(200, 205)]  # gate oddities
        rows += [self._decided(pr, ["big_drop"]) for pr in range(300, 303)]
        rows += [self._decided(pr, ["merge_pn_only"]) for pr in range(400, 402)]
        rows += [self._decided(pr, []) for pr in range(500, 510)]  # never reached
        sample, not_opened = cw.render_sample(rows, "2026-10-07")
        assert sample == [400, 401, 300, 301, 302, 200, 201, 202, 203, 204, 100, 101, 102, 103, 104]
        assert not_opened == [105, 106, 107, 108, 109]  # ties break by PR number

    def test_rows_without_a_pair_artifact_are_never_sampled(self, cw):
        rows = [self._decided(1, ["merge_pn_only"], artifact=False), self._decided(2, [], artifact=False)]
        rows.append(self._decided(3, []))
        assert cw.render_sample(rows, "2026-10-07") == ([3], [])

    def test_not_opened_is_listed_in_the_digest(self, cw):
        rows = self._rows(cw)
        text = cw.render_markdown(cw.summarize(rows, {}, None), rows, [200], None, not_opened=[201, 202])
        assert "Suspicious but not opened (over the cap): #201, #202" in text

    def test_markdown_digest_with_last_week(self, cw):
        rows = self._rows(cw)
        summary = cw.summarize(rows, {}, 12.5)
        text = cw.render_markdown(summary, rows, [200], previous=summary)
        assert "| Merge rate | 5–50 % | 100 % | 100 % |" in text
        assert "| #200 ◆ | bar-basic / altair |" in text
        assert "$12" in text or "$13" in text

    def test_records_without_newer_keys_render_as_dashes(self, cw):
        record = _record(improvements={"carriers": 1})
        row = cw.build_row(_pull(), _comments(record, None), None, PAIR)
        text = cw.render_markdown(cw.summarize([row], {}, None), [row], [], None)
        assert "1 (–, –)" in text and "None" not in text


def test_only_open_prs_come_back_from_last_week(cw):
    rows = [
        {"pr": 1, "state": "MERGED", "verdict": "merge"},
        {"pr": 2, "state": "CLOSED", "verdict": None, "forced": True},  # a finished forced regen
        {"pr": 3, "state": "OPEN", "verdict": None},
    ]
    assert cw.previously_reported(rows) == {1, 2}


def test_a_missing_previous_file_fails_fast(cw, tmp_path):
    with pytest.raises(SystemExit):
        cw.main(["--since", "2026-10-01", "--out", str(tmp_path / "w.json"), "--previous", str(tmp_path / "nope.json")])


def test_previous_summary_with_missing_keys_still_renders(cw, tmp_path):
    rows = []
    summary = cw.summarize(rows, {}, None)
    text = cw.render_markdown(summary, rows, [], previous={"regen_prs": 3})
    assert "| Regen PRs (specs) |" in text
    json.dumps(summary)  # the summary is what --out stores


class TestSessionCost:
    """A job log's cost: the workflows' `claude-cost` lines, else Claude Code's own lines."""

    # What a job log holds since the cost step: Claude Code's own result line,
    # the step's script as the runner echoes it, and the line it printed.
    LOG = """\
2026-10-31T02:30:00.0Z   "total_cost_usd": 0.2931,
2026-10-31T02:30:01.0Z line="claude-cost step=${CLAUDE_STEP} auth=${CLAUDE_AUTH_MODE} model=${model:-n/a} total_cost_usd=${cost:-n/a}"
2026-10-31T02:30:01.1Z claude-cost step=impl-generate auth=api model=claude-sonnet-5-5 total_cost_usd=0.2931
2026-10-31T02:40:00.0Z claude-cost step=impl-generate/retry auth=api model=n/a total_cost_usd=n/a
"""

    def test_cost_lines_win_and_carry_the_credential(self, cw):
        assert cw.log_cost(self.LOG) == {"api": 0.2931}

    def test_federation_is_api_credits_too(self, cw):
        log = "claude-cost step=impl-review auth=oidc model=claude-opus-5-5 total_cost_usd=1.1\n"
        assert cw.log_cost(log) == {"oidc": 1.1}
        assert set(cw.API_MODES) == {"api", "oidc"}

    def test_the_second_subscription_is_read_and_is_no_api_credit(self, cw):
        log = "claude-cost step=impl-generate auth=subscription-2 model=claude-sonnet-5-5 total_cost_usd=0.4\n"
        assert cw.log_cost(log) == {"subscription-2": 0.4}
        assert "subscription-2" not in cw.API_MODES

    def test_an_older_log_counts_as_subscription(self, cw):
        assert cw.log_cost('  "total_cost_usd": 1.1,\n  "total_cost_usd": 0.4\n') == {"subscription": 1.5}

    def test_the_digest_names_the_api_part(self, cw):
        assert "| Session cost (USD) | – | $42 (API $30) |" in cw.render_markdown(
            cw.summarize([], {}, 42.0, 30.0), [], [], None
        )
        assert "| Session cost (USD) | – | $42 |" in cw.render_markdown(cw.summarize([], {}, 42.0, 0.0), [], [], None)

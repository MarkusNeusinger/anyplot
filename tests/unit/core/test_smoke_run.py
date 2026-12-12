"""Tests for core/smoke_run.py: the perturbation smoke run, the render pair and the generator's self-check.

The fixtures are the bar-grouped example of docs/concepts/adaptable-code.md (it passes) and a
variant with a fixed bar width, an unguarded index into the second-largest bar and a callout
typed as "Near-tie in Q3" (it fails). Every run uses the light theme only and a minimal spec,
so the module stays at a few seconds and needs no network.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import pytest

from automation.scripts.impl_header import replace_js_header
from core import smoke_run
from core.smoke_run import (
    SmokeRun,
    code_sha256,
    execute,
    execution_env,
    line_map,
    main,
    pair,
    pair_exit_code,
    run,
    selfcheck,
    stale_labels,
    traceback_error,
)
from tests.catalogue_pin import PINNED_PLOTS


FIXTURES = Path(__file__).parent / "fixtures" / "adaptability"
PASSING = (FIXTURES / "bar_grouped_matplotlib.py").read_text(encoding="utf-8")
SPEC = """# bar-grouped: Grouped Bar Chart

## Data

- `category` (categorical) - Labels for each group of bars on the x-axis
- `group` (categorical) - The different series being compared (creates side-by-side bars)
- `value` (numeric) - Heights of the bars

## Notes

- Minimal spec for the smoke-run tests.
"""
LIGHT = ("light",)


def _replace(source: str, old: str, new: str) -> str:
    assert source.count(old) == 1, old
    return source.replace(old, new)


FAILING = _replace(
    _replace(
        _replace(PASSING, "width = 0.8 / len(table.columns)", "width = 0.25"),
        "if len(table.columns) > 1:\n",
        "if True:\n",
    ),
    'f"Near-tie in {table.index[tie]}"',
    '"Near-tie in Q3"',
)
SECOND_LARGEST_LINE = FAILING.splitlines().index("    gaps = ranked[:, -1] - ranked[:, -2]") + 1
STATIC_FAILING = _replace(
    FAILING,
    'IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]',
    'IMPRINT = ["#009E73", "#C475FD", "#4467A3"]',
)
"""The failing variant with three palette positions, which the static palette rule rejects."""


def _catalogue(root: Path, source: str, library: str = "matplotlib", spec_id: str = "bar-grouped") -> Path:
    """`plots/<spec>/implementations/python/<library>.py` with its specification.md under `root`."""
    spec_dir = root / "plots" / spec_id
    impl = spec_dir / "implementations" / "python" / f"{library}.py"
    impl.parent.mkdir(parents=True, exist_ok=True)
    (spec_dir / "specification.md").write_text(SPEC, encoding="utf-8")
    impl.write_text(source, encoding="utf-8")
    return impl


@pytest.fixture(scope="module")
def passing_run(tmp_path_factory: pytest.TempPathFactory) -> SmokeRun:
    return run(_catalogue(tmp_path_factory.mktemp("pass"), PASSING), themes=LIGHT)


@pytest.fixture(scope="module")
def failing_run(tmp_path_factory: pytest.TempPathFactory) -> SmokeRun:
    return run(_catalogue(tmp_path_factory.mktemp("fail"), FAILING), themes=LIGHT)


def _result(smoke: SmokeRun, name: str) -> dict[str, object]:
    (found,) = [result for result in smoke.results if result["name"] == name]
    return found


class TestRun:
    def test_the_example_passes_every_binding_perturbation(self, passing_run: SmokeRun) -> None:
        record = passing_run.to_dict()
        assert (record["status"], record["why"], record["failed"]) == ("pass", "-", [])
        assert passing_run.exit_code() == 0
        assert record["shape"] == "table" and record["color_role"] == "group" and record["static_status"] == "pass"
        assert record["sample"] == {
            "status": "pass",
            "rows": 12,
            "columns": {"category": "Quarter", "group": "Product line", "value": "Sales (thousand USD)"},
            "error": None,
            "line": None,
        }
        names = [result["name"] for result in passing_run.results]
        assert names[:7] == [
            "renamed",
            "more_categories",
            "fewer_categories",
            "single_group",
            "fewer_rows",
            "more_rows",
            "scaled",
        ]
        assert set(names[7:]) <= {"missing_number", "missing_nullable"}
        assert _result(passing_run, "renamed")["canvas"] == {"light": "3200x1800"}
        assert _result(passing_run, "renamed")["stale_labels"] == []

    def test_the_record_carries_the_pinned_fields(self, passing_run: SmokeRun) -> None:
        record = passing_run.to_dict()
        assert record["v"] == 1 and record["tool"] == "core.smoke_run run" and record["checker_version"] == 2
        assert (record["spec"], record["library"], record["language"], record["themes"]) == (
            "bar-grouped",
            "matplotlib",
            "python",
            ["light"],
        )
        assert record["code_sha256"] == code_sha256(PASSING)
        for result in passing_run.results:
            assert set(result) == {
                "name",
                "description",
                "advisory",
                "status",
                "rows",
                "theme",
                "error",
                "line",
                "code",
                "canvas",
                "stale_labels",
                "seconds",
                "peak_mb",
            }
        json.dumps(record)  # serializable as it stands

    def test_an_unguarded_second_largest_index_fails_the_single_group(self, failing_run: SmokeRun) -> None:
        # The design's point: this draft passes every static rule, only the smoke run finds the crash.
        assert failing_run.to_dict()["static_status"] == "pass"
        assert (failing_run.status, failing_run.why) == ("fail", "perturbation_failed")
        assert failing_run.exit_code() == 1
        single = _result(failing_run, "single_group")
        assert single["status"] == "fail" and single["theme"] == "light"
        assert str(single["error"]).startswith("IndexError")
        assert single["line"] == SECOND_LARGEST_LINE  # the original source's line, not the smoke file's
        assert single["code"] == "gaps = ranked[:, -1] - ranked[:, -2]"
        assert "single_group" in failing_run.failed

    def test_a_typed_callout_is_a_stale_label_on_renamed_data(self, failing_run: SmokeRun) -> None:
        renamed = _result(failing_run, "renamed")
        assert renamed["status"] == "fail" and renamed["line"] is None
        assert renamed["stale_labels"] == ["Near-tie in Q3"]
        assert renamed["error"] == "stale label: 'Near-tie in Q3' shows the retired category 'Q3'"
        assert renamed["canvas"] == {"light": "3200x1800"}  # the render itself was fine

    def test_the_summary_names_each_failure(self, failing_run: SmokeRun) -> None:
        lines = failing_run.summary()
        assert lines[0].startswith("smoke_run bar-grouped matplotlib: fail (perturbation_failed): ")
        (single,) = [line for line in lines if line.startswith("  single_group")]
        assert f"FAIL  line {SECOND_LARGEST_LINE}: IndexError" in single
        assert single.endswith("|  gaps = ranked[:, -1] - ranked[:, -2]")

    def test_a_block_without_df_fails_the_sample(self, tmp_path: Path) -> None:
        source = _replace(PASSING, "df = pd.DataFrame(\n", "frame = pd.DataFrame(\n")
        smoke = run(_catalogue(tmp_path, source), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.results) == ("fail", "sample_failed", [])
        assert smoke.sample is not None and smoke.sample["status"] == "fail"
        assert "binds no df" in str(smoke.sample["error"])

    def test_a_raising_block_reports_its_line(self, tmp_path: Path) -> None:
        source = _replace(PASSING, "df = pd.DataFrame(\n", "raise ValueError('no sample')\ndf = pd.DataFrame(\n")
        smoke = run(_catalogue(tmp_path, source), themes=LIGHT)
        assert smoke.why == "sample_failed" and smoke.sample is not None
        assert smoke.sample["error"] == "ValueError: no sample"
        assert smoke.sample["line"] == source.splitlines().index("raise ValueError('no sample')") + 1

    def test_skip_if_static_fails_runs_nothing(self, tmp_path: Path) -> None:
        smoke = run(_catalogue(tmp_path, STATIC_FAILING), themes=LIGHT, skip_if_static_fails=True)
        assert (smoke.status, smoke.why, smoke.results, smoke.sample) == ("skipped", "static_failed", [], None)
        assert smoke.to_dict()["static_status"] == "fail" and smoke.exit_code() == 0

    @pytest.mark.parametrize(
        ("spec_id", "why"), [("maze-circular", "shape:generated"), ("choropleth-basic", "shape:excluded")]
    )
    def test_shapes_without_a_table_skip_without_probing(self, tmp_path: Path, spec_id: str, why: str) -> None:
        impl = _catalogue(tmp_path, PASSING)
        smoke = run(impl, spec_id=spec_id, themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.sample) == ("skipped", why, None)

    def test_a_table_sample_with_nothing_to_perturb_has_its_own_reason(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Not `shape:table`: the shape has tables, only this sample yields none."""
        monkeypatch.setattr(smoke_run, "perturbations", lambda *_args, **_kwargs: [])
        smoke = run(_catalogue(tmp_path, PASSING), themes=LIGHT)
        assert (smoke.status, smoke.why, smoke.results) == ("skipped", "no_perturbations:table", [])
        assert smoke.sample is not None and smoke.sample["status"] == "pass"  # the probe ran
        assert smoke.exit_code() == 0

    def test_no_block_is_skipped(self, tmp_path: Path) -> None:
        source = _replace(PASSING, "# Plot: reads only df", "# Drawing: reads only df")
        smoke = run(_catalogue(tmp_path, source), themes=LIGHT)
        assert (smoke.status, smoke.why) == ("skipped", "no_block")

    def test_other_languages_are_not_python(self, tmp_path: Path) -> None:
        impl = tmp_path / "ggplot2.R"
        impl.write_text("library(ggplot2)\n", encoding="utf-8")
        smoke = run(impl)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "not_python", 0)
        assert smoke.to_dict()["language"] == "r"

    @pytest.mark.parametrize(
        ("file_name", "library", "python", "message"),
        [
            ("missing.py", "matplotlib", None, "cannot read the source"),
            ("plot.py", None, None, "pass --library"),
            ("plot.py", "excel", None, "unknown library"),
            ("plot.py", "matplotlib", "/nonexistent/python", "no Python interpreter"),
        ],
    )
    def test_a_run_that_cannot_happen_is_a_runner_error(
        self, tmp_path: Path, file_name: str, library: str | None, python: str | None, message: str
    ) -> None:
        spec = _catalogue(tmp_path, PASSING).parents[2] / "specification.md"
        source = tmp_path / file_name
        if file_name == "plot.py":
            source.write_text(PASSING, encoding="utf-8")
        smoke = run(source, spec_path=spec, library=library, python=python)
        assert (smoke.status, smoke.why, smoke.exit_code()) == ("skipped", "runner_error", 2)
        assert message in str(smoke.error)
        assert smoke.to_dict()["error"] == smoke.error

    def test_the_cli_writes_the_record_and_exits_by_status(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out = tmp_path / "out" / "smoke.json"
        impl = tmp_path / "ggplot2.R"
        impl.write_text("library(ggplot2)\n", encoding="utf-8")
        assert main(["run", str(impl), "--out", str(out)]) == 0
        assert json.loads(out.read_text(encoding="utf-8"))["why"] == "not_python"
        assert main(["run", str(tmp_path / "nothing.py"), "--library", "matplotlib", "--out", str(out)]) == 2
        record = json.loads(out.read_text(encoding="utf-8"))
        assert (record["status"], record["why"]) == ("skipped", "runner_error")
        assert "smoke_run" in capsys.readouterr().out


class TestPair:
    def test_the_same_source_renders_identical(self, tmp_path: Path) -> None:
        new, prev = tmp_path / "new" / "matplotlib.py", tmp_path / "prev" / "matplotlib.py"
        for path in (new, prev):
            path.parent.mkdir()
            path.write_text(PASSING, encoding="utf-8")
        out = tmp_path / "adapt"
        record = pair(new, prev, out, themes=LIGHT)
        assert (record["status"], record["why"], pair_exit_code(record)) == ("identical", "-", 0)
        assert (out / "new" / "plot-light.png").is_file() and (out / "prev" / "plot-light.png").is_file()
        identity = record["identity"]
        assert isinstance(identity, dict) and identity["light"]["fraction"] == 0.0 and identity["light"]["passed"]
        new_side = record["new"]
        assert isinstance(new_side, dict) and new_side["code_sha256"] == code_sha256(PASSING)
        assert new_side["renders"]["light"]["status"] == "ok" and new_side["renders"]["light"]["size"] == [3200, 1800]

    def test_another_palette_is_different(self, tmp_path: Path) -> None:
        new, prev = tmp_path / "matplotlib.py", tmp_path / "prev" / "matplotlib.py"
        new.write_text(PASSING, encoding="utf-8")
        prev.parent.mkdir()
        prev.write_text(_replace(PASSING, 'IMPRINT = ["#009E73"', 'IMPRINT = ["#000000"'), encoding="utf-8")
        record = pair(new, prev, tmp_path / "adapt", themes=LIGHT)
        assert (record["status"], record["why"], pair_exit_code(record)) == ("different", "identity_light", 1)

    def test_a_failing_predecessor_is_an_error(self, tmp_path: Path) -> None:
        new, prev = tmp_path / "matplotlib.py", tmp_path / "prev" / "matplotlib.py"
        new.write_text(PASSING, encoding="utf-8")
        prev.parent.mkdir()
        prev.write_text("raise SystemExit('broken predecessor')\n", encoding="utf-8")
        record = pair(new, prev, tmp_path / "adapt", themes=LIGHT)
        assert (record["status"], record["why"], record["identity"]) == ("error", "prev_render_failed", None)
        assert pair_exit_code(record) == 2
        prev_side = record["prev"]
        assert isinstance(prev_side, dict) and "broken predecessor" in str(prev_side["error"])
        assert not (tmp_path / "adapt" / "prev" / "plot-light.png").exists()

    def test_a_non_python_library_is_an_error(self, tmp_path: Path) -> None:
        record = pair(tmp_path / "ggplot2.R", tmp_path / "prev.R", tmp_path / "adapt", themes=LIGHT)
        assert (record["status"], record["why"], pair_exit_code(record)) == ("error", "new_render_failed", 2)


class TestSelfcheck:
    def test_attempts_are_logged_and_counted(self, tmp_path: Path, passing_run: SmokeRun) -> None:
        impl = _catalogue(tmp_path, PASSING)
        log, static, smoke = tmp_path / "log.jsonl", tmp_path / "static.json", tmp_path / "smoke.json"
        for attempt in (1, 2):
            code, lines = selfcheck(impl, log=log, static_out=static, smoke_out=smoke, runner=lambda _: passing_run)
            assert code == 0
            assert lines[-1] == f"selfcheck attempt {attempt}: pass"
        entries = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        assert [entry["attempt"] for entry in entries] == [1, 2]
        assert entries[0]["static"] == "pass" and entries[0]["smoke"] == "pass" and entries[0]["failed"] == []
        assert entries[0]["code_sha256"] == code_sha256(PASSING)
        assert set(entries[0]) == {
            "at",
            "attempt",
            "code_sha256",
            "static",
            "classes",
            "advisory",
            "smoke",
            "smoke_why",
            "failed",
            "advisory_failed",
        }
        assert entries[0]["smoke_why"] == "-"
        assert json.loads(static.read_text(encoding="utf-8"))["status"] == "pass"
        assert json.loads(smoke.read_text(encoding="utf-8"))["status"] == "pass"

    def test_a_static_failure_fails_the_selfcheck(self, tmp_path: Path, passing_run: SmokeRun) -> None:
        impl = _catalogue(tmp_path, STATIC_FAILING)
        log = tmp_path / "log.jsonl"
        code, lines = selfcheck(
            impl,
            log=log,
            static_out=tmp_path / "static.json",
            smoke_out=tmp_path / "smoke.json",
            runner=lambda _: passing_run,
        )
        assert code == 1
        entry = json.loads(log.read_text(encoding="utf-8"))
        assert entry["static"] == "fail" and "palette" in entry["classes"]
        assert any(line.startswith("CQ-01 (code):") for line in lines)

    def test_a_skipped_shape_passes_but_a_failed_smoke_run_does_not(
        self, tmp_path: Path, failing_run: SmokeRun
    ) -> None:
        impl = _catalogue(tmp_path, PASSING)
        paths = {"log": tmp_path / "log.jsonl", "static_out": tmp_path / "s.json", "smoke_out": tmp_path / "m.json"}
        skipped = SmokeRun(impl, "matplotlib", LIGHT, status="skipped", why="shape:generated")
        assert selfcheck(impl, runner=lambda _: skipped, **paths)[0] == 0
        assert selfcheck(impl, runner=lambda _: failing_run, **paths)[0] == 1

    @pytest.mark.parametrize(
        ("why", "code"),
        [
            ("shape:network", 0),
            ("no_perturbations:table", 0),  # nothing the model can fix
            ("no_perturbations:matrix", 0),
            ("no_block", 1),
            ("static_failed", 1),
            ("runner_error", 2),
        ],
    )
    def test_which_skips_pass_the_selfcheck(self, tmp_path: Path, why: str, code: int) -> None:
        impl = _catalogue(tmp_path, PASSING)
        paths = {"log": tmp_path / "log.jsonl", "static_out": tmp_path / "s.json", "smoke_out": tmp_path / "m.json"}
        skipped = SmokeRun(impl, "matplotlib", LIGHT, status="skipped", why=why)
        assert selfcheck(impl, runner=lambda _: skipped, **paths)[0] == code
        assert json.loads(paths["log"].read_text(encoding="utf-8"))["smoke_why"] == why

    def test_an_unknown_file_name_is_an_input_error(self, tmp_path: Path) -> None:
        assert selfcheck(tmp_path / "plot.py", log=tmp_path / "log.jsonl")[0] == 2


class TestHelpers:
    def test_code_sha256_ignores_the_header(self) -> None:
        rescored = PASSING.replace("Quality: pending | Created: 2026-10-23", "Quality: 91/100 | Updated: 2026-11-02")
        assert rescored != PASSING and code_sha256(rescored) == code_sha256(PASSING)
        assert code_sha256(PASSING + "\nprint(1)\n") != code_sha256(PASSING)
        assert code_sha256("x = 1\n") == code_sha256("\n\nx = 1")

    def test_code_sha256_ignores_leading_r_roxygen_header(self) -> None:
        body = "library(ggplot2)\ndf <- data.frame(x = 1:4, y = c(3, 1, 4, 2))\n"
        pending = (
            "#' anyplot.ai\n"
            "#' line-basic: Basic Line Plot\n"
            "#' Library: ggplot2 3.5.1 | R 4.4.1\n"
            "#' Quality: pending | Created: 2026-10-29\n\n" + body
        )
        scored = (
            "#' anyplot.ai\n"
            "#' line-basic: Basic Line Plot\n"
            "#' Library: ggplot2 4.0.3 | R 4.6.1\n"
            "#' Quality: 82/100 | Updated: 2026-12-05\n" + body
        )
        crlf = "#' anyplot.ai\r\n#' Quality: 82/100 | Updated: 2026-12-05\r\n\r\n" + body
        assert code_sha256(pending) == code_sha256(scored) == code_sha256(body) == code_sha256(crlf)
        assert code_sha256("#' anyplot.ai\n#' Quality: pending") == code_sha256("")
        assert code_sha256("#' anyplot.ai\n#' Quality: pending\n") == code_sha256("")
        # Code edits, plain # comments, and #' comments after a blank line or code must change the hash.
        assert code_sha256(scored.replace("c(3, 1, 4, 2)", "c(3, 1, 4, 9)")) != code_sha256(scored)
        assert code_sha256("# Theme tokens\nx <- 1\n") != code_sha256("# Other tokens\nx <- 1\n")
        assert code_sha256("# Theme tokens\nx <- 1\n") != code_sha256("x <- 1\n")
        assert code_sha256("#' anyplot.ai\n# Data\nx <- 1\n") != code_sha256("#' anyplot.ai\n# Plot\nx <- 1\n")
        assert code_sha256("\n#' after blank line\nx <- 1\n") != code_sha256("x <- 1\n")
        assert code_sha256("#' anyplot.ai\nx <- 1\n#' doc a\nf <- function() 1\n") != code_sha256(
            "#' anyplot.ai\nx <- 1\n#' doc b\nf <- function() 1\n"
        )

    def _rewrite_julia_header(self, content: str, score: int = 82) -> str:
        """impl-review.yml's ``language == "julia"`` header writer, verbatim."""
        new_header = (
            "# anyplot.ai\n"
            "# box-basic: Basic Box Plot\n"
            "# Library: makie 0.24.16 | Julia 1.13.4\n"
            f"# Quality: {score}/100 | Updated: 2026-12-07"
        )
        pattern = r"\A(?:#(?:[ \t][^\n]*|)\n)+"
        if re.match(pattern, content):
            return re.sub(pattern, new_header + "\n", content, count=1)
        return new_header + "\n" + content

    def test_code_sha256_ignores_leading_julia_header_run(self) -> None:
        body = "using CairoMakie, DataFrames\ndf = DataFrame(x = 1:4, y = [3, 1, 4, 2])\n"
        pending = (
            "# anyplot.ai\n"
            "# box-basic: Basic Box Plot\n"
            "# Library: makie 0.24.12 | Julia 1.13.1\n"
            "# Quality: pending | Created: 2026-11-27\n\n" + body
        )
        rewritten = self._rewrite_julia_header(pending)
        with_adjacent_comments = (
            "# anyplot.ai\n"
            "# box-basic: Basic Box Plot\n"
            "# Library: makie 0.24.12 | Julia 1.13.1\n"
            "# Quality: pending | Created: 2026-11-27\n"
            "# Extra note right below header that impl-review swallows\n"
            "#\n"
            "#\tTab-indented note\n\n" + body
        )
        rewritten_adjacent = self._rewrite_julia_header(with_adjacent_comments)
        assert "# Extra note" not in rewritten_adjacent
        headerless_rewritten = self._rewrite_julia_header(body)
        assert (
            code_sha256(pending, "julia")
            == code_sha256(rewritten, "julia")
            == code_sha256(with_adjacent_comments, "julia")
            == code_sha256(rewritten_adjacent, "julia")
            == code_sha256(headerless_rewritten, "julia")
            == code_sha256(body, "julia")
        )
        # Every shape hashes the same before and after the writer: the rule strips exactly the run it replaces.
        crlf = "# anyplot.ai\r\n#\r\n# Quality: 82/100 | Updated: 2026-12-07\r\n\r\n" + body
        block_below = "# anyplot.ai\n# Quality: pending\n#= keep me =#\n" + body
        shebang_below = "# anyplot.ai\n# Quality: pending\n#!/usr/bin/env julia\n" + body
        nospace_below = "# anyplot.ai\n# Quality: pending\n#nospace\n" + body
        unanchored = "# box-basic: Basic Box Plot\n# Quality: pending | Created: 2026-12-07\n\n" + body
        docstring_first = '"""Notes on the data."""\n' + body
        shapes = [
            crlf,
            block_below,
            shebang_below,
            nospace_below,
            unanchored,
            docstring_first,
            "# anyplot.ai",
            "# anyplot.ai\n#",
            "# anyplot.ai\r\n#\r",
            "# anyplot.ai\n# Quality: pending",
            "# anyplot.ai\n# Quality: pending\n",
        ]
        for shape in shapes:
            assert code_sha256(shape, "julia") == code_sha256(self._rewrite_julia_header(shape), "julia"), shape
        # What is no header stays in the hash: block comments, shebangs, `#` without a space, a docstring.
        assert code_sha256(block_below, "julia") != code_sha256(block_below.replace("keep me", "changed"), "julia")
        assert code_sha256(shebang_below, "julia") != code_sha256(body, "julia")
        assert code_sha256(nospace_below, "julia") != code_sha256(body, "julia")
        assert code_sha256(docstring_first, "julia") != code_sha256(body, "julia")
        # Code changes and comments separated from the header by a blank line change the hash.
        assert code_sha256(rewritten.replace("[3, 1, 4, 2]", "[3, 1, 4, 9]"), "julia") != code_sha256(
            rewritten, "julia"
        )
        assert code_sha256("# anyplot.ai\n\n# Data\nx = 1\n", "julia") != code_sha256(
            "# anyplot.ai\n\n# Plot\nx = 1\n", "julia"
        )
        for rel_path in (
            "acf-pacf/implementations/julia/makie.jl",
            "box-basic/implementations/julia/makie.jl",
            "sparkline-basic/implementations/julia/makie.jl",
        ):
            catalogue_text = (PINNED_PLOTS / rel_path).read_text(encoding="utf-8")
            assert code_sha256(catalogue_text, "julia") == code_sha256(
                self._rewrite_julia_header(catalogue_text, score=93), "julia"
            )

    def test_code_sha256_applies_the_julia_rule_only_for_julia(self) -> None:
        """A generated R or Python file can open with the same `# anyplot.ai` lines; it keeps its own rule."""
        opening = "# anyplot.ai\n# surface-basic: Basic Surface Plot\n# Library: ggplot2 | R\n\nlibrary(ggplot2)\n"
        assert code_sha256(opening, "julia") == code_sha256("library(ggplot2)\n", "julia")
        for language in (None, "python", "r"):
            assert code_sha256(opening, language) == code_sha256(opening, None)
            assert code_sha256(opening, language) != code_sha256("library(ggplot2)\n", language)

    @pytest.mark.parametrize(
        ("rel_path", "expected_sha"),
        [
            # """ anyplot.ai + Updated:
            (
                "acf-pacf/implementations/python/altair.py",
                "1738f6422eda53e14b56922a16a11a9fb853f7b460623881a6c29f870c59d1bd",
            ),
            # """ anyplot.ai + Created:
            (
                "arc-basic/implementations/python/pygal.py",
                "7cd5de94b89c380284560d2d84def81c377bd045e0df90626d2bca26a7879cc4",
            ),
            # """ anyplot.ai immediately followed by a # comment line
            (
                "bullet-basic/implementations/python/letsplot.py",
                "040d4be2c4f78977f08a33399cb3f5005fec1ac92ea58e3bc5311c90039d687b",
            ),
            # """anyplot.ai + Quality: pending
            (
                "calibration-beer-lambert/implementations/python/seaborn.py",
                "3dd18b520e0f40551576fd6277e6f8246939473dd9a0c311e982525a6560c330",
            ),
            # """anyplot.ai + scored
            (
                "sparkline-basic/implementations/python/bokeh.py",
                "b61e4adaaa63c2b1301bc8178306d3554fe154dab7d207c7bed5c227bf5162c1",
            ),
        ],
    )
    def test_code_sha256_preserves_pinned_python_hashes(self, rel_path: str, expected_sha: str) -> None:
        text = (PINNED_PLOTS / rel_path).read_text(encoding="utf-8")
        assert code_sha256(text) == expected_sha

    def test_code_sha256_preserves_pinned_leading_comment_python_hash(self) -> None:
        assert code_sha256("# Theme tokens\nx = 1\n") == (
            "3bd8d1413e74338f840dd2513db4da6463136cdf73ea0123c4867c6e25a13a84"
        )

    @pytest.mark.parametrize(
        ("rel_path", "expected_sha"),
        [
            (
                "acf-pacf/implementations/r/ggplot2.R",
                "e97b0e50797427319aa2c304b759230cd781e3e18911434fd12f104dc43a3ad9",
            ),
            (
                "arc-basic/implementations/r/ggplot2.R",
                "28126f98a43f9987cd99e2109c8570a6846fe6d26b58674b758b5caf32a5560d",
            ),
            (
                "bar-grouped/implementations/r/ggplot2.R",
                "6ac2bc45e2bcf8ff3fe92a55323ce3393642f03a0787fe94802a17496dc6d6d1",
            ),
            (
                "sparkline-basic/implementations/r/ggplot2.R",
                "beb68621d807e341638a2e3d8094b2172c00a610aba7fd169b6e2a9e82f91615",
            ),
            # #' header immediately followed on line 5 by a literal `# anyplot.ai` comment line
            (
                "surface-basic/implementations/r/ggplot2.R",
                "ce230c00f39475b170d09daf1224387e71d1758b81df33474790e781c6e74535",
            ),
        ],
    )
    def test_code_sha256_preserves_pinned_r_hashes(self, rel_path: str, expected_sha: str) -> None:
        text = (PINNED_PLOTS / rel_path).read_text(encoding="utf-8")
        assert code_sha256(text) == expected_sha

    def test_code_sha256_preserves_pinned_leading_comment_r_hash(self) -> None:
        assert code_sha256("# Theme tokens\ndf <- data.frame(x = 1:3, y = c(2, 4, 6))\n") == (
            "1316c8a2c9abced0df39f88e9fe422c04ecac5da89853872b7cce96b160f753f"
        )

    @pytest.mark.parametrize(
        ("rel_path", "expected_sha"),
        [
            (
                "acf-pacf/implementations/julia/makie.jl",
                "75c49dedf94060acc27830ad6a98e28161f67ad13d5578fccf21379e0a62e3db",
            ),
            (
                "arc-basic/implementations/julia/makie.jl",
                "46b520d9abf8defcbb41d8ba9b288237335dacaa156b1300475e912bb7d5bdef",
            ),
            (
                "bar-grouped/implementations/julia/makie.jl",
                "4376300be4acd62831dd19aca4064d6173e28ffbce6c73b8981b9ebfdf245470",
            ),
            (
                "box-basic/implementations/julia/makie.jl",
                "4419711bcec225192fa2790ad9b6b5ae2d6e95bd04014aba8966e45cf0151903",
            ),
            (
                "sparkline-basic/implementations/julia/makie.jl",
                "81183761a32c6862ee050c7906e8abe295022c168009c3a4cc8cf5bd0513e270",
            ),
        ],
    )
    def test_code_sha256_preserves_pinned_julia_hashes(self, rel_path: str, expected_sha: str) -> None:
        text = (PINNED_PLOTS / rel_path).read_text(encoding="utf-8")
        assert code_sha256(text, "julia") == expected_sha

    def test_code_sha256_applies_the_javascript_rule_only_for_javascript(self) -> None:
        """Python, R, and Julia keep their rules even when a source opens with `// anyplot.ai`."""
        slash_opening = "// anyplot.ai\n// Quality: pending | Created: 2026-12-11\nx = 1 // 2\n"
        pinned_unstripped = "e5be37ba27768b8021859956c82a58029ebcfff7da0cc0a8dfd44b0ac65a8be1"
        assert code_sha256(slash_opening, "javascript") == code_sha256("x = 1 // 2\n", "javascript")
        for language in (None, "python", "r", "julia"):
            assert code_sha256(slash_opening, language) == pinned_unstripped
        py_text = (PINNED_PLOTS / "acf-pacf/implementations/python/altair.py").read_text(encoding="utf-8")
        assert code_sha256(py_text, "python") == "1738f6422eda53e14b56922a16a11a9fb853f7b460623881a6c29f870c59d1bd"
        r_text = (PINNED_PLOTS / "acf-pacf/implementations/r/ggplot2.R").read_text(encoding="utf-8")
        assert code_sha256(r_text, "r") == "e97b0e50797427319aa2c304b759230cd781e3e18911434fd12f104dc43a3ad9"

    _JS_NEW_HEADER = (
        "// anyplot.ai\n"
        "// gauge-basic: Basic Gauge Chart\n"
        "// Library: d3 7.9.0 | JavaScript 22.23.3\n"
        "// Quality: 93/100 | Updated: 2026-12-11"
    )

    def test_code_sha256_javascript_catalogue_header_rewrite_loop(self) -> None:
        js_files = sorted(PINNED_PLOTS.glob("*/implementations/javascript/*.*"))
        assert len(js_files) >= 1600
        assert {path.suffix for path in js_files} == {".js", ".tsx"}
        for path in js_files:
            text = path.read_text(encoding="utf-8")
            rewritten = replace_js_header(text, self._JS_NEW_HEADER)
            assert code_sha256(text, "javascript") == code_sha256(rewritten, "javascript"), path

    def test_code_sha256_javascript_directive_above_header(self) -> None:
        old = (
            "// anyplot.ai\n"
            "// gauge-basic: Basic Gauge Chart\n"
            "// Library: d3 7.9.0 | JavaScript 22.22.3\n"
            "// Quality: pending | Created: 2026-06-30\n"
        )
        directive = "//# anyplot-orientation: square\n"
        code = "const t = window.ANYPLOT_TOKENS;\nconst value = 68;\n"
        for before in (
            directive + old + "\n" + code,
            directive + "\n" + old + "\n" + code,
            directive + "//# anyplot-other: x\n" + old + code,
            directive.replace("\n", "\r\n") + old.replace("\n", "\r\n") + code.replace("\n", "\r\n"),
        ):
            rewritten = replace_js_header(before, self._JS_NEW_HEADER)
            assert rewritten.startswith(self._JS_NEW_HEADER + "\n")
            assert code_sha256(before, "javascript") == code_sha256(rewritten, "javascript")

    def test_code_sha256_javascript_stale_second_header_block(self) -> None:
        old = (
            "// anyplot.ai\n"
            "// gauge-basic: Basic Gauge Chart\n"
            "// Library: d3 7.9.0 | JavaScript 22.23.1\n"
            "// Quality: 90/100 | Created: 2026-06-30\n"
        )
        stale = (
            "// anyplot.ai\n"
            "// gauge-basic: Basic Gauge Chart\n"
            "// Library: MUI X Charts | React | Node 22\n"
            "// License: @mui/x-charts - MIT (community).\n"
            "// Quality: pending | Created: 2026-06-30\n"
        )
        directive = "//# anyplot-orientation: square\n"
        code = "const t = window.ANYPLOT_TOKENS;\nconst value = 68;\n"
        for before in (
            old + directive + stale + "\n" + code,
            old + directive + stale + code,
            old + directive + "\n" + stale + "\n" + code,
            old + directive + old + stale + "\n" + code,
            directive + old + stale + "\n" + code,
        ):
            rewritten = replace_js_header(before, self._JS_NEW_HEADER)
            assert code_sha256(before, "javascript") == code_sha256(rewritten, "javascript")

    def test_code_sha256_javascript_comment_below_header_and_headerless_shapes(self) -> None:
        old = (
            "// anyplot.ai\n"
            "// gauge-basic: Basic Gauge Chart\n"
            "// Library: d3 7.9.0 | JavaScript 22.23.1\n"
            "// Quality: pending | Created: 2026-06-30\n"
        )
        directive = "//# anyplot-orientation: square\n"
        comment = "// Data: a fixed 68 % completion.\n"
        code = "const t = window.ANYPLOT_TOKENS;\nconst value = 68;\n"
        for before in (
            old + comment + code,
            directive + old + comment + code,
            old + directive + comment + "\n" + code,
            old + directive + "// anyplot.ai renders this in two themes\n" + code,
            "// Basic gauge\n// drawn with d3\n" + code,
            code,
            directive + code,
            old + "//# anyplot-orientation: square",
        ):
            rewritten = replace_js_header(before, self._JS_NEW_HEADER)
            assert code_sha256(before, "javascript") == code_sha256(rewritten, "javascript")
        # A comment right below `Quality:` is code comment, not header: changing or dropping it changes the hash.
        assert code_sha256(old + comment + code, "javascript") != code_sha256(old + code, "javascript")

    def test_code_sha256_javascript_equals_the_writer_on_edge_shapes(self) -> None:
        # Each shape catches a variant of the rule that the catalogue loop misses: a CRLF stale block, a header
        # without `Quality:` above a directive, and a code comment below a stale block's `Quality:` line.
        for text in (
            "// anyplot.ai\r\n// Quality: 1\r\n//# d: 1\r\n// anyplot.ai\r\n// Quality: 2\r\nconst x = 1;\r\n",
            "// lead\n//# d: 1\nconst x = 1;\n",
            "// anyplot.ai\n// Quality: 1\n//# d\n// anyplot.ai\n// Quality: 2\n// code comment\nconst x = 1;\n",
        ):
            expected = hashlib.sha256(replace_js_header(text, "")[1:].strip().encode("utf-8")).hexdigest()
            assert code_sha256(text, "javascript") == expected, text
            rewritten = replace_js_header(text, self._JS_NEW_HEADER)
            assert code_sha256(rewritten, "javascript") == expected, text

    def test_code_sha256_javascript_changes_when_code_or_directive_changes(self) -> None:
        header = (
            "// anyplot.ai\n"
            "// area-basic: Basic Area Chart\n"
            "// Library: d3 7.9.0 | JavaScript 22.22.3\n"
            "// Quality: 84/100 | Created: 2026-06-02\n"
        )
        base = header + "//# anyplot-orientation: landscape\n\nconst value = 68;\n"
        assert code_sha256(base, "javascript") != code_sha256(
            base.replace("const value = 68;", "const value = 69;"), "javascript"
        )
        assert code_sha256(base, "javascript") != code_sha256(base.replace("landscape", "square"), "javascript")
        assert code_sha256(base, "javascript") != code_sha256(header + "\nconst value = 68;\n", "javascript")

    def test_the_traceback_names_the_innermost_line_of_the_script(self, tmp_path: Path) -> None:
        script = tmp_path / "matplotlib.py"
        stderr = (
            "Traceback (most recent call last):\n"
            f'  File "{script}", line 12, in <module>\n'
            "    draw()\n"
            f'  File "{script}", line 7, in draw\n'
            "    values[3]\n"
            "    ~~~~~~^^^\n"
            '  File "/usr/lib/python3/site-packages/numpy/core.py", line 99, in f\n'
            "IndexError: list index out of range\n"
            "Exception ignored in: <function Service.__del__ at 0x7f>\n"
            "Traceback (most recent call last):\n"
            '  File "/site-packages/selenium/service.py", line 3, in __del__\n'
            "AttributeError: 'NoneType' object has no attribute 'close'\n"
        )
        assert traceback_error(stderr, script) == ("IndexError: list index out of range", 7)

    def test_a_syntax_error_has_no_traceback_header(self, tmp_path: Path) -> None:
        script = tmp_path / "matplotlib.py"
        stderr = f"  File \"{script}\", line 3\n    x = (\n        ^\nSyntaxError: '(' was never closed\n"
        assert traceback_error(stderr, script) == ("SyntaxError: '(' was never closed", 3)

    def test_without_a_traceback_the_last_line_is_the_error(self, tmp_path: Path) -> None:
        assert traceback_error("warning: x\nsmoke_run: the Data block binds no df\n", tmp_path / "a.py") == (
            "smoke_run: the Data block binds no df",
            None,
        )

    def test_line_map_shifts_the_lines_below_the_block(self) -> None:
        original = "A = 1  # role: x\n# Data\nx = 1\ny = 2\nz = 3\n# Plot\nplot()\nsave()\n"
        executed = "A = 2  # role: x\n# Data\ndf = read()\n\n# Plot\nplot()\nsave()\n"
        mapping = line_map(original, executed)
        assert mapping[6] == 7 and mapping[7] == 8  # plot() and save()
        assert mapping[2] == 2 and mapping[1] == 1
        assert 3 <= mapping[3] <= 5  # inside the replaced block

    def test_stale_labels_skip_prose_numbers_and_the_title(self) -> None:
        retired = frozenset({"Q3", "Total", "2024", "A", "Home & Garden"})
        texts = ["Near-tie in Q3", "Q30 forecast", "Total sales", "2024", "A", "Home & Garden", "x · anyplot.ai Q3"]
        assert stale_labels(texts, retired) == [("Near-tie in Q3", "Q3"), ("Home & Garden", "Home & Garden")]

    def test_stale_labels_mask_the_names_the_table_brought_in(self) -> None:
        """scatter-matrix/seaborn drew the renamed column "Value no. 1 (k EUR)" beside a retired "Value"."""
        retired = frozenset({"Value", "Product"})
        texts = ["Value no. 1 (k EUR)", "Product 2", "Product 2 vs Product"]
        introduced = ["Value no. 1 (k EUR)", "Product 2"]
        assert [text for text, _ in stale_labels(texts, retired)] == texts
        assert stale_labels(texts, retired, introduced) == [("Product 2 vs Product", "Product")]

    def test_the_execution_env_is_the_pipelines(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("PYTHONPATH", "/runner/tools")
        env = execution_env("dark")
        assert "PYTHONPATH" not in env
        assert {
            key: env[key] for key in ("ANYPLOT_THEME", "MPLBACKEND", "PYTHONHASHSEED", "PYTHONDONTWRITEBYTECODE")
        } == {"ANYPLOT_THEME": "dark", "MPLBACKEND": "Agg", "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1"}

    def test_the_actions_runtime_never_reaches_model_written_code(self, monkeypatch: pytest.MonkeyPatch) -> None:
        dropped = {
            "GITHUB_TOKEN": "ghs_secret",
            "GITHUB_REPOSITORY": "owner/repo",
            "GITHUB_OUTPUT": "/runner/_temp/out",
            "ACTIONS_RUNTIME_TOKEN": "secret",
            "ACTIONS_ID_TOKEN_REQUEST_URL": "https://token",
            "RUNNER_TEMP": "/runner/_temp",
            "GH_TOKEN": "gho_secret",
            "github_token": "lower-case too",
        }
        kept = {"HOME": "/home/runner", "DISPLAY": ":99", "LANG": "C.UTF-8", "MPLCONFIGDIR": "/tmp/mpl", "CI": "true"}
        for key, value in {**dropped, **kept}.items():
            monkeypatch.setenv(key, value)
        env = execution_env("light")
        assert not set(dropped) & set(env)
        assert {key: env[key] for key in kept} == kept
        assert env["PATH"] == os.environ["PATH"]

    def test_an_execution_sees_no_token(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("GITHUB_TOKEN", "ghs_secret")
        code = "import os, sys; sys.exit(1 if any(k.startswith(('GITHUB_', 'GH_')) for k in os.environ) else 0)"
        execution = execute([sys.executable, "-c", code], tmp_path, execution_env("light"), timeout=30)
        assert execution.returncode == 0, execution.stderr

    def test_a_timeout_kills_the_process_group(self, tmp_path: Path) -> None:
        marker = tmp_path / "survived"
        child = f"import time, pathlib; time.sleep(1); pathlib.Path({str(marker)!r}).touch()"
        code = f"import subprocess, sys, time; subprocess.Popen([sys.executable, '-c', {child!r}]); time.sleep(30)"
        execution = execute([sys.executable, "-c", code], tmp_path, execution_env("light"), timeout=0.5)
        assert execution.timed_out and execution.seconds < 10
        time.sleep(1.5)
        assert not marker.exists()  # the grandchild died with the group

    @pytest.mark.skipif(not Path("/proc").is_dir(), reason="the session is read from /proc")
    def test_the_kill_reaches_a_process_that_left_the_group(self, tmp_path: Path) -> None:
        marker = tmp_path / "survived"
        child = f"import os, time, pathlib; os.setpgid(0, 0); time.sleep(1); pathlib.Path({str(marker)!r}).touch()"
        code = f"import subprocess, sys, time; subprocess.Popen([sys.executable, '-c', {child!r}]); time.sleep(30)"
        execution = execute([sys.executable, "-c", code], tmp_path, execution_env("light"), timeout=0.5)
        assert execution.timed_out
        time.sleep(1.5)
        assert not marker.exists()  # its own process group, same session: still killed

    @pytest.mark.skipif(not Path("/proc/self/smaps_rollup").is_file(), reason="memory is measured through /proc")
    def test_the_memory_limit_stops_an_execution(self, tmp_path: Path) -> None:
        code = "import time; block = bytearray(400 * 1024 * 1024); time.sleep(30)"
        execution = execute([sys.executable, "-c", code], tmp_path, execution_env("light"), 30, memory_limit_mb=200)
        assert execution.returncode is None and not execution.timed_out and execution.seconds < 10
        assert execution.memory_limit_mb == 200 and execution.peak_mb is not None and execution.peak_mb > 200
        assert execution.stopped(30) == f"used more than 200 MB of memory ({execution.peak_mb:,} MB measured)"

    @pytest.mark.skipif(not Path("/proc/self/smaps_rollup").is_file(), reason="memory is measured through /proc")
    def test_an_execution_within_the_limit_reports_its_peak(self, tmp_path: Path) -> None:
        code = "import time; block = bytearray(100 * 1024 * 1024); time.sleep(1.2)"
        execution = execute([sys.executable, "-c", code], tmp_path, execution_env("light"), 30)
        assert execution.returncode == 0 and execution.stopped(30) is None
        assert execution.peak_mb is not None and 100 <= execution.peak_mb < smoke_run.MEMORY_LIMIT_MB

    def test_a_timeout_reads_as_a_timeout(self) -> None:
        assert smoke_run.Execution(None, "", 0.6).stopped(0.5) == "timed out after 0.5 s"
        assert smoke_run.Execution(0, "", 0.1).stopped(0.5) is None

    def test_session_memory_sums_one_session_from_proc(self, tmp_path: Path) -> None:
        def process(pid: int, name: str, session: int, pss_kb: int) -> None:
            entry = tmp_path / str(pid)
            entry.mkdir()
            (entry / "stat").write_text(f"{pid} ({name}) S 1 {session} {session} 0 -1 4194560 0 0", encoding="utf-8")
            (entry / "smaps_rollup").write_text(f"Rss: {2 * pss_kb} kB\nPss: {pss_kb} kB\n", encoding="utf-8")

        (tmp_path / "self").mkdir()
        (tmp_path / "self" / "smaps_rollup").write_text("Pss: 1 kB\n", encoding="utf-8")
        process(41, "python", 41, 300 * 1024)
        process(42, "chrome (renderer) x", 41, 200 * 1024)  # a name with spaces and parentheses
        process(43, "bash", 7, 900 * 1024)  # another session
        (tmp_path / "44").mkdir()  # a process that ended between the listing and the read
        process(45, "python", 41, 0)
        (tmp_path / "45" / "smaps_rollup").write_text("Rss: 8 kB\nPss:", encoding="utf-8")  # cut off mid-read
        assert smoke_run.session_memory_mb(41, tmp_path) == 500
        assert smoke_run.session_memory_mb(41, tmp_path / "missing") is None

    def test_workers_are_fewer_for_chrome_libraries(self) -> None:
        assert smoke_run.LIBRARY_WORKERS == {"bokeh": 2, "plotly": 2}
        assert smoke_run.DEFAULT_WORKERS == 4

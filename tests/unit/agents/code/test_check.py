"""Tests for agents/anyplot/code/check.py: an adapter plan from the working form to the run form, and what it loads."""

import ast
import asyncio
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from agents.anyplot.code.check import InlineChecker, PlanJob, PlanOutcome, check_plan
from agents.anyplot.code.data_code import check_data_code
from agents.anyplot.code.edits import TOLERANT_TIERS
from agents.anyplot.code.validate import Finding
from agents.anyplot.render.runtimes import RUNTIME_LIBRARIES, runtime_for
from agents.anyplot.render.runtimes.python import PythonRuntime
from agents.anyplot.schemas import AdaptPlan
from tests.catalogue_pin import PINNED_PLOTS

from .conftest import REPO_ROOT


CODE_DIR = REPO_ROOT / "agents" / "anyplot" / "code"

USE_THE_DATA = {
    "python": "df = load_user_data()\nrow_count = len(df)\n",
    "r": "df <- load_user_data()\nrow_count <- nrow(df)\n",
    "julia": "df = load_user_data()\nrow_count = nrow(df)\n",
    "javascript": "const data = loadUserData();\nconst rowCount = data.length;\n",
}
"""The lines a plan needs to reach the loader: the data placeholder and one use of it."""


def catalogue_job(library: str) -> PlanJob:
    """A plan that puts the data placeholder into the library's `scatter-basic`, in front of a top-level line."""
    runtime = runtime_for(library)
    (path,) = [
        path
        for path in PINNED_PLOTS.glob(f"scatter-basic/implementations/{runtime.language}/{library}.*")
        if path.suffix in (".py", ".R", ".jl", ".js", ".tsx")
    ]
    working = runtime.normalise(path.read_text(encoding="utf-8"), library)
    imprint = runtime.regions(working).imprint
    lines = working.splitlines()
    anchors = [
        line for line in reversed(lines) if len(line) > 12 and lines.count(line) == 1 and line[0] not in " \t#/})]"
    ]
    for anchor in anchors:
        plan = AdaptPlan.model_validate(
            {"edits": [{"find": anchor, "replace": USE_THE_DATA[runtime.language] + anchor}]}
        )
        applied = runtime.apply_plan(working, plan)
        if applied.code is not None and not runtime.security(applied.code):
            break
    else:
        raise AssertionError(f"no line of {path} takes the placeholder")
    return PlanJob(
        library=library,
        working=working,
        plan=plan,
        palette=list(imprint.entries) if imprint else [],
        origin=working,
        restore=False,
        rewrite=False,
        columns=["group", "value", "day"],
        dtypes={"group": "text", "value": "number", "day": "datetime"},
        parse_dates=["day"],
        kinds={"group": "text", "value": "number", "day": "date"},
    )


WITH_DATA = (
    "import os\n"
    "import matplotlib.pyplot as plt\n"
    'THEME = os.getenv("ANYPLOT_THEME", "light")\n'
    "df = load_user_data()\n"
    "fig, ax = plt.subplots()\n"
    "ax.set_title('Sales')\n"
    'fig.savefig(f"plot-{THEME}.png")\n'
)


def job(plan: dict[str, Any], *, working: str = WITH_DATA, **changes: Any) -> PlanJob:
    base = PlanJob(
        library="matplotlib",
        working=working,
        plan=AdaptPlan.model_validate(plan),
        palette=[],
        origin=working,
        restore=False,
        rewrite=False,
        columns=["a"],
        dtypes={"a": "integer"},
        parse_dates=[],
        kinds={"a": "integer"},
    )
    return replace(base, **changes)


def title(text: str) -> dict[str, Any]:
    return {"edits": [{"find": "ax.set_title('Sales')", "replace": f"ax.set_title({text!r})"}]}


class TestCheckPlan:
    @pytest.mark.parametrize("library", sorted(RUNTIME_LIBRARIES))
    def test_a_plan_reaches_the_run_form_in_every_library(self, library: str) -> None:
        """The outcome is what the runtime's own steps give, one after the other."""
        plan_job = catalogue_job(library)
        runtime = runtime_for(library)

        outcome = check_plan(plan_job)

        code = runtime.apply_plan(plan_job.working, plan_job.plan).code
        assert code is not None and outcome.code == code
        assert outcome.findings is not None and outcome.findings.rejecting(runtime.blocking_rules) == []
        assert outcome.findings.adaptation == runtime.adaptation(code, original_palette=plan_job.palette)
        assert outcome.loader_error is None
        assert outcome.run_form == runtime.loader_block(
            runtime.normalise(code, library),
            columns=plan_job.columns,
            dtypes=plan_job.dtypes,
            parse_dates=plan_job.parse_dates,
            kinds=plan_job.kinds,
        )
        assert "data.csv" in outcome.run_form or runtime.language == "javascript"

    def test_edits_that_do_not_apply_end_the_check(self) -> None:
        outcome = check_plan(job({"edits": [{"find": "not in the code", "replace": "x"}]}))

        assert (outcome.code, outcome.findings, outcome.run_form, outcome.loader_error) == (None, None, None, None)
        assert outcome.failures and outcome.kinds and not outcome.restored

    def test_code_a_profile_rejects_gets_no_run_form(self) -> None:
        outcome = check_plan(job({"edits": [{"find": "import os\n", "replace": "import os\nimport socket\n"}]}))

        assert outcome.findings is not None
        assert [finding.rule for finding in outcome.findings.security] == ["banned-import"]
        assert outcome.findings.rejecting(frozenset()) == outcome.findings.security
        assert (outcome.run_form, outcome.loader_error) == (None, None)

    def test_a_syntax_error_rejects_once(self) -> None:
        outcome = check_plan(job({"edits": [{"find": "fig, ax = ", "replace": "fig, ax = = "}]}))

        rejected = outcome.failures if outcome.findings is None else outcome.findings.rejecting({"syntax"})
        assert len(rejected) == 1

    def test_a_blocking_adaptation_rule_rejects_the_code_too(self) -> None:
        twice = {"edits": [{"find": "fig, ax = ", "replace": "again = load_user_data()\nfig, ax = "}]}

        outcome = check_plan(job(twice))

        assert outcome.findings is not None and outcome.findings.security == []
        assert "placeholder-use" in [finding.rule for finding in outcome.findings.adaptation]
        assert (outcome.run_form, outcome.loader_error, outcome.crash) == (None, None, None)

    def test_the_palette_is_judged_against_the_catalogue_original(self) -> None:
        plan_job = catalogue_job("matplotlib")

        findings = [check_plan(one).findings for one in (plan_job, replace(plan_job, palette=["#000000", "#111111"]))]

        rules = [[finding.rule for finding in found.adaptation] for found in findings if found is not None]
        assert len(rules) == 2
        assert "palette-prefix" not in rules[0] and "palette-prefix" in rules[1]

    def test_the_run_form_is_normalised_and_the_working_form_is_not(self) -> None:
        sized = {"edits": [{"find": "plt.subplots()", "replace": "plt.subplots(figsize=(16, 9))"}]}

        outcome = check_plan(job(sized))

        assert outcome.code is not None and outcome.run_form is not None
        assert "figsize=(16, 9)" in outcome.code and "dpi=200" not in outcome.code
        assert "dpi=200" in outcome.run_form

    def test_the_loader_parses_the_date_columns_of_the_job(self) -> None:
        plan_job = job(title("Orders"), columns=["day"], dtypes={}, kinds={"day": "date"})

        plain, parsed = (check_plan(replace(plan_job, parse_dates=dates)).run_form for dates in ([], ["day"]))

        assert plain is not None and parsed is not None
        assert 'parse_dates=["day"]' in parsed and "parse_dates" not in plain

    def test_an_edit_that_applies_by_its_words_names_the_tier(self) -> None:
        outcome = check_plan(
            job({"edits": [{"find": "ax.set_title('Sales')   ", "replace": "ax.set_title('Orders')"}]})
        )

        assert outcome.run_form is not None and outcome.failures == []
        assert outcome.tolerant and set(outcome.tolerant) <= set(TOLERANT_TIERS)
        assert outcome.check_s > 0

    def test_a_loader_that_refuses_the_code_says_why(self) -> None:
        outcome = check_plan(replace(catalogue_job("ggplot2"), kinds={}))

        assert outcome.code is not None and outcome.findings is not None
        assert outcome.run_form is None and outcome.loader_error and outcome.crash is None

    @pytest.mark.parametrize("step", ["normalise", "loader_block"])
    def test_a_crash_after_the_findings_is_handed_over_with_them(
        self, step: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The caller records the findings before it raises the crash, so the outcome holds both."""
        bug = RuntimeError("a bug")

        def crash(*args: Any, **kwargs: Any) -> str:
            raise bug

        monkeypatch.setattr(PythonRuntime, step, crash)
        outcome = check_plan(job(title("Orders")))

        assert outcome.crash is bug
        assert outcome.findings is not None and outcome.findings.rejecting(frozenset()) == []
        assert outcome.code is not None
        assert (outcome.run_form, outcome.loader_error) == (None, None)

    def test_changed_protected_statements_are_put_back_only_on_request(self) -> None:
        drift = {"full_code": WITH_DATA.replace('"light")', '"dark")').replace("'Sales'", "'Orders'")}

        refused = check_plan(job(drift))
        restored = check_plan(job(drift, restore=True))

        assert refused.code is None and refused.kinds and not refused.restored
        assert restored.restored and restored.kinds == refused.kinds
        assert restored.code == WITH_DATA.replace("'Sales'", "'Orders'")
        assert restored.run_form is not None

    def test_the_literals_are_told_apart(self) -> None:
        """New against the working form, dropped from it on a rewrite, and new against the catalogue original."""
        earlier = WITH_DATA.replace("'Sales')", "'Sales in May')\nax.set_xlabel('Set by an earlier plan')")
        change = {"edits": [{"find": "'Sales in May'", "replace": "'Umsatz im Mai'"}]}

        plain = check_plan(job(change, working=earlier))
        rewrite = check_plan(job(change, working=earlier, origin=WITH_DATA, rewrite=True))

        assert plain.findings is not None and rewrite.findings is not None
        assert (plain.findings.added, plain.findings.dropped, plain.findings.piled) == (["Umsatz im Mai"], [], [])
        assert rewrite.findings.added == ["Umsatz im Mai"]
        assert rewrite.findings.dropped == ["Sales in May"]
        assert sorted(rewrite.findings.piled) == ["Set by an earlier plan", "Umsatz im Mai"]


@pytest.mark.parametrize(
    "snippet",
    [
        "import pandas as pd\ndf = pd.DataFrame({'a': [1, 2]})\n",
        "import pandas as pd\nif __name__ == '__main__':\n    import socket\n    df = pd.DataFrame({'a': [1, 2]})\n",
    ],
    ids=["clean", "banned-import"],
)
def test_the_inline_checker_answers_as_the_functions_do(snippet: str) -> None:
    plan_job = job(title("Orders"))

    async def ask() -> tuple[PlanOutcome, tuple[str, list[Finding]]]:
        checker = InlineChecker()
        return await checker.check_plan(plan_job), await checker.check_data_code(snippet)

    outcome, data = asyncio.run(ask())

    assert replace(outcome, check_s=0.0) == replace(check_plan(plan_job), check_s=0.0)
    assert data == check_data_code(snippet)


def test_the_checks_load_without_the_agent_runtime() -> None:
    """In a process of its own, since the other tests load all of it."""
    program = (
        "import sys, agents.anyplot.code.check as check\n"
        "print(check.__file__)\n"
        "print(*sorted(sys.modules.keys() & {'google', 'numpy', 'pandas', 'httpx', 'asyncio'}))\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", program],
        cwd=REPO_ROOT,
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT)},
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )

    path, loaded = done.stdout.split("\n")[:2]
    assert Path(path) == CODE_DIR / "check.py"
    assert loaded == ""


def test_no_other_code_module_imports_the_checks() -> None:
    """The plot pipeline loads this directory without `render/`, which only `check.py` imports."""
    importers = set()
    for path in sorted(CODE_DIR.rglob("*.py")):
        depth = len(path.relative_to(CODE_DIR).parts)  # the dots of a relative import that reach this directory
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.level >= depth:
                targets = [node.module] if node.module else [alias.name for alias in node.names]
                name = "check" if node.level == depth else "render"
                if any(target.split(".")[0] == name for target in targets):
                    importers.add(path.relative_to(CODE_DIR).as_posix())

    assert importers == {"check.py"}

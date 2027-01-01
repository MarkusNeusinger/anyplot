"""The checks of model-written code as pure functions: plain data in, plain data out.

`check_plan` takes an adapter plan from the working form to the run form: the edits, the
protected statements put back where the round has no retry left, both validator profiles,
the string literals the plan adds, the normaliser and the data loader. `check_data_code`
(`data_code.py`) checks a data snippet. Neither reads a session, a setting or a store, so
the answer depends on the job alone.

What the pipeline decides stays there: the literal budget (it needs every cell of the
dataset), the lines the adapter gets back, the attribution log and the state of the run.

`Checker` is how the pipeline and `run_data_code` reach the checks (`Services.checker`);
`InlineChecker` runs them in the caller's process.

This module imports the runtimes, which import the rest of this directory, so no other
module of this directory may import it: the plot pipeline's checks load the directory
without `render/`. No ADK import.
"""

import time
from collections.abc import Collection
from dataclasses import dataclass, field
from typing import Protocol

from ..render.contract import RuntimeAdapter
from ..render.runtimes import runtime_for
from ..schemas import AdaptPlan
from .data_code import check_data_code
from .validate import Finding


@dataclass(frozen=True)
class PlanJob:
    """One adapter plan to check."""

    library: str
    working: str
    """The working form the plan edits."""
    plan: AdaptPlan
    palette: list[str]
    """The palette entries of the catalogue original, for the ADAPTATION profile."""
    origin: str
    """The normalised catalogue original, against which all added literals count; `working` on the first plan."""
    restore: bool
    """Whether protected statements that the plan changed are put back (no retry left) instead of refusing the plan."""
    rewrite: bool
    """Whether the plan writes the working form's text in another language, so the dropped literals count too."""
    columns: list[str]
    dtypes: dict[str, str]
    parse_dates: list[str]
    kinds: dict[str, str]
    """The value kinds of the columns (`data.kinds.read_kinds`), empty when the data does not fit its own typing."""


@dataclass(frozen=True)
class CodeFindings:
    """What the validator profiles and the literal diff found in a working form."""

    security: list[Finding]
    adaptation: list[Finding]
    added: list[str]
    """The string literals the code holds and its base does not."""
    dropped: list[str]
    """The string literals only the base holds; empty unless the plan is a rewrite."""
    piled: list[str]
    """The string literals the code holds and the origin does not; empty when the origin is the base."""

    def rejecting(self, rules: Collection[str]) -> list[Finding]:
        """The findings that keep the code from running: every SECURITY one, and the ADAPTATION ones of `rules`.

        Both profiles parse the code, so an unparseable file is one `syntax` finding, not two."""
        return list(dict.fromkeys([*self.security, *(f for f in self.adaptation if f.rule in rules)]))


@dataclass(frozen=True)
class PlanOutcome:
    """What became of a plan: refused edits (`code` is None), findings that reject the code, or a run form.

    A run form is no permit to render: the literal budget is judged by the caller (`pipeline._verdict`)."""

    code: str | None
    """The edited working form; None when the edits could not be applied (`failures`)."""
    failures: list[str] = field(default_factory=list)
    kinds: tuple[str, ...] = ()
    """The `edits.FAILURE_KINDS` of the failures; of a restored plan, the drift that was put back."""
    tolerant: tuple[str, ...] = ()
    """The tolerant tiers that edits applied through (`edits.TOLERANT_TIERS`)."""
    restored: bool = False
    findings: CodeFindings | None = None
    """None only when `code` is."""
    run_form: str | None = None
    """The code as it renders; None when a finding rejects the code, the loader refused it or a step crashed."""
    loader_error: str | None = None
    crash: Exception | None = None
    """What the normaliser or the loader raised besides a refusal. The caller raises it once it has recorded the
    check, and only for code it would render: a plan over the literal budget goes back to the adapter either way."""
    check_s: float = 0.0
    """The seconds up to the findings, without the normaliser and the loader."""


def examine(
    runtime: RuntimeAdapter, code: str, *, base: str, palette: list[str], origin: str | None = None, rewrite: bool
) -> CodeFindings:
    """Both validator profiles on a working form, and its string literals against its base and its origin."""
    return CodeFindings(
        security=runtime.security(code),
        adaptation=runtime.adaptation(code, original_palette=palette),
        added=runtime.new_literals(base, code),
        dropped=runtime.new_literals(code, base) if rewrite else [],
        piled=runtime.new_literals(origin, code) if origin is not None and origin != base else [],
    )


def check_plan(job: PlanJob) -> PlanOutcome:
    """Take a plan from the working form to the run form, or to the first reason it has none."""
    runtime = runtime_for(job.library)
    started = time.monotonic()
    applied = runtime.apply_plan(job.working, job.plan)
    code = applied.code
    restored = False
    if code is None and applied.drifted is not None and job.restore:
        code = runtime.restore_protected(job.working, applied.drifted)
        restored = code is not None
    if code is None:
        return PlanOutcome(None, applied.failures, applied.kinds, applied.tolerant, check_s=time.monotonic() - started)
    findings = examine(runtime, code, base=job.working, palette=job.palette, origin=job.origin, rewrite=job.rewrite)
    check_s = time.monotonic() - started
    run_form = loader_error = crash = None
    if not findings.rejecting(runtime.blocking_rules):
        try:
            run_form = runtime.loader_block(
                runtime.normalise(code, job.library),
                columns=job.columns,
                dtypes=job.dtypes,
                parse_dates=job.parse_dates,
                kinds=job.kinds,
            )
        except ValueError as exc:
            loader_error = str(exc)
        except Exception as exc:
            crash = exc
    return PlanOutcome(
        code,
        applied.failures,
        applied.kinds,
        applied.tolerant,
        restored=restored,
        findings=findings,
        run_form=run_form,
        loader_error=loader_error,
        crash=crash,
        check_s=check_s,
    )


class Checker(Protocol):
    """Where the checks run."""

    async def check_plan(self, job: PlanJob) -> PlanOutcome:
        """`check_plan` of this module."""
        ...

    async def check_data_code(self, code: str) -> tuple[str, list[Finding]]:
        """`data_code.check_data_code`: the snippet as it will run, and its findings."""
        ...


class InlineChecker:
    """The checks in the caller's process, on its event loop."""

    async def check_plan(self, job: PlanJob) -> PlanOutcome:
        return check_plan(job)

    async def check_data_code(self, code: str) -> tuple[str, list[Finding]]:
        return check_data_code(code)

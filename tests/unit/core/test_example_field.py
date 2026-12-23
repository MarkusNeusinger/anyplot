"""The example field of a new implementation, from the function to the generator's prompt."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml

from core.constants import SUPPORTED_LIBRARIES
from core.example_field import FIELDS, example_field


ROOT = Path(__file__).resolve().parents[3]
SPEC_IDS = [f"spec-{number}" for number in range(300)]
GENERATE_PROMPT = ROOT / "prompts" / "workflow-prompts" / "impl-generate-claude.md"
PLOT_GENERATOR = ROOT / "prompts" / "plot-generator.md"


def generate_steps() -> list[dict]:
    workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "impl-generate.yml").read_text(encoding="utf-8"))
    return [step for job in workflow["jobs"].values() for step in job.get("steps", [])]


class TestTheField:
    def test_every_library_of_a_spec_has_its_own(self) -> None:
        """Fails too when the catalogue gets more libraries than the list has fields."""
        for spec_id in SPEC_IDS:
            fields = {example_field(spec_id, library) for library in SUPPORTED_LIBRARIES}
            assert len(fields) == len(SUPPORTED_LIBRARIES), spec_id

    def test_a_retry_gets_the_same_one(self) -> None:
        """A fixed value, because Python's own hash() would change with every process."""
        assert example_field("scatter-basic", "altair") == "construction and housing"

    def test_a_library_does_not_keep_one_field_across_specs(self) -> None:
        assert {example_field(spec_id, "matplotlib") for spec_id in SPEC_IDS} == set(FIELDS)

    def test_an_unknown_library_is_an_error(self) -> None:
        with pytest.raises(ValueError):
            example_field("scatter-basic", "gnuplot")


class TestTheRunGetsIt:
    def test_the_step_writes_the_field(self, tmp_path: Path) -> None:
        step = next(step for step in generate_steps() if step.get("id") == "example_field")
        # An existing implementation keeps its subject, so a regeneration must not be handed a field.
        assert step["if"] == "steps.existing.outputs.is_regeneration == 'false'"
        output = tmp_path / "output"
        env = {**os.environ, "SPEC_ID": "scatter-basic", "LIBRARY": "altair", "GITHUB_OUTPUT": str(output)}
        subprocess.run(["bash", "-e", "-c", step["run"]], cwd=ROOT, env=env, check=True, capture_output=True)
        assert output.read_text() == f"field={example_field('scatter-basic', 'altair')}\n"

    def test_both_generator_runs_carry_it(self) -> None:
        """The first attempt and its retry get the field and the change request as prompt variables."""
        prompts = [
            prompt
            for step in generate_steps()
            if "IS_REGENERATION" in (prompt := (step.get("with") or {}).get("prompt", ""))
        ]
        assert len(prompts) == 2
        for prompt in prompts:
            assert "- EXAMPLE_FIELD: ${{ steps.example_field.outputs.field || 'none' }}" in prompt
            assert "- CHANGE_REQUEST: ${{ inputs.change_request != ''" in prompt

    def test_no_generator_prompt_sends_every_library_to_the_same_example(self) -> None:
        generator, prompt = PLOT_GENERATOR.read_text(encoding="utf-8"), GENERATE_PROMPT.read_text(encoding="utf-8")
        for text in (generator, prompt):
            assert "use the spec's example if provided" not in text
            assert "pick one freely" not in text
            assert "EXAMPLE_FIELD" in text
        assert "- Example field: {EXAMPLE_FIELD}" in prompt
        assert "A regeneration keeps the subject of the previous file" in prompt

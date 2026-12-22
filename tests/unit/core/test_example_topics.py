"""The `example_topics` block of `specification.yaml`, from the template to the generator's prompt.

The runs that generate a spec's libraries cannot see each other, and left alone most of them pick the same
example. The block names one topic per library, and `impl-generate.yml` hands it to a first implementation as a
prompt variable. The tests hold the block's form in every spec file and the texts that must agree about it.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from core.constants import SUPPORTED_LIBRARIES


ROOT = Path(__file__).resolve().parents[3]
SPEC_FILES = sorted((ROOT / "plots").glob("*/specification.yaml"))
TEMPLATE = ROOT / "prompts" / "templates" / "specification.yaml"
GENERATE_PROMPT = ROOT / "prompts" / "workflow-prompts" / "impl-generate-claude.md"
PLOT_GENERATOR = ROOT / "prompts" / "plot-generator.md"
WORKFLOWS = ROOT / ".github" / "workflows"

# impl-generate.yml cuts a topic at this length on its way into the prompt.
MAX_LENGTH = 200


def topic_problems(block: object) -> list[str]:
    """What is wrong with a block; an absent one is fine, because the generator then chooses."""
    if block is None:
        return []
    if not isinstance(block, dict) or not block:
        return ["example_topics must map library ids to phrases; leave the block out when there is none"]
    problems = [f"{key}: no library id" for key in block if key not in SUPPORTED_LIBRARIES]
    seen: dict[str, str] = {}
    for library, topic in block.items():
        if not isinstance(topic, str) or not topic.strip():
            problems.append(f"{library}: the topic must be a quoted phrase")
            continue
        if "\n" in topic or len(topic) > MAX_LENGTH:
            problems.append(f"{library}: the topic must be one line of at most {MAX_LENGTH} characters")
        words = " ".join(topic.lower().split())
        if words in seen:
            problems.append(f"{library}: same topic as {seen[words]}")
        seen.setdefault(words, str(library))
    return problems


@pytest.mark.parametrize("path", SPEC_FILES, ids=lambda path: path.parent.name)
def test_every_spec_file_has_a_sound_block(path: Path) -> None:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    assert topic_problems(data.get("example_topics")) == [], f"{path.relative_to(ROOT)}"


class TestTheCheck:
    def test_a_partial_block_passes(self) -> None:
        """A library that joins the catalogue later must not break the older specs."""
        assert topic_problems({"d3": "a music school's week", "bokeh": "a theatre's rehearsal week"}) == []

    @pytest.mark.parametrize(
        ("block", "expected"),
        [
            ({}, "leave the block out"),
            (["d3"], "must map library ids"),
            ({"d4": "a music school's week"}, "d4: no library id"),
            ({"d3": None}, "d3: the topic must be a quoted phrase"),
            ({"d3": {"Museum visits": "weekdays"}}, "d3: the topic must be a quoted phrase"),
            ({"d3": "one line\nand another"}, "d3: the topic must be one line"),
            ({"d3": "x" * (MAX_LENGTH + 1)}, "d3: the topic must be one line"),
            ({"d3": "A music school", "bokeh": "a  music school"}, "bokeh: same topic as d3"),
        ],
    )
    def test_a_faulty_block_is_named(self, block: object, expected: str) -> None:
        problems = topic_problems(block)
        assert len(problems) == 1
        assert expected in problems[0]


class TestTheTextsAgree:
    def test_the_template_has_a_line_for_every_library(self) -> None:
        assert set(yaml.safe_load(TEMPLATE.read_text())["example_topics"]) == SUPPORTED_LIBRARIES

    def test_both_generator_runs_get_the_topic(self) -> None:
        """The first attempt and its retry carry the topic and the change request as prompt variables."""
        workflow = yaml.safe_load((WORKFLOWS / "impl-generate.yml").read_text())
        steps = [step for job in workflow["jobs"].values() for step in job.get("steps", [])]
        prompts = [
            prompt for step in steps if "IS_REGENERATION" in (prompt := (step.get("with") or {}).get("prompt", ""))
        ]
        assert len(prompts) == 2
        for prompt in prompts:
            assert "- EXAMPLE_TOPIC: ${{ steps.example_topic.outputs.topic || 'none' }}" in prompt
            assert "- CHANGE_REQUEST: ${{ inputs.change_request != ''" in prompt
        reader = next(step for step in steps if step.get("id") == "example_topic")
        # An existing implementation keeps its topic, so a regeneration must not be handed another one.
        assert reader["if"] == "steps.existing.outputs.is_regeneration == 'false'"
        assert f"cut -c1-{MAX_LENGTH}" in reader["run"]

    def test_both_spec_create_prompts_ask_for_the_block(self) -> None:
        workflow = yaml.safe_load((WORKFLOWS / "spec-create.yml").read_text())
        prompts = [
            " ".join(prompt.split())
            for job in workflow["jobs"].values()
            for step in job.get("steps", [])
            if "Task: Create New Specification" in (prompt := (step.get("with") or {}).get("prompt", ""))
        ]
        assert len(prompts) == 2
        blocks = {
            prompt[prompt.index("- `example_topics`:") : prompt.index("- Create empty folder:")] for prompt in prompts
        }
        assert len(blocks) == 1
        assert "one quoted English phrase" in blocks.pop()

    def test_no_generator_prompt_sends_every_library_to_the_same_example(self) -> None:
        generator, prompt = PLOT_GENERATOR.read_text(), GENERATE_PROMPT.read_text()
        for text in (generator, prompt):
            assert "use the spec's example if provided" not in text
            assert "pick one freely" not in text
            assert "not the subject" in text
        assert "- Example topic: {EXAMPLE_TOPIC}" in prompt
        assert "A regeneration keeps the topic of the previous\nfile." in prompt

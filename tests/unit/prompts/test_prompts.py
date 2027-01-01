"""
Tests for AI prompts structure and content validation.

Best practices for prompt testing:
1. File existence - All expected prompts exist
2. Required sections - Core sections are present (## Role, ## Task, etc.)
3. No placeholders - No TODO, FIXME, or {placeholder} left behind
4. Cross-references valid - Referenced files exist
5. Consistent formatting - Markdown is well-formed
"""

import json
import re
import tomllib
from pathlib import Path

import pytest

from automation.scripts import contract_check, regen_gate
from automation.scripts.regen_gate import DEFECT_RE, SUGGESTION_RE
from automation.scripts.spec_characteristics_lint import check_contract
from core.adaptability import LIBRARIES as PYTHON_LIBRARIES
from core.adaptability import check_source, spec_context
from core.constants import (
    INTERACTIVE_LIBRARIES,
    LANGUAGE_FILE_EXTENSIONS,
    LIBRARIES_METADATA,
    SUPPORTED_LANGUAGES,
    SUPPORTED_LIBRARIES,
)


# Base paths
PROMPTS_DIR = Path(__file__).parent.parent.parent.parent / "prompts"
LIBRARY_PROMPTS_DIR = PROMPTS_DIR / "library"

# Expected files
EXPECTED_BASE_PROMPTS = [
    "plot-generator.md",
    "adaptable-code.md",
    "quality-criteria.md",
    "quality-evaluator.md",
    "spec-id-generator.md",
    "default-style-guide.md",
]

# Library prompts checked for the Python-style structure (## Import / ## Save /
# ## Colors). The JavaScript libraries (chartjs, d3, echarts, highcharts, and the
# React MUI X entry `muix`) follow a different convention — a mount-node / harness
# contract, "## Output Files", and (for muix) a default-exported React component —
# so they are intentionally excluded here, the same way the Phase-1 JS prompts
# are. highcharts moved Python → JavaScript in Phase 2; muix is the first React
# (.tsx) entry.
EXPECTED_LIBRARY_PROMPTS = [
    "matplotlib.md",
    "seaborn.md",
    "plotly.md",
    "bokeh.md",
    "altair.md",
    "plotnine.md",
    "pygal.md",
    "letsplot.md",
]

STATIC_LIBRARIES = ["matplotlib.md", "seaborn.md", "plotnine.md"]


class TestPromptFileExistence:
    """Test that all expected prompt files exist."""

    def test_prompts_directory_exists(self) -> None:
        """Prompts directory should exist."""
        assert PROMPTS_DIR.exists(), f"Prompts directory not found: {PROMPTS_DIR}"
        assert PROMPTS_DIR.is_dir(), f"Prompts path is not a directory: {PROMPTS_DIR}"

    def test_library_directory_exists(self) -> None:
        """Library prompts subdirectory should exist."""
        assert LIBRARY_PROMPTS_DIR.exists(), f"Library prompts not found: {LIBRARY_PROMPTS_DIR}"
        assert LIBRARY_PROMPTS_DIR.is_dir()

    @pytest.mark.parametrize("filename", EXPECTED_BASE_PROMPTS)
    def test_base_prompt_exists(self, filename: str) -> None:
        """Each base prompt file should exist."""
        filepath = PROMPTS_DIR / filename
        assert filepath.exists(), f"Missing base prompt: {filename}"

    @pytest.mark.parametrize("filename", EXPECTED_LIBRARY_PROMPTS)
    def test_library_prompt_exists(self, filename: str) -> None:
        """Each library-specific prompt file should exist."""
        filepath = LIBRARY_PROMPTS_DIR / filename
        assert filepath.exists(), f"Missing library prompt: {filename}"


class TestPromptStructure:
    """Test prompt structure and required sections."""

    @pytest.fixture
    def plot_generator_content(self) -> str:
        """Load plot-generator.md content."""
        return (PROMPTS_DIR / "plot-generator.md").read_text()

    @pytest.fixture
    def quality_criteria_content(self) -> str:
        """Load quality-criteria.md content."""
        return (PROMPTS_DIR / "quality-criteria.md").read_text()

    @pytest.fixture
    def quality_evaluator_content(self) -> str:
        """Load quality-evaluator.md content."""
        return (PROMPTS_DIR / "quality-evaluator.md").read_text()

    def test_plot_generator_has_required_sections(self, plot_generator_content: str) -> None:
        """Plot generator should have Role, Task, Output sections."""
        # Core sections at level 2
        required_sections = ["## Role", "## Task", "## Output"]
        for section in required_sections:
            assert section in plot_generator_content, f"Missing section: {section}"
        # Rules can be at level 2 or 3 (### Rules under ## Output)
        assert "Rules" in plot_generator_content, "Missing Rules section"

    def test_plot_generator_has_code_template(self, plot_generator_content: str) -> None:
        """Plot generator should include a code template."""
        assert "```python" in plot_generator_content, "Missing Python code template"
        # KISS style: a top-down script with comments, not a main() function
        assert "plt.savefig" in plot_generator_content, "Missing plot save example"

    def test_plot_generator_has_fake_functionality_section(self, plot_generator_content: str) -> None:
        """Plot generator should have Fake Functionality section."""
        assert "## Fake Functionality is Forbidden" in plot_generator_content
        assert "NOT_FEASIBLE" in plot_generator_content
        assert "Feasibility Pre-Check" in plot_generator_content

    def test_plot_generator_has_code_style_section(self, plot_generator_content: str) -> None:
        """Plot generator should have Code Style section."""
        assert "## Code Style: Clean and Pythonic" in plot_generator_content
        assert "Variable Naming" in plot_generator_content

    def test_quality_criteria_has_scoring_section(self, quality_criteria_content: str) -> None:
        """Quality criteria should have scoring information."""
        assert "## Stage 2: Quality Scoring" in quality_criteria_content
        assert "### Scoring principles" in quality_criteria_content

    def test_quality_criteria_has_six_categories(self, quality_criteria_content: str) -> None:
        """Quality criteria should have all 6 scoring categories."""
        assert "## Visual Quality" in quality_criteria_content
        assert "## Design Excellence" in quality_criteria_content
        assert "## Spec Compliance" in quality_criteria_content
        assert "## Data Quality" in quality_criteria_content
        assert "## Code Quality" in quality_criteria_content
        assert "## Library Mastery" in quality_criteria_content

    def test_quality_criteria_has_ar08(self, quality_criteria_content: str) -> None:
        """Quality criteria should include AR-08 FAKE_FUNCTIONALITY."""
        assert "AR-08" in quality_criteria_content
        assert "FAKE_FUNCTIONALITY" in quality_criteria_content

    def test_quality_criteria_has_design_excellence(self, quality_criteria_content: str) -> None:
        """Quality criteria should have Design Excellence criteria."""
        assert "DE-01" in quality_criteria_content
        assert "DE-02" in quality_criteria_content
        assert "DE-03" in quality_criteria_content
        assert "Aesthetic Sophistication" in quality_criteria_content
        assert "Data Storytelling" in quality_criteria_content

    def test_quality_criteria_has_library_mastery(self, quality_criteria_content: str) -> None:
        """Quality criteria should have Library Mastery criteria."""
        assert "LM-01" in quality_criteria_content
        assert "LM-02" in quality_criteria_content
        assert "Idiomatic Usage" in quality_criteria_content
        assert "Distinctive Features" in quality_criteria_content

    def test_quality_criteria_has_score_caps(self, quality_criteria_content: str) -> None:
        """Quality criteria should include the correct-but-boring cap."""
        assert "## Score Caps" in quality_criteria_content
        assert "DE-01" in quality_criteria_content
        assert "75" in quality_criteria_content

    def test_quality_criteria_has_anti_inflation(self, quality_criteria_content: str) -> None:
        """Quality criteria should have anti-inflation calibration anchors."""
        assert "## Anti-Inflation" in quality_criteria_content
        assert "72-78" in quality_criteria_content

    def test_vq05_judges_canvas_use_without_percentages(self, quality_criteria_content: str) -> None:
        """VQ-05 rates canvas use by eye: review rules hold no hard thresholds."""
        section = quality_criteria_content.split("### VQ-05:", 1)[1].split("### VQ-06:", 1)[0]
        assert "%" not in section
        assert "Judge by eye in the full-size render, without a percentage" in section

    def test_the_rules_the_judges_applied_are_stated(self, quality_criteria_content: str) -> None:
        """Axis fit, readable ticks, a key for every encoding and labels readable on fills are rules, not taste."""
        sc03 = quality_criteria_content.split("### SC-03:", 1)[1].split("### SC-04:", 1)[0]
        sc04 = quality_criteria_content.split("### SC-04:", 1)[1].split("## Data Quality", 1)[0]
        vq01 = quality_criteria_content.split("### VQ-01:", 1)[1].split("### VQ-02:", 1)[0]
        assert "**Axes fitted to the data.**" in sc03
        assert "**Ticks a reader can use.**" in sc03
        assert "**Every encoding has a key.**" in sc04
        assert "A label printed on a colored fill stays readable on that fill in both themes" in vq01
        assert "Deduct VQ-01 in proportion to the labels that are hard to read." in vq01
        # The generator prompts' zero-start limit example says it is the bar baseline, not the rule.
        sentence = (
            "a line or point axis takes both limits from the data, a little outside its smallest and largest value"
        )
        # Every library prompt that carries the example, so a prompt the edit missed fails here.
        with_example = [path for path in sorted((PROMPTS_DIR / "library").glob("*.md")) if "* 1.15" in path.read_text()]
        assert with_example, "no library prompt carries the `* 1.15` axis-limit example"
        for path in with_example:
            assert sentence in path.read_text(), path.name
        assert sentence in (PROMPTS_DIR / "adaptable-code.md").read_text()
        # ECharts keeps zero on a value axis by default, so its prompt says how a line or point axis leaves it.
        assert "`scale: true`" in (PROMPTS_DIR / "library" / "echarts.md").read_text()
        # Both review prompts point their checklist rows at the new rules, and the routing table names them.
        for prompt in (WORKFLOW_PROMPTS_DIR / "ai-quality-review.md", PROMPTS_DIR / "quality-evaluator.md"):
            text = prompt.read_text()
            assert "(`quality-criteria.md` → VQ-01)?" in text, prompt.name
            assert "(`quality-criteria.md` → SC-03)?" in text, prompt.name
            assert "(`quality-criteria.md` → SC-04)?" in text, prompt.name
        routing = quality_criteria_content.split("### Which criterion a gap belongs to", 1)[1].split(
            "## Score Caps", 1
        )[0]
        assert "| SC-03 defect (axis, ticks) or SC-04 defect (key) |" in routing

    def test_quality_criteria_points_sum_to_100(self, quality_criteria_content: str) -> None:
        """Quality criteria point distribution should sum to 100."""
        # Check that the point distribution table contains 30+20+15+15+10+10=100
        assert "| Visual Quality | 30 |" in quality_criteria_content
        assert "| Design Excellence | 20 |" in quality_criteria_content
        assert "| Spec Compliance | 15 |" in quality_criteria_content
        assert "| Data Quality | 15 |" in quality_criteria_content
        assert "| Code Quality | 10 |" in quality_criteria_content
        assert "| Library Mastery | 10 |" in quality_criteria_content
        assert "| **Total** | **100** |" in quality_criteria_content

    def test_quality_evaluator_has_six_categories(self, quality_evaluator_content: str) -> None:
        """Quality evaluator should have all 6 scoring categories."""
        assert "Design Excellence" in quality_evaluator_content
        assert "Library Mastery" in quality_evaluator_content
        assert "design_excellence" in quality_evaluator_content
        assert "library_mastery" in quality_evaluator_content

    def test_quality_evaluator_has_ar08_check(self, quality_evaluator_content: str) -> None:
        """Quality evaluator should have AR-08 check step."""
        assert "AR-08" in quality_evaluator_content
        assert "Fake Functionality" in quality_evaluator_content or "FAKE_FUNCTIONALITY" in quality_evaluator_content

    def test_quality_evaluator_has_anti_inflation(self, quality_evaluator_content: str) -> None:
        """Quality evaluator should have anti-inflation rules."""
        assert "Anti-Inflation" in quality_evaluator_content
        assert "72-78" in quality_evaluator_content

    @pytest.mark.parametrize("filename", EXPECTED_LIBRARY_PROMPTS)
    def test_library_prompt_has_required_sections(self, filename: str) -> None:
        """Each library prompt should have import, create figure, and save sections."""
        content = (LIBRARY_PROMPTS_DIR / filename).read_text()
        library_name = filename.replace(".md", "")

        # Check for header (normalize by removing hyphens for comparison)
        content_normalized = content.lower().replace("-", "")
        assert f"# {library_name}" in content_normalized, f"Missing header for {library_name}"

        # Check for import section
        assert "## Import" in content or "import" in content.lower(), f"Missing import section in {filename}"

        # Check for code examples
        assert "```python" in content, f"Missing Python code examples in {filename}"

    @pytest.mark.parametrize("filename", EXPECTED_LIBRARY_PROMPTS)
    def test_library_prompt_has_save_section(self, filename: str) -> None:
        """Each library prompt should show how to save the plot."""
        content = (LIBRARY_PROMPTS_DIR / filename).read_text()
        # KISS style: prompts show how to save, not function return types
        save_patterns = ["## Save", "savefig", "save(", "write_image", "save_screenshot", "export_png"]
        has_save_info = any(pattern in content for pattern in save_patterns)
        assert has_save_info, f"Missing save/output section in {filename}"

    @pytest.mark.parametrize("filename", STATIC_LIBRARIES)
    def test_static_library_has_interactive_handling(self, filename: str) -> None:
        """Static library prompts should have Interactive Spec Handling section."""
        content = (LIBRARY_PROMPTS_DIR / filename).read_text()
        assert "## Interactive Spec Handling" in content, f"{filename} missing Interactive Spec Handling section"
        assert "NOT_FEASIBLE" in content, f"{filename} missing NOT_FEASIBLE guidance"
        assert "AR-08" in content, f"{filename} missing AR-08 reference"

    @pytest.mark.parametrize("filename", sorted(path.name for path in LIBRARY_PROMPTS_DIR.glob("*.md")))
    def test_only_interaction_makes_a_plot_not_feasible(self, filename: str) -> None:
        """No prompt tells the generator to give up on a plot its library has no chart type for."""
        content = (LIBRARY_PROMPTS_DIR / filename).read_text()
        assert "should FAIL" not in content
        for match in re.finditer("NOT_FEASIBLE", content):
            before = content[max(0, match.start() - 250) : match.start()]
            assert "interactiv" in before, f"{filename}: NOT_FEASIBLE for something other than interaction: {before!r}"

    @pytest.mark.parametrize(
        "filename", ["chartjs.md", "ggplot2.md", "highcharts.md", "makie.md", "muix.md", "plotnine.md"]
    )
    def test_a_library_without_a_chart_type_points_to_the_shared_rule(self, filename: str) -> None:
        heading = "A missing chart type is no reason to stop"
        assert f"### {heading}\n" in (PROMPTS_DIR / "plot-generator.md").read_text()
        assert heading in " ".join((LIBRARY_PROMPTS_DIR / filename).read_text().split())

    @pytest.mark.parametrize("filename", EXPECTED_LIBRARY_PROMPTS)
    def test_library_prompt_has_color_section(self, filename: str) -> None:
        """Each library prompt should have a Colors section with the anyplot brand color."""
        content = (LIBRARY_PROMPTS_DIR / filename).read_text()
        assert "## Colors" in content, f"{filename} missing ## Colors section"
        # The brand bluish green (#009E73) is mandated as the first-series color
        # across all library prompts — anyplot palette position 1.
        assert "#009E73" in content, f"{filename} missing anyplot brand color reference"

    @pytest.mark.parametrize("filename", EXPECTED_LIBRARY_PROMPTS)
    def test_library_prompt_no_hardcoded_yellow(self, filename: str) -> None:
        """Library prompts should not hardcode Python Yellow as automatic second color."""
        content = (LIBRARY_PROMPTS_DIR / filename).read_text()
        # Check that FFD43B is not in the colors section as a recommended color
        # It may appear in old comments or examples, but should not be in ## Colors
        colors_section_match = re.search(r"## Colors\n(.*?)(?=\n## |\Z)", content, re.DOTALL)
        if colors_section_match:
            colors_section = colors_section_match.group(1)
            assert "#FFD43B" not in colors_section, f"{filename} still has hardcoded Python Yellow in Colors section"


class TestNoPlaceholders:
    """Test that no placeholder text is left in prompts."""

    PLACEHOLDER_PATTERNS = [
        r"\{TODO\}",
        r"\bTODO\b",
        r"\bFIXME\b",
        r"\bXXX\b",
        r"\{placeholder\}",
        r"\{PLACEHOLDER\}",
        r"<INSERT.*>",
        r"\[TBD\]",
    ]

    def _get_all_prompt_files(self) -> list[Path]:
        """Get all markdown files in prompts directory."""
        files = list(PROMPTS_DIR.glob("*.md"))
        files.extend(LIBRARY_PROMPTS_DIR.glob("*.md"))
        return files

    @pytest.mark.parametrize("pattern", PLACEHOLDER_PATTERNS, ids=[p.replace("\\", "") for p in PLACEHOLDER_PATTERNS])
    def test_no_placeholder_pattern(self, pattern: str) -> None:
        """No placeholder patterns should exist in any prompt."""
        regex = re.compile(pattern, re.IGNORECASE)

        for filepath in self._get_all_prompt_files():
            content = filepath.read_text()
            matches = regex.findall(content)
            assert not matches, f"Found placeholder '{pattern}' in {filepath.name}: {matches}"

    def test_no_empty_sections(self) -> None:
        """No empty sections (## Header followed by another ## or end of file)."""
        # Find all level-2 headers and their positions
        header_pattern = re.compile(r"^## .+$", re.MULTILINE)

        for filepath in self._get_all_prompt_files():
            content = filepath.read_text()
            headers = list(header_pattern.finditer(content))

            empty_sections = []
            for i, match in enumerate(headers):
                header = match.group()
                start = match.end()
                # End is either the next header or end of content
                end = headers[i + 1].start() if i + 1 < len(headers) else len(content)
                section_content = content[start:end].strip()

                # Check if section content is empty (only whitespace)
                if not section_content:
                    empty_sections.append(header)

            assert not empty_sections, f"Found empty sections in {filepath.name}: {empty_sections}"


class TestCrossReferences:
    """Test that cross-references in prompts are valid."""

    def test_plot_generator_references_exist(self) -> None:
        """Files referenced in plot-generator.md should exist."""
        content = (PROMPTS_DIR / "plot-generator.md").read_text()

        # Check for references to library prompts
        if "prompts/library/" in content:
            # All library prompts should exist
            for lib_file in EXPECTED_LIBRARY_PROMPTS:
                assert (LIBRARY_PROMPTS_DIR / lib_file).exists()

    def test_no_broken_internal_links(self) -> None:
        """Internal markdown links should point to existing files."""
        link_pattern = re.compile(r"\[.*?\]\((?!http)([^)]+\.md)\)")

        for filepath in PROMPTS_DIR.glob("**/*.md"):
            content = filepath.read_text()
            links = link_pattern.findall(content)

            for link in links:
                # Resolve relative to the file's directory
                target = (filepath.parent / link).resolve()
                # Also check relative to prompts root
                target_alt = (PROMPTS_DIR / link).resolve()

                exists = target.exists() or target_alt.exists()
                assert exists, f"Broken link in {filepath.name}: {link}"


class TestPromptConsistency:
    """Test consistency across prompts."""

    def test_all_libraries_have_same_structure(self) -> None:
        """All library prompts should have consistent structure."""
        structures: dict[str, set[str]] = {}
        section_pattern = re.compile(r"^## (.+)$", re.MULTILINE)

        for lib_file in EXPECTED_LIBRARY_PROMPTS:
            content = (LIBRARY_PROMPTS_DIR / lib_file).read_text()
            sections = set(section_pattern.findall(content))
            structures[lib_file] = sections

        # Check that all have at least the common sections
        common_sections = {"Import", "Colors"}
        for lib_file, sections in structures.items():
            missing = common_sections - sections
            assert not missing, f"{lib_file} missing common sections: {missing}"

    @pytest.mark.parametrize(
        "prompt_path",
        [
            PROMPTS_DIR / "quality-criteria.md",
            PROMPTS_DIR / "quality-evaluator.md",
            PROMPTS_DIR / "workflow-prompts" / "ai-quality-review.md",
        ],
        ids=lambda p: p.name,
    )
    def test_the_reviewer_never_sees_the_approval_cascade(self, prompt_path: Path) -> None:
        """P10: a review scores without the bar in view. The thresholds and
        what follows from a score live in the workflow and in the docs."""
        content = prompt_path.read_text()
        for phrase in (
            "≥ 90",
            ">= 90",
            "Review 1",
            "ai-approved, merge",
            "repair loop exists",
            "Cascading",
            "cascade",
            "cannot pass on first review",
            "To reach 90+",
            "→ Repair loop",
            "current ~95% scoring 90+",
        ):
            assert phrase not in content, phrase
        overview = (PROMPTS_DIR.parent / "docs" / "workflows" / "overview.md").read_text()
        assert "Score >= 90" in overview and "Score >= 50" in overview

    def test_scoring_categories_consistent(self) -> None:
        """Quality criteria and evaluator should have the same 6 categories."""
        criteria = (PROMPTS_DIR / "quality-criteria.md").read_text()
        evaluator = (PROMPTS_DIR / "quality-evaluator.md").read_text()

        categories = [
            "Visual Quality",
            "Design Excellence",
            "Spec Compliance",
            "Data Quality",
            "Code Quality",
            "Library Mastery",
        ]

        for category in categories:
            assert category in criteria, f"Missing {category} in quality-criteria.md"
            assert category in evaluator, f"Missing {category} in quality-evaluator.md"


class TestPromptQuality:
    """Test overall prompt quality."""

    def test_prompts_not_too_short(self) -> None:
        """Prompts should have substantial content (>100 chars)."""
        min_length = 100

        for filepath in PROMPTS_DIR.glob("**/*.md"):
            if filepath.name == "README.md":
                continue
            content = filepath.read_text()
            assert len(content) > min_length, f"{filepath.name} too short ({len(content)} chars)"

    def test_prompts_have_headers(self) -> None:
        """All prompts should have at least one header."""
        for filepath in PROMPTS_DIR.glob("**/*.md"):
            if filepath.name == "README.md":
                continue
            content = filepath.read_text()
            assert re.search(r"^#+ ", content, re.MULTILINE), f"{filepath.name} has no markdown headers"

    def test_code_blocks_have_language(self) -> None:
        """Code blocks should specify language for syntax highlighting."""
        # Pattern for code blocks without language
        unlabeled_pattern = re.compile(r"^```\s*$", re.MULTILINE)
        labeled_pattern = re.compile(r"^```\w+", re.MULTILINE)

        for filepath in PROMPTS_DIR.glob("**/*.md"):
            content = filepath.read_text()
            unlabeled = len(unlabeled_pattern.findall(content))
            labeled = len(labeled_pattern.findall(content))

            # If there are code blocks, at least some should have language hints
            # Prompts often use unlabeled blocks for output examples
            total = unlabeled + labeled
            if total > 0:
                labeled_ratio = labeled / total
                assert labeled_ratio >= 0.2, (
                    f"{filepath.name} has too few labeled code blocks "
                    f"({labeled}/{total} = {labeled_ratio:.0%}, need ≥20%)"
                )


class TestFifteenLibraryCoverage:
    """Review prompts must know the full library registry.

    Guards against the drift the 2026-07-08 audit found (M#12): scoring
    prompts still describing the 9-Python-library era while the pipeline
    reviews R, Julia, and JavaScript implementations. Expectations derive
    from core.constants so a future library lands here as a failing test,
    not as silent scoring bias.
    """

    WORKFLOW_PROMPTS_DIR = PROMPTS_DIR / "workflow-prompts"

    SCORING_PROMPTS = [PROMPTS_DIR / "quality-evaluator.md", PROMPTS_DIR / "workflow-prompts" / "ai-quality-review.md"]

    @pytest.mark.parametrize("prompt_path", SCORING_PROMPTS, ids=lambda p: p.name)
    def test_interactive_library_list_matches_registry(self, prompt_path: Path) -> None:
        """The '**Interactive libraries**' line must EQUAL the canonical set —
        a missing entry biases scoring against that library, an extra entry
        makes reviewers expect HTML output the library never produces."""
        content = prompt_path.read_text()
        line = next((line for line in content.splitlines() if line.startswith("**Interactive libraries**")), None)
        assert line is not None, f"{prompt_path.name} has no '**Interactive libraries**' line"
        listed = {entry.strip().rstrip(".") for entry in line.rsplit(":", 1)[1].split(",")}
        assert listed == set(INTERACTIVE_LIBRARIES), (
            f"{prompt_path.name} interactive list drifted — "
            f"missing: {sorted(set(INTERACTIVE_LIBRARIES) - listed)}, "
            f"extra: {sorted(listed - set(INTERACTIVE_LIBRARIES))}"
        )

    @pytest.mark.parametrize("prompt_path", SCORING_PROMPTS, ids=lambda p: p.name)
    def test_every_file_extension_documented(self, prompt_path: Path) -> None:
        """Language defaults plus per-library overrides (.tsx) must all appear."""
        expected = set(LANGUAGE_FILE_EXTENSIONS.values()) | {
            lib["file_extension"] for lib in LIBRARIES_METADATA if "file_extension" in lib
        }
        content = prompt_path.read_text()
        missing = [ext for ext in sorted(expected) if f"`{ext}`" not in content]
        assert not missing, f"{prompt_path.name} missing file extensions: {missing}"

    @pytest.mark.parametrize(
        "prompt_path",
        [
            PROMPTS_DIR / "quality-criteria.md",
            PROMPTS_DIR / "quality-evaluator.md",
            PROMPTS_DIR / "workflow-prompts" / "ai-quality-review.md",
        ],
        ids=lambda p: p.name,
    )
    def test_sc04_title_rule_accepts_every_language(self, prompt_path: Path) -> None:
        """SC-04's language set must include every supported language, or every
        correct JS/Julia title costs points."""
        content = prompt_path.read_text()
        sc04_lines = [line for line in content.splitlines() if "language ∈" in line]
        assert sc04_lines, f"{prompt_path.name} has no SC-04 'language ∈' rule"
        joined = "\n".join(sc04_lines)
        missing = [lang for lang in sorted(SUPPORTED_LANGUAGES) if lang not in joined]
        assert not missing, f"{prompt_path.name} SC-04 language set missing: {missing}"

    def test_checklist_example_uses_canonical_six_keys(self) -> None:
        """The step-10 review_checklist.json example must show exactly the six
        canonical category keys (the website renders this shape directly)."""
        content = (self.WORKFLOW_PROMPTS_DIR / "ai-quality-review.md").read_text()
        for key in (
            "visual_quality",
            "design_excellence",
            "spec_compliance",
            "data_quality",
            "code_quality",
            "library_mastery",
        ):
            assert f'"{key}"' in content, f"checklist example missing key: {key}"
        assert "library_features" not in content, "stale 5-category checklist key resurfaced"


CHARACTERISTICS_HEADING = "## What a good version looks like"
PLOTS_DIR = PROMPTS_DIR.parent / "plots"
WORKFLOW_PROMPTS_DIR = PROMPTS_DIR / "workflow-prompts"

# Hand-seeded (owner-approved, one-off) characteristic sections for the most
# regenerated / central plot types, split to one kind per bullet ("A good
# version shows:" / "Expected, not a defect:") in the P0 lint PR. Every other
# spec gets the section from spec-create or the one-time backfill, or keeps
# relying on the review inferring it from Description/Notes.
SEEDED_CHARACTERISTIC_SPECS = [
    "bubble-basic",
    "scatter-basic",
    "line-basic",
    "bar-basic",
    "heatmap-basic",
    "heatmap-correlation",
    "violin-basic",
    "network-force-directed",
]


def _specs_with_characteristics() -> list[str]:
    return sorted(
        path.parent.name
        for path in PLOTS_DIR.glob("*/specification.md")
        if CHARACTERISTICS_HEADING in path.read_text(encoding="utf-8")
    )


class TestPlotTypeCharacteristics:
    """The per-spec "What a good version looks like" section and the review
    rules built on it (regen-stability experiment on bubble-basic, 2026-09-27:
    marks displaced by collision layouts, invisible size-legend glyphs and extra
    encodings on -basic specs were scored as strengths or not at all)."""

    def test_template_ends_with_characteristics_section(self) -> None:
        """Trailing, so sync_to_postgres' `(?=\\n##|\\Z)` split can't leak it into Notes."""
        content = (PROMPTS_DIR / "templates" / "specification.md").read_text()
        headings = re.findall(r"^## .+$", content, re.MULTILINE)
        assert headings[-2:] == ["## Notes", CHARACTERISTICS_HEADING]

    def test_template_placeholders_carry_the_kinds(self) -> None:
        content = (PROMPTS_DIR / "templates" / "specification.md").read_text()
        section = content[content.index(CHARACTERISTICS_HEADING) :]
        assert "\n- A good version shows: {" in section
        assert "\n- Expected, not a defect: {" in section
        assert "3-6 in total, one kind per bullet" in section
        assert "the basic variant's" in section
        assert "Derived layers (trend or fit lines" in section

    def test_quality_criteria_covers_new_rules(self) -> None:
        content = (PROMPTS_DIR / "quality-criteria.md").read_text()
        assert "## Plot-Type Characteristics" in content
        assert content.index("## Plot-Type Characteristics") < content.index("## Score Caps")
        assert "What a good version looks like" in content
        assert "Data-value integrity" in content
        assert "Legend glyphs" in content
        assert "hides information" in content
        assert "Variant creep on `-basic` specs" in content
        assert "Affirmative properties" in content
        assert "absence of a permitted thing never deducts" in content
        assert "not the render's chrome" in content
        # One kind per bullet, and what a permission never becomes.
        assert "`A good version shows:`" in content
        assert "`Expected, not a defect:`" in content
        assert "Nothing an `Expected, not a defect:` bullet names is ever a weakness" in content
        assert "A permission is not an aspect to exhibit" in content
        assert "Related but different form" in content
        assert "spline overshoot" in content

    @pytest.mark.parametrize(
        "prompt_path",
        [WORKFLOW_PROMPTS_DIR / "ai-quality-review.md", PROMPTS_DIR / "quality-evaluator.md"],
        ids=lambda p: p.name,
    )
    def test_scoring_prompts_mirror_the_rules(self, prompt_path: Path) -> None:
        """Both scoring prompts — the workflow reviewer and the one
        scripts/evaluate-plot.py concatenates with the rubric — carry the
        same characteristic-section rules, so neither scores by the old ones."""
        content = prompt_path.read_text()
        assert "What a good version looks like" in content
        assert "affirmative properties" in content
        assert "absence of a permitted thing never deducts" in content
        assert "hides information" in content
        assert "visible in BOTH themes" in content
        assert "Marks sit at their data values" in content
        assert "layout-positioned types" in content
        assert "any jitter, dodge or offset the spec's Data or Notes ask for" in content
        assert "neither requires nor offers as optional" in content
        assert "wrong variant" in content
        assert "are permissions, not features" in content
        assert "`A good version shows:` bullets are *affirmative properties*" in content
        assert "`Expected, not a defect:` bullets are *permissions*" in content
        assert "Nothing a permission names is ever a weakness" in content
        assert "A permission is not an aspect to exhibit" in content
        assert "a donut for a pie" in content
        assert "spline overshoot" in content
        assert "Check each Notes bullet and each `A good version shows:` bullet" in content

    @pytest.mark.parametrize(
        "prompt_path",
        [
            PROMPTS_DIR / "quality-criteria.md",
            PROMPTS_DIR / "quality-evaluator.md",
            WORKFLOW_PROMPTS_DIR / "ai-quality-review.md",
        ],
        ids=lambda p: p.name,
    )
    def test_dq02_excludes_real_politics_not_fictional_parliaments(self, prompt_path: Path) -> None:
        """DQ-02's content policy targets real political content; a clearly
        fictional parliament (parliament-basic asks for one) is not zeroed."""
        content = prompt_path.read_text()
        assert "Real politics" in content
        assert "fictional parliament" in content
        assert "is not political content" in content
        assert "❌ Politics (" not in content

    def test_a_real_name_carries_real_numbers_in_every_copy(self) -> None:
        """The generator and the reviewer hold the same rule on names. A copy that
        still allowed real terms beside invented numbers would let one stage
        produce what the other one marks down."""
        for path in (PROMPTS_DIR / "quality-criteria.md", PROMPTS_DIR / "quality-evaluator.md"):
            content = path.read_text()
            assert (
                "**Real names carry real numbers.** Name and numbers are either both real or both invented." in content
            )
            assert "The mix scores 1" in content, path.name
        generator = (PROMPTS_DIR / "plot-generator.md").read_text()
        assert "**Real names:** a real name carries real numbers. Name and numbers are either both real" in generator
        review = (WORKFLOW_PROMPTS_DIR / "ai-quality-review.md").read_text()
        assert "Real names beside invented numbers score 1" in review
        assert "A DQ-02 line for real names beside invented numbers lists the names" in review
        for path in PROMPTS_DIR.rglob("*.md"):
            content = path.read_text()
            for permission in (
                "terms are welcome with invented numbers",
                "with invented numbers are no defect",
                "Real names here are brands, teams and companies",
                "→ real region names",
            ):
                assert permission not in content, f"{path.name}: {permission}"

    def test_regen_step_8b_rules(self) -> None:
        """Step 8b: a permission is never an improvement ref, an unasked layer
        is never an improvement, and the regression wording carries the SC-03
        exemptions and the required-element exception."""
        content = (WORKFLOW_PROMPTS_DIR / "ai-quality-review.md").read_text()
        step = content[content.index("### 8b.") : content.index("### 9.")]
        assert "can never be an improvement `ref`" in step
        assert "is never an improvement, on any spec" in step
        assert "Chrome the criteria require (title format, legend, axis labels, color bar) is not an addition" in step
        assert "jitter in categorical strip and swarm plots" in step
        assert "layout-positioned types" in step
        assert "any jitter, dodge or offset the spec's Data or Notes ask for" in step
        assert "a required element the predecessor lacked is an improvement, not an addition" in step
        assert "every `C` ref an id of an `A good version shows:` bullet" in step
        assert "(jitter, force or declutter passes that move the marks)" not in step
        # P8: the code improvement bullet and the source carve-out for CQ items.
        assert "List it under `code_improvements`" in step
        assert "Only `W` ids qualify" in step
        assert "(or its source, `/tmp/anyplot-prev-impl${EXT}`, for CQ items" in step
        assert "code-only changes still never go under `improvements`" in step
        example = json.loads(step.split("```json\n", 1)[1].split("\n```", 1)[0])
        assert example["code_improvements"] == []

    def test_generation_prompts_forbid_moving_marks(self) -> None:
        for path in (
            WORKFLOW_PROMPTS_DIR / "impl-generate-claude.md",
            WORKFLOW_PROMPTS_DIR / "impl-repair-claude.md",
            PROMPTS_DIR / "plot-generator.md",
        ):
            content = path.read_text()
            assert "What a good version looks like" in content or "characteristic section" in content, path.name
            assert re.search(r"never (?:by )?mov(?:e|ing) marks", content, re.IGNORECASE), path.name
            # The SC-03 exemptions travel with the rule, or generation would
            # "fix" legitimate strip-plot jitter or network layouts.
            assert "layout-positioned types" in content, path.name
            assert "any jitter, dodge or offset the spec's Data or Notes ask for" in content, path.name
            # Permissions are never targets (the bubble-overlap leak: data
            # clustered to "show" the overlap a spec only permits).
            assert "`Expected, not a defect:` bullets are permissions, not targets" in content, path.name
            assert re.search(r"never shape the data to produce them", content, re.IGNORECASE), path.name

    @pytest.mark.parametrize(
        "prompt_path",
        [WORKFLOW_PROMPTS_DIR / "impl-generate-claude.md", WORKFLOW_PROMPTS_DIR / "impl-repair-claude.md"],
        ids=lambda p: p.name,
    )
    def test_regen_and_repair_decline_unreal_weaknesses(self, prompt_path: Path) -> None:
        content = prompt_path.read_text()
        assert 'Address every bullet under "Weaknesses"' not in content
        assert "(fix these problems - decide HOW yourself)" not in content
        assert "Keep the data scenario and the variant" in content
        assert "Don't add code for changes that don't show" in content
        assert "Declined:" in content

    def test_spec_polish_never_touches_the_section(self) -> None:
        content = (WORKFLOW_PROMPTS_DIR / "spec-polish-claude.md").read_text()
        assert "Do NOT author, rewrite" in content
        assert "What a good version looks like" in content
        assert "is out of scope for this audit" in content

    @pytest.mark.parametrize("spec_id", SEEDED_CHARACTERISTIC_SPECS)
    def test_seeded_spec_has_section(self, spec_id: str) -> None:
        content = (PLOTS_DIR / spec_id / "specification.md").read_text(encoding="utf-8")
        assert CHARACTERISTICS_HEADING in content, f"{spec_id} lost its seeded characteristic section"

    @pytest.mark.parametrize("spec_id", _specs_with_characteristics())
    def test_section_follows_parser_format(self, spec_id: str) -> None:
        """The parser contract the regen gate reads as C1..Cn, checked by the
        same lint CI runs (automation/scripts/spec_characteristics_lint.py
        `contract`): heading once, last section, column-0 `- ` bullets with a
        kind prefix, 2-8 of them. House style (3-6, one line each) is the
        lint's `style` check, which only warns."""
        content = (PLOTS_DIR / spec_id / "specification.md").read_text(encoding="utf-8")
        findings = check_contract(content)
        assert not findings, f"{spec_id}: " + "; ".join(f"{f.rule} line {f.line}: {f.message}" for f in findings)


REVIEW_PROMPT = WORKFLOW_PROMPTS_DIR / "ai-quality-review.md"
GENERATION_PROMPTS = [
    WORKFLOW_PROMPTS_DIR / "impl-generate-claude.md",
    WORKFLOW_PROMPTS_DIR / "impl-repair-claude.md",
    PROMPTS_DIR / "plot-generator.md",
]


class TestDefectsAndSuggestions:
    """P3: a weakness is a defect line or a `Suggestion:` line, a regen review
    classifies the previous weaknesses (obsolete included), and generation acts
    on defects only (regen round 1, 2026-09-27: 17 of 30 cited improvements
    were suggestions and six merges rested on no defect)."""

    def _section(self, content: str, start: str, end: str) -> str:
        return content[content.index(start) : content.index(end, content.index(start))]

    def test_template_weaknesses_use_the_two_formats(self) -> None:
        content = REVIEW_PROMPT.read_text()
        template = self._section(content, "### 9.", "### 10.")
        weaknesses = self._section(template, "### Weaknesses", "### Regeneration comparison")
        lines = [line[2:] for line in weaknesses.splitlines() if line.startswith("- ")]
        assert len(lines) >= 4
        assert all(DEFECT_RE.match(line) or SUGGESTION_RE.match(line) for line in lines), lines
        assert any(SUGGESTION_RE.match(line) for line in lines)
        assert sum(1 for line in lines if DEFECT_RE.match(line)) == 3

    def test_old_order_sections_are_gone(self) -> None:
        content = REVIEW_PROMPT.read_text()
        for phrase in ("Issues Found", "AI Feedback for Next Attempt", "Consider a more refined"):
            assert phrase not in content, phrase
        gate = (PROMPTS_DIR.parent / "automation" / "scripts" / "regen_gate.py").read_text()
        assert "FIX these" not in gate

    def test_every_review_reads_the_definitions(self) -> None:
        content = REVIEW_PROMPT.read_text()
        section = self._section(content, "### 8a.", "### 8b.")
        assert "(every review)" in section
        assert "`Suggestion: <idea>`" in section
        assert "At most three" in section
        assert "A behavior is never both a strength and a weakness" in section
        assert "Never write a defect that asks to add something the spec does not ask for" in section
        assert "never suggest a layer the spec does not ask for" in section
        assert "Never propose moving marks" in section

    def test_step_8b_classifies_and_keeps_the_scores_final(self) -> None:
        content = REVIEW_PROMPT.read_text()
        step = self._section(content, "### 8b.", "### 9.")
        for word in ("prev_checklist", "prev_weaknesses", "obsolete", "`rule`"):
            assert word in step, word
        assert "change the claim, never the scores" in step
        assert "`prev_checklist` and `review_checklist.json` are final" in step
        assert "an unclassified `W` counts as a suggestion" in step
        # D7: the gate list stays as it is until P6-B, and 8b never says what carries.
        assert "at least one improvement a viewer can see (non-empty `where_visible`)" in step
        for phrase in ("carrier", "carries a merge", "never carry", "DE and LM"):
            assert phrase not in step, phrase

    def test_step_10_runs_the_self_check(self) -> None:
        content = REVIEW_PROMPT.read_text()
        step = self._section(content, "### 10.", "### 11.")
        assert "python3 /tmp/anyplot-regen-gate.py check-feedback" in step
        assert "--regen review_regen.json --prev-weaknesses /tmp/anyplot-prev-weaknesses.json" in step
        # The regen flags are code the block runs when review_regen.json exists,
        # not a commented-out alternative a reviewer following it never runs.
        assert "if [ -f review_regen.json ]; then" in step
        regen_lines = [line for line in step.splitlines() if "--regen review_regen.json" in line]
        assert regen_lines and not any(line.lstrip().startswith("#") for line in regen_lines), regen_lines
        assert "never `prev_checklist` or `review_checklist.json`" in step
        assert '"prev_checklist": {' in step and '"prev_weaknesses": [' in step

    def test_important_list_carries_the_rules(self) -> None:
        important = REVIEW_PROMPT.read_text().split("## Important", 1)[1]
        assert "Every weakness line is a defect" in important
        assert "Never write a defect that asks to add something the spec does not ask for" in important
        assert "On a `-basic` spec, never suggest a layer the spec does not ask for" in important
        assert "Every weakness is acted on by the next generation" not in important

    def test_canvas_weakness_is_a_defect_line(self) -> None:
        content = REVIEW_PROMPT.read_text()
        assert "`VQ-05 (both): Canvas dimensions drifted from required target." in content

    @pytest.mark.parametrize("prompt_path", GENERATION_PROMPTS, ids=lambda p: p.name)
    def test_generation_acts_on_defects_only(self, prompt_path: Path) -> None:
        content = prompt_path.read_text()
        assert "`Suggestion:` line" in content
        assert "suggestion, not taken" in content
        assert "obsolete" in content
        assert "checklist is context" in content

    def test_step_8b_writes_the_rescore_as_a_full_review(self) -> None:
        """P9b: 8b step 5 writes review_prev.json, which a keep stores as the
        live implementation's review; its checklist is prev_checklist."""
        step = self._section(REVIEW_PROMPT.read_text(), "### 8b.", "### 9.")
        assert step.index("4. **Write `review_regen.json`**") < step.index("5. **Write `review_prev.json`**")
        for key in ("image_description", "criteria_checklist", "strengths", "weaknesses"):
            assert f"`{key}`" in step, key
        # P10: the reviewer writes no verdict; the write-back sets it.
        assert "`verdict`" not in step
        assert "Every item score equals the same item in `prev_checklist`" in step
        assert "each category's `score` is the sum of its items" in step
        assert "skip steps 1–5, do not write `review_regen.json` or `review_prev.json`" in step
        # P3.1: a P item of kind addition or polish is a suggestion line, not a defect line.
        assert (
            "They become the defect lines of `review_prev.json` (step 5), except the ones step 3 lists as an "
            "`addition` or `polish`"
        ) in step
        assert "without the `P` id, then at most three `Suggestion:` lines" in step
        assert "with kind `addition` or `polish` is one of those `Suggestion:` lines, not a defect line" in step
        assert "in that order" not in step
        assert "never mention the new render, the comparison, or the regeneration" in step
        assert "No score key and no verdict: the stored score is `prev_rescored`" in step
        assert "changes nothing you decided above" in step

    def test_step_10_has_the_review_prev_example_and_checks_it(self) -> None:
        content = REVIEW_PROMPT.read_text()
        step = self._section(content, "### 10.", "### 11.")
        example = step.split("cat > review_prev.json << 'EOF'\n", 1)[1].split("\nEOF", 1)[0]
        assert "python3 -c \"import json; json.load(open('review_prev.json'))\"" in step
        for key in ("image_description", "criteria_checklist", "strengths", "weaknesses"):
            assert f'"{key}"' in example, key
        assert '"quality_score"' not in example and '"prev_rescored"' not in example
        assert '"verdict"' not in example and "review_verdict.txt" not in step
        # The example agrees with the review_regen.json example: its items are
        # prev_checklist's, each category is the sum of its prev_checklist
        # items, and the categories add up to prev_rescored (no cap applies).
        regen = json.loads(step.split("cat > review_regen.json << 'EOF'\n", 1)[1].split("\nEOF", 1)[0])
        items = re.findall(r'"id": "([A-Z]{2}-\d{2})", "name": "[^"]*", "score": (\d+)', example)
        assert items and all(regen["prev_checklist"][cid] == int(score) for cid, score in items)
        categories = re.findall(r'"[a-z_]+": \{\s*"score": (\d+),\s*"max": (\d+)', example)
        assert len(categories) == 6
        assert [int(score) for score, _ in categories] == [
            sum(v for cid, v in regen["prev_checklist"].items() if cid.startswith(prefix))
            for prefix in ("VQ", "DE", "SC", "DQ", "CQ", "LM")
        ]
        assert sum(int(score) for score, _ in categories) == regen["prev_rescored"]
        assert [int(top) for _, top in categories] == [30, 20, 15, 15, 10, 10]
        weaknesses = json.loads(re.search(r'"weaknesses": (\[.*\])\n', example).group(1))
        assert DEFECT_RE.match(weaknesses[0]) and SUGGESTION_RE.match(weaknesses[-1])
        # The self-check covers the file whenever review_regen.json exists.
        flags = [line for line in step.splitlines() if "--prev-review review_prev.json" in line]
        assert len(flags) == 1 and "FLAGS+=(--regen review_regen.json" in flags[0]
        assert "goes only into `review_regen.json`" not in content
        assert (
            "except `review_regen.json` and `review_prev.json`, which describe your re-score of the predecessor" in step
        )
        assert "A `review_prev.json` problem is fixed in `review_prev.json`" in step

    def test_step_8b_names_the_improvement_kinds(self) -> None:
        """P3.1: every improvement names a kind; the prompt defines the four
        kinds but never says which carry (D7)."""
        content = REVIEW_PROMPT.read_text()
        step = self._section(content, "### 8b.", "### 9.")
        for kind in ("fix", "removal", "addition", "polish"):
            assert f"     - `{kind}` — " in step, kind
        assert "every improvement names one `kind`" in step
        assert "An `addition` or `polish` item names no violated rule (8a)" in step
        assert "in `review_prev.json` it is a `Suggestion:` line" in step
        # An addition or polish fixes no rule: it names none and claims no score delta.
        assert "or, for an `addition` or `polish` (see **Kind**), changes something no rule required" in step
        assert 'A `P` or `"new"` item of kind `fix` or `removal` also names its `rule`' in step
        assert "An improvement of kind `fix` or `removal` that claims a criterion" in step
        # Definitions only: nothing says which kinds count for the gate.
        for phrase in ("only a fix", "do not count", "does not count toward", "kinds that count", "gate ignores"):
            assert phrase not in step.lower(), phrase
        # Both examples carry a kind on every improvement.
        example = json.loads(step.split("```json\n", 1)[1].split("\n```", 1)[0])
        assert all(item.get("kind") in ("fix", "removal", "addition", "polish") for item in example["improvements"])
        one_liner = self._section(content, "### 10.", "### 11.")
        regen = json.loads(one_liner.split("cat > review_regen.json << 'EOF'\n", 1)[1].split("\nEOF", 1)[0])
        assert all(item.get("kind") == "fix" for item in regen["improvements"])

    def test_examples_use_an_in_scope_collision(self) -> None:
        """P3.1: the BEAU-001 callout is polish on bubble-basic, so the prompt's
        examples use the size legend's label, which the Notes require."""
        content = REVIEW_PROMPT.read_text()
        assert "BEAU-001" not in content
        assert '"Size-legend value labels clear of their reference bubbles"' in content
        assert 'the size legend\'s "500" label overlaps its reference bubble' in content

    def test_8a_scope_and_counter_examples(self) -> None:
        section = self._section(REVIEW_PROMPT.read_text(), "### 8a.", "### 8b.")
        assert (
            "polishing an element the spec's scope excludes (on a `-basic` spec, the layers SC-01 lists; on any "
            "spec, an annotation or callout the spec does not request), including moving another element clear of it"
        ) in section
        assert "moving the label clear of it, like recoloring the line, is a suggestion" in section
        assert "A count plot without percentage labels has no DQ-01 defect" in section
        assert '"if drawn"' in section and '"the Notes allow"' in section

    @pytest.mark.parametrize(
        "prompt_path",
        [WORKFLOW_PROMPTS_DIR / "ai-quality-review.md", PROMPTS_DIR / "quality-evaluator.md"],
        ids=lambda p: p.name,
    )
    def test_dq01_row_names_optional_features(self, prompt_path: Path) -> None:
        row = next(line for line in prompt_path.read_text().splitlines() if line.startswith("| DQ-01 |"))
        assert "neither is an optional feature the Notes only allow" in row
        assert "a missing optional feature deducts nothing" in row
        criteria = (PROMPTS_DIR / "quality-criteria.md").read_text()
        assert "**An optional feature is not an aspect to exhibit either.**" in criteria

    def test_important_list_names_the_stored_rescore(self) -> None:
        important = REVIEW_PROMPT.read_text().split("## Important", 1)[1]
        assert "including `review_prev.json`, which is stored as the live implementation's review" in important

    def test_f5_one_addition_is_creep(self) -> None:
        criteria = (PROMPTS_DIR / "quality-criteria.md").read_text()
        assert "one such addition is enough" in criteria
        assert "several annotation layers" not in criteria
        assert "the list names the likeliest additions, not all of them" in criteria
        for path in (REVIEW_PROMPT, *GENERATION_PROMPTS):
            content = path.read_text()
            assert "reference lines" in content or "reference or" in content, path.name
            assert "callouts" in content, path.name
        assert "one is enough, listed in the variant bullet or not" in REVIEW_PROMPT.read_text()


REPO_ROOT = PROMPTS_DIR.parent
JS_LIBRARY_PROMPTS = ["d3.md", "echarts.md", "chartjs.md", "highcharts.md", "muix.md"]
LANGUAGE_BLOCK_RE = re.compile(r"^\*\*(Python|R|Julia|JavaScript) — compute with:\*\*$")


def _language_blocks(content: str) -> dict[str, str]:
    """The four "compute with" blocks: the lead-in line and its list lines."""
    blocks: dict[str, str] = {}
    lines = content.splitlines()
    for i, line in enumerate(lines):
        m = LANGUAGE_BLOCK_RE.match(line)
        if not m:
            continue
        body = [line]
        for follow in lines[i + 1 :]:
            if not follow.startswith(("- ", "  ")):
                break
            body.append(follow)
        blocks[m.group(1)] = "\n".join(body)
    return blocks


class TestLeanCode:
    """P8: implementations compute with the runtime's libraries, and CQ-04
    deducts one point for a written-out algorithm an available call computes,
    naming the call and the lines."""

    def test_quality_criteria_carries_the_rule(self) -> None:
        criteria = (PROMPTS_DIR / "quality-criteria.md").read_text()
        cq04 = criteria[criteria.index("### CQ-04") : criteria.index("## Library Mastery")]
        assert "#### Available to compute with" in cq04
        assert "no algorithm written out that an available call computes" in cq04
        assert "``CQ-04 (code): lines A–B" in cq04 and "→ `<call>` (<package>)" in cq04
        assert "Without a concrete replacement it is a `Suggestion:` line" in cq04
        assert "never takes CQ-04 to 0" in cq04
        # The defect line's target stays checkable (a call or a removal): a helper the review asks for is a suggestion.
        assert (
            "A CQ-04 defect's target is an existing library call or a removal, never extracting a custom helper" in cq04
        )
        assert "A function that wraps the plot or the save is never a replacement" in cq04
        assert "never a new helper function" not in criteria
        assert "never credit a hand-roll for avoiding one" in cq04
        assert "ok but slightly verbose" not in criteria

    def test_scoring_rows_name_the_rule(self) -> None:
        review_row = next(line for line in REVIEW_PROMPT.read_text().splitlines() if line.startswith("| CQ-04 |"))
        assert "No algorithm written out that an available call computes" in review_row
        assert "Name the call and the line range" in review_row
        evaluator = (PROMPTS_DIR / "quality-evaluator.md").read_text()
        evaluator_row = next(line for line in evaluator.splitlines() if line.startswith("| CQ-04 |"))
        assert "No algorithm written out that an available call computes" in evaluator_row
        important = REVIEW_PROMPT.read_text().split("## Important", 1)[1]
        assert "never credit a hand-roll for avoiding one" in important

    def test_generator_has_the_lean_code_section(self) -> None:
        content = (PROMPTS_DIR / "plot-generator.md").read_text()
        section = content[content.index("### Lean code") : content.index("## Visual Quality")]
        assert "never by hand" in section
        assert "a short helper above its first use (CQ-01)" in section
        assert "A function that wraps the plot or the save is never a replacement" in section
        assert "never a new helper function" not in content
        assert "no code golf" in section
        assert 'Installed packages are not "dependencies" to avoid' in section
        assert "(CQ-04 includes the lean-code rule below)" in content

    def test_regen_prompt_keeps_a_square_plot_square(self) -> None:
        """Three matplotlib regenerations of 2026-11-21 kept the old landscape figure of an equal-aspect plot, whose
        empty sides the old `bbox_inches="tight"` had cut away, and shrank it to the middle of the canvas."""
        content = (WORKFLOW_PROMPTS_DIR / "impl-generate-claude.md").read_text()
        step = content[content.index("## Step 0: Canvas dimensions") : content.index("## Step 1:")]
        assert "Choose the orientation from what the plot draws, not from the old figure" in step
        assert 'a plot that keeps a 1:1 aspect (`set_aspect("equal")`, `axis("equal")`' in step
        assert "takes the square pair" in step
        assert 'let `bbox_inches="tight"` cut the empty sides away' in step
        assert "Venn diagrams, circle packing, polar charts, a plot drawn with equal axes" in step
        for library in ("matplotlib.md", "seaborn.md"):
            square = next(
                line for line in (LIBRARY_PROMPTS_DIR / library).read_text().splitlines() if "# Square" in line
            )
            assert "only for" not in square and "Venn, polar, equal axes" in square

    def test_regen_prompt_applies_only_a_named_replacement(self) -> None:
        content = (WORKFLOW_PROMPTS_DIR / "impl-generate-claude.md").read_text()
        assert "A `CQ-04` weakness names its replacement: apply exactly that replacement" in content
        assert "Without a CQ-04 weakness, leave computations as they are on a regeneration" in content
        assert "names a call the runtime does not provide" in content

    @pytest.mark.parametrize("filename", JS_LIBRARY_PROMPTS)
    def test_js_library_prompt_has_a_computation_line(self, filename: str) -> None:
        assert "**Computation:**" in (LIBRARY_PROMPTS_DIR / filename).read_text()


class TestAvailablePackages:
    """P8: the per-language "compute with" blocks exist twice — for the
    generator and for the reviewer, which read different files — and both
    copies match each other and what CI installs."""

    @pytest.fixture
    def blocks(self) -> dict[str, str]:
        generator = _language_blocks((PROMPTS_DIR / "plot-generator.md").read_text())
        criteria = _language_blocks((PROMPTS_DIR / "quality-criteria.md").read_text())
        assert set(generator) == set(criteria) == {"Python", "R", "Julia", "JavaScript"}
        return generator

    @pytest.mark.parametrize("language", ["Python", "R", "Julia", "JavaScript"])
    def test_blocks_are_identical(self, language: str) -> None:
        generator = _language_blocks((PROMPTS_DIR / "plot-generator.md").read_text())
        criteria = _language_blocks((PROMPTS_DIR / "quality-criteria.md").read_text())
        assert generator[language] == criteria[language]

    def test_python_block_matches_pyproject(self, blocks: dict[str, str]) -> None:
        project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text())
        extras = {k: v for k, v in project["project"]["optional-dependencies"].items() if k.startswith("lib-")}

        def names(specs: list[str]) -> set[str]:
            return {re.split(r"[<>=\[; ]", spec, maxsplit=1)[0].lower() for spec in specs}

        shared = set.intersection(*(names(v) for v in extras.values()))
        main = names(project["project"]["dependencies"])
        block = blocks["Python"].lower()
        for package in shared | ({"numpy", "matplotlib"} & main):
            assert package in block, package
        assert "its plotting calls belong only in matplotlib and seaborn implementations" in blocks["Python"]
        installed = set().union(*(names(v) for v in extras.values())) | main
        for package in ("networkx", "squarify", "cartopy"):
            assert package not in installed, package
            assert package in block, package

    def test_r_block_matches_setup_r(self, blocks: dict[str, str]) -> None:
        action = (REPO_ROOT / ".github" / "actions" / "setup-r" / "action.yml").read_text()
        call = action[action.index("install.packages(") : action.index("dependencies =")]
        installed = set(re.findall(r'"([A-Za-z0-9.]+)"', call))
        lead = blocks["R"].splitlines()[1]
        named = set(re.findall(r"\b[A-Za-z][A-Za-z0-9.]+\b", lead.split("their imports")[0]))
        named -= {"and"}
        assert installed == named, sorted(installed ^ named)
        recommended = set(re.findall(r"\(([^)]*)\)", lead)[0].replace(" ", "").split(","))
        assert recommended <= {
            "survival",
            "MASS",
            "class",
            "cluster",
            "lattice",
            "Matrix",
            "nlme",
            "mgcv",
            "KernSmooth",
        }

    # In Project.toml for the agent renderer's data loader, not for catalogue plot code: TimeZones.jl turns the
    # user's datetimes with offsets into UTC (owner decision of 2026-10-29, step 5 of
    # agentic/specs/261024-agent-all-libraries.md). The block does not advertise it to the generator or the reviewer.
    JULIA_LOADER_ONLY = frozenset({"TimeZones"})

    def test_julia_block_matches_project_toml(self, blocks: dict[str, str]) -> None:
        deps = set(tomllib.loads((REPO_ROOT / "Project.toml").read_text())["deps"])
        assert self.JULIA_LOADER_ONLY <= deps  # a loader-only package that left the project leaves this list too
        lead = blocks["Julia"].splitlines()[1]
        packages, stdlibs = lead.split(", plus the standard libraries ")
        named = set(re.findall(r"\b[A-Z][A-Za-z]+\b", packages.split(". Examples")[0]))
        assert deps - self.JULIA_LOADER_ONLY == named, sorted((deps - self.JULIA_LOADER_ONLY) ^ named)
        assert set(re.findall(r"\b[A-Z][A-Za-z]+\b", stdlibs.split(". Examples")[0])) <= {
            "LinearAlgebra",
            "Dates",
            "Printf",
            "Statistics",
            "Random",
        }
        missing = re.search(r"Not loadable: ([^.]*)\.", blocks["Julia"]).group(1)
        assert not set(re.findall(r"\b[A-Z][A-Za-z]+\b", missing)) & deps

    def test_javascript_block_matches_the_render_harness(self, blocks: dict[str, str]) -> None:
        render = (REPO_ROOT / "automation" / "js-render" / "render.mjs").read_text()
        bundles = render[render.index("const BUNDLES = {") : render.index("};", render.index("const BUNDLES = {"))]
        keys = set(re.findall(r"^\s{2}(\w+): \{", bundles, re.MULTILINE))
        listed = re.search(r"Only the snippet's own library is loaded: ([^.]*)\.", blocks["JavaScript"]).group(1)
        assert keys == set(re.findall(r"\b[a-z0-9]+\b", listed)) - {"or"}


CRITERIA_PROMPT = PROMPTS_DIR / "quality-criteria.md"
EVALUATOR_PROMPT = PROMPTS_DIR / "quality-evaluator.md"


class TestFirstReviewScoring:
    """P10: a deduction names its defect, the same gap costs the same
    criterion on every library, a review is blind to earlier ones and writes
    no verdict, and a spec's check values are verified (the 15 first reviews
    of line-tanabe-sugano, 2026-10-01: 7 of 27 deducted technical items had no
    defect line, and a wrong matrix scored DQ-03 at 4/4)."""

    def _section(self, content: str, start: str, end: str) -> str:
        return content[content.index(start) : content.index(end, content.index(start))]

    def test_criteria_start_at_the_maximum_or_the_default(self) -> None:
        principles = self._section(CRITERIA_PROMPT.read_text(), "### Scoring principles", "### Point Distribution")
        assert "Each starts at its **maximum**" in principles
        assert "is carried by a defect line that names that criterion" in principles
        assert "A deduction you cannot write that line for is no deduction" in principles
        assert "Each starts at its **default**" in principles
        assert "You never pick it" in principles
        assert "not your concern" in principles

    def test_review_lists_defects_before_it_scores(self) -> None:
        content = REVIEW_PROMPT.read_text()
        step = self._section(content, "### 7.", "### 8.")
        assert step.index("**List the defects first**") < step.index("**Score the 19 technical items**")
        assert step.index("**Score the 19 technical items**") < step.index("**Score the five judgment items**")
        assert "You never pick the total" in step
        assert "would deduct the same criterion for the same gap" in step
        rules = self._section(content, "### 8a.", "### 8b.")
        assert "every technical item (VQ, SC, DQ, CQ) below its maximum is named by a defect line" in rules
        assert "A suggestion costs no points, and a deducted technical item has a defect line" in rules
        # The DQ-02 guard: a generic-scenario deduction renames, real names beside
        # invented numbers get other names or the true values, and only an
        # excluded scenario is replaced.
        assert "A DQ-02 line for a plausible but generic scenario names the labels or values" in rules
        assert "and its fix renames them" in rules
        assert "a scenario the content policy excludes is named as the scenario itself" in rules
        assert "its fix asks for realistic invented names or for the true values" in rules
        assert "and add up again" in rules
        # The check runs before 8b, so a regeneration's comparison starts from final scores.
        assert "restore the point now, before step 8b and before you write any file" in rules
        assert "From here on your checklist is final" in rules

    def test_step_10_says_how_a_silent_deduction_is_fixed(self) -> None:
        step = REVIEW_PROMPT.read_text().split("### 10.", 1)[1].split("### 11.", 1)[0]
        assert "is fixed by writing the defect line the deduction rests on" in step
        # The checklist example models the rule: its one deducted item names its defect.
        example = step.split("cat > review_checklist.json << 'EOF'\n", 1)[1].split("\nEOF", 1)[0]
        items = re.findall(r'"id": "([A-Z]{2}-\d{2})", "name": "[^"]*", "score": (\d+), "max": (\d+)', example)
        assert items == [("VQ-01", "8", "8"), ("VQ-02", "5", "6")]

    def test_routing_table(self) -> None:
        criteria = CRITERIA_PROMPT.read_text()
        table = self._section(criteria, "### Which criterion a gap belongs to", "## Score Caps")
        rows = [line for line in table.splitlines() if line.startswith("| ") and not line.startswith("| Gap")]
        assert len(rows) == 8
        for gap, verdict in (
            ("A Notes bullet or an `A good version shows:` property that the render misses or breaks", "SC-02 defect"),
            ("A range, size or example of the Data section that the implementation departs from", "Nothing, unless"),
            ("A conditional requirement", "Nothing: not SC-02, not DQ-01"),
            ("names unconditionally", "DQ-01 defect"),
            ("an aspect nothing in the spec names", "At most a `Suggestion:`"),
            ("An axis that runs far past its data", "SC-03 defect (axis, ticks) or SC-04 defect (key)"),
            ("or a check value missed", "DQ-03 defect"),
            ("A comment or label that contradicts the code or the data it describes", "else CQ-04 defect"),
        ):
            row = next(r for r in rows if gap in r)
            assert verdict in row.split("|")[2], gap
        # Routing, never a threshold.
        assert "how many points it costs stays proportional" in table

    @pytest.mark.parametrize("prompt_path", [REVIEW_PROMPT, EVALUATOR_PROMPT], ids=lambda p: p.name)
    def test_scoring_prompts_name_check_values(self, prompt_path: Path) -> None:
        row = next(line for line in prompt_path.read_text().splitlines() if line.startswith("| DQ-03 |"))
        assert "`Check values:`" in row
        assert "must fall out of the computation" in row
        assert "claim no correctness you did not check" in row

    def test_check_values_rule(self) -> None:
        criteria = CRITERIA_PROMPT.read_text()
        dq03 = self._section(criteria, "### DQ-03", "## Code Quality")
        assert "bullet that starts with `Check values:`" in dq03
        assert "must **fall out of the computation**" in dq03
        assert "is a DQ-03 defect, not a pass" in dq03
        assert "the expected value, the observed value and the signed delta" in dq03
        assert "is skipped, and the comment says so" in dq03
        assert "is a `Suggestion:` that states the doubt, not a deduction" in dq03
        template = (PROMPTS_DIR / "templates" / "specification.md").read_text()
        notes = self._section(template, "## Notes", "## What a good version looks like")
        assert "`Check values:`" in notes and "never hard-coded" in notes

    def test_cq04_examples_are_not_a_whitelist(self) -> None:
        criteria = CRITERIA_PROMPT.read_text()
        row = next(line for line in criteria.splitlines() if line.startswith("| 1 | A named block"))
        assert "a fit," not in row
        assert "a fit that takes an iteration or a matrix solve" in row
        assert "The examples are not a list to match against" in row
        assert "makes a closed-form slope and intercept a suggestion" in row

    def test_the_review_is_blind_and_writes_no_verdict(self) -> None:
        content = REVIEW_PROMPT.read_text()
        assert "### Verdict" not in content and "review_verdict.txt" not in content
        assert "verdict = REJECTED" not in content
        assert "it does not change how you score" in content
        assert "review 1 of up to 5" not in content
        important = content.split("## Important", 1)[1]
        assert "Do not open earlier review comments on the pull request" in important
        assert "You write no verdict" in important
        # 8b still needs to say that a regeneration has one review and no repair.
        assert "and no repair loop" in content
        assert "there is no repair: the regen gate reads the same file" in content
        evaluator = EVALUATOR_PROMPT.read_text()
        assert '"pass"' not in evaluator and '"recommendation"' not in evaluator
        assert "Determine Recommendation" not in evaluator

    @pytest.mark.parametrize("prompt_path", [CRITERIA_PROMPT, REVIEW_PROMPT, EVALUATOR_PROMPT], ids=lambda p: p.name)
    def test_compliance_is_not_excellence(self, prompt_path: Path) -> None:
        """R4: what the spec or the style guide requires raises no DE or LM item."""
        content = prompt_path.read_text()
        assert "Compliance is not excellence" in content
        assert (
            "**beyond** what the spec's Notes and characteristic section require and beyond what the style guide "
            "mandates ("
        ) in content
        # The style guide lets a plot drop every spine and the grid: neither is short of the baseline.
        assert "top and right spines removed or none at all, a subtle grid or none" in content
        assert "Meeting those is scored in SC and VQ" in content
        assert "The complete style-guide baseline earns exactly the defaults" in content.replace("**", "")
        # No ladder or check credits a mandated or a forbidden thing any more.
        for phrase in ("custom palette", "Custom palette", "Spines removed?", "spines partially removed"):
            assert phrase not in content, phrase
        assert "Raise only if spines removed" not in content

    def test_design_ladders_start_at_the_baseline(self) -> None:
        criteria = CRITERIA_PROMPT.read_text()
        de01 = self._section(criteria, "### DE-01", "### DE-02")
        assert (
            "| 8 | Publication-ready: typography, spacing and hierarchy decided beyond the baseline, within the" in de01
        )
        assert "| 4 | The complete style-guide baseline" in de01
        de02 = self._section(criteria, "### DE-02", "### DE-03")
        assert "| 6 | Perfect: every detail decided rather than inherited" in de02
        assert "| 4 | Good: refinement beyond the style-guide baseline" in de02
        assert "| 2 | The style-guide baseline" in de02
        assert "subtle grid (or none), spines removed" not in criteria
        # The 75 cap needs both items at 2 or below; the baseline keeps DE-01 at 4.
        caps = self._section(criteria, "## Score Caps", "## Anti-Inflation")
        assert "this cap never fires on a compliant implementation" in caps
        assert "A hierarchy the spec's Notes prescribe" in self._section(criteria, "### DE-03", "## Spec Compliance")
        mastery = self._section(criteria, "## Library Mastery", "## Plot-Type")
        assert "Compliance is not mastery" in mastery
        # An addition the variant excludes earns no LM credit, in the re-score of the live file too.
        assert "No credit for what the variant excludes" in mastery
        assert "range selector buttons" in mastery and "(`prev_checklist`)" in mastery

    def test_a_gap_that_fits_two_rows_follows_its_fix(self) -> None:
        criteria = CRITERIA_PROMPT.read_text()
        table = self._section(criteria, "### Which criterion a gap belongs to", "## Score Caps")
        assert "When a gap fits two rows, the fix decides" in table
        assert "a gap closed in the data generation or the computation is DQ-01" in table
        assert "one closed in the plotting code is SC-02" in table
        # A Notes preference ("prefer d⁴–d⁷") is no requirement.
        assert 'or a Notes preference it does not follow ("prefer", "typically", "e.g.")' in table
        assert "a preference is not a requirement" in table
        dq01 = self._section(criteria, "### DQ-01", "### DQ-02")
        assert "A conditional requirement whose condition the data does not meet is not an aspect to exhibit" in dq01

    def test_the_median_describes_and_is_no_target(self) -> None:
        """A compliant implementation without a defect lands above the old
        median by construction; the number must not read as a total to reach."""
        assert "it is never a total to steer toward" in CRITERIA_PROMPT.read_text()
        review = REVIEW_PROMPT.read_text()
        assert "the number describes, it is not a target" in review
        assert "score the item at its maximum and say N/A in the comment" in review
        evaluator = EVALUATOR_PROMPT.read_text()
        assert "it is not a total to steer toward" in evaluator
        assert "Start low, justify up" not in evaluator

    def test_the_prompts_own_examples_have_no_silent_deduction(self) -> None:
        """The reviewer copies the shape of the examples: every technical item
        an example deducts is named by one of its defect lines."""
        from automation.scripts.regen_gate import _silent_deduction_problems

        step = REVIEW_PROMPT.read_text().split("### 10.", 1)[1].split("### 11.", 1)[0]
        regen = json.loads(step.split("cat > review_regen.json << 'EOF'\n", 1)[1].split("\nEOF", 1)[0])
        example = step.split("cat > review_prev.json << 'EOF'\n", 1)[1].split("\nEOF", 1)[0]
        weaknesses = json.loads(re.search(r'"weaknesses": (\[.*\])\n', example).group(1))
        assert _silent_deduction_problems(weaknesses, regen["prev_checklist"]) == []

    def test_stale_distribution_is_gone_and_the_anchors_stay(self) -> None:
        criteria = CRITERIA_PROMPT.read_text()
        assert "Expected distribution" not in criteria
        assert "When in doubt, deduct" not in criteria
        assert "When in doubt whether evidence raises a design or library item, keep the default" in criteria
        assert "Median implementation should score 72-78" in criteria
        assert "median implementation should score 72-78" in REVIEW_PROMPT.read_text()


ADAPTABLE_CODE = PROMPTS_DIR / "adaptable-code.md"
GENERATE_PROMPT = WORKFLOW_PROMPTS_DIR / "impl-generate-claude.md"
REPAIR_PROMPT = WORKFLOW_PROMPTS_DIR / "impl-repair-claude.md"
ALL_LIBRARY_PROMPTS = sorted(path.name for path in LIBRARY_PROMPTS_DIR.glob("*.md"))
PYTHON_AMENDMENT = "For Python (`LANGUAGE=python`)"
EVERY_LANGUAGE_AMENDMENT = "In every language (`LANGUAGE=python`, `r`, `julia` or `javascript`)"


def _python_block_after(content: str, heading: str) -> str:
    """The first ```python block after `heading`."""
    return re.search(r"```python\n(.*?)\n```", content[content.index(heading) :], re.DOTALL).group(1)


def _section(content: str, heading: str) -> str:
    """The text under a `## ` heading, up to the next `## ` heading."""
    return content.split(f"\n{heading}\n", 1)[1].split("\n## ", 1)[0]


class TestAdaptableCode:
    """PR 2 of docs/concepts/adaptable-code.md: one copy of the convention, the
    generator's examples in its six zones, one Data block idiom per library,
    the self-check of Step 3c, and the regen amendments, which hold in every
    language since each has a checker."""

    def test_the_convention_names_the_six_zones_and_the_markers(self) -> None:
        content = ADAPTABLE_CODE.read_text()
        for zone in (
            "**Head.**",
            "**`# Constants`, optional.**",
            "**Column constants.**",
            "**Exactly one `# Data` block.**",
            "**Plot code, below a `# Plot` marker.**",
            "**Output.**",
        ):
            assert zone in content, zone
        assert "# role: <role>" in content
        assert "`// Data`, `// Plot`" in content  # JavaScript's markers
        assert 'never with `bbox_inches="tight"`' in content

    @pytest.mark.parametrize(
        ("path", "heading", "spec_id"),
        [
            (ADAPTABLE_CODE, "## Example", "bar-grouped"),
            (PROMPTS_DIR / "plot-generator.md", "## Output", "scatter-basic"),
        ],
        ids=["convention-example", "generator-template"],
    )
    def test_the_full_examples_pass_the_checker(self, path: Path, heading: str, spec_id: str) -> None:
        """The examples the generator copies are the ones the checker passes (core/adaptability.py)."""
        source = _python_block_after(path.read_text(), heading)
        _, roles, shape = spec_context(PLOTS_DIR / spec_id / "specification.md")
        record = check_source(source, roles, shape, library="matplotlib")
        assert record.status == "pass", record.defect_lines()
        assert set(record.constants) == {role.name for role in roles if role.required}

    @pytest.mark.parametrize(
        "path",
        [PROMPTS_DIR / "plot-generator.md", PROMPTS_DIR / "default-style-guide.md", ADAPTABLE_CODE]
        + [LIBRARY_PROMPTS_DIR / name for name in ALL_LIBRARY_PROMPTS],
        ids=lambda p: p.name,
    )
    def test_no_prompt_recommends_bbox_inches_tight(self, path: Path) -> None:
        """It trims the saved PNG below the fixed canvas; every mention says not to use it."""
        for line in path.read_text().splitlines():
            if re.search(r"bbox_inches\s*=\s*['\"]tight", line):
                assert re.search(r"\b(never|not|no|don't)\b", line, re.IGNORECASE), line

    @pytest.mark.parametrize("filename", ALL_LIBRARY_PROMPTS)
    def test_every_library_prompt_has_its_data_block_idiom(self, filename: str) -> None:
        section = _section((LIBRARY_PROMPTS_DIR / filename).read_text(), "## Data block")
        assert "prompts/adaptable-code.md" in section
        if filename in JS_LIBRARY_PROMPTS:
            assert "// role:" in section and "// Data" in section and "// Plot" in section
            assert "const data = window.ANYPLOT_DATA;" in section
            assert "d[QUARTER]" in section
        elif filename in ("ggplot2.md", "makie.md"):
            assert "# role:" in section and "# Data" in section and "# Plot" in section
        else:  # Python: the zones and the role comments are the convention's example; the section is the idiom
            assert "`df`" in section

    def test_fifteen_library_prompts(self) -> None:
        python = {f"{library}.md" for library in PYTHON_LIBRARIES}
        assert python | set(JS_LIBRARY_PROMPTS) | {"ggplot2.md", "makie.md"} == set(ALL_LIBRARY_PROMPTS)

    def test_r_and_julia_idioms(self) -> None:
        ggplot2 = _section((LIBRARY_PROMPTS_DIR / "ggplot2.md").read_text(), "## Data block")
        assert "tibble::tibble(" in ggplot2 and ".data[[QUARTER]]" in ggplot2 and "labs(" in ggplot2
        makie = _section((LIBRARY_PROMPTS_DIR / "makie.md").read_text(), "## Data block")
        assert "DataFrame(" in makie and "df[!, QUARTER]" in makie

    def test_altair_escapes_field_names(self) -> None:
        section = _section((LIBRARY_PROMPTS_DIR / "altair.md").read_text(), "## Data block")
        assert 'ESCAPE = str.maketrans({".": "\\\\.", "[": "\\\\[", "]": "\\\\]", ":": "\\\\:"})' in section
        assert "title=QUARTER" in section

    def test_no_palette_slice_sized_to_the_sample(self) -> None:
        for filename in ("matplotlib.md", "seaborn.md"):
            assert "IMPRINT_PALETTE[:N]" not in (LIBRARY_PROMPTS_DIR / filename).read_text(), filename
        style = (PROMPTS_DIR / "default-style-guide.md").read_text()
        restraint = style[style.index("### Color Restraint") : style.index("### Optional outline pattern")]
        assert "list all eight hues and use the first n" in restraint

    def test_the_generator_reads_the_convention(self) -> None:
        reading_list = GENERATE_PROMPT.read_text().split("## Step 1:", 1)[1].split("### If regenerating", 1)[0]
        assert "`prompts/adaptable-code.md`" in reading_list
        generator = (PROMPTS_DIR / "plot-generator.md").read_text()
        allowed = generator.split("**Allowed inputs for this implementation:**", 1)[1].split("**Forbidden:**", 1)[0]
        assert "`prompts/adaptable-code.md`" in allowed
        storytelling = generator.split("**Data storytelling (for DE-03 score):**", 1)[1].split("## Output Files", 1)[0]
        assert "**Callout targets come from a rule over the data:**" in storytelling

    def test_step_3c_follows_3b_and_never_blocks(self) -> None:
        content = GENERATE_PROMPT.read_text()
        start = content.index("### Step 3c: Adaptability self-check (every language)")
        assert content.index("### Step 3b:") < start < content.index("## Step 4:")
        step = content[start : content.index("## Step 4:")]
        assert (
            "python -m core.smoke_run selfcheck plots/{SPEC_ID}/implementations/python/{LIBRARY}.py "
            "--log /tmp/anyplot-selfcheck.jsonl"
        ) in step
        # R, Julia and JavaScript run the same two checks through the launchers impl-generate's "Prepare the R
        # checks", "Prepare the Julia checks" and "Prepare the JavaScript checks" write.
        assert (
            "/tmp/anyplot-r-checks/r-check smoke selfcheck plots/{SPEC_ID}/implementations/r/{LIBRARY}.R "
            "--log /tmp/anyplot-selfcheck.jsonl"
        ) in step
        assert "/tmp/anyplot-r-checks/r-check smoke pair --new" in step
        assert (
            "/tmp/anyplot-julia-checks/julia-check smoke selfcheck plots/{SPEC_ID}/implementations/julia/{LIBRARY}.jl "
            "--log /tmp/anyplot-selfcheck.jsonl"
        ) in step
        assert "/tmp/anyplot-julia-checks/julia-check smoke pair --new" in step
        assert "> /tmp/anyplot-prev-src/{LIBRARY}.jl" in step
        assert (
            "/tmp/anyplot-js-checks/js-check smoke selfcheck plots/{SPEC_ID}/implementations/javascript/"
            "{LIBRARY}{EXT} --log /tmp/anyplot-selfcheck.jsonl"
        ) in step
        assert "/tmp/anyplot-js-checks/js-check smoke pair --new" in step
        assert "> /tmp/anyplot-prev-src/{LIBRARY}{EXT}" in step
        # No language skips the step any more, and JavaScript's two extra failures are named.
        assert "**Every language (`LANGUAGE=python`, `r`, `julia` or `javascript`) runs this step.**" in step
        assert "skips this step" not in step
        assert (
            "two more things fail it: an error the page logs while it renders, even when a picture comes out, and a "
            "picture that changes when the file renders once more in another time zone."
        ) in step
        # The base rules the generator reads first say the same.
        generator = (PROMPTS_DIR / "plot-generator.md").read_text()
        assert "4. **In every language**, run the adaptability self-check" in generator
        assert "10-minute timeout" in step
        assert "**At most three attempts in total,**" in step
        assert "Adaptability never blocks the implementation" in step
        assert "python -m core.smoke_run pair --new" in step
        assert "Adaptability self-check: pass, attempt 1" in content

    def test_step_3c_runs_the_chats_readiness_check_in_the_same_attempts(self) -> None:
        content = GENERATE_PROMPT.read_text()
        step = content[content.index("### Step 3c:") : content.index("## Step 4:")]
        assert (
            ".venv/bin/python -I -B /tmp/anyplot-readiness/automation/scripts/readiness_scan.py check \\\n"
            "    plots/{SPEC_ID}/implementations/python/{LIBRARY}.py --spec-id {SPEC_ID} --library {LIBRARY}"
        ) in step
        # Each sentence that keeps a session from damaging a plot for a clean check, pinned on its own.
        for sentence in (
            "One attempt runs both commands (for R, Julia and JavaScript, the one), and you fix what both report "
            "before you re-render.",
            "Adaptability never blocks the implementation, and neither does readiness",
            "**Remove every refusal of the readiness check that you can remove without making the plot worse,** "
            "on a regeneration also the ones the previous file already had.",
            "The render stays as it is.",
            "**Never remove an element the spec asks for to get rid of a refusal.**",
            "When the spec needs the construct, leave the refusal and say so in the commit body: a 3D trace in "
            "plotly draws with WebGL, which the chat's renderer lacks, and a 3D spec still needs it.",
            "**A map spec is excluded** (`readiness: excluded`)",
            "**The check accepts these files when the rest of the file passes:** an example dataset (a "
            "`sklearn.datasets` toy loader such as `load_iris()` or a generator such as `make_moons()`, or "
            "`sns.load_dataset`, which downloads its CSV) is no refusal, because the chat never runs your file and "
            "replaces the data before anything runs.",
            "Never swap the data scenario or write the dataset out inline because of the check.",
            "A refusal the check prints is removed as above, also one about a dataset (a `fetch_*` download, a "
            "loader that reads a path).",
            "this prompt names no refused construct of its own, so don't guess at any.",
            "Never trade a defect in the render for a clean check.",
            "2 when the check itself cannot run (its copy is missing or broken, or the path names no file).",
            "When the chat's own tools fail on your file, or cannot read it, that is a refusal of the file like any "
            "other (exit 1)",
            "say so in the commit body and don't run it again.",
            "One check that cannot run doesn't end the other: keep fixing what the other reports within the three "
            "attempts, then go on to Step 4.",
        ):
            assert sentence in step, sentence
        assert "Readiness self-check: accepted" in content
        assert "Readiness self-check: refused (webgl), kept: the spec's 3D surface needs a WebGL trace" in content
        assert "Readiness self-check:` lines" in content  # the final check asks for it
        # On a regeneration, removing a refusal is a code change the regen mindset allows.
        mindset = next(
            line for line in content.splitlines() if "**Don't add code for changes that don't show.**" in line
        )
        assert "a refusal of its readiness check, also one the previous file already had" in mindset

    def test_step_4_asks_the_reviews_questions_without_values(self) -> None:
        """The visual self-check asks what the review deducts for, and fixes without deleting elements."""
        content = GENERATE_PROMPT.read_text()
        step = content[content.index("## Step 4:") : content.index("## Step 5:")]
        assert "`A good version shows:`" in step
        for criterion in ("SC-02", "VQ-07", "VQ-04", "VQ-01", "VQ-05", "AR-09", "VQ-02", "VQ-03", "SC-04", "VQ-06"):
            assert f"{criterion}" in step, criterion
        assert "Use the Read tool to open" in step
        assert 'and a "yes" means that part is clean.' in step
        assert "None of them names a value: judge by eye, as the review does." in step
        # The spec question keeps the review's qualifiers and never invites variant creep on a -basic spec.
        assert "Keep the spec's qualifiers, as the review does" in step
        assert "On a `-basic` spec, never add an element to answer yes." in step
        # The palette question keeps the review's exceptions, so a fix never recolors a correct ramp.
        assert "Ordered categories (Likert levels, grades, sizes) run through the steps of one Imprint ramp" in step
        assert "a semantic reassignment of Step 2 counts as yes." in step
        assert 'Never answer a "no" by deleting the element' in step
        assert "This step has one fix round of its own, apart from the three attempts of Step 3." in step
        # The trailing Step 3c run only records, in a log of its own that the attempt count never reads.
        assert "This run only records: it is not a new attempt, and nothing in the file changes after it" in step
        assert "--log /tmp/anyplot-selfcheck-final.jsonl" in step
        assert "keeps the attempt number Step 3c reached, not the one this run prints." in step
        # No percentage or pixel threshold leaks into the questions (soft, proportional rules).
        assert "%" not in step
        assert " px" not in step
        # The result is recorded for every language, and the final check asks for it.
        assert 'git commit -m "feat({LIBRARY}): implement {SPEC_ID}" -m "Visual self-check: fixed' in content
        assert "Visual self-check: pass\nAdaptability self-check: pass, attempt 1" in content
        assert "the commit body carries its `Visual self-check:` line" in content

    def test_regeneration_keeps_its_data_source(self) -> None:
        """A regeneration brings in no built-in dataset its previous file did not load (#13305 was kept for it)."""
        content = GENERATE_PROMPT.read_text()
        scenario = next(line for line in content.splitlines() if "**Keep the data scenario and the variant.**" in line)
        assert (
            "Keep the data source too: a regeneration loads no built-in dataset (`sklearn.datasets`, "
            "`sns.load_dataset`) that the previous file did not load, whatever `prompts/plot-generator.md` "
            "prefers for new files, and a built-in dataset the previous file loads stays."
        ) in scenario
        # The rule is the generator's: the repair prompt, which the chat's adapter reads, does not carry it.
        repair = (WORKFLOW_PROMPTS_DIR / "impl-repair-claude.md").read_text()
        assert "Keep the data source too" not in repair

    def test_repair_runs_the_same_readiness_check(self) -> None:
        content = REPAIR_PROMPT.read_text()
        step = content[content.index("### Step 5b:") : content.index("## Step 6:")]
        assert (
            ".venv/bin/python -I -B /tmp/anyplot-readiness/automation/scripts/readiness_scan.py check \\\n"
            "    plots/{SPEC_ID}/implementations/python/{LIBRARY}.py --spec-id {SPEC_ID} --library {LIBRARY}"
        ) in step
        for sentence in (
            "At most three attempts in total, the first run included, each running both commands.",
            "The self-check never blocks the repair, and neither does readiness",
            "Remove every refusal of the readiness check that you can remove without making the plot worse",
            "Such a fix is a named code-quality item, like a line of the self-check: keep the render the same.",
            "Never remove an element the spec asks for to get rid of a refusal: when the spec needs the construct",
            "leave the refusal and say so in the commit body.",
            "An example dataset (a `sklearn.datasets` toy loader or generator, or `sns.load_dataset`, which downloads "
            "its CSV) is no refusal: the check accepts these files when the rest of the file passes, because the chat "
            "never runs your file and replaces the data before anything runs, so never swap the data scenario or "
            "write the dataset out inline because of the check.",
            "Its output is the whole rule.",
            "A map spec is excluded (`readiness: excluded`): there is nothing to fix.",
            "Never trade a defect in the render for a clean check.",
            "2 when the check itself cannot run (its copy is missing or broken, or the path names no file).",
            "When the chat's own tools fail on your file, or cannot read it, that is a refusal of the file like any "
            "other (exit 1).",
            "If a command cannot run (exit 2), say so in the commit body and don't run it again. One check that "
            "cannot run doesn't end the other: keep fixing what the other reports within the three attempts.",
        ):
            assert sentence in step, sentence
        assert "Readiness self-check: accepted" in content

    # Rule ids and category names that are also plain English words, each with the use the steps make of it.
    PLAIN_WORDS = {
        "canvas": "Step 3c's pair comparison measures renders 'at the same canvas size'",
        "size": "the same phrase",
    }

    def test_the_readiness_steps_leave_the_rules_to_the_command(self) -> None:
        """The command's output is the rule; a list of refused constructs in the prompt would drift from it.

        The names come from the validator and the readiness scan themselves: every rule id the validator emits and
        every category the scan blocks for, so a new one is checked without editing this test.
        """
        validator = (REPO_ROOT / "agents" / "anyplot" / "code" / "validate.py").read_text(encoding="utf-8")
        readiness = (REPO_ROOT / "agents" / "anyplot" / "code" / "readiness.py").read_text(encoding="utf-8")
        rules = set(re.findall(r'(?:self\.add|Finding)\(\s*"([a-z][a-z0-9-]*)"', validator))
        rules |= set(re.findall(r"""f?["']([a-z][a-z-]*): """, readiness))
        assert {"banned-import", "url-literal", "dunder", "rng", "syntax", "no-theme", "map-spec", "webgl"} <= rules
        generate, repair = GENERATE_PROMPT.read_text(), REPAIR_PROMPT.read_text()
        sections = [
            generate[generate.index("### Step 3c:") : generate.index("## Step 4:")],
            repair[repair.index("### Step 5b:") : repair.index("## Step 6:")],
        ]
        for section in sections:
            named = [rule for rule in sorted(rules) if re.search(rf"(?<![\w-]){re.escape(rule)}(?![\w-])", section)]
            assert set(named) <= set(self.PLAIN_WORDS), named
            for construct in ("import json", ".format", "aes(", "class "):
                assert construct not in section

    @pytest.mark.parametrize(
        "anchor",
        [
            "**Keep the data scenario and the variant.**",
            "**Don't add code for changes that don't show.**",
            "Do NOT discard working structure / data generation / layout choices",
            "No defect listed and nothing in Step 0 or the base style to align",
            "7. ✅ If regenerating:",
        ],
    )
    def test_the_five_regen_amendments_hold_in_every_language(self, anchor: str) -> None:
        """The same prompt serves every language, and every language now has a checker, so each amendment names
        all four."""
        line = next(line for line in GENERATE_PROMPT.read_text().splitlines() if anchor in line)
        assert EVERY_LANGUAGE_AMENDMENT in line

    def test_julia_and_javascript_convert_as_r_does(self) -> None:
        content = GENERATE_PROMPT.read_text()
        assert "no reason to rewrite working data code" not in content
        assert "keeps its working data code" not in content
        assert "Julia and JavaScript (`LANGUAGE=julia`" not in content
        r_conversion = next(line for line in content.splitlines() if "**Converting an R file (`LANGUAGE=r`).**" in line)
        assert "/tmp/anyplot-r-checks/r-check form check plots/{SPEC_ID}/implementations/r/{LIBRARY}.R" in r_conversion
        assert "toward an identical picture" in r_conversion
        # Julia converts as R does, with its own check at the path "Prepare the Julia checks" writes.
        julia_conversion = next(
            line for line in content.splitlines() if "**Converting a Julia file (`LANGUAGE=julia`).**" in line
        )
        assert (
            "/tmp/anyplot-julia-checks/julia-check form check plots/{SPEC_ID}/implementations/julia/{LIBRARY}.jl"
            in julia_conversion
        )
        assert "when it cannot run (exit 2, or no `julia-check` at that path), say so in the commit body" in (
            julia_conversion
        )
        assert "The pure-conversion bound of 0.5 % per theme and the optional `pair` command" in julia_conversion
        # JavaScript converts as well, with its own check at the path "Prepare the JavaScript checks" writes, and
        # the owner's rules for dates, absent values and time axes.
        js_conversion = next(
            line for line in content.splitlines() if "**Converting a JavaScript file (`LANGUAGE=javascript`).**" in line
        )
        assert (
            "/tmp/anyplot-js-checks/js-check form check plots/{SPEC_ID}/implementations/javascript/{LIBRARY}{EXT}"
            in js_conversion
        )
        assert "when it cannot run (exit 2, or no `js-check` at that path), say so in the commit body" in js_conversion
        for rule in (
            'A date in the block is an ISO string (`"2024-01-31"`, or a UTC timestamp ending in `Z`), never a `Date` '
            "object, and the plot code parses it with `new Date(d[DAY])`",
            'an absent value is `null`, never `""`',
            "Every time axis is in UTC",
            "The pure-conversion bound of 0.5 % per theme and the optional `pair` command",
        ):
            assert rule in js_conversion, rule
        assert (
            content.index("**Converting an R file")
            < content.index("**Converting a Julia file")
            < content.index("**Converting a JavaScript file")
        )
        # The convention says the same: every language is checked and converted.
        convention = ADAPTABLE_CODE.read_text()
        assert (
            "In every language (Python, R, Julia and JavaScript), a static checker and a perturbation smoke run test it"
        ) in convention
        assert "so a Julia file is converted on a regeneration too" in convention
        assert "so a JavaScript file is converted on a regeneration too" in convention
        for rule in (
            "**A date is an ISO string.**",
            "**An absent value is `null`,**",
            "**Every time axis is in UTC.**",
        ):
            assert rule in convention, rule
        assert "without a checker" not in convention and "No checker runs on" not in convention
        # The Makie idioms the Julia conversion and Step 3c point at are in the library prompt's Data block section.
        makie = _section((LIBRARY_PROMPTS_DIR / "makie.md").read_text(), "## Data block")
        for idiom in ("dropmissing(df, [", "coalesce.(df[!, ", "mod1.("):
            assert idiom in makie, idiom
        # Each JavaScript library prompt's Data block section names the ISO date form, null, and its UTC idiom
        # (the agent chat's adapter prompt states the same per library), and none still says the harness never
        # hands in a table.
        utc_idioms = {
            "chartjs.md": ('`type: "time"` axis fails', "toISOString()"),
            "d3.md": ("d3.scaleUtc()", "d3.utcFormat("),
            "echarts.md": ("useUTC: true", 'type: "time"'),
            "highcharts.md": ('type: "datetime"', "Highcharts shows the axis in UTC"),
            "muix.md": ('scaleType: "utc"', "toISOString()"),
        }
        for name, idioms in utc_idioms.items():
            block = _section((LIBRARY_PROMPTS_DIR / name).read_text(), "## Data block")
            for idiom in (*idioms, '`"2024-01-31"`', "never a `Date` object", "`null`"):
                assert idiom in block, (name, idiom)
            assert "harness does not set it" not in block, name
            assert "replace the block with\n`const data = window.ANYPLOT_DATA;`" in block, name

    def test_repair_treats_checker_lines_as_real_defects(self) -> None:
        content = REPAIR_PROMPT.read_text()
        weaknesses = content[content.index("### Which weaknesses to fix") : content.index("## Step 2")]
        assert "is a real defect, like a canvas line" in weaknesses
        line = next(
            line for line in weaknesses.splitlines() if "**Don't add code for changes that don't show.**" in line
        )
        assert PYTHON_AMENDMENT in line
        step = content[
            content.index("### Step 5b: Adaptability self-check (Python only)") : content.index("## Step 6:")
        ]
        assert "python -m core.smoke_run selfcheck" in step and "At most three attempts" in step


class TestTheDrawingRoute:
    """Who draws a file's data: the rubric, the review, the generator and the library prompts say the same."""

    CRITERIA = PROMPTS_DIR / "quality-criteria.md"
    REVIEW = PROMPTS_DIR / "workflow-prompts" / "ai-quality-review.md"
    EVALUATOR = PROMPTS_DIR / "quality-evaluator.md"
    GENERATOR = PROMPTS_DIR / "plot-generator.md"
    REPAIR = PROMPTS_DIR / "workflow-prompts" / "impl-repair-claude.md"
    PYGAL = PROMPTS_DIR / "library" / "pygal.md"

    def _route(self) -> str:
        rubric = self.CRITERIA.read_text(encoding="utf-8")
        return rubric[rubric.index("**The drawing route.**") : rubric.index("**No credit for a class, or for")]

    def test_the_rubric_asks_one_question_and_names_three_outcomes(self) -> None:
        route = self._route()
        assert "**who draws its data, the library or the file itself?**" in route
        assert "1. The file hands the values to the library as data" in route
        assert "2. The marks that show the values" in route
        for outcome in (
            "**The library draws the data.**",
            "**A small extra around it.**",
            "**The file draws the data.**",
        ):
            assert outcome in route, outcome
        assert "**a file that draws its data itself gets no Library Mastery points**: LM-01 and LM-02 are 0" in route
        # The other 90 points are the picture's; the rubric's other caps hold for it as for any file.
        assert "Nothing else is lowered for it, and the route brings no cap of its own" in route
        assert 'the caps under "Score Caps" hold as on any file' in route
        assert "the caps of step 8 hold as on any file" in self.REVIEW.read_text(encoding="utf-8")
        assert "the caps of Step 7 hold as on any file" in self.EVALUATOR.read_text(encoding="utf-8")
        # A figure whose main content another library draws is the file's, and a library that adds to it is not.
        assert "or it lets another library draw them" in route
        assert "A seaborn plotting call shows the data; matplotlib may add to it" in route
        # A small extra is design, never library mastery, and it costs nothing.
        assert "earns no LM-01 and no LM-02 credit, however much it shows, and it costs none" in route

    def test_the_question_is_asked_of_the_file_and_no_plot_is_exempt(self) -> None:
        """A chessboard or a maze needs no exception: a library that is handed its squares or walls draws it."""
        route = self._route()
        assert "The question is asked of the file, never of the plot." in route
        assert "No plot is exempt, and none is ruled out." in route
        for text in (self.REVIEW, self.EVALUATOR):
            assert "the question is asked of the file" in text.read_text(encoding="utf-8").lower(), text.name
        # No list of specs anywhere, and nothing left of the question that was asked of the plot.
        for path in (self.CRITERIA, self.REVIEW, self.EVALUATOR, self.GENERATOR, self.REPAIR, self.PYGAL):
            text = path.read_text(encoding="utf-8")
            assert not re.search(r"\b(maze-printable|chessboard-basic|sudoku-basic)\b", text), path.name
            assert not re.search(r"built plot|built one|5g|chart_types|NO DATA PASSES", text), path.name

    def test_the_table_names_every_library_once(self) -> None:
        rows = [line for line in self._route().splitlines() if line.startswith("| ") and "|" in line[2:]]
        table = rows[rows.index("| Library | The library draws the data | The file draws it itself |") + 1 :]
        table = table[: next(i for i, row in enumerate(table) if row.startswith("| What the file does"))]
        named = [name for row in table for name in row.split("|")[1].strip().split(", ")]
        assert sorted(named) == sorted(SUPPORTED_LIBRARIES)
        assert all(len(row.split("|")) == 5 for row in table)

    def test_the_review_asks_before_it_scores_and_the_source_is_never_overruled(self) -> None:
        review = self.REVIEW.read_text(encoding="utf-8")
        mastery = review[review.index("#### Library Mastery (10 pts)") : review.index("### 8. Apply Score Caps")]
        assert mastery.index("**First the route**") < mastery.index("**Defaults:** LM-01=3, LM-02=1.")
        assert (
            "`signal THE FILE DRAWS THE DATA: yes` is the answer for that side, and you do not overrule it" in mastery
        )
        assert "In doubt, the library draws the data." in mastery
        # The predecessor is asked the same, or a painted live file keeps its old score against every successor.
        assert "when the predecessor draws its data itself, its LM items are 0 as on any file" in review

    def test_the_route_rejects_nothing(self) -> None:
        review = self.REVIEW.read_text(encoding="utf-8")
        assert "### 6. Check for Auto-Reject (AR-08, AR-09)" in review
        rubric = self.CRITERIA.read_text(encoding="utf-8")
        assert "A file that draws the chart the spec asks for itself is never this one" in rubric
        assert "A file that does not use its library is not rejected" in rubric
        assert "AR-05 → " not in rubric and "AR-05: Library not used" not in self.EVALUATOR.read_text(encoding="utf-8")

    def test_the_answer_file_is_the_one_the_gate_reads(self) -> None:
        review = self.REVIEW.read_text(encoding="utf-8")
        assert f"Write the answer to `{regen_gate.ROUTE_FILE}`" in review
        assert f"--route {regen_gate.ROUTE_FILE} --score-file quality_score.txt" in review
        # The form in step 10 answers nothing, so a session that copies it unchanged takes no point and is told so.
        form = re.search(r"cat > review_route\.json << 'EOF'\n(.*)\nEOF", review)
        assert form
        payload = json.loads(form.group(1))
        assert set(payload) == {"new", "prev"} and all(set(side) == {"draws", "why"} for side in payload.values())
        assert regen_gate.route_word(payload, "new") == "" and regen_gate.route_problems(payload, {})
        answered = {side: {"draws": "library", "why": "ax.imshow in line 40"} for side in payload}
        assert regen_gate.route_problems(answered, {}) == []

    def test_the_answer_is_never_changed_to_fit_the_scores(self) -> None:
        """The self-check names an item above its limit; the way out must not be the other answer."""
        review = self.REVIEW.read_text(encoding="utf-8")
        assert "who draws the data is never changed to fit the scores" in review
        assert "lower that item (with its category and the score) or that score" in review

    def test_the_generator_lets_the_library_draw(self) -> None:
        generator = self.GENERATOR.read_text(encoding="utf-8")
        rule = generator[generator.index("**Let the library draw the data**") :].split("\n>\n")[0]
        assert "gets no Library Mastery points, documented way or not" in rule
        assert "a hidden or placeholder series beside the drawing changes nothing" in rule
        assert "A small extra the file draws beside the library's marks costs nothing." in rule
        repair = self.REPAIR.read_text(encoding="utf-8")
        assert "Never fix it by giving the chart a hidden or placeholder series next to the drawing" in repair

    @pytest.mark.parametrize("library", ["chartjs", "highcharts", "muix", "pygal"])
    def test_the_libraries_that_paint_most_name_the_price(self, library) -> None:
        text = (PROMPTS_DIR / "library" / f"{library}.md").read_text(encoding="utf-8")
        assert "gets no Library Mastery points" in " ".join(text.split())

    def test_the_class_rule_names_the_route(self) -> None:
        rubric = self.CRITERIA.read_text(encoding="utf-8")
        rule = rubric[rubric.index("**No credit for a class, or for what only internals reach.**") :]
        assert "`self.svg.node(...)` inside it earns nothing" in rule
        assert "(`chart.svg.node(...)`) earns nothing either, because the route decides and not the class" in rule

    def test_the_pygal_prompt_lists_every_chart_type(self) -> None:
        pygal = pytest.importorskip("pygal")
        base = {"Graph", "BaseMap"}
        types = {
            name for name, value in vars(pygal).items() if isinstance(value, type) and issubclass(value, pygal.Graph)
        }
        text = self.PYGAL.read_text(encoding="utf-8")
        section = text[text.index("## Chart Types") : text.index("## What pygal does not draw")]
        missing = [name for name in sorted(types - base) if not re.search(rf"\b{name}\b", section)]
        assert types and missing == []

    def test_the_pygal_prompt_names_the_drawing_as_the_last_resort(self) -> None:
        text = self.PYGAL.read_text(encoding="utf-8")
        section = text[text.index("## What pygal does not draw") : text.index("## Add Data")]
        assert "**The data goes in through `chart.add(...)`, and pygal draws the marks that show it.**" in section
        assert "Draw the chart yourself only when no type above and no form of it can carry the data" in section


class TestTextSizeIsJudgedAtFullSize:
    """VQ-01 measures text in the full-size render, against the style guide's own sizes.

    The rubric used to ask for text that stays legible at about 400 px wide. The style guide's tick labels
    (8 pt, about 44 px of 3200) are about 5 px there, so the two rules contradicted each other, and a
    reviewer that followed the rubric named the house size as a defect. A reduced view is never the test.
    """

    CRITERIA = PROMPTS_DIR / "quality-criteria.md"
    STYLE_GUIDE = PROMPTS_DIR / "default-style-guide.md"
    REVIEW = PROMPTS_DIR / "workflow-prompts" / "ai-quality-review.md"
    REDUCED_VIEW = re.compile(r"400 ?px|mobile|thumbnail|scaled down", re.IGNORECASE)

    def _vq01(self) -> str:
        content = self.CRITERIA.read_text()
        return content[content.index("### VQ-01: Text Legibility") : content.index("### VQ-02:")]

    def test_the_rubric_judges_text_in_the_full_size_render(self) -> None:
        rule = self._vq01()
        assert "full-size render" in rule
        assert "a reduced view is never the test" in rule
        assert "Text at or above its reference is never too small" in rule
        # The thumbnail is named once, to rule it out; no point row asks for it.
        rows = [line for line in rule.splitlines() if line.startswith("| ")]
        assert rows and not [row for row in rows if self.REDUCED_VIEW.search(row)]

    def test_the_rubrics_reference_is_a_section_the_style_guide_has(self) -> None:
        assert '"Text Sizes"' in self._vq01()
        headings = [line for line in self.STYLE_GUIDE.read_text().splitlines() if line.startswith("#")]
        assert "### Text Sizes" in headings
        assert headings.index("## Visual Sizing Defaults") < headings.index("### Text Sizes")

    @pytest.mark.parametrize(
        "prompt_path",
        [PROMPTS_DIR / "quality-evaluator.md", PROMPTS_DIR / "workflow-prompts" / "ai-quality-review.md"],
        ids=lambda p: p.name,
    )
    def test_no_scoring_table_asks_for_legibility_in_a_reduced_view(self, prompt_path: Path) -> None:
        rows = [line for line in prompt_path.read_text().splitlines() if line.startswith("| VQ-01 |")]
        assert rows, f"{prompt_path.name} has no VQ-01 row"
        for row in rows:
            assert "full-size render" in row
            assert "a reduced view is never the test" in row

    def test_no_example_defect_line_argues_with_the_thumbnail(self) -> None:
        """An example line is what a reviewer copies: one that says "blurs in the thumbnail" teaches the argument."""
        examples = [
            line
            for line in self.REVIEW.read_text().splitlines()
            if "VQ-01" in line and self.REDUCED_VIEW.search(line) and "neither" not in line
        ]
        assert not examples, examples

    def test_the_style_guide_does_not_test_text_at_thumbnail_size(self) -> None:
        content = self.STYLE_GUIDE.read_text()
        assert "AND on a 400 px mobile width" not in content
        assert "AND when scaled down to mobile width" not in content
        sizes = content[content.index("### Text Sizes") : content.index("### Marker and Line Sizes")]
        assert "text at or above them is never too small" in sizes

    def test_the_style_guide_calls_none_of_its_own_text_sizes_too_small(self) -> None:
        """`fontsize=10` is the table's axis-title size at dpi=400. As the example of a size that is too small it
        taught a reviewer to call the table's own sizes too small."""
        content = self.STYLE_GUIDE.read_text()
        note = next(line for line in content.splitlines() if line.startswith("**Common Mistake:**"))
        assert "fontsize" not in note
        rules = content[content.index("### General Rules") : content.index("## Proportional Sizing")]
        assert 'Text follows "Text Sizes" above, not this rule.' in rules

    def test_the_generators_size_rule_is_about_marks_and_lines(self) -> None:
        """The generator reads its own copy of the "2-3x larger" rule; applied to text it outgrows the table."""
        content = (PROMPTS_DIR / "plot-generator.md").read_text()
        line = next(line for line in content.splitlines() if "2-3x larger" in line)
        assert line.startswith("- Marks and lines") and '"Text Sizes"' in line

    def test_size_alone_settles_nothing_else(self) -> None:
        """Text at its reference can still be faint, overlapping or cut off."""
        rule = self._vq01()
        assert "That settles its size only" in rule
        row = next(line for line in rule.splitlines() if line.startswith("| 8 |"))
        assert "all text clearly readable in both themes" in row

    def test_the_text_sizes_name_every_library(self) -> None:
        """The agent chat's reviewer reads this section alone, for any of the libraries, so each needs its sizes."""
        content = self.STYLE_GUIDE.read_text()
        sizes = content[content.index("### Text Sizes") : content.index("### Marker and Line Sizes")].lower()
        spelled = {"letsplot": "lets-plot"}
        missing = [
            library["id"] for library in LIBRARIES_METADATA if spelled.get(library["id"], library["id"]) not in sizes
        ]
        assert not missing, missing


class TestGeneratorSelfChecks:
    """What the generator checks on its own file before it commits, beyond the picture.

    Three gaps the review does not close: a lets-plot figure with a fixed aspect that the canvas
    wrap paints but leaves small, library-prompt lines that a regeneration carries over only when
    something checks them, and labels, legends or structures that contradict the plot's own data,
    which a review of the picture cannot recompute.
    """

    LETSPLOT = LIBRARY_PROMPTS_DIR / "letsplot.md"

    def test_letsplot_lets_a_fixed_aspect_panel_fill_the_canvas(self) -> None:
        """The wrap paints the strips; the legend's side, the canvas and a map's span make the panel fill them."""
        canvas = self.LETSPLOT.read_text()
        canvas = canvas[canvas.index("## Canvas") : canvas.index("## Figure Size")]
        assert (
            "Wrap the finished plot in a one-panel `gggrid` of the canvas size that carries the page color." in canvas
        )
        fill = canvas[canvas.index("**Then let a fixed-aspect panel fill the canvas.**") :]
        # The legend's side follows the bands: below for bands above and below, beside for bands at the sides.
        legend = next(line for line in fill.splitlines() if "**The legend goes where the blank bands are.**" in line)
        assert "put the legend below (`theme(legend_position='bottom')`)" in legend
        assert "Bands at the left and right mean that its height limits it: keep the legend beside it" in legend
        assert "**The canvas suits the figure with its title and legend below it**, not only its equal axes." in fill
        assert "**A map fills the panel through its span.**" in fill
        assert "never a typed number" in fill
        assert "theme(legend_position='bottom')  # only when the bands are above and below the panel" in fill
        # The old sentence kept whatever canvas Step 0 picked, whatever the figure's shape.
        assert "Keep the canvas Step 0 picks for the plot" not in canvas

    def test_step_2b_runs_the_contract_check_before_the_first_render(self, tmp_path: Path) -> None:
        """Every language, right after the file is written; the command's output is the rule."""
        content = GENERATE_PROMPT.read_text()
        assert content.index("## Step 2:") < content.index("### Step 2b:") < content.index("## Step 3:")
        step = content[content.index("### Step 2b: Contract self-check (every language)") : content.index("## Step 3:")]
        command = (
            ".venv/bin/python -I automation/scripts/contract_check.py selfcheck \\\n"
            "    plots/{SPEC_ID}/implementations/{LANGUAGE}/{LIBRARY}{EXT} --spec-id {SPEC_ID} --language {LANGUAGE} "
            "--library {LIBRARY} \\\n"
            "    --regeneration {IS_REGENERATION}"
        )
        assert command in step
        # The one exception the step names: in R, Julia and JavaScript the form check of Step 3c, not this line,
        # says what the data code of a regeneration becomes.
        exception = (
            "**On a regeneration, a `data-block` line is not fixed here** (R, Julia and JavaScript): the check marks "
            "it `(advisory on a regeneration)`, because the form check of Step 3c says what the data code must become."
        )
        assert exception in step
        assert step.count("data-block") == 1
        # The final check asks R, Julia and JavaScript for the same Step 3c line, and every language for the zones.
        final_check = next(line for line in content.splitlines() if line.startswith("9. ✅"))
        assert final_check.endswith("for every language, the file follows the zones of `prompts/adaptable-code.md`")
        assert (
            "for R, Julia and JavaScript (`LANGUAGE=r`, `julia` or `javascript`): Step 3c ran (at most three "
            "attempts) and the commit body carries its `Adaptability self-check:` line"
        ) in final_check
        for sentence in (
            "It exits 0 when nothing must be fixed, 1 when something must, and 2 when it cannot read the file.",
            "**Fix every line that is not marked `(advisory)`,** then run the check again.",
            "The output is the whole rule: don't read the script for its patterns.",
            "**On a regeneration, also fix the lines the previous file already broke.**",
            "Keep one only for a reason that holds, such as a semantic exception of the style guide or a colour the "
            "spec names, and name the colour and the reason in the commit line",
            "**Never trade a defect in the render for a clean check,** and never remove an element the spec asks for",
            "it never blocks the implementation. `impl-review.yml` runs the same check on the committed file again, "
            "record-only.",
        ):
            assert sentence in step, sentence
        # The step names no rule key or pattern of its own: they live in the script and its output.
        for mandate in contract_check.MANDATES:
            assert mandate.key not in step, mandate.key
        # The command the step names exists, with these arguments, in the workspace copy of the script.
        source = tmp_path / "plot.py"
        source.write_text('import os\nTHEME = os.getenv("ANYPLOT_THEME", "light")\n', encoding="utf-8")
        argv = ["selfcheck", str(source), "--spec-id", "scatter-basic", "--language", "python", "--library", "bokeh"]
        # No title, no save target, the toolbar kept.
        assert contract_check.main([*argv, "--regeneration", "false"]) == 1
        # The session passes its IS_REGENERATION: the regeneration exception touches only data-block.
        assert contract_check.main([*argv, "--regeneration", "true"]) == 1

    def test_step_4_checks_the_plots_claims_by_computation(self) -> None:
        """The review reads the picture; the generator recomputes what the picture states, outside the file."""
        content = GENERATE_PROMPT.read_text()
        step = content[content.index("## Step 4:") : content.index("## Step 5:")]
        start = step.index("**What the plot claims (computed, not by eye)**")
        claims = step[start : step.index("**When an answer is no**")]
        for sentence in (
            "These are answered by a computation, because the review reads the picture and cannot recompute it",
            "**Check each one with a short computation in the session, never in the file.**",
            "(for example `/tmp/anyplot-claims.py`)",
            "The scratch files are never staged, and the implementation never carries checking code.",
            "**Check what is drawn, not only what produced it.**",
            "a check of the generator alone passes that maze.",
            '**A failed claim is a "no" like the others,** fixed in the round below',
            "Never shape the data only to make a claim come true.",
        ):
            assert sentence in claims, sentence
        # The kinds of claim the blind check found wrong, each named once, none of them for one language only.
        for kind in (
            "a change indicator",
            "the legend:",
            "an axis title against its tick values",
            "a projection named in the title",
            "a maze with exactly one route from the entry to the goal",
            "a legal position in a game",
            "check digit",
        ):
            assert kind in claims, kind
        assert "In Python, R and Julia one way is a copy of your file" in claims
        assert "in JavaScript, copy the data and the computation into a short script" in claims
        # The claims share Step 4's one fix round, and the record-only runs stay the last ones.
        assert start < step.index("This step has one fix round of its own")
        contract = step.index("run the contract self-check of Step 2b once more")
        assert step.index("This step has one fix round of its own") < contract < step.index("run Step 3c once more")
        assert "before the run of the next bullet" in step

    def test_the_commit_body_carries_the_contract_line_in_every_language(self) -> None:
        content = GENERATE_PROMPT.read_text()
        commit = content[content.index("## Step 7:") : content.index("## Final Check")]
        assert "One more line follows it in every language, as the last line of the body:" in commit
        assert (
            '-m "Visual self-check: fixed (canvas, legend)\nAdaptability self-check: fail (columns, renamed), '
            'attempt 3\nContract self-check: pass"'
        ) in commit
        assert 'Readiness self-check: accepted\nContract self-check: fixed (bokeh-page-paint)"' in commit
        for form in (
            "Contract self-check: pass; palette kept: #C0C0C0, the silver medal the spec names",
            "Contract self-check: open (pygal-tick-sizes)",
            "Contract self-check: not run (exit 2, the file is not UTF-8 text)",
        ):
            assert form in commit, form
        # The regeneration example carries it too, after the Python lines.
        assert "Readiness self-check: accepted\nContract self-check: fixed (bbox-tight)\n```" in commit
        final = content[content.index("## Final Check") :]
        assert "11. ✅ Step 2b ran on the file" in final and "its `Contract self-check:` line" in final
        assert "12. ✅ Every claim the plot states" in final
        # Every key the examples name is one the script knows.
        named = set(re.findall(r"Contract self-check: (?:fixed|open) \(([a-z-]+)\)", content))
        assert named and named <= set(contract_check.RULES)

    def test_no_line_reports_a_claims_check_that_nothing_proves(self) -> None:
        """Sessions wrote "pass (N checked)" without a computation, so the body has no such line to fill in."""
        content = GENERATE_PROMPT.read_text()
        assert "Claims self-check" not in content
        assert "The body carries no line about the claims of Step 4" in content
        assert "Count the claims you checked" not in content

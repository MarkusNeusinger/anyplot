"""
Tests for GitHub Actions workflows structure and security.

Best practices for workflow testing:
1. Valid YAML syntax - All workflow files parse correctly
2. Required fields - name, on, jobs are present
3. Security - No hardcoded secrets, proper permissions
4. Pinned versions - Action versions are pinned (v1, not @main)
5. Naming conventions - Consistent file and job naming
6. Best practices - Uses recommended patterns
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml


# Base paths
WORKFLOWS_DIR = Path(__file__).parent.parent.parent.parent / ".github" / "workflows"

# Expected workflow files (updated for new architecture)
EXPECTED_WORKFLOWS = [
    # CI workflows
    "ci-lint.yml",
    "ci-tests.yml",
    "ci-migrations.yml",
    # Specification workflows
    "spec-create.yml",
    # Implementation workflows
    "impl-generate.yml",
    "impl-review.yml",
    "impl-repair.yml",
    "impl-merge.yml",
    "bulk-generate.yml",
    # Measurement (opt-in, dispatch-only)
    "review-retest.yml",
    # Database sync
    "sync-postgres.yml",
    # Utility
    "util-claude.yml",
]

# Actions that should have pinned versions
KNOWN_ACTIONS = [
    "actions/checkout",
    "actions/setup-python",
    "actions/upload-artifact",
    "astral-sh/setup-uv",
    "codecov/codecov-action",
    "anthropics/claude-code-action",
]


def load_workflow(filename: str) -> dict[str, Any]:
    """Load and parse a workflow YAML file.

    Note: YAML's 'on' keyword is parsed as True (boolean) in Python.
    We handle this by checking for both 'on' and True keys.
    """
    filepath = WORKFLOWS_DIR / filename
    with open(filepath) as f:
        return yaml.safe_load(f)


def get_workflow_trigger(workflow: dict[str, Any]) -> dict[str, Any] | str | list | None:
    """Get the 'on' trigger from a workflow, handling YAML's reserved word.

    YAML parses 'on' as True (boolean), so we need to check for both.
    """
    return workflow.get("on") or workflow.get(True)


def get_all_workflow_files() -> list[Path]:
    """Get all YAML workflow files."""
    return list(WORKFLOWS_DIR.glob("*.yml"))


class TestWorkflowFileExistence:
    """Test that all expected workflow files exist."""

    def test_workflows_directory_exists(self) -> None:
        """Workflows directory should exist."""
        assert WORKFLOWS_DIR.exists(), f"Workflows directory not found: {WORKFLOWS_DIR}"
        assert WORKFLOWS_DIR.is_dir()

    @pytest.mark.parametrize("filename", EXPECTED_WORKFLOWS)
    def test_expected_workflow_exists(self, filename: str) -> None:
        """Each expected workflow file should exist."""
        filepath = WORKFLOWS_DIR / filename
        assert filepath.exists(), f"Missing workflow: {filename}"


class TestYamlValidity:
    """Test that all workflow files are valid YAML."""

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_valid_yaml_syntax(self, filepath: Path) -> None:
        """Each workflow file should be valid YAML."""
        try:
            with open(filepath) as f:
                content = yaml.safe_load(f)
            assert content is not None, f"Empty YAML file: {filepath.name}"
        except yaml.YAMLError as e:
            pytest.fail(f"Invalid YAML in {filepath.name}: {e}")

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_no_tabs_in_yaml(self, filepath: Path) -> None:
        """YAML files should use spaces, not tabs."""
        content = filepath.read_text()
        lines_with_tabs = [i + 1 for i, line in enumerate(content.split("\n")) if "\t" in line]
        assert not lines_with_tabs, f"Tabs found in {filepath.name} at lines: {lines_with_tabs}"

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_expression_values_stay_under_the_length_limit(self, filepath: Path) -> None:
        """A value that holds `${{ }}` stays well below GitHub's 21,000-character expression limit.

        GitHub turns a whole value with an expression in it, such as a long
        `run:` script, into one expression and refuses the workflow file when
        that exceeds 21,000 characters ("Exceeded max expression length").
        A refused file cannot be dispatched, and no pull request check shows
        it. The margin covers the quoting the conversion adds. A long script
        reads `${{ }}` values through `env:` instead, so it holds no
        expression and has no such limit.
        """

        def expression_values(node: Any, path: str) -> list[tuple[str, int]]:
            if isinstance(node, dict):
                return [hit for key, value in node.items() for hit in expression_values(value, f"{path}/{key}")]
            if isinstance(node, list):
                return [hit for i, value in enumerate(node) for hit in expression_values(value, f"{path}/{i}")]
            if isinstance(node, str) and "${{" in node:
                return [(path, len(node))]
            return []

        too_long = [
            (path, length) for path, length in expression_values(load_workflow(filepath.name), "") if length > 20_000
        ]
        assert not too_long, f"{filepath.name}: values with an expression over 20,000 characters: {too_long}"


class TestWorkflowStructure:
    """Test required workflow structure."""

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_has_name(self, filepath: Path) -> None:
        """Each workflow should have a name."""
        workflow = load_workflow(filepath.name)
        assert "name" in workflow, f"Missing 'name' in {filepath.name}"
        assert workflow["name"], f"Empty 'name' in {filepath.name}"

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_has_trigger(self, filepath: Path) -> None:
        """Each workflow should have a trigger (on)."""
        workflow = load_workflow(filepath.name)
        trigger = get_workflow_trigger(workflow)
        assert trigger is not None, f"Missing 'on' trigger in {filepath.name}"

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_has_jobs(self, filepath: Path) -> None:
        """Each workflow should have jobs defined."""
        workflow = load_workflow(filepath.name)
        assert "jobs" in workflow, f"Missing 'jobs' in {filepath.name}"
        assert workflow["jobs"], f"Empty 'jobs' in {filepath.name}"

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_jobs_have_runs_on(self, filepath: Path) -> None:
        """Each job should specify runs-on."""
        workflow = load_workflow(filepath.name)
        for job_name, job in workflow.get("jobs", {}).items():
            # Skip reusable workflow calls (they use 'uses' instead of 'runs-on')
            if "uses" in job:
                continue
            assert "runs-on" in job, f"Job '{job_name}' missing runs-on in {filepath.name}"


class TestSecurityBestPractices:
    """Test security best practices in workflows."""

    # Patterns that might indicate hardcoded secrets
    SECRET_PATTERNS = [
        r"sk-[a-zA-Z0-9]{20,}",  # API keys
        r"ghp_[a-zA-Z0-9]{36}",  # GitHub PAT
        r"ghs_[a-zA-Z0-9]{36}",  # GitHub App token
        r"password:\s*['\"][^$]",  # Hardcoded password
        r"api_key:\s*['\"][^$]",  # Hardcoded API key
    ]

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_no_hardcoded_secrets(self, filepath: Path) -> None:
        """No hardcoded secrets should be present."""
        content = filepath.read_text()

        for pattern in self.SECRET_PATTERNS:
            matches = re.findall(pattern, content, re.IGNORECASE)
            assert not matches, f"Possible hardcoded secret in {filepath.name}: {matches}"

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_secrets_use_proper_syntax(self, filepath: Path) -> None:
        """Secrets should use ${{ secrets.NAME }} syntax."""
        content = filepath.read_text()

        # Find all secret references
        secret_refs = re.findall(r"\$\{\{\s*secrets\.([A-Z_]+)\s*\}\}", content)

        # These are valid - just make sure they're using proper naming
        for secret_name in secret_refs:
            assert secret_name.isupper(), f"Secret name should be UPPER_CASE: {secret_name}"
            assert "_" in secret_name or len(secret_name) > 3, f"Secret name too short: {secret_name}"

    def test_ci_workflows_dont_need_write_permissions(self) -> None:
        """CI workflows should use minimal permissions."""
        ci_workflows = ["ci-lint.yml", "ci-tests.yml"]

        for filename in ci_workflows:
            filepath = WORKFLOWS_DIR / filename
            if not filepath.exists():
                continue

            workflow = load_workflow(filename)
            for job_name, job in workflow.get("jobs", {}).items():
                if "uses" in job:
                    continue
                perms = job.get("permissions", {})
                # CI jobs shouldn't need write access to contents
                if "contents" in perms:
                    assert perms["contents"] in ["read", None], f"CI job '{job_name}' has unnecessary write permissions"


class TestActionVersions:
    """Test that actions use pinned versions."""

    VERSION_PATTERN = re.compile(r"uses:\s*([^@\s]+)@(\S+)")

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_actions_have_version(self, filepath: Path) -> None:
        """All external actions should have a version specified.

        Local workflow references (starting with ./) don't need versions.
        """
        content = filepath.read_text()

        # Find actions without version, excluding local references (./)
        no_version = re.findall(r"uses:\s*([^\s@]+)\s*$", content, re.MULTILINE)
        # Filter out local workflow references
        external_no_version = [a for a in no_version if not a.startswith("./")]
        assert not external_no_version, f"Actions without version in {filepath.name}: {external_no_version}"

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_no_main_branch_versions(self, filepath: Path) -> None:
        """Actions should not use @main or @master."""
        content = filepath.read_text()

        bad_versions = re.findall(r"uses:\s*([^@\s]+)@(main|master)\b", content)
        assert not bad_versions, f"Actions using @main/@master in {filepath.name}: {bad_versions}"

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_uses_semver_or_major_version(self, filepath: Path) -> None:
        """Actions should use semantic versioning (v1, v2.1.0, etc.)."""
        content = filepath.read_text()

        for match in self.VERSION_PATTERN.finditer(content):
            action, version = match.groups()
            # Skip local actions (start with ./)
            if action.startswith("./"):
                continue
            # Check for valid version format (v1, v2, v1.2.3, sha)
            valid = (
                version.startswith("v")
                or re.match(r"^[a-f0-9]{40}$", version)  # SHA
                or version == "latest"  # Some actions use this
            )
            assert valid, f"Invalid version format for {action}@{version} in {filepath.name}"


class TestNamingConventions:
    """Test naming conventions for workflows."""

    def test_workflow_file_naming(self) -> None:
        """Workflow files should follow naming convention."""
        for filepath in get_all_workflow_files():
            name = filepath.stem
            # Should be lowercase with hyphens
            assert name == name.lower(), f"Workflow name should be lowercase: {filepath.name}"
            assert "_" not in name, f"Use hyphens, not underscores: {filepath.name}"

    def test_workflow_name_matches_file(self) -> None:
        """Workflow name should relate to filename."""
        for filepath in get_all_workflow_files():
            workflow = load_workflow(filepath.name)
            name = workflow.get("name", "").lower()
            file_stem = filepath.stem.replace("-", " ").replace("_", " ")

            # At least some keywords should match
            file_words = set(file_stem.split())
            name_words = set(name.lower().split())

            # Remove common words
            common_words = {"the", "a", "an", "for", "to", "and", "or", "in", "on"}
            file_words -= common_words
            name_words -= common_words

            # Check for at least some word overlap between filename and workflow name
            # This is a lenient check using multiple strategies
            if file_words and name_words:
                # Strategy 1: Exact word overlap
                overlap = file_words & name_words

                # Strategy 2: Substring matching (e.g., "plottest" contains "plot")
                has_substring_match = any(
                    fw in nw or nw in fw
                    for fw in file_words
                    for nw in name_words
                    if len(fw) >= 3 and len(nw) >= 3  # Only match words with 3+ chars
                )

                has_relation = len(overlap) > 0 or has_substring_match
                assert has_relation, f"Workflow name '{name}' unrelated to file: {filepath.name}"


class TestWorkflowBestPractices:
    """Test workflow best practices."""

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_checkout_with_fetch_depth(self, filepath: Path) -> None:
        """Checkout actions should consider fetch-depth for history needs."""
        content = filepath.read_text()

        # Best practice: fetch-depth: 0 is needed for full git history
        # When using git log/diff, workflows should set fetch-depth
        # Note: This is advisory only - workflows may have valid reasons not to fetch full history
        _ = content  # Suppress unused variable warning; content is read for potential future validation

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_uses_environment_for_secrets(self, filepath: Path) -> None:
        """Production secrets should use environments for protection."""
        workflow = load_workflow(filepath.name)

        # This is a soft check - environments are recommended for production
        # Just verify the structure is valid
        for job_name, job in workflow.get("jobs", {}).items():
            if "uses" in job:
                continue
            # If job uses secrets, it should work
            env = job.get("env", {})
            for _key, value in env.items():
                if isinstance(value, str) and "secrets." in value:
                    # Valid secret reference
                    assert "${{" in value, f"Malformed secret reference in {job_name}"

    def test_reusable_workflows_have_inputs(self) -> None:
        """Reusable workflows should define their inputs."""
        # Check for any workflows that use workflow_call trigger
        for filepath in get_all_workflow_files():
            workflow = load_workflow(filepath.name)
            on_trigger = get_workflow_trigger(workflow)

            if isinstance(on_trigger, dict) and "workflow_call" in on_trigger:
                call_config = on_trigger["workflow_call"]
                # Reusable workflows should define inputs or secrets
                assert "inputs" in call_config or "secrets" in call_config or call_config is None, (
                    f"Reusable workflow {filepath.name} should define inputs or secrets"
                )


class TestWorkflowTriggers:
    """Test workflow trigger configurations."""

    @pytest.mark.parametrize("filepath", get_all_workflow_files(), ids=lambda p: p.name)
    def test_valid_trigger_events(self, filepath: Path) -> None:
        """Workflow triggers should be valid GitHub events."""
        valid_events = {
            "push",
            "pull_request",
            "pull_request_target",
            "pull_request_review",
            "pull_request_review_comment",
            "merge_group",
            "workflow_dispatch",
            "workflow_call",
            "workflow_run",
            "issues",
            "issue_comment",
            "schedule",
            "release",
            "repository_dispatch",
            "create",
            "delete",
            "fork",
            "deployment",
            "deployment_status",
        }

        workflow = load_workflow(filepath.name)
        on_trigger = get_workflow_trigger(workflow)

        if isinstance(on_trigger, dict):
            events = set(on_trigger.keys())
        elif isinstance(on_trigger, list):
            events = set(on_trigger)
        else:
            events = {on_trigger} if on_trigger else set()

        invalid = events - valid_events
        assert not invalid, f"Invalid trigger events in {filepath.name}: {invalid}"

    def test_ci_workflows_trigger_on_push_and_pr(self) -> None:
        """CI workflows should run on both push and PR."""
        ci_workflows = ["ci-lint.yml", "ci-tests.yml"]

        for filename in ci_workflows:
            filepath = WORKFLOWS_DIR / filename
            if not filepath.exists():
                continue

            workflow = load_workflow(filename)
            on_trigger = get_workflow_trigger(workflow)

            if isinstance(on_trigger, dict):
                assert "push" in on_trigger or "pull_request" in on_trigger, (
                    f"CI workflow {filename} should trigger on push or PR"
                )


class TestCiTestsSpecSectionCheck:
    """ci-tests.yml lints every spec's characteristic section on every event,
    inside the required "Run Tests" job — a PR that changes only plots/ files
    other than the two specification files skips pytest, so this step is the only thing
    that guards the regen gate's C1..Cn contract there."""

    def _steps(self) -> list[dict[str, Any]]:
        return load_workflow("ci-tests.yml")["jobs"]["test"]["steps"]

    def _step(self, name: str) -> dict[str, Any]:
        matches = [s for s in self._steps() if s.get("name") == name]
        assert len(matches) == 1, f"expected exactly one step named {name!r}"
        return matches[0]

    def _config_changes_pattern(self) -> re.Pattern[str]:
        """The pattern CONFIG_CHANGES passes to `grep -E`, compiled with `re`."""
        check = self._step("Check for testable changes")["run"]
        [config] = [line for line in check.splitlines() if "CONFIG_CHANGES=$(" in line]
        found = re.search(r"grep -E '([^']+)'", config)
        assert found, "CONFIG_CHANGES no longer filters the changed files with grep -E '<pattern>'"
        return re.compile(found.group(1))

    def test_step_runs_unconditionally_in_the_required_job(self) -> None:
        assert load_workflow("ci-tests.yml")["jobs"]["test"]["name"] == "Run Tests"
        step = self._step("Check spec characteristic sections")
        assert "if" not in step

    def test_contract_runs_repo_wide_and_style_on_changed_specs(self) -> None:
        script = self._step("Check spec characteristic sections")["run"]
        assert "python3 -m automation.scripts.spec_characteristics_lint contract --all" in script
        assert "spec_characteristics_lint style" in script
        assert "--strict" not in script  # style only warns in CI
        assert '"$RUNNER_TEMP/changed_specs.txt"' in script
        check = self._step("Check for testable changes")["run"]
        assert "$RUNNER_TEMP/changed_specs.txt" in check
        assert "specification\\.md$" in check

    def test_a_changed_specification_runs_the_unit_tests(self) -> None:
        """The role audit (tests/unit/agents/data/test_computed.py) reads every spec's Data bullets, and
        tests/unit/core/test_spec_sources.py every spec's sources block: a PR that changes only one of the two files
        runs them, instead of leaving a failure to the next Python PR."""
        pattern = self._config_changes_pattern()
        assert pattern.search("plots/scatter-basic/specification.md")
        assert pattern.search("plots/scatter-basic/specification.yaml")
        assert not pattern.search("plots/scatter-basic/metadata/python/matplotlib.yaml")
        assert not pattern.search("plots/scatter-basic/specification.yaml.bak")

    def test_a_changed_chat_explainer_runs_the_unit_tests(self) -> None:
        """tests/unit/test_agent_intro_examples.py reads the explainer's example pairs from AgentIntro.tsx: a PR that
        changes only that file runs it, instead of leaving a missing implementation to the next Python PR."""
        check = self._step("Check for testable changes")["run"]
        [config] = [line for line in check.splitlines() if "CONFIG_CHANGES=$(" in line]
        assert "|app/src/sections/agent-chat/AgentIntro\\.tsx|" in config
        assert (WORKFLOWS_DIR.parent.parent / "app" / "src" / "sections" / "agent-chat" / "AgentIntro.tsx").is_file()

    def test_a_changed_readme_or_legal_page_runs_the_unit_tests(self) -> None:
        """tests/unit/test_agent_intro_crawler_copy.py reads README.md, whose heading the explainer's GitHub link lands
        on, and LegalPage.tsx, whose row on the model the explainer repeats: a PR that changes only one of them runs
        it, instead of leaving a dead anchor or a different model to the next Python PR."""
        check = self._step("Check for testable changes")["run"]
        [config] = [line for line in check.splitlines() if "CONFIG_CHANGES=$(" in line]
        assert "|README\\.md|" in config
        assert "|app/src/pages/LegalPage\\.tsx|" in config
        root = WORKFLOWS_DIR.parent.parent
        assert (root / "README.md").is_file()
        assert (root / "app" / "src" / "pages" / "LegalPage.tsx").is_file()

    def test_a_changed_text_that_the_readme_claims_test_reads_runs_the_unit_tests(self) -> None:
        """tests/unit/test_readme_claims.py reads README.md, docs/concepts/ai-workflow.md, docs/concepts/agent-network.md
        and AboutPage.tsx: a PR that only rewords one of them runs it, instead of leaving a stale claim or a dead link to
        the next Python PR. The paths go through the filter's own pattern, so a typo in it fails here."""
        pattern = self._config_changes_pattern()
        root = WORKFLOWS_DIR.parent.parent
        for path in (
            "README.md",
            "docs/concepts/ai-workflow.md",
            "docs/concepts/agent-network.md",
            "app/src/pages/AboutPage.tsx",
        ):
            assert (root / path).is_file(), f"{path} is gone: update the filter and this list"
            assert pattern.search(path), f"a PR that changes only {path} skips the unit tests"
        # Anchored at both ends: only the closing `$` keeps out a copy saved beside the page, and only the leading `^`
        # keeps out a README in another directory.
        assert not pattern.search("app/src/pages/AboutPage.tsx.bak")
        assert not pattern.search("app/README.md")

    def test_a_changed_nginx_file_runs_the_unit_tests(self) -> None:
        """test_app_origin_gate.py, test_csp_policy.py and test_machine_reads_nginx.py read app/nginx.conf and the files
        beside it, and test_analytics_event_proxy.py reads app/nginx.conf through test_machine_reads_nginx.py: a PR
        that changes only one of those files runs them. The paths are taken from the three tests' own source, so a file
        under app/ that one of them starts reading fails here until the filter lists it, as long as its path is written
        as `ROOT / "app" / ...`; a path built another way escapes this scan."""
        pattern = self._config_changes_pattern()
        root = WORKFLOWS_DIR.parent.parent
        tests_dir = root / "tests" / "unit" / "api"
        proxy_test = (tests_dir / "test_analytics_event_proxy.py").read_text(encoding="utf-8")
        assert "from tests.unit.api.test_machine_reads_nginx import CONF" in proxy_test
        read: set[str] = set()
        for name in ("test_app_origin_gate.py", "test_csp_policy.py", "test_machine_reads_nginx.py"):
            source = (tests_dir / name).read_text(encoding="utf-8")
            # A path the test builds as `ROOT / "app" / "x" / "y"`, written back as app/x/y.
            paths = {
                "/".join(["app", *re.findall(r'"([^"]+)"', parts)])
                for parts in re.findall(r'"app"((?: / "[^"]+")+)', source)
            }
            assert "app/nginx.conf" in paths, f"{name} no longer builds the path of app/nginx.conf as ROOT / 'app' / …"
            read |= paths
        for path in sorted(read):
            assert (root / path).is_file(), f"{path} is gone: update the filter"
            assert pattern.search(path), f"a PR that changes only {path} skips the tests that read it"
        # The closing `$` keeps out a copy saved beside the file.
        assert not pattern.search("app/nginx.conf.orig")

    def test_step_needs_no_dependency_install(self) -> None:
        # The step runs on the pinned interpreter (regen_gate's `except A, B:` needs 3.14),
        # so setup-python precedes it unconditionally; uv and the project install do not.
        names = [s.get("name") for s in self._steps()]
        assert names.index("Set up Python") < names.index("Check spec characteristic sections")
        assert "if" not in self._step("Set up Python")
        assert names.index("Check spec characteristic sections") < names.index("Install uv")
        assert names.index("Check spec characteristic sections") < names.index("Install dependencies")


def test_run_tests_installs_and_requires_the_renderers_libraries() -> None:
    """The job "Run Tests" installs every `lib-*` extra the renderer image installs and sets
    `ANYPLOT_REQUIRE_LIBRARIES=1`, so the validator's walk of the admitted modules and the harness's library cases run
    there, and a library that does not import fails them (`tests/libraries.py`). Before 2026-11-02 the job installed
    none, and the walk, which skips a module that does not import, checked matplotlib's stack alone."""
    job = load_workflow("ci-tests.yml")["jobs"]["test"]
    assert job["env"]["ANYPLOT_REQUIRE_LIBRARIES"] == "1"
    [install] = [step["run"] for step in job["steps"] if step.get("name") == "Install dependencies"]
    renderer = (WORKFLOWS_DIR.parent.parent / "agents" / "renderer" / "Dockerfile").read_text(encoding="utf-8")
    extras = set(re.findall(r"--extra (lib-[\w-]+)", renderer))
    assert extras and extras <= set(re.findall(r"--extra (lib-[\w-]+)", install))
    # The image's export stacks stay out of the test job too, so a library behaves there as in the sandbox.
    left_out = set(re.findall(r"--no-install-package ([\w-]+)", renderer))
    assert left_out and left_out == set(re.findall(r"--no-install-package ([\w-]+)", install))
    [cairo] = [step["run"] for step in job["steps"] if step.get("name") == "Install libcairo"]
    assert "libcairo2" in cairo and "libcairo2" in renderer


def test_run_tests_sets_up_and_requires_the_javascript_runtime() -> None:
    """The job "Run Tests" sets up Node, the lock's `node_modules` and Chromium with the composite action before pytest
    and sets `ANYPLOT_REQUIRE_JS_RUNTIME=1`, so the tests that render through `automation/js-render/render.mjs` run
    there, and a missing piece fails them instead of skipping them (`tests/libraries.py`). A job that installs Python
    alone skips every one of them without a word."""
    job = load_workflow("ci-tests.yml")["jobs"]["test"]
    assert job["env"]["ANYPLOT_REQUIRE_JS_RUNTIME"] == "1"
    steps = job["steps"]
    [setup] = [i for i, step in enumerate(steps) if step.get("uses") == "./.github/actions/setup-node"]
    [pytest_step] = [i for i, step in enumerate(steps) if "uv run pytest" in step.get("run", "")]
    assert setup < pytest_step
    assert steps[setup]["if"] == "steps.check.outputs.should_test == 'true'"


class TestCiHoldsNoProductionCredential:
    """CI runs a pull request's code before anyone has read it. What that code can reach in the test jobs is decided by
    what they hold, not by a list of authors: the database tests run against a throwaway PostgreSQL, and no job in
    ci-tests.yml can log in to GCP. The one CI job that does log in, in ci-image.yml, has its own author conditions."""

    TESTS = load_workflow("ci-tests.yml")

    def _e2e(self) -> dict[str, Any]:
        return self.TESTS["jobs"]["test-e2e"]

    @staticmethod
    def _excluded_pr_authors(condition: str) -> set[str]:
        """The PR authors that an `if` shuts out. An `||` in it could let one of them in again."""
        assert "||" not in condition
        excluded = re.search(
            r"!contains\(fromJSON\('(\[.*?\])'\), github\.event\.pull_request\.user\.login\)", condition
        )
        assert excluded, condition
        return set(json.loads(excluded.group(1)))

    def test_the_test_jobs_can_only_read_the_repository(self) -> None:
        """Without `id-token: write`, no code in a job can get a GitHub OIDC token. Every job names its permissions,
        because one that names none takes the repository's default."""
        assert "permissions" not in self.TESTS
        for name, job in self.TESTS["jobs"].items():
            assert job["permissions"] == {"contents": "read"}, name

    def test_the_codecov_token_is_the_only_secret_and_unread_code_does_not_get_it(self) -> None:
        """The parsed file, not its text: comments fall away, so a bare `secrets` in it is an access to all of them."""
        workflow = json.dumps(self.TESTS)
        assert set(re.findall(r"\bsecrets\b(?:\.\w+)?", workflow)) == {"secrets.CODECOV_TOKEN"}
        assert "google-github-actions/auth" not in workflow
        uploads = [
            step
            for job in self.TESTS["jobs"].values()
            for step in job["steps"]
            if "secrets.CODECOV_TOKEN" in json.dumps(step)
        ]
        assert uploads
        for step in uploads:
            condition = step["if"]
            # An earlier step can change any `env` variable, so the condition must not rest on one.
            assert "env." not in condition, step["name"]
            assert "github.actor != 'dependabot[bot]'" in condition, step["name"]
            assert self._excluded_pr_authors(condition) >= {
                "dependabot[bot]",
                "google-labs-jules[bot]",
                "claude[bot]",
            }, step["name"]

    def test_only_the_sync_after_the_merge_names_the_database_secrets(self) -> None:
        pattern = re.compile(r"\bsecrets\.(DB_\w+|INSTANCE_CONNECTION_NAME)")
        users = {path.name for path in get_all_workflow_files() if pattern.search(path.read_text(encoding="utf-8"))}
        assert users == {"sync-postgres.yml"}
        trigger = get_workflow_trigger(load_workflow("sync-postgres.yml"))
        assert isinstance(trigger, dict)
        assert set(trigger) == {"push", "workflow_dispatch"}
        assert trigger["push"]["branches"] == ["main"]

    def test_every_job_with_a_database_secret_names_the_protected_environment(self) -> None:
        """The database login is stored in this environment alone. A job that doesn't name it gets empty values, and a
        misspelled name creates a new environment without the secrets and without the `main` rule."""
        for name, job in load_workflow("sync-postgres.yml")["jobs"].items():
            if re.search(r"\bsecrets\.(DB_\w+|INSTANCE_CONNECTION_NAME)", json.dumps(job)):
                assert job["environment"] == {"name": "production-database", "deployment": False}, name

    @pytest.mark.parametrize("filename", ["ci-tests.yml", "ci-image.yml"])
    def test_a_push_starts_ci_on_main_only(self, filename: str) -> None:
        """A push run has no pull request author, so the author conditions below cannot hold for another branch."""
        trigger = get_workflow_trigger(load_workflow(filename))
        assert isinstance(trigger, dict)
        assert trigger["push"]["branches"] == ["main"]

    def test_the_only_ci_job_with_a_login_never_starts_for_jules_or_claude_bot(self) -> None:
        """The condition stands on the job: a skipped login step alone would leave the job its `id-token: write`. The
        two are the least it has to name, so a longer list passes."""
        with_token = {
            (path.name, name): job
            for path in WORKFLOWS_DIR.glob("ci-*.yml")
            for name, job in load_workflow(path.name)["jobs"].items()
            if job["permissions"].get("id-token") == "write"
        }
        assert set(with_token) == {("ci-image.yml", "renderer-image")}
        excluded = self._excluded_pr_authors(with_token["ci-image.yml", "renderer-image"]["if"])
        assert excluded >= {"google-labs-jules[bot]", "claude[bot]"}

    def test_the_only_ci_login_step_skips_a_dependabot_pr(self) -> None:
        """CLAUDE.md promises it by the PR author, because `github.actor` is whoever pushed last."""
        logins = [
            (path.name, name, step["if"])
            for path in WORKFLOWS_DIR.glob("ci-*.yml")
            for name, job in load_workflow(path.name)["jobs"].items()
            for step in job["steps"]
            if step.get("uses", "").startswith("google-github-actions/auth@")
        ]
        assert [login[:2] for login in logins] == [("ci-image.yml", "renderer-image")]
        assert "dependabot[bot]" in self._excluded_pr_authors(logins[0][2])

    def test_the_e2e_check_keeps_its_name_and_runs_for_every_author(self) -> None:
        """`Run E2E Tests` is a context the ruleset of main requires; a renamed job would leave every PR waiting."""
        assert self._e2e()["name"] == "Run E2E Tests"
        assert self._e2e()["if"] == "needs.test.outputs.should_test == 'true'"

    def test_the_e2e_database_is_the_service_container(self) -> None:
        job = self._e2e()
        service = job["services"]["postgres"]
        assert service["image"] == "postgres:18"  # production runs Cloud SQL POSTGRES_18
        login = service["env"]
        assert job["env"]["TEST_DATABASE_URL"] == (
            f"postgresql+asyncpg://{login['POSTGRES_USER']}:{login['POSTGRES_PASSWORD']}"
            f"@localhost:5432/{login['POSTGRES_DB']}"
        )

    @pytest.mark.parametrize("in_ci", [False, True], ids=["developer machine", "CI"])
    @pytest.mark.parametrize(
        ("url", "reason"),
        [
            ("", "neither TEST_DATABASE_URL nor DATABASE_URL is set"),
            ("postgresql://postgres@127.0.0.1:1/test", "Database for the E2E tests unreachable"),
            ("postgresql://postgres@127.0.0.1:1/test?no_such_option=1", "Database setup for the E2E tests failed"),
        ],
        ids=["no URL", "nothing listens", "setup fails"],
    )
    def test_a_missing_e2e_database_fails_the_job_instead_of_skipping_its_tests(
        self, url: str, reason: str, in_ci: bool
    ) -> None:
        """With every e2e test skipped, pytest exits 0, and the required check would pass without having run one. So
        the exit code of a real run of one e2e test is what counts here."""
        # Both URLs are set, if only to nothing: the fixture would fill an absent one from this checkout's .env.
        env = {**os.environ, "TEST_DATABASE_URL": url, "DATABASE_URL": "", "ANYPLOT_REQUIRE_POSTGRES": ""}
        if in_ci:
            env["ANYPLOT_REQUIRE_POSTGRES"] = self._e2e()["env"]["ANYPLOT_REQUIRE_POSTGRES"]
        test = "tests/e2e/test_api_postgres.py::TestLibrariesEndpoints::test_get_libraries"
        run = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider", test],
            cwd=WORKFLOWS_DIR.parents[1],
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert reason in run.stdout, run.stdout + run.stderr
        assert run.returncode == (1 if in_ci else 0), run.stdout
        assert ("1 error" if in_ci else "1 skipped") in run.stdout


class TestCiMigrationsWorkflow:
    """ci-migrations.yml runs every revision against a throwaway PostgreSQL, never against a shared one."""

    WORKFLOW = load_workflow("ci-migrations.yml")
    TEXT = (WORKFLOWS_DIR / "ci-migrations.yml").read_text(encoding="utf-8")

    def _job(self) -> dict[str, Any]:
        return self.WORKFLOW["jobs"]["migrations"]

    def test_the_check_name_is_stable(self) -> None:
        """`Verify Migrations` is the context a required status check names; renaming it unprotects main."""
        assert self._job()["name"] == "Verify Migrations"

    def test_the_database_is_the_service_container(self) -> None:
        job = self._job()
        assert job["services"]["postgres"]["image"] == "postgres:18"  # production runs Cloud SQL POSTGRES_18
        assert job["env"]["DATABASE_URL"] == "postgresql+asyncpg://postgres:postgres@localhost:5432/anyplot"
        assert "secrets." not in self.TEXT
        assert "INSTANCE_CONNECTION_NAME:" not in self.TEXT
        assert job["permissions"] == {"contents": "read"}

    def test_the_job_always_reports(self) -> None:
        """Only steps are skipped, so a required check never stays pending on a PR without schema changes."""
        job = self._job()
        assert "if" not in job
        steps = {step.get("name"): step for step in job["steps"]}
        assert "if" not in steps["Check for schema changes"]
        assert steps["Skip notice"]["if"] == "steps.check.outputs.should_check == 'false'"

    def test_runs_the_four_checks_and_the_parity_query(self) -> None:
        scripts = "\n".join(str(step.get("run", "")) for step in self._job()["steps"])
        for command in ("uv run alembic heads", "uv run alembic upgrade head", "uv run alembic check"):
            assert command in scripts, command
        assert 'uv run alembic downgrade "$target"' in scripts
        assert "pg_get_constraintdef" in scripts


def _variable_names(prompt: str) -> set[str]:
    block = prompt.split("Variables for this run:", 1)[1]
    return set(re.findall(r"^- ([A-Z_]+):", block, re.MULTILINE))


def _action_step(workflow: dict[str, Any], job: str) -> dict[str, Any]:
    return next(
        s for s in workflow["jobs"][job]["steps"] if str(s.get("uses", "")).startswith("anthropics/claude-code-action@")
    )


class TestReviewRetestWorkflow:
    """The retest harness is opt-in and can never write anywhere (P6 A2)."""

    WORKFLOW = load_workflow("review-retest.yml")
    TEXT = (WORKFLOWS_DIR / "review-retest.yml").read_text(encoding="utf-8")
    SETTINGS_FILE = WORKFLOWS_DIR.parent.parent / "automation" / "retest" / "claude-settings.json"

    def test_dispatch_only(self) -> None:
        assert set(get_workflow_trigger(self.WORKFLOW)) == {"workflow_dispatch"}

    def test_no_job_can_write(self) -> None:
        assert self.WORKFLOW.get("permissions") == {}
        for name, job in self.WORKFLOW["jobs"].items():
            perms = job.get("permissions")
            assert isinstance(perms, dict), f"{name} must declare its permissions"
            assert "id-token" not in perms, name
            assert all(value == "read" for value in perms.values()), f"{name}: {perms}"
        assert self.WORKFLOW["jobs"]["review"]["permissions"] == {"contents": "read"}

    def test_no_github_writes_or_dispatches(self) -> None:
        scripts = "\n".join(
            str(step.get("run", "")) for job in self.WORKFLOW["jobs"].values() for step in job.get("steps", [])
        )
        for needle in ("gh ", "repository_dispatch", "git push", "git commit", "curl", "gsutil", "gcloud"):
            assert needle not in scripts, needle
        assert "repository_dispatch" not in self.TEXT

    def test_sessions_use_the_retest_settings(self) -> None:
        step = _action_step(self.WORKFLOW, "review")
        args = step["with"]["claude_args"]
        assert "--settings ${{ github.workspace }}/automation/retest/claude-settings.json" in args
        assert step["with"]["github_token"] == "${{ github.token }}"
        assert step["continue-on-error"] is True

    def test_retest_settings_deny_github_writes(self) -> None:
        settings = json.loads(self.SETTINGS_FILE.read_text(encoding="utf-8"))
        production = json.loads((WORKFLOWS_DIR.parent.parent / ".claude" / "settings.json").read_text(encoding="utf-8"))
        deny = set(settings["permissions"]["deny"])
        assert {"Bash(gh *)", "Bash(git push *)", "Bash(git commit *)", "WebFetch"} <= deny
        allow = set(settings["permissions"]["allow"])
        assert "Read(//tmp/anyplot-*)" in allow  # predecessor files live in /tmp, as in production
        # The owner's Todoist rules serve interactive sessions; a harness that never writes doesn't carry them.
        todoist = {rule for rule in production["permissions"]["allow"] if "Todoist__" in rule}
        # Production's allow list minus those and what the retest denies — nothing else drifts.
        assert allow == set(production["permissions"]["allow"]) - todoist - deny
        assert settings.get("env") == production.get("env")

    def test_prompt_matches_impl_review(self) -> None:
        retest = _action_step(self.WORKFLOW, "review")["with"]["prompt"]
        review = _action_step(load_workflow("impl-review.yml"), "review")["with"]["prompt"]
        assert retest.splitlines()[0] == review.splitlines()[0]
        assert _variable_names(retest) >= _variable_names(review)
        assert "write the exact comment body to `review_comment.md`" in retest
        assert "test" not in retest.lower() and "measurement" not in retest.lower()

    def test_same_action_pin_as_impl_review(self) -> None:
        retest = _action_step(self.WORKFLOW, "review")["uses"]
        review = _action_step(load_workflow("impl-review.yml"), "review")["uses"]
        assert retest == review
        # Workflow-level: the review job records it, plan checks resumed records against it.
        assert self.WORKFLOW["env"]["ACTION_SHA"] == retest.split("@", 1)[1]

    def test_resume_reuses_only_what_plan_accepted(self) -> None:
        steps = {s.get("name"): s for job in self.WORKFLOW["jobs"].values() for s in job.get("steps", [])}
        plan = steps["Plan"]["run"]
        assert '--action-sha "$ACTION_SHA"' in plan and '--spec-source "$SPEC_SOURCE"' in plan
        assert steps["Plan"]["env"]["SPEC_SOURCE"] == "${{ inputs.spec_source }}"
        collect = steps["Collect the cell"]
        assert '--spec-source "$SPEC_SOURCE"' in collect["run"]
        assert collect["env"]["SPEC_SOURCE"] == "${{ inputs.spec_source }}"
        assert self.WORKFLOW["jobs"]["prep"]["outputs"]["resumed"] == "${{ steps.plan.outputs.resumed }}"
        report = steps["Report"]
        assert report["env"]["RESUMED"] == "${{ needs.prep.outputs.resumed }}"
        assert '--resumed-cells "$RESUMED"' in report["run"]

    def test_matrix_and_limits(self) -> None:
        review = self.WORKFLOW["jobs"]["review"]
        assert review["strategy"]["fail-fast"] is False
        assert review["strategy"]["max-parallel"] == "${{ fromJSON(inputs.max_parallel) }}"
        assert review["timeout-minutes"] == 30
        assert self.WORKFLOW["concurrency"]["group"] == "review-retest"
        assert self.WORKFLOW["concurrency"]["cancel-in-progress"] is False

    def test_rules_overlay_and_shallow_checkout(self) -> None:
        steps = {s.get("name"): s for s in self.WORKFLOW["jobs"]["review"]["steps"]}
        checkout = steps["Checkout harness"]
        assert checkout["with"]["fetch-depth"] == 1
        assert checkout["with"]["persist-credentials"] is False
        overlay = steps["Overlay the rules under test"]["run"]
        assert 'git fetch -q --depth=1 origin "$RULES_SHA"' in overlay
        # Nothing from the harness commit survives: prompts/ and the gate come
        # from the rules under test, and rules older than the gate have none.
        assert "rm -rf prompts automation/scripts/regen_gate.py" in overlay
        assert "git checkout FETCH_HEAD -- prompts/" in overlay
        assert "git cat-file -e FETCH_HEAD:automation/scripts/regen_gate.py" in overlay
        assert "git checkout FETCH_HEAD -- automation/scripts/regen_gate.py" in overlay
        names = [s.get("name") for s in self.WORKFLOW["jobs"]["review"]["steps"]]
        assert names.index("Copy the harness out of the workspace") < names.index("Overlay the rules under test")
        assert (
            names.index("Overlay the rules under test")
            < names.index("Record rules version")
            < names.index("Run AI Quality Review")
        )

    def test_uploads_survive_a_rerun(self) -> None:
        # Artifacts belong to the run, not the attempt: without overwrite a
        # "Re-run failed jobs" attempt fails its upload with a conflict.
        uploads = [
            step
            for job in self.WORKFLOW["jobs"].values()
            for step in job.get("steps", [])
            if str(step.get("uses", "")).startswith("actions/upload-artifact@")
        ]
        assert len(uploads) == 3
        for step in uploads:
            assert step["with"].get("overwrite") is True, step["name"]

    def test_frozen_set_is_read_anonymously(self) -> None:
        # The prep job has no GCP credentials: renders come over public HTTPS.
        assert "google-github-actions/auth" not in self.TEXT
        assert "gsutil" not in self.TEXT and "gcloud" not in self.TEXT

    def test_every_input_is_used(self) -> None:
        inputs = get_workflow_trigger(self.WORKFLOW)["workflow_dispatch"]["inputs"]
        for name in inputs:
            assert f"inputs.{name}" in self.TEXT, name

    def test_set_input_picks_the_manifest_and_its_lock(self) -> None:
        """plan, bundle and report read the chosen set; collect and materialize read the cell."""
        choice = get_workflow_trigger(self.WORKFLOW)["workflow_dispatch"]["inputs"]["set"]
        assert choice["type"] == "choice" and choice["default"] == "v1"
        retest_dir = WORKFLOWS_DIR.parent.parent / "automation" / "retest"
        for name in choice["options"]:
            assert (retest_dir / f"set-{name}.yaml").is_file(), name
        steps = {s.get("name"): s for job in self.WORKFLOW["jobs"].values() for s in job.get("steps", [])}
        pair = '--manifest "automation/retest/set-${SET}.yaml" --lock "automation/retest/set-${SET}.lock.json"'
        for name in ("Plan", "Bundle pinned sources and frozen renders", "Report"):
            assert pair in steps[name]["run"], name
            assert steps[name]["env"]["SET"] == "${{ inputs.set || 'v1' }}", name
        assert "set ${{ inputs.set || 'v1' }}" in self.WORKFLOW["run-name"]


class TestSpecCreateCharacteristicsSection:
    """spec-create must ask for the review's yardstick section in BOTH Claude
    prompts (first attempt and retry), in the one-line-per-bullet shape the
    regen gate's C1..Cn parser reads."""

    def _spec_create_prompts(self) -> dict[str, str]:
        workflow = load_workflow("spec-create.yml")
        prompts: dict[str, str] = {}
        for job in workflow["jobs"].values():
            for step in job.get("steps", []):
                prompt = (step.get("with") or {}).get("prompt", "")
                if "Task: Create New Specification" in prompt:
                    prompts[step.get("id", step.get("name", "?"))] = prompt
        return prompts

    def test_first_attempt_and_retry_prompts_found(self) -> None:
        assert len(self._spec_create_prompts()) == 2

    def test_both_prompts_request_the_section(self) -> None:
        for step_id, prompt in self._spec_create_prompts().items():
            assert "## What a good version looks like" in prompt, step_id
            assert "3-6 column-0 `- ` bullets" in prompt, step_id
            assert "one line per bullet (no wrapped continuation lines)" in prompt, step_id
            assert "`A good version shows: `" in prompt, step_id
            assert "`Expected, not a defect: `" in prompt, step_id
            assert "one kind per bullet" in prompt, step_id
            assert "at least one of each" in prompt, step_id
            assert "the basic variant's" in prompt, step_id

    def test_both_prompts_self_check_with_the_lint(self) -> None:
        for step_id, prompt in self._spec_create_prompts().items():
            assert "python3 -m automation.scripts.spec_characteristics_lint contract plots/" in prompt, step_id
            assert "python3 -m automation.scripts.spec_characteristics_lint style plots/" in prompt, step_id

    def test_both_prompts_share_the_section_rules(self) -> None:
        """First attempt and retry carry the same section instructions (the
        retry only adds its repair sentence)."""
        retry = (
            " If the first attempt left a `specification.md` without this section, add it;"
            " if it left bullets without a kind prefix, fix them."
        )
        blocks = []
        for prompt in self._spec_create_prompts().values():
            start = prompt.index("- End `specification.md` with the template's")
            end = prompt.index("- Create: `plots/{specification-id}/specification.yaml`")
            blocks.append(" ".join(prompt[start:end].split()))
        assert sum(retry in block for block in blocks) == 1
        assert len({block.replace(retry, "") for block in blocks}) == 1

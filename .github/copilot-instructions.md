# Copilot Instructions

This file provides guidance to GitHub Copilot when working with code in this repository.

A companion guide `CLAUDE.md` at the repo root carries the shared rules for Claude Code. Both files MUST stay in sync — when you change a rule that exists in both, update the other in the same commit.

## Important Rules

- **Always write in English** - All output text (code comments, commit messages, PR descriptions, issue comments, documentation) must be in English, even if the user writes in another language.
- **Repository prose follows the Google developer documentation style guide** - `docs/`, `README.md`, `agentic/docs/`, changelog entries, and PR/issue text use [Google style](https://developers.google.com/style) (sentence-case headings, second person, numbered procedures); the concrete rules and the house-style exception (`docs/reference/style-guide.md` governs website/brand surfaces) live in the `write-docs` skill (`.claude/skills/write-docs/SKILL.md`). Existing docs migrate on touch, not via bulk rewrites.
- **Changelog and releases** - see [Changelog + releases](#changelog--releases) below: every PR adds a fragment under `changelog.d/` and adds nothing to `CHANGELOG.md`, a release folds the fragments and bumps the version files via a PR, and the GitHub release is that section condensed, never copied. When reviewing a non-exempt PR that lacks a fragment — or that ADDS a bullet to `[Unreleased]` — flag it; correcting the wording of a bullet already there is allowed and must not be flagged.
- **Never echo secret values into transcripts or logs** - Verify secrets by exit code or metadata, never by printing them.
- **The owner's task list is private** - It lives in Todoist. Issues, PRs, commits, and docs describe the change; they never quote or link a task. Open an issue only for work that may be public, that a PR here closes, and that spans several PRs, waits for upstream, or serves an automation or outsiders; security, accounts, costs, and owner decisions never become one. The writing rules for tasks are in `CLAUDE.md`, "Tasks: Todoist and issues".
- **Fix small build/test blockers directly, even when out of scope** - If a typecheck error, failing test, lint failure, or other small pipeline blocker shows up while you work on something unrelated, fix it in the same PR or a tiny follow-up — never leave it parked as "pre-existing" or "out of scope". A latent error that doesn't surface locally silently breaks the next Cloud Build, which deploys nothing while every PR check looks green. The bar: if the fix is under ~20 lines and obviously correct, make it; if it would expand scope meaningfully, ask first rather than deferring silently.
- **Structural fix over symptomatic fix** - When a cheap symptomatic fix and a correct structural fix compete, take the structural one: fix the cause, never mute the alarm. Never modify working code to make a broken test pass — fix the test or flag it.
- **Comments say why, not who** - A code comment explains why the code is the way it is; provenance (who asked for it, which review found it, the date) goes into the commit message or the PR description. Code that still carries such provenance migrates on touch, not via bulk rewrites.
- **Resolve a merge conflict inside its markers** - Never take a whole file from one side during a merge (`git checkout --ours <file>` or `--theirs <file>`): that silently drops the other side's changes in that file that had no conflict. After a merge that had a conflict, run `.claude/skills/open-pr/scripts/merge_audit.py origin/main` on the branch and read its report before you push.
- **Never manually merge a pipeline PR, and never bypass the pipeline** - Specifications and implementations go through the GitHub Actions workflows: `spec-create.yml` writes `plots/{spec-id}/specification.md` and `.yaml`, `impl-merge.yml` merges implementation PRs and creates their `metadata/*.yaml`, promotes the preview images to GCS and sets the `impl:{library}:done` label. Merging one by hand skips all of that and leaves `quality_score: null`, no review data, missing GCS images and the issue open. So: never write those files by hand, never run `gh pr merge` on a spec or implementation PR, and add the `approved` label to the **issue**, never to the PR. The full DON'T/DO table is in `CLAUDE.md`. Ordinary (non-pipeline) PRs are merged only on the owner's explicit, named authorization in the session.

## Changelog + releases

- **Every PR adds `changelog.d/<slug>.md`, and NEVER a new bullet in `CHANGELOG.md`** — the fragment is a slice of the changelog in the changelog's own format (`### Category` over bold-titled English bullets with PR refs; the rules and an example are in `changelog.d/README.md`). That shared `[Unreleased]` spot is where sibling PRs used to conflict each other — three times in one night on 2026-09-02/03 — and the CI job "Changelog (fragment)" refuses both a missing fragment and a bullet ADDED to `[Unreleased]` directly — added, not merely different: a bullet is identified by its bold title, so correcting the wording of one already there passes. It also refuses a bare `(#NNNNN)` placeholder: leave the reference out and let `/pull_request` append the real number. Same check locally: `uv run python -m tools.changelog check --base origin/main`. **Exempt:** catalogue-only PRs (everything under `plots/`), the automated plot pipeline (`github-actions[bot]`; spec-create and spec auto-polish open their PRs as `claude[bot]` and pass as `plots/`-only) and Dependabot — summarized in aggregate at release time (see `agentic/commands/release.md`) — plus any PR labelled `skip-changelog`. This rule is duplicated in `CLAUDE.md` and `agentic/commands/pull_request.md`; keep all three in sync when changing it.
- **A release** runs `uv run python -m tools.changelog release X.Y.Z --title "<codename>"`, which folds every fragment under a new version heading (`## [X.Y.Z] — YYYY-MM-DD — <codename>`), bumps the version files (`pyproject.toml` `project.version`, `uv.lock`, `app/package.json`), repoints the compare links and deletes the fragments. The two aggregate lines for the exempt classes stay by hand (the italic *Catalog* line, the single **Dependencies:** bullet) because they summarize a window rather than a PR. All of it on a `release/vX.Y.Z` PR. Every bullet already carries its PR reference — `/pull_request` appends it when the PR opens. After the merge the tag goes on the merge commit and the GitHub release is created from the section.
- **A GitHub release is that section condensed, never copied:** an intro line (merge count, PR range, link to `CHANGELOG.md`); the section's own `### Added / Changed / Removed / Fixed` headings in the section's order (an empty one is omitted); one bullet per NOTABLE entry — chores, dependency bumps and small fixes are left out, no fixed count — each at most two lines: its bold title, one clause with the essence or the headline number, its PR reference; a compare link (`compare/vPREV...vNEW`) as the last line. Numbers are copied exactly; only PR numbers from the section are cited; the full text lives only in the CHANGELOG — the release page is the index into it. The cut procedure itself is `agentic/commands/release.md`.

## Task Suitability

**Good tasks for Copilot:**
- Bug fixes in existing plot implementations
- Proposing new plot types as a `spec-request` issue (the pipeline writes the spec and implementations; see Important Rules)
- Updating documentation
- Writing or improving unit tests
- Code refactoring within established patterns
- Fixing linting/formatting issues — **proper lint fixes only**: fix the cause. Never use disable comments (`eslint-disable`, `noqa`, `type: ignore`, or similar) unless explicitly approved by the repository owner.
- Updating dependencies (after checking security advisories)

**Tasks requiring human review:**
- Changes to core architecture or database schema
- Security-sensitive code (authentication, API keys, credentials)
- Complex algorithmic changes requiring domain expertise
- Breaking changes to public APIs
- Infrastructure or deployment configuration changes

**How to iterate with Copilot:**
- Use `@copilot` in PR comments to request changes or corrections
- Provide specific, actionable feedback referencing line numbers
- Link to relevant documentation or examples in the codebase
- Request explanations if the approach is unclear

## Project Overview

**anyplot** is an AI-powered platform for data visualization that automatically discovers, generates, tests, and maintains plotting examples. The platform is specification-driven: every plot starts as a library-agnostic Markdown spec, then AI generates implementations for all supported libraries.

**Supported Libraries** (15 total, per `LIBRARIES_METADATA` in `core/constants.py`):
- Python (8): matplotlib, seaborn, plotly, bokeh, altair, plotnine, pygal, lets-plot
- R (1): ggplot2
- Julia (1): Makie.jl
- JavaScript (5): Chart.js, D3.js, Apache ECharts, Highcharts, MUI X Charts (React, `.tsx`) — rendered via the Node + Playwright browser harness

**Core Principle**: Community proposes plot ideas via GitHub Issues → AI generates code → AI quality review → Deployed.

## Development Setup

```bash
# Install dependencies (uses uv - fast Python package manager)
uv sync --all-extras

# Run all tests (unit + integration + e2e)
uv run pytest

# Run only unit tests
uv run pytest tests/unit

# Run only integration tests (uses SQLite in-memory)
uv run pytest tests/integration

# Run only E2E tests (requires TEST_DATABASE_URL or DATABASE_URL)
uv run pytest tests/e2e

# Linting (required for CI); ruff is in the dev extra
uv run --extra dev ruff check .

# Auto-fix linting issues
uv run --extra dev ruff check . --fix

# Formatting (required for CI)
uv run --extra dev ruff format .
```

### Frontend Development

```bash
cd app
yarn install
yarn dev          # Development server
yarn build        # Production build
```

## Architecture

### Plot-Centric Design

Everything for one plot type lives in a single directory:

```
plots/{spec-id}/
├── specification.md             # Library-agnostic description
├── specification.yaml           # Tags, created, issue, suggested
├── metadata/                    # Per-library metadata, grouped by language
│   ├── python/{matplotlib,seaborn,…}.yaml
│   ├── r/ggplot2.yaml
│   ├── julia/makie.yaml
│   └── javascript/{chartjs,d3,echarts,highcharts,muix}.yaml
└── implementations/             # Library implementations, grouped by language
    ├── python/{matplotlib,seaborn,…}.py
    ├── r/ggplot2.R
    ├── julia/makie.jl
    └── javascript/{chartjs,d3,echarts,highcharts}.js + muix.tsx
```

Implementations and metadata are grouped by language subdirectory. All paths in code, prompts, and metadata refer to the language-prefixed form: `plots/{spec-id}/implementations/{language}/{library}{ext}` and `plots/{spec-id}/metadata/{language}/{library}.yaml`.

Example: `plots/scatter-basic/` contains everything for the basic scatter plot.

### Spec ID Naming Convention

**Format:** `{plot-type}-{variant}-{modifier}` (all lowercase, hyphens only)

Examples: `scatter-basic`, `scatter-color-mapped`, `bar-grouped-horizontal`, `heatmap-correlation`

### Directory Structure

- **`plots/{spec-id}/`**: Plot-centric directories (spec + metadata + implementations)
- **`prompts/`**: AI agent prompts for code generation and quality evaluation
- **`core/`**: Shared business logic (database, repositories, config, utils, images)
  - **`core/database/types.py`**: Custom SQLAlchemy types (PostgreSQL + SQLite compatibility)
  - **`core/database/repositories.py`**: Data access layer
- **`api/`**: FastAPI backend (routers, schemas, dependencies, cache, analytics, MCP server)
- **`app/`**: React frontend (React 19 + TypeScript 6 + Vite 8 + MUI 9)
- **`agentic/`**: Commands and docs for the coding agents (slash commands, plans, audit reports, project guide)
- **`automation/`**: Scripts that the workflows run (regen_gate, pr_guard, sync_to_postgres, and more)
- **`tests/unit/`**: Unit tests with mocked dependencies
- **`tests/integration/`**: Integration tests with SQLite in-memory database
- **`tests/e2e/`**: End-to-end tests with full FastAPI stack
- **`docs/`**: Architecture and workflow documentation

## GitHub Issue Labels

### Specification Labels

- **`spec-request`** - New specification request
- **`spec-ready`** - Specification merged to main, ready for implementations

### Implementation Labels

- **`generate:{library}`** - Trigger single library generation (e.g., `generate:matplotlib`)
- **`generate:all`** - Trigger all 15 libraries via bulk-generate
- **`impl:{library}:done`** - Implementation merged to main
- **`impl:{library}:failed`** - Max retries exhausted (4 repair attempts)

### PR Labels (set by workflows)

- **`approved`** - Human approved specification for merge
- **`ai-approved`** - AI quality check passed at the current cascading threshold (see below)
- **`ai-rejected`** - AI quality check failed at the current threshold, triggers repair loop
- **`quality:XX`** - Quality score (e.g., `quality:92`)

**Quality threshold cascade** (`.github/workflows/impl-review.yml`): the threshold drops by 10 each repair attempt to give partial credit for incremental improvement.

| Review # | Repair attempt | Threshold |
|----------|----------------|-----------|
| 1 (initial) | 0 | ≥ 90 |
| 2 | 1 | ≥ 80 |
| 3 | 2 | ≥ 70 |
| 4 | 3 | ≥ 60 |
| 5 | 4 | ≥ 50 |

If the score is still below 50 after 4 repair attempts, the PR is closed (`gh pr close`) and the workflow posts a comment with next-step options. Regeneration is **manual**, not automatic — re-apply the `generate:{library}` label on the spec issue to start a fresh attempt.

**Specification Lifecycle:**
```
[open] spec-request → approved → spec-ready [implementations can start]
```

**Implementation PR Lifecycle:**
```
[open] → impl-review → ai-approved (≥ current threshold) → impl-merge → impl:{library}:done
                     → ai-rejected (< threshold)        → impl-repair (×4) → cascade re-review
                     → after 4 failed repairs           → close PR; manual regen via generate:{library} label
```

## Code Standards

### Python Style

- **Linter/Formatter**: Ruff (enforces PEP 8)
- **Line Length**: 120 characters
- **Type Hints**: Required for all functions
- **Docstrings**: Google style for all public functions
- **Import Order**: Standard library → Third-party → Local

### Testing Standards

- **Coverage Target**: 90%+
- **Test Structure**: Mirror source structure in `tests/unit/` and `tests/integration/`
- **Naming**: `test_{what_it_does}`
- **Fixtures**: Use pytest fixtures in `tests/conftest.py`
- **Test Types**:
  - **Unit tests** (`tests/unit/`): Fast, isolated, mocked dependencies
  - **Integration tests** (`tests/integration/`): SQLite in-memory for API tests
  - **E2E tests** (`tests/e2e/`): Real PostgreSQL with separate `test` database (skipped if neither `TEST_DATABASE_URL` nor `DATABASE_URL` is set; in CI a missing database fails them)
- **Markers**: Use `@pytest.mark.unit`, `@pytest.mark.integration`, `@pytest.mark.e2e`

### Plot Implementation Style (KISS)

Plot implementations are **simple, readable scripts** - like matplotlib gallery examples:

```python
""" anyplot.ai
scatter-basic: Basic Scatter Plot
Library: matplotlib 3.10.0 | Python 3.14
Quality: 92/100 | Created: 2025-01-10
"""

import matplotlib.pyplot as plt
import numpy as np

# Data
np.random.seed(42)
x = np.random.randn(100)
y = x * 0.8 + np.random.randn(100) * 0.5

# Plot
fig, ax = plt.subplots(figsize=(16, 9))
ax.scatter(x, y, alpha=0.7, s=50, color='#306998')
ax.set_title('Basic Scatter Plot')

plt.tight_layout()
plt.savefig(f'plot-{THEME}.png', dpi=300, bbox_inches='tight')  # THEME = os.getenv('ANYPLOT_THEME', 'light')
```

**Header format:** 4-line docstring with anyplot.ai branding, spec-id, library version, quality score.
**Rules:** The script reads top to bottom, cell by cell: imports → data → plot → save. No `main()`, no class, no function that wraps the plot or the save, no function inside a function, no `if __name__ == '__main__'`. A short helper above its first use is fine (CQ-01 in `prompts/quality-criteria.md`).

### Anti-Patterns to Avoid

- No `preview.png` files in repository (stored in GCS)
- No hardcoded API keys (use environment variables)

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy (async), PostgreSQL, Python 3.14+
- **Frontend**: React 19, TypeScript 6, Vite 8, MUI 9
- **Package Manager**: uv (Python), yarn (Node.js)
- **Linting**: Ruff (Python), ESLint (TypeScript)

## Deployment

The project runs on **Google Cloud Platform** (europe-west4 region):

| Service | Component          | Purpose |
|---------|--------------------|---------|
| **Cloud Run** | `anyplot-api` | FastAPI API (auto-scaling, serverless) |
| **Cloud Run** | `anyplot-app` | React SPA served via nginx |
| **Cloud SQL** | PostgreSQL 18      | Database (Unix socket in production) |
| **Cloud Storage** | `anyplot-images`   | Preview images (GCS bucket) |
| **Secret Manager** | `DATABASE_URL`     | Secure credential storage |
| **Cloud Build** | Triggers           | Auto-deploy on push to main |

Automatic deployment on push to `main`:
- `api/**`, `core/**`, `pyproject.toml` changes → Backend redeploy
- `app/**` changes → Frontend redeploy

## Acceptance Criteria

Before completing any task:
1. All tests pass: `uv run pytest tests/unit tests/integration`
2. Code passes linting: `uv run --extra dev ruff check .`
3. Code is properly formatted: `uv run --extra dev ruff format --check .`
4. Type hints are included for all new functions
5. Docstrings follow Google style for public functions
6. Add integration tests for database-related changes (repositories, models)
7. Non-exempt changes carry a `changelog.d/<slug>.md` fragment and leave `CHANGELOG.md` alone (see Important Rules)

## Database

**Connection**: PostgreSQL via SQLAlchemy async + asyncpg

**Connection Modes** (priority order):
1. `DATABASE_URL` - Direct connection (local development)
2. `INSTANCE_CONNECTION_NAME` - Cloud SQL Connector (Cloud Run)

**Database Types** (`core/database/types.py`):
- Custom SQLAlchemy types support both PostgreSQL (production) and SQLite (tests)
- **Production**: Uses optimized PostgreSQL native types (ARRAY, JSONB, UUID)
- **Tests**: Uses compatible SQLite types (JSON, String) for in-memory testing
- **StringArray**: ARRAY(String) in PostgreSQL, JSON text in SQLite
- **UniversalJSON**: JSONB in PostgreSQL, JSON in SQLite
- **UniversalUUID**: UUID in PostgreSQL, String(36) in SQLite

**Benefits**:
- Integration tests run with SQLite in CI (no PostgreSQL needed)
- Production still uses optimized PostgreSQL types
- Same models/code work in both environments

**Local Setup**:
```bash
cp .env.example .env
# Edit .env with DATABASE_URL
uv run alembic upgrade head
```

**Migrations**: CI verifies every migration on a throwaway PostgreSQL 18 (`Verify Migrations`, `.github/workflows/ci-migrations.yml`) for every PR touching `alembic/` or `core/database/`. Production gets a new revision only through `sync-postgres.yml` after the merge; never run alembic against the shared database by hand.

**E2E tests in CI**: No job in `ci-tests.yml` has a GCP login or a database secret, whoever opened the PR: the e2e tests run against a throwaway PostgreSQL 18 (`Run E2E Tests`, `.github/workflows/ci-tests.yml`). Flag a PR that gives a job there either.

**Note**: The API works without database in limited mode (filesystem fallback for specs).

## Environment and Troubleshooting

### Known Limitations

- **Package Manager**: Python dependencies are managed with `uv` only — run everything through `uv sync` and `uv run`, never `pip`. If `uv` is missing, install `uv` itself ([installation guide](https://docs.astral.sh/uv/getting-started/installation/)) instead of falling back to `pip`.
- **External Dependencies**: Some domains may be blocked. If encountering network issues, document them in the PR.
- **Database**: Cloud SQL requires proper credentials. Use `.env.example` as template for local development.

### Getting Help

- **Documentation**: Check `docs/` directory for architecture, workflow, and development guides
- **Examples**: Look at existing plot implementations in `plots/` for patterns
- **CLAUDE.md**: Additional guidance specific to Claude AI agent workflows; `AGENTS.md` is a symlink to it, so agents that read `AGENTS.md` get the same rules
- **Issue Templates**: Use GitHub issue templates for consistent problem reporting

### Common Issues

- **Import errors**: Run `uv sync --all-extras` to install dependencies
- **Test failures**: Fix a small failure you run into even when your task did not cause it (see "Fix small build/test blockers directly" under Important Rules); ask before a fix that would expand the PR's scope meaningfully
- **Linting failures**: Run `uv run --extra dev ruff check . --fix` to auto-fix common issues
- **Type checking**: Add type hints using standard Python typing (e.g., `list[str]`, `dict[str, int]`)

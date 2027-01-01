# Project Guide for AI Agents

This document contains comprehensive project documentation for AI agents working on the anyplot codebase. For critical rules that must always be visible, see [CLAUDE.md](../../CLAUDE.md).

## Project Overview

**anyplot** is an AI-powered platform for data visualization in Python, R, Julia, and JavaScript that automatically discovers, generates, tests, and maintains plotting examples. The platform is specification-driven: every plot starts as a library-agnostic Markdown spec, then AI generates implementations for all supported libraries.

**Supported Libraries** (15 total):

*Python (8):*
- **matplotlib** - The classic standard, maximum flexibility
- **seaborn** - Statistical visualizations, beautiful defaults
- **plotly** - Interactive web plots, dashboards, 3D
- **bokeh** - Interactive, streaming data, large datasets
- **altair** - Declarative/Vega-Lite, elegant exploration
- **plotnine** - ggplot2 syntax for R users
- **pygal** - Minimalistic SVG charts
- **lets-plot** - ggplot2 grammar of graphics by JetBrains, interactive

*R (1):*
- **ggplot2** - The de facto standard for R; grammar of graphics, layered chart composition

*Julia (1):*
- **Makie.jl** - High-performance Julia visualization. CairoMakie ships publication-quality static PNG via a pure-Cairo backend.

*JavaScript (5):* — rendered through the Node 22 + Playwright browser harness (`automation/js-render/render.mjs`)
- **Chart.js** - Simple, flexible HTML5-canvas charts; the popular JS default
- **D3.js** - Data-driven SVG, low-level and maximally flexible
- **Apache ECharts** - Powerful interactive charts, vast catalog
- **highcharts** - Industry-standard SVG charts (commercial license, free for non-commercial use); migrated Python → JavaScript in Phase 2
- **MUI X Charts** - Charts for the MUI / Material UI **React** ecosystem (`framework: react`, authored as `.tsx`). Community `@mui/x-charts` (MIT) only; Pro/Premium out of scope. The first React entry — bundled via the harness's esbuild React branch.

**Core Principle**: Community proposes plot ideas via GitHub Issues -> AI generates code -> AI quality review -> Deployed.

## Essential Commands

### Development Setup

```bash
# Install dependencies (uses uv - fast Python package manager)
uv sync --all-extras

# Fetch the agents' tree-sitter grammars once per pack version (the tests and the service load them)
uv run python -m tools.tree_sitter_grammars

# Start backend API
uv run uvicorn api.main:app --reload --port 8000

# Run database migrations
uv run alembic upgrade head
```

### Testing

```bash
# Run all tests (unit + integration + e2e)
uv run pytest

# Run only unit tests
uv run pytest tests/unit

# Run only integration tests (uses SQLite in-memory)
uv run pytest tests/integration

# Run only E2E tests (requires TEST_DATABASE_URL)
uv run pytest tests/e2e

# Run with coverage (sources configured in pyproject.toml)
uv run pytest tests/unit tests/integration --cov --cov-report=html

# Run the unit and integration suites on one worker per CPU (pytest-xdist; CI runs
# them with -n 4 --dist worksteal)
uv run pytest tests/unit tests/integration -n auto

# Run specific test file
uv run pytest tests/unit/api/test_routers.py

# Run a single test
uv run pytest tests/unit/api/test_routers.py::test_get_specs
```

**Test Infrastructure**:
- **Unit tests** (`tests/unit/`): Fast, mocked dependencies
- **Integration tests** (`tests/integration/`): SQLite in-memory for API tests
- **E2E tests** (`tests/e2e/`): Real PostgreSQL with separate `test` database

**Database for Tests**:
- **Unit/Integration**: SQLite in-memory (via custom types in `core/database/types.py`)
- **E2E**: PostgreSQL with separate `test` database (tables auto-created, auto-dropped); in CI a throwaway
  PostgreSQL 18 container, and `docs/development.md` § "Running tests" has the local one
- E2E tests are skipped if `TEST_DATABASE_URL` is not set; with `ANYPLOT_REQUIRE_POSTGRES=1`, as in CI, they fail instead
- `tests/production_guard.py` keeps the tests away from production: it empties `DATABASE_URL` and the secrets, and fails
  a test that opens a real connection (`docs/development.md` § "The guard against production")

### Code Quality

**Both linting and formatting must pass for CI.**

**IMPORTANT: Always run `uv run --extra dev ruff check <files> && uv run --extra dev ruff format <files>` on changed files BEFORE every commit!** Ruff lives in the `dev` extra, which a fresh worktree's `.venv` lacks.

```bash
# Linting (required for CI)
uv run --extra dev ruff check .

# Auto-fix linting issues
uv run --extra dev ruff check . --fix

# Formatting (required for CI)
uv run --extra dev ruff format .

# Before committing - always run both on changed files:
uv run --extra dev ruff check <files> && uv run --extra dev ruff format <files>
```

### Frontend Development

```bash
cd app
yarn install
yarn dev               # Development server (TS/ESLint errors show as browser overlay)
yarn lint              # ESLint (0 errors required)
yarn fm:check          # Prettier check (fm:fix to write, fix:all for both)
yarn type-check        # tsc for app AND test files (tsconfig.test.json)
yarn test              # Vitest
yarn build             # Production build (runs tsc + vite build)
```

**Run the full gate before committing frontend changes:**
`yarn lint && yarn fm:check && yarn type-check && yarn test`. CI enforces the
same gates in the `test-frontend` job, and `yarn dev` surfaces TS/ESLint
errors live via vite-plugin-checker — but Vite HMR itself is permissive, so
don't rely on the dev server alone. Cloud Build runs `tsc && vite build` and
fails on any strict-TS error (e.g. TS6133 "declared but never read"). Common traps:

- Removing a prop's usage from a component body but forgetting to remove it from `XxxProps`
- Removing a feature (e.g. color accents) but leaving the import (`import { colors }`)
- Changing a hook's shape and leaving a now-unused destructured name

Structure, conventions (src/ alias imports, `paths.*` URLs, `lib/api` client,
theme tokens), and how to add pages/sections/hooks: see
[`app/ARCHITECTURE.md`](../../app/ARCHITECTURE.md).

## Architecture

### Plot-Centric Design

Everything for one plot type lives in a single directory:

```
plots/{specification-id}/
├── specification.md       # Description, Applications, Data, Notes, What a good version looks like
├── specification.yaml     # Spec-level metadata (tags, created, issue, suggested, updates, sources)
├── metadata/              # Per-library metadata, grouped by language
│   ├── python/{matplotlib,seaborn,…}.yaml
│   ├── r/ggplot2.yaml
│   ├── julia/makie.yaml
│   └── javascript/{chartjs,d3,echarts,highcharts,muix}.yaml
└── implementations/       # Library implementations, grouped by language
    ├── python/{matplotlib,seaborn,plotly,bokeh,altair,plotnine,pygal,letsplot}.py
    ├── r/ggplot2.R
    ├── julia/makie.jl
    └── javascript/
        ├── chartjs.js      # framework-agnostic JS libs are .js
        ├── d3.js
        ├── echarts.js
        ├── highcharts.js
        └── muix.tsx        # MUI X — React, authored as .tsx
```

Example: `plots/scatter-basic/` contains everything for the basic scatter plot.

**Key benefits of per-library metadata:**
- No merge conflicts (each library updates only its own file)
- Partial implementations OK (e.g. 6/10 done = fine)
- Each library runs independently

### Spec ID Naming Convention

**Format:** `{plot-type}-{variant}-{modifier}` (all lowercase, hyphens only)

- `plot-type`: Main visualization type (scatter, bar, line, heatmap, histogram, box, violin, pie, etc.)
- `variant`: Main characteristic (basic, grouped, stacked, horizontal, 3d, multi, etc.)
- `modifier`: Optional additional feature (regression, animated, interactive, annotated, etc.)

**Examples:**
- `scatter-basic` - Simple 2D scatter plot
- `scatter-color-mapped` - Scatter with color encoding
- `scatter-regression-linear` - Scatter with trend line
- `bar-grouped-horizontal` - Horizontal grouped bars
- `heatmap-correlation` - Correlation matrix heatmap
- `line-timeseries-multi` - Multiple time series

**Note:** Legacy specs may use numbered format (`scatter-basic-001`). Both formats are supported.

### Directory Structure

- **`plots/{specification-id}/`**: Plot-centric directories (spec, metadata, implementations together)
  - `specification.md`: Library-agnostic specification (Description, Applications, Data, Notes, and a closing "What a good version looks like" section — 3-6 one-line bullets, each starting with its kind (`A good version shows:` for an observable property of a good render of that plot type, `Expected, not a defect:` for a permission), that the AI review scores against and CI lints (`automation/scripts/spec_characteristics_lint.py`); written by spec-create, never by spec polish, and not synced to the database)
  - `specification.yaml`: Spec-level metadata (tags, created, issue, suggested, updates, optional sources)
  - `metadata/{language}/{library}.yaml`: Per-library metadata (preview_url, quality_score, review feedback)
  - `implementations/{language}/{library}{ext}`: Library-specific implementations
- **`prompts/`**: AI agent prompts for code generation, quality evaluation, and tagging
  - `templates/`: Spec and metadata templates
  - `library/`: Library-specific generation rules (15 files, one per library)
- **`core/`**: Shared business logic (database, repositories, config, utils, images)
  - **`core/database/types.py`**: Custom SQLAlchemy types (PostgreSQL + SQLite compatibility)
  - **`core/database/repositories.py`**: Data access layer
- **`api/`**: FastAPI backend (routers, schemas, dependencies, cache, analytics, MCP server)
- **`app/`**: React frontend (Vite 8 + TypeScript 6 + MUI 9)
- **`agents/`**: Agent network on Google ADK 2.15 and Vertex AI ("Use with my data"; Claude Haiku 5.5 by default, Gemini 3.8 Flash behind `AGENT_PROVIDER`); the runtime core (agents, plot pipeline, plugins, render layer, private `/v1` service) runs locally, see `agents/README.md`; design in `docs/concepts/agent-network.md`
- **`agentic/`**: Commands and docs for the coding agents (slash commands, plans, audit reports, this guide)
  - **`agentic/commands/`**: Markdown prompt templates, each one a slash command
- **Agent instruction files**: `CLAUDE.md` holds the rules and `.claude/skills/` the skills; `agentic/docs/agent-operations.md` holds the model routing that `CLAUDE.md` points to. Three symlinks make them visible to other tools without a copy to keep in sync: `.claude/commands/` points to `agentic/commands/`, `AGENTS.md` points to `CLAUDE.md` (read by the Antigravity CLI `agy`, Codex, and the GitHub Copilot coding agent), and `.agents/skills/` points to `.claude/skills/` (the skills directory `agy` reads). `.github/copilot-instructions.md` is the separate, hand-synced guide for Copilot. `tests/unit/test_agent_instructions.py` fails if a link is replaced by a real file or points elsewhere.
- **`automation/`**: Scripts that the workflows run (regen_gate, pr_guard, sync_to_postgres, and more)
- **`infra/`**: Infrastructure that would otherwise live only in a dashboard
  - **`infra/cloudflare/`**: Source of the apex `anyplot.ai/api/*` Worker, plus the origin gate's rollout and measuring procedure
  - **`infra/monitoring/`**: Script that sets up the Google Cloud uptime checks and alerts, and the guide to every alarm that mails the owner
- **`tests/`**: Unit, integration, and e2e tests mirroring source structure
- **`docs/`**: Architecture and workflow documentation

### Key Architecture Patterns

1. **Repository Pattern**: Data access layer in `core/database/repositories.py`
2. **Async Everything**: FastAPI + SQLAlchemy async + asyncpg
3. **Clean Repo**: Only production code in git. Quality reports -> `metadata/{language}/{library}.yaml`. Preview images -> GCS.
4. **Issue-Based Workflow**: GitHub Issues as state machine for plot lifecycle

### Metadata System

Plot metadata is split into two types of files to avoid merge conflicts:

**1. Specification-level metadata:** `plots/{specification-id}/specification.yaml`

```yaml
spec_id: scatter-basic
title: Basic Scatter Plot
created: 2025-01-10T08:00:00Z
updated: 2025-01-15T10:30:00Z
issue: 42
suggested: CoolContributor123
tags:
  plot_type: [scatter, point]
  domain: [statistics, general]
  features: [basic, 2d, correlation]
  data_type: [numeric, continuous]
```

**2. Per-library metadata:** `plots/{specification-id}/metadata/{language}/{library}.yaml`

```yaml
library: matplotlib
language: python
specification_id: scatter-basic

# Timestamps
created: 2025-01-10T08:00:00Z
updated: 2025-01-15T10:30:00Z

# Generation. An adopted file names the model that wrote it and its source
# instead, for example:
#   generated_by: gemini-4-argon
#   adopted_from: gemini/muix-9 (<commit sha>)
generated_by: claude-opus-4-7
workflow_run: 12345678
issue: 42

# Versions: the runtime of the implementation's language, and the library
language_version: 3.13.14
library_version: 3.11.0

# Previews, one per theme (the HTML variants only for interactive libraries)
preview_url_light: https://storage.googleapis.com/anyplot-images/plots/scatter-basic/python/matplotlib/plot-light.png
preview_url_dark: https://storage.googleapis.com/anyplot-images/plots/scatter-basic/python/matplotlib/plot-dark.png
preview_html_light: null
preview_html_dark: null

# Quality
quality_score: 92

# Implementation-level tags (describes HOW the code implements the plot)
impl_tags:
  dependencies: []  # External packages (scipy, sklearn, etc.)
  techniques: [colorbar, annotations]  # Visualization techniques
  patterns: [data-generation]  # Code patterns
  dataprep: []  # Data transformations
  styling: [publication-ready]  # Visual style

# Review feedback (used for regeneration)
review:
  # AI's visual description of the generated plot
  image_description: |
    The plot shows a scatter plot with 100 data points displaying
    a positive correlation. Points are rendered in blue with 70%
    opacity. Axes are clearly labeled and a subtle grid is visible.

  # Detailed scoring breakdown by category
  criteria_checklist:
    visual_quality:
      score: 36
      max: 40
      items:
        - id: VQ-01
          name: Text Legibility
          score: 10
          max: 10
          passed: true
          comment: "All text readable at full size"
    spec_compliance:
      score: 23
      max: 25
      items: [...]
    # ... data_quality, code_quality, library_features

  # Final verdict
  verdict: APPROVED

  # Summary feedback
  strengths:
    - "Clean code structure"
    - "Good use of alpha for overlapping points"
  weaknesses:  # defect lines first, then at most three "Suggestion:" lines
    - "VQ-01 (both): tick labels at 6 pt, below the style guide's 8 pt, read small beside the 10 pt axis titles → 8 pt (+2 pt). Likely cause: tick_params labelsize=6."
    - "Suggestion: a slightly lighter grid would recede further"
```

**3. Implementation headers:** `plots/{specification-id}/implementations/python/{library}.py`

```python
""" anyplot.ai
scatter-basic: Basic Scatter Plot
Library: matplotlib 3.10.0 | Python 3.14
Quality: 92/100 | Created: 2025-01-10
"""
```

**Key points:**
- Spec-level tracking in `specification.yaml`: `created`, `updated`, `issue`, `suggested`, `tags`, and the optional
  `sources` block (works that gave the idea, literature the values follow, where the example data comes from; rules in
  [repository.md](../../docs/reference/repository.md#the-sources-block), checked by `core/spec_sources.py`)
- Per-library metadata in separate files (no merge conflicts!)
- **Review feedback** stored in metadata for regeneration (AI reads previous feedback to improve)
- **Extended review data**: `image_description`, `criteria_checklist`, and `verdict` for targeted fixes
- Contributors credited via `suggested` field
- **Two-level tagging**: Spec-level `tags` describe WHAT is visualized (same for all libraries), impl-level `impl_tags` describe HOW code implements it (per-library)
- Per-library metadata updated automatically by `impl-review.yml` (quality score, review feedback, impl_tags)
- `sync-postgres.yml` workflow syncs to database on push to main
- Database stores full spec content (markdown) and implementation code (Python source)

### GCS Storage Structure

Preview images are stored in Google Cloud Storage (`anyplot-images` bucket):

```
gs://anyplot-images/
├── staging/{spec-id}/{language}/{library}/   # Temp images (during generation/review)
│   ├── plot-light.png                        # Generated by impl-generate.yml
│   ├── plot-dark.png                         # (theme pair — one render per theme)
│   └── plot-{light,dark}.html                # Optional (interactive libraries)
│
└── plots/{spec-id}/{language}/{library}/     # Production images (after merge to main)
    ├── plot-light.png                        # Promoted by impl-merge.yml
    ├── plot-dark.png
    └── plot-{light,dark}.html                # Optional (interactive libraries)
```

**Flow:**
1. `impl-generate.yml` uploads to `staging/{spec-id}/{library}/`
2. `impl-review.yml` reads from staging for AI evaluation
3. `impl-merge.yml` promotes staging -> production when PR merges to main

**Interactive libraries** (generate `.html`): plotly, bokeh, altair, highcharts, pygal, letsplot, chartjs, d3, echarts, muix
**PNG only**: matplotlib, seaborn, plotnine, ggplot2, makie

### Bucket CORS configuration

The `anyplot-images` bucket serves read-only CORS headers so third-party pages
and AI chat clients can embed the renders with `fetch`/XHR or
`<img crossorigin>` — without them, browsers block cross-origin image reads
even though the objects are public (applied 2026-08-19, AI-access audit; the
bucket previously had no CORS configuration at all). This is bucket metadata,
not code: it does not deploy with the repo, so re-apply it after any bucket
rebuild.

To apply the configuration:

1. Save the policy as `cors.json`:

   ```json
   [
     {
       "origin": ["*"],
       "method": ["GET", "HEAD"],
       "responseHeader": ["Content-Type", "Cache-Control"],
       "maxAgeSeconds": 3600
     }
   ]
   ```

2. Apply it to the bucket:

   ```bash
   gcloud storage buckets update gs://anyplot-images --cors-file=cors.json
   ```

3. Verify that a cross-origin request gets the header:

   ```bash
   curl -sI -H "Origin: https://example.com" \
     "https://storage.googleapis.com/anyplot-images/plots/scatter-basic/python/matplotlib/plot-light.png" \
     | grep -i access-control-allow-origin   # expect: *
   ```

To remove it, run `gcloud storage buckets update gs://anyplot-images --clear-cors`.

Known limitation: GCS cannot send `Cross-Origin-Resource-Policy` headers, so a
page under `COEP: require-corp` must load the renders with a `crossorigin`
attribute (or through its own proxy); plain same-tab fetches and `<img>` tags
are unaffected.

### Bucket public-access policy

Objects are publicly fetchable by URL, but the bucket is NOT publicly listable:
`allUsers` holds `roles/storage.legacyObjectReader` (grants `storage.objects.get`
only). It previously held `roles/storage.objectViewer`, whose bundled
`storage.objects.list` let anyone enumerate the whole bucket — including the
`staging/` prefix, where unreviewed pre-merge renders sit indistinguishable
from promoted ones (AI-access audit 2026-08-19; changed 2026-08-19). Like the
CORS policy above, this is bucket metadata that does not deploy with the repo —
re-apply after a bucket rebuild. Both commands are needed: adding the get-only
role does not remove public listability if an `objectViewer` binding exists
(the removal is a no-op when the binding is already absent):

```bash
gcloud storage buckets add-iam-policy-binding gs://anyplot-images \
  --member=allUsers --role=roles/storage.legacyObjectReader
gcloud storage buckets remove-iam-policy-binding gs://anyplot-images \
  --member=allUsers --role=roles/storage.objectViewer
```

Never grant `allUsers` a role that includes `storage.objects.list`. To verify:
an object URL must return 200 anonymously, while
`https://storage.googleapis.com/storage/v1/b/anyplot-images/o` must return 401.

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy (async), PostgreSQL, Python 3.14+
- **Frontend**: React 19, Vite 8, TypeScript 6, MUI 9
- **Plotting (Python)**: matplotlib, seaborn, plotly, bokeh, altair, plotnine, pygal, lets-plot
- **Plotting (R)**: ggplot2 · **Plotting (Julia)**: Makie.jl
- **Plotting (JavaScript)**: Chart.js, D3.js, ECharts, Highcharts, MUI X Charts (React)
- **Package Manager**: uv (fast Python installer)
- **Infrastructure**: Google Cloud Run, Cloud SQL, Cloud Storage
- **Automation**: GitHub Actions
- **AI**: Claude (code generation + quality review)

## Code Standards

### Python Style (API, Core, Tests)

- **Linter/Formatter**: Ruff (enforces PEP 8)
- **Line Length**: 120 characters
- **Type Hints**: Required for all functions
- **Docstrings**: Google style for all public functions
- **Import Order**: Standard library -> Third-party -> Local

**Note:** Plot implementations in `plots/` follow a simpler KISS style - see "Implementation Guidelines" below.

Example (for API/core code):
```python
def get_spec_by_id(spec_id: str, db: Session) -> Spec:
    """
    Retrieve a spec by its ID.

    Args:
        spec_id: The unique spec identifier
        db: Database session

    Returns:
        Spec object if found

    Raises:
        NotFoundError: If spec doesn't exist
    """
    pass
```

### Testing Standards

- **Coverage Target**: 90%+ on tested modules (see `codecov.yml` and `pyproject.toml [tool.coverage]`)
- **Test Structure**: Mirror source structure
- **Naming**: `test_{what_it_does}`
- **Fixtures**: Use pytest fixtures in `tests/conftest.py`

### File Naming Conventions

**Spec IDs**: `{type}-{variant}-{modifier}` (e.g., `scatter-basic`, `heatmap-correlation`)
- No numbers needed - descriptive names scale better
- See "Spec ID Naming Convention" section above for details

**Implementation Files** (in `plots/{spec-id}/implementations/`):
- `{library}.py`: One file per library (e.g., `matplotlib.py`, `seaborn.py`)

## Database

**Connection**: PostgreSQL via SQLAlchemy async + asyncpg

**Connection Modes** (priority order):
1. `DATABASE_URL` - Direct connection (local development via public IP)
2. `INSTANCE_CONNECTION_NAME` - Cloud SQL Connector (Cloud Run, uses IAM auth)

**Local Development**:
```bash
# Copy environment template
cp .env.example .env

# Edit .env with your DATABASE_URL
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/anyplot

# Test connection
uv run python -c "from core.database import is_db_configured; print(is_db_configured())"
```

**What's Stored** (synced from `plots/{specification-id}/`):
- Spec content (full markdown from specification.md)
- Spec metadata (title, description, tags, structured_tags from specification.yaml)
- Implementation code (full Python source)
- Implementation metadata (library, variant, quality score, impl_tags, generation info from metadata/*.yaml)
- GCS URLs for preview images

**What's in Repository** (source of truth):
- Everything in `plots/{specification-id}/`:
  - `specification.md` - specification description
  - `specification.yaml` - spec-level metadata (tags, created, issue, etc.)
  - `metadata/{language}/{library}.yaml` - per-library metadata (quality score, review feedback)
  - `implementations/{language}/{library}{ext}` - library implementations

**What's NOT Stored in DB**:
- Preview images (in GCS)

**Migrations**: Managed with Alembic
```bash
# Create migration
uv run alembic revision --autogenerate -m "description"

# Apply migrations
uv run alembic upgrade head

# Check current revision
uv run alembic current
```

A new revision is verified before merge by the CI job `Verify Migrations` (`.github/workflows/ci-migrations.yml`) on a throwaway PostgreSQL 18, and locally with `/verify-migrations`; production gets it only through `sync-postgres.yml` after the merge (`docs/reference/database.md`, "Database migrations").

## Prompts System

The `prompts/` directory contains AI agent prompts for code generation, quality evaluation, and tagging.

### Prompt Files

| File | Purpose |
|------|---------|
| `plot-generator.md` | Base rules for all plot implementations |
| `adaptable-code.md` | The Data block convention: one replaceable block ending in `df`, columns named once, plot code derived from `df` |
| `default-style-guide.md` | Default visual style rules (colors, typography, layout) |
| `library/*.md` | Library-specific rules (15 files, one per library) |
| `quality-criteria.md` | Definition of code/visual quality |
| `quality-evaluator.md` | AI quality evaluation prompt |
| `spec-id-generator.md` | Assigns unique spec IDs |
| `spec-tags-generator.md` | AI rules for spec-level tag assignment |
| `impl-tags-generator.md` | AI rules for impl-level tag assignment |
| `templates/*.{md,yaml}` | Spec + metadata starter templates |
| `workflow-prompts/*.md` | Per-workflow prompts (impl-generate, impl-repair, impl-review, report-validate) — see `prompts/workflow-prompts/README.md` |

### Using Prompts

```bash
# View a prompt
cat prompts/plot-generator.md
cat prompts/library/matplotlib.md

# Edit a prompt
vim prompts/quality-criteria.md
git commit -m "prompts: improve quality criteria"
```

**No folder versioning** - Git history tracks all changes. View old versions with `git log -p prompts/*.md`.

### Workflow Integration

Workflows reference prompts instead of embedding long instructions:

```yaml
# Example usage in workflow
prompt: |
  $(cat prompts/plot-generator.md)
  $(cat prompts/library/matplotlib.md)

  ## Spec
  $(cat plots/scatter-basic/specification.md)
```

## Implementation Guidelines

### Plot Code Style (KISS)

Plot implementations should be **simple, readable scripts** - like matplotlib gallery examples:

```python
"""
scatter-basic: Basic Scatter Plot
Library: matplotlib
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

ax.set_xlabel('X Value')
ax.set_ylabel('Y Value')
ax.set_title('Basic Scatter Plot')
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(f'plot-{THEME}.png', dpi=300, bbox_inches='tight')  # THEME = os.getenv('ANYPLOT_THEME', 'light')
```

**Rules:**
- No `main()`, no class, no function that wraps the plot or the save, no function inside a function; a short helper above its first use is fine (CQ-01 in `prompts/quality-criteria.md`)
- No `if __name__ == '__main__':`
- No type hints or docstrings (in plot code)
- Only imports -> data -> plot -> save

### Anti-Patterns to Avoid

- No `preview.png` files in repository (use GCS)
- No `quality_report.json` files (use GitHub Issues)
- No hardcoded API keys (use environment variables)
- No version-specific implementation files: one file per library (`implementations/python/{library}.py`) that runs on the project's Python (3.14)

## GitHub Actions Workflows

Located in `.github/workflows/`:

### Specification Workflows (`spec-*.yml`)

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| **spec-create.yml** | `spec-request` label | Creates new specification (branch -> PR -> approval -> merge) |

### Implementation Workflows (`impl-*.yml`)

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| **impl-generate.yml** | `generate:{library}` label OR workflow_dispatch | Generates single library implementation |
| **impl-review.yml** | Called by impl-generate | AI quality review, adds `quality:XX` and `ai-approved`/`ai-rejected`; on a regeneration (implementation already on `origin/main`) the regen gate decides instead: `regen:improved` + `ai-approved` or `regen:kept` (PR closed, never `ai-rejected`; the re-score of the live implementation goes to a `review-writeback` metadata PR) — see `docs/workflows/overview.md#regen-gate-regenerations` |
| **impl-review-retry.yml** | PR labeled `ai-review-failed` | Re-dispatches impl-review exactly once after a failed/timed-out review |
| **impl-repair.yml** | Called by impl-review (on rejection) | Fixes rejected implementation (max 4 attempts) |
| **impl-merge.yml** | `ai-approved` label OR workflow_dispatch | Merges approved PR, creates metadata/{language}/{library}.yaml; its `writeback` job (workflow_dispatch only) merges a kept regeneration's `review-writeback` PR after `regen_writeback.py` `check-pr`, `verify-diff`, and `check-fresh` |
| **bulk-generate.yml** | workflow_dispatch only | Sequential paced dispatch of impl-generate per (spec, library) pair (default 180 s between dispatches for model `auto`/`opus`, 120 s for `sonnet`/`haiku`) |
| **review-retest.yml** | workflow_dispatch only | Measurement, not pipeline: re-runs the AI quality review on the frozen retest set for one `rules_ref` and reports spread, flips, and gate order bias against a baseline arm; read-only, writes only its own artifacts — see `docs/workflows/review-retest.md` |

### Report Workflows (`report-*.yml`)

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| **report-validate.yml** | `report-pending` label | Validates and structures user-submitted issue reports |

### Workflow Data Flow

**Flow A: New Specification (with approval gate)**

```
Issue + spec-request label
    |
    v
spec-create.yml
    |-- Creates branch: specification/{specification-id}
    |-- Creates: plots/{specification-id}/specification.md
    |-- Creates: plots/{specification-id}/specification.yaml
    |-- Validates: checks for duplicates (closes issue if duplicate detected)
    |-- Claude opens PR as claude[bot]: specification/{specification-id} -> main
    +-- Posts: spec analysis comment (waits for approval)
    |
    v (repository owner adds `approved` label)
    |
spec-create.yml (merge job)
    |-- Verifies PR (fail closed): Claude app author, head/base branch,
    |   issue reference, diff limited to the spec files
    |-- Enables auto-merge (GITHUB_TOKEN, no --admin); waits <= 15 min for MERGED
    |-- Dispatches sync-postgres.yml (updates database)
    +-- Adds `spec-ready` label
```

The spec PR comes from the Claude GitHub App token that claude-code-action
mints for the Claude step, not from `GITHUB_TOKEN`: since GitHub's 2026-06-11
change, runs on a PR that `GITHUB_TOKEN` opens or updates wait at
`action_required` for a human, so the required checks never ran and the merge
was refused (#11847). A merge made with `GITHUB_TOKEN` triggers no `push`
workflows, which is why the merge job dispatches `sync-postgres.yml` itself.
The file allowlist lives in `automation/scripts/spec_pr_guard.py`.

**Flow B: Generate Implementation**

```
Issue + generate:matplotlib label  OR  workflow_dispatch
    |
    v
impl-generate.yml
    |-- Creates branch: implementation/{specification-id}/{library}
    |-- Generates implementation code
    |-- Tests with MPLBACKEND=Agg
    |-- Verifies implementation exists before committing metadata
    |-- Fails if the commit changes a dependency file (uv.lock, package-lock.json, Manifest.toml, ...)
    |-- Uploads preview to GCS staging
    |-- Creates PR: implementation/{specification-id}/{library} -> main
    +-- Triggers impl-review.yml
        |
        v
impl-review.yml
    |-- AI evaluates code + image
    |-- Posts review comment with score
    |-- Adds labels: quality:XX, ai-approved OR ai-rejected
    |
    |-- If APPROVED -> triggers impl-merge.yml
    |       |-- Validates PR completeness (blocks merge if implementation file missing or a dependency file changed)
    |       |-- Squash-merges PR to main
    |       |-- Creates metadata/{language}/{library}.yaml
    |       |-- Promotes GCS: staging -> production
    |       |-- sync-postgres.yml triggers (updates database)
    |       +-- Updates issue: impl:{library}:done
    |
    +-- If REJECTED -> triggers impl-repair.yml (max 4 attempts)
            |-- Reads AI feedback
            |-- Fixes implementation
            +-- Re-triggers impl-review.yml
```

The implementation PR comes from `GITHUB_TOKEN`, so its CI runs would wait at
`action_required` like the spec PR's did; it changes only
`plots/*/implementations/**` and `plots/*/metadata/**`, which the five CI
workflows ignore on `pull_request` (#12499), so it starts no CI run. The AI review
is its gate, and impl-merge merges it with `--admin` past the ruleset's required
checks.

**Flow C: Report Issue**

```
User submits report issue (from anyplot.ai or GitHub)
    |
    v (report-pending label auto-added)
    |
report-validate.yml
    |-- Validates spec/impl exists
    |-- Reads specification and metadata
    |-- AI analyzes the issue
    |-- Posts structured analysis comment
    |-- Updates title: [{spec-id}] {brief description}
    +-- Updates labels: report-validated + category:* + report:spec/impl
    |
    v
Issue ready for maintainer review
    |
    v (maintainer adds `approved` label)
    |
(Fix workflow - future implementation)
```

### Supporting Workflows

| Workflow | Purpose |
|----------|---------|
| **ci-lint.yml** | Ruff linting on PR |
| **ci-tests.yml** | Unit and integration tests on PR (also into `feature/**`), on four pytest-xdist workers (`-n 4 --dist worksteal`) with coverage, in "Run Tests", with the renderer image's eight `lib-*` extras and `ANYPLOT_REQUIRE_LIBRARIES=1` (a library that does not import fails its tests, `tests/libraries.py`); "Run E2E Tests" afterwards, for every author, against a throwaway PostgreSQL 18 service container; no job has a GCP login or a database secret; plus the characteristic-section lint on every run (contract over every spec, blocking; style of changed specs, warnings) |
| **ci-image.yml** | Builds `api/Dockerfile` and smoke-tests the container on PR (health, reported version vs `pyproject.toml`, the runtime stage's COPY payload, non-root uid) plus hadolint on both Dockerfiles; skips when only `plots/**` or frontend sources changed. Two more jobs build the agent network's images: `agents/renderer/Dockerfile` (a seaborn render through the harness), on the toolchain image of `agents/renderer/toolchain.Dockerfile`, which it pulls from Artifact Registry through Workload Identity Federation or builds itself when its input hash is new, and `agents/Dockerfile` (`/v1/status` reports its configured model and libraries, the production default refuses an anonymous caller, the prompts and fonts are in the image) |
| **ci-migrations.yml** | `Verify Migrations` on PR: one head, `alembic upgrade head`, `alembic check`, CHECK-constraint parity, and a downgrade to the base commit's head and back, on a throwaway PostgreSQL 18 service container; runs the checks only when `alembic/`, `alembic.ini`, `core/database/`, `pyproject.toml` or `uv.lock` changed |
| **sync-postgres.yml** | Syncs plots/ to database on push to main, after `alembic upgrade head` against Cloud SQL |
| **sync-labels.yml** | Auto-syncs labels after manual PR merges (spec-ready, impl:*:done) |
| **notify-deployment.yml** | Deployment notifications |
| **deploy-watch.yml** | After every push to main that deploys something, and daily: waits for the Cloud Build checks of the four services (`tools/deploywatch`) and opens/comments the fixed-title issue "A deploy to production failed", assigned to the owner (closed again by the first run that finds all four deployed) |
| **util-claude.yml** | Claude utility workflow |
| **daily-regen.yml** | Scheduled: picks the oldest specs, runs spec polish + cross-library similarity audit, then dispatches bulk-generate. With the repository variable `REGEN_PAIRS_PER_DAY` (or the manual `pairs` input) it picks the N oldest (spec, library) pairs instead (`automation/scripts/regen_pick_pairs.py`), skipping pairs merged or really attempted within the attempt window (30 days by default; a pair kept on a regression or a technical failure then returns at its age from before the keep, once per streak), skips the polish and dispatches each pair straight to impl-generate; see `docs/workflows/overview.md#daily-regeneration-modes` |
| **watchdog-stuck-jobs.yml** | Periodic safety net: detects and unsticks stalled impl-pipeline PRs |
| **bot-serving-check.yml** | Daily synthetic monitor for the nginx bot -> seo-proxy path; routes and titles derived from `api/routers/seo.py` and the spec files, and a failure opens/comments the fixed-title issue "Bot serving check is red" (closed again by the next green run) |
| **render-match-check.yml** | Weekly: compares the code hash on the live pictures with the implementation on `main` (`automation/scripts/render_match.py`); a picture that is of other code, older than its pair's last merge, missing or unreadable opens/comments the fixed-title issue "Live pictures do not match their code" (closed again by the next clean run) |

### Decoupled Architecture

The new architecture separates specification and implementation processes:

**Benefits:**
- **No single point of failure** - Each library runs independently
- **Specifications can land in main without implementations**
- **Partial implementations OK** - 9/15 done = fine
- **No merge conflicts** - Per-library metadata files
- **Flexible triggers** - Labels for single, dispatch for bulk
- **PostgreSQL synced on every merge to main**
- **Labels auto-synced** - Manual PR merges automatically update issue labels

**Branch naming:**
- `specification/{specification-id}` - New specification PRs
- `implementation/{specification-id}/{library}` - Library implementation PRs

**Concurrency:**
- `bulk-generate.yml` dispatches impl-generate runs sequentially with a configurable pause between dispatches (default 180 s for model `auto`/`opus`, 120 s for `sonnet`/`haiku`; a pinned run still reviews on Opus, so pass `pace_seconds` for a large one) to stay under the Claude concurrency budget
- Spec merge operations are serialized (one at a time) to prevent race conditions

**Models:**
- **Generation model.** `impl-generate.yml` routes each (spec, library) pair: Opus for its first implementation (no implementation file on `origin/main` yet), Sonnet for a regeneration, Opus again for a forced regeneration (`regen_gate=false`). The resolved model is threaded into that PR's repairs and recorded in the PR body (`**Model:** opus`). When a rescue (impl-review-retry, the watchdog, a manual rerun) dispatches `impl-review.yml` or `impl-repair.yml` without a model, they read that line back, so an explicit pin survives; only a PR without it is routed. `impl-review.yml` resolves this value only to forward it to repair. If `origin/main` is unavailable, impl-generate fails instead of guessing, while review and repair warn and assume a first run (Opus).
- The `model` input (default `auto`) on `impl-generate.yml`, `bulk-generate.yml`, `daily-regen.yml`, `impl-review.yml` and `impl-repair.yml` overrides the generation routing when set to `haiku`, `sonnet` or `opus`; label-triggered runs always route. A pin covers generation and repair, never the review.
- **Adopt mode.** The `source_ref` input (default empty) on `impl-generate.yml` and `bulk-generate.yml` takes each implementation file from that branch, tag or SHA instead of running Claude, for code written outside the pipeline (a `gemini/*` branch). The run renders the file with the generator's commands, checks the canvas with `core.canvas`, and is always a forced regeneration (`regen:forced`); the routed model only runs repair, and the PR body adds a `**Generation:** adopted from …` line above `**Model:**`. The optional `source_model` input (a model name such as `gemini-4-argon`, only with `source_ref`) names the model that wrote the code and goes on that line. The metadata records `generated_by: {source_model}`, or `generated_by: adopted:{source_ref}` without one, followed by `adopted_from: {source_ref} ({sha})` for every adopted file. Both workflows reject a malformed `source_ref` or `source_model` without echoing it. Retries keep both inputs; the watchdog forwards neither. Python and JavaScript only. A missing file or a failed render is never retried and never counts toward the 3-attempt cap. See `docs/workflows/overview.md#adopt-implementations-from-a-branch`.
- **Review model.** Every quality review runs on Opus, whatever model generated the implementation: first implementations, reviews after a repair, and the regen gate's session (the predecessor's re-score and the new render's review). Only `impl-review.yml` chooses it; its `review_model` input (default `opus`) pins another model for one manual review and that run's own auto-retry, and no other workflow forwards one. The retest harness's `models=production` runs every cell on Opus to match (`review_retest.PRODUCTION_MODELS`, kept equal by `tests/unit/workflows/test_model_routing.py`).
- Fixed models: `spec-create.yml` runs on Opus; the spec polish and cross-library similarity audit in `daily-regen.yml` run on Sonnet. See `docs/workflows/overview.md#pipeline-models`.
- **Credentials.** The repository variable `CLAUDE_AUTH` chooses what every Claude step runs on: unset or `subscription` = the `CLAUDE_CODE_OAUTH_TOKEN` secret (the owner's subscription), `subscription-2` = the `CLAUDE_CODE_OAUTH_TOKEN_2` secret (a second subscription of the owner, never the first one's token in its place), `oidc` = workload identity federation with the `CLAUDE_WIF_*` variables (API credits of the `ci-regen` workspace; accepts only runs on `main`, so pull-request events, other refs and jobs without `id-token`, such as review-retest, run on the subscription with a logged notice), `api` = the `ANTHROPIC_API_KEY` secret (API credits, the fallback). The step "Resolve Claude credentials" (id `claude_auth`) at the start of every Claude job stops on any other value or a missing credential, never falling back to the subscription silently, and every Claude step reads its outputs, so each passes exactly one credential. After each Claude step, "Claude session summary" (id `<step id>_cost`) records `total_cost_usd`, the model and the mode, and flags when Claude stopped the session (outputs `stopped`, `stop_reason`): a spend or usage limit in any mode, or refused credentials with `api`/`oidc`. The retry is skipped; impl-generate parks the pair, impl-review and impl-repair pause the PR (`ai-review-paused`, `ai-repair-paused`, skipped by the watchdog, resumed first by daily-regen's pair mode), all without a retry, a counted attempt or `impl:<lib>:failed`. A new Claude step copies all three patterns, which `tests/unit/workflows/test_claude_auth.py` enforces. See `docs/workflows/overview.md#claude-credentials`.

## GitHub Issue Labels

The project uses a structured labeling system. The workflows in `.github/workflows/`
set and read the labels themselves; there is no helper script for them. List the
repository's labels with `gh label list --limit 300`.

### Specification Labels

- **`spec-request`** - New specification request
- **`spec-ready`** - Specification merged to main, ready for implementations

### Implementation Labels (on specification issue)

- **`generate:{library}`** - Trigger single library generation (e.g., `generate:matplotlib`)
- **`generate:all`** - Trigger all 15 libraries via bulk-generate
- **`impl:{library}:pending`** - Generation in progress
- **`impl:{library}:done`** - Implementation merged to main
- **`impl:{library}:failed`** - Set by impl-generate after three failed generation attempts for the pair within a 12-hour window, or by impl-review when the PR still scores below 50 after four repair attempts; infrastructure failures (provider incident, cloud auth, GitHub API) are retried on their own cap of 5 and never set it

### PR Labels (set by workflows)

- **`ai-attempt-1`** … **`ai-attempt-4`** - Repair attempt counter
- **`ai-review-failed`** - AI review action failed or timed out
- **`not-feasible`** - Library cannot implement this specification (NOT_FEASIBLE verdict)

### Approval Labels (Human vs AI distinction)

| Label | Meaning | Set by |
|-------|---------|--------|
| `approved` | Human approved specification for merge | Maintainer manually |
| `ai-approved` | AI quality check passed (based on cascading thresholds) | Workflow automatically |
| `rejected` | Human rejected | Maintainer manually |
| `ai-rejected` | AI quality check failed (below current threshold), triggers repair loop | Workflow automatically |
| `quality-poor` | Score < 50, needs fundamental fixes | Workflow automatically |

**Quality Workflow (Cascading Thresholds):**
- **Review 1 (Initial)**: >= 90 -> ai-approved, merged immediately
- **Review 2 (Repair 1)**: >= 80 -> ai-approved, merged immediately
- **Review 3 (Repair 2)**: >= 70 -> ai-approved, merged immediately
- **Review 4 (Repair 3)**: >= 60 -> ai-approved, merged immediately
- **Review 5 (Repair 4)**: >= 50 -> ai-approved, merged immediately
- **Failure**: < 50 after 4 repairs -> close PR and regenerate
- **Nothing to repair**: a review below its threshold with a score >= 80, no defect line and every technical criterion (VQ, SC, DQ, CQ) at its maximum -> ai-approved as it stands
- **During a review** the stored score and review are out of the working tree (the header reads `Quality: pending`, the metadata file is moved aside); the branch history and the pull request still hold them (see `docs/workflows/overview.md`, "Quality workflow")
- **Regenerations** skip the cascade: one review, and the regen gate (`automation/scripts/regen_gate.py`) replaces the live implementation only when nothing regressed, the new score is at most a point below the predecessor re-scored in the same review, and a visible improvement fixes a defect (or the regeneration fixes a code defect the previous review named). A Python conversion to the adaptable-code convention passes on an unchanged render instead. The full conditions are in `docs/workflows/overview.md`, "Regen gate (regenerations)". `regen_gate=false` on `impl-generate.yml` / `bulk-generate.yml` forces the old path (`regen:forced`), and so does adopt mode (`source_ref`).

### Quality Score Labels

Quality scores are added as labels in format `quality:XX` (e.g., `quality:92`, `quality:85`).

These are set automatically by `impl-review.yml` after AI evaluation and used by `impl-merge.yml` to create metadata/{language}/{library}.yaml.

### Development Labels

- **`bug`** - Something isn't working
- **`infrastructure`** - Workflow, backend, or frontend issues
- **`documentation`** - Documentation improvements
- **`enhancement`** - New feature or improvement

### Report Labels

| Label | Purpose |
|-------|---------|
| `report:spec` | Issue with the specification (affects all libraries) |
| `report:impl` | Issue with a specific implementation |
| `report:impl:{library}` | Specific library affected (e.g., `report:impl:matplotlib`) |
| `category:visual` | Design/visual issues |
| `category:data` | Data quality issues |
| `category:functional` | Non-functional elements |
| `category:other` | Other issues |
| `report-pending` | Report submitted, awaiting AI validation |
| `report-validated` | AI validated, ready for maintainer review |

### New Specification Workflow

1. User creates issue with descriptive title (e.g., "3D scatter plot with rotation animation")
2. Add `spec-request` label
3. **`spec-create.yml` automatically runs:**
   - Analyzes the request, assigns spec ID (e.g., `scatter-3d-animated`)
   - Creates branch: `specification/{specification-id}`
   - Generates: `plots/{specification-id}/specification.md` + `specification.yaml`
   - Claude opens the PR `specification/{specification-id}` -> `main` as `claude[bot]`, so CI runs without a manual approval
   - Posts comment with spec analysis (waits for approval)
4. Repository owner reviews spec and adds `approved` label (only the owner's label triggers the merge)
5. **`spec-create.yml` merge job triggers:**
   - Verifies the PR (Claude app author, branch, issue reference, only spec files changed); refuses with an issue comment otherwise
   - Enables auto-merge; GitHub squash-merges once the required checks pass
   - Dispatches `sync-postgres.yml` once the merge has landed
   - Adds `spec-ready` label

**Specification is now in main, ready for implementations.**

### Generate Implementations

**Option A: Single library (label trigger)**
1. Add `generate:matplotlib` label to specification issue
2. `impl-generate.yml` triggers for that library

**Option B: Single library (manual dispatch)**
1. Go to Actions -> impl-generate.yml -> Run workflow
2. Enter specification_id and library

**Option C: Bulk (all libraries for one spec)**
1. Go to Actions -> bulk-generate.yml -> Run workflow
2. Enter specification_id, library=all

**Option D: Bulk (one library across all specs)**
1. Go to Actions -> bulk-generate.yml -> Run workflow
2. Enter specification_id=all, library=matplotlib

### Issue Lifecycle

```
[open] spec-request -> approved -> spec-ready [implementations can start]
```

### Implementation PR Lifecycle

```
[open] -> impl-review
       -> ai-approved -> impl-merge -> impl:{library}:done
       -> ai-rejected -> impl-repair (x4) -> ai-attempt-1/2/3/4
                                          -> PR closed (after 4 failed repairs; manual regen via generate:{library})
       -> regeneration (impl on main) -> regen gate, one review, no repair
                                          -> regen:improved + ai-approved -> impl-merge
                                          -> regen:kept -> PR closed, live implementation stays
                                                       -> review-writeback PR (stored review <- re-score) -> impl-merge (writeback job)
```

**Test Issues:** When creating issues for testing workflows, add the `test` label to exclude them from production searches.

## Environment Variables

Required in `.env` for local development:
```bash
# Database (Cloud SQL via public IP for local dev)
DATABASE_URL=postgresql+asyncpg://user:password@CLOUD_SQL_IP:5432/anyplot

# Google Cloud
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json

# Environment
ENVIRONMENT=development
```

**Production** (Cloud Run): Secrets are injected via Secret Manager and environment variables set in `cloudbuild.yaml`.

See `.env.example` for full list with comments.

## Common Development Tasks

### Adding a New Plot Type

1. Create GitHub Issue with descriptive title (e.g., "Grouped bar chart with error bars")
2. Add label `spec-request`
3. `spec-create.yml` automatically:
   - Assigns spec ID (e.g., `bar-grouped-errorbars`)
   - Creates specification PR
4. Maintainer reviews spec and adds `approved` label
5. Specification merges to main
6. Add `generate:{library}` labels to trigger implementations
   - Or use `bulk-generate.yml` for all libraries at once
7. Each library PR goes through AI quality review
8. Approved implementations merge independently

### Updating an Existing Implementation

1. Use `impl-generate.yml` via workflow_dispatch
2. Enter specification_id and library to regenerate
3. New implementation PR goes through AI quality review
4. Approved changes merge to main

### Testing Plot Generation Locally

```bash
# Run implementation file directly
python plots/scatter-basic/implementations/python/matplotlib.py
```

## Cloud Deployment

The project runs on **Google Cloud Platform**:

| Service | Component | Purpose |
|---------|-----------|---------|
| **Cloud Run** | `anyplot-api` | FastAPI API (serverless, one instance: `api/cloudbuild.yaml`) |
| **Cloud Run** | `anyplot-app` | React SPA served via nginx |
| **Cloud SQL** | PostgreSQL | Database (connected via Unix socket) |
| **Cloud Storage** | `anyplot-images` | Preview images (GCS bucket) |
| **Secret Manager** | `DATABASE_URL` | Secure credential storage |
| **Cloud Build** | Triggers | Auto-deploy on push to main |

### Automatic Deployment

Push to `main` branch triggers Cloud Build:
- Changes in `api/`, `core/`, `pyproject.toml` -> Backend redeploy (`deploy-api`)
- Changes in `app/` -> Frontend redeploy (`deploy-app`)

The agent network's two services have their own configs, `agents/cloudbuild.yaml` (`anyplot-agents`) and `agents/renderer/cloudbuild.yaml` (`anyplot-renderer`). Their triggers, `deploy-agents` and `deploy-renderer`, exist since 2026-10-11 and run as the Compute Engine default service account. The header of `agents/cloudbuild.yaml` lists the agents service's bootstrap commands; the renderer's bootstrap is owner task 14 in `docs/concepts/agent-network.md`.

Roughly five minutes from merge to live, per build.

#### Checking whether something actually deployed

The triggers are **regional, in `europe-west4`**, and regional builds do not
appear in the global build list. Always pass both `--region` and `--project`:

```bash
gcloud builds list --region=europe-west4 --project=anyplot --limit=10 \
  --format="table(id.slice(0,8),status,createTime.date('%H:%M'),substitutions.TRIGGER_NAME,substitutions.SHORT_SHA)"
gcloud builds describe <build-id> --region=europe-west4 --project=anyplot
```

Omitting `--region` returns a handful of builds from early 2026 and nothing
since — which reads as "nothing has deployed for months" and is simply the
wrong list. That mistake has been made and had to be corrected by the repo
owner.

Omitting `--project` fails more quietly. A gcloud install whose default project
is another one of the owner's projects returns *that* project's builds, and
because those triggers carry the same names in the same region, the output looks
entirely credible — a plausible list of `deploy-api` and `deploy-app` runs that
simply stop a few days ago. There is no error to notice. Confirm the context
before drawing a conclusion from it:

```bash
gcloud config get-value project    # must print: anyplot
```

`.github/workflows/notify-deployment.yml` only **records** a GitHub deployment;
it does not deploy anything. A green run there says nothing about whether the
code is live. `uv run --no-project python -m tools.deploywatch` does say it, also
where there is no `gcloud`: it reads the Cloud Build checks of the newest commit
that touches each service.

The most trustworthy check is neither of the above: probe production and
compare against the expected behaviour, which is the only method that survives
a build succeeding while shipping the wrong thing.

```bash
curl -A "Mozilla/5.0 (compatible; Googlebot/2.1)" -sSI https://anyplot.ai/box-basic/ | head -3
curl -s https://anyplot.ai/robots.txt | head -5
```

This matters most for `app/nginx.conf`: nginx behaviour has no local
verification loop in this repo, so production is the first place a change is
observable at all.

#### Change a trigger's included files

The triggers are second-generation triggers on the `anyplot-github` repository
connection. `gcloud builds triggers update github <name> --included-files=…`
fails on them with `INVALID_ARGUMENT: Request contains an invalid argument`,
with or without `--repository` and `--branch-pattern` (2026-10-29,
`deploy-renderer`). Export the trigger, edit the file, and import it instead.
A trigger edit is a Cloud Build config change, so name the trigger and the
paths to the owner and get a yes before step 4 (`CLAUDE.md`, external-system
writes).

1. Export the trigger into a scratch directory, not the repository:

   ```bash
   gcloud builds triggers describe <name> --region=europe-west4 --project=anyplot --format=yaml > before.yaml
   ```

2. Copy `before.yaml` to `after.yaml` and add or remove paths under
   `includedFiles`. Leave every other key as exported.
3. Check that `diff before.yaml after.yaml` shows only the `includedFiles`
   lines you meant.
4. Import the edited config. It keeps the trigger's `id`, so it updates the
   trigger in place:

   ```bash
   gcloud builds triggers import --source=after.yaml --region=europe-west4 --project=anyplot
   ```

5. Read the trigger back and compare:

   ```bash
   gcloud builds triggers describe <name> --region=europe-west4 --project=anyplot --format=yaml > verify.yaml
   diff after.yaml verify.yaml && echo "trigger matches the edited config"
   ```

This route updated `deploy-renderer` at the first attempt on 2026-10-29
(`Project.toml`, `Manifest.toml`) and on 2026-10-30
(`agents/anyplot/render/convert.py`, `package.json`, `package-lock.json`,
`automation/js-render/**`).

### Manual Deployment

```bash
# Backend
gcloud builds submit --config=api/cloudbuild.yaml --region=europe-west4 --project=YOUR_PROJECT_ID

# Frontend
gcloud builds submit --config=app/cloudbuild.yaml --region=europe-west4 --project=YOUR_PROJECT_ID
```

### Configuration Files

- **`api/cloudbuild.yaml`**: Backend build + deploy (includes Cloud SQL connection)
- **`api/Dockerfile`**: Python 3.14 + uv + FastAPI
- **`app/cloudbuild.yaml`**: Frontend build + deploy
- **`app/Dockerfile`**: Multi-stage build (Node -> nginx)

Both cloudbuild files deploy through a **candidate revision**: a `wait-turn` step, then
`gcloud run deploy --no-traffic --tag=candidate --revision-suffix=b$BUILD_ID`, a smoke
step against the candidate's tag URL, then `gcloud run services update-traffic
--to-revisions=…=100`. `agents/cloudbuild.yaml` and `agents/renderer/cloudbuild.yaml`
follow the same shape. A revision that fails its smoke therefore never takes **live
traffic** — the only requests it ever answers are the smoke's own, sent deliberately to
its tag URL. The app's smoke covers both halves of the crawler split (browser UA -> SPA
shell, Googlebot -> prerendered page via `@seo_proxy`) plus the `location =` bypasses for
`robots.txt` and `llms.txt`; the API's covers `/health`, the public read paths and the
fail-closed admin gate.

- **One deploy per service at a time.** `candidate` is one tag per service, so two
  builds of the same service in flight fight over it: the later deploy moves the tag to
  its own revision, and the other build's smoke refuses to promote. When the loser was
  the newer commit, production stayed on the older one until someone reran the trigger
  (`deploy-app` on 2026-10-16 and 2026-10-21, `deploy-api` and `deploy-agents` on
  2026-10-12). The `wait-turn` step (`scripts/cloudbuild-wait-turn.sh`) holds each build,
  after its image push, until no older build with the same `_SERVICE_NAME` is queued or
  running, so the deploys of one service run in the order their builds were created and
  the newest commit deploys last. The image builds still run in parallel. A
  hand-submitted build without `--region` runs in `global`, outside the queue, so its
  `wait-turn` step fails and asks for `--region=europe-west4`.
- **`:latest`.** Both pipelines push it only after the promotion, so the tag cannot name
  an image that was never rolled out. Neither pipeline *reads* `:latest` — both deploy
  `:$BUILD_ID` — so the tag is a convenience for humans.
- **The candidate-tag recheck.** Both smokes assert before and after their probes that
  `candidate` still names this build's revision and refuse to promote otherwise; a
  competing build only ever tags its own revision and never ours back, so matching at
  both ends means the tag was never re-assigned during the smoke. Since `wait-turn`, this
  only catches a build the queue cannot see.

Both checks read `status.traffic`, which is the **control-plane tag assignment** and not
proof of which revision answered a given request: because `candidate` is reused across
builds, a probe issued while a re-assignment is still propagating can reach the previous
revision. Closing that gap needs either a build-unique tag (tag URLs then accumulate on
the service without bound) or a build id the served response itself carries. Neither is in
place, and the residual is narrow: it needs the previous candidate to pass every probe as
well, so the worst case is promoting a revision that was believed smoked, not shipping a
page known to be broken.

### Rollback

Every deploy names its revision deterministically (`--revision-suffix=b$BUILD_ID`) and
promotes it explicitly, so earlier revisions are still there, still healthy, and one
command away. Rolling back needs no rebuild and takes under a minute:

1. List the recent revisions with their creation times:

   ```bash
   gcloud run revisions list --service anyplot-app --region europe-west4 \
     --format='table(name, creationTimestamp, status.conditions[0].status)' --limit 10
   ```

2. Send all traffic to the revision you want back:

   ```bash
   gcloud run services update-traffic anyplot-app --region europe-west4 \
     --to-revisions=<chosen-revision>=100
   ```

Same shape for `anyplot-api`. This is the lever for anything that ships inside the image
and only reveals itself in production.

**Pick the target by what it contains, not by its position.** "The previous revision" is
the right answer only while the change you are undoing is the most recent deploy; one more
deploy later, the previous revision carries it too. The creation timestamps in step 1 are
there for that — find the last revision created before the change landed. The current
example is the CSP nonce path in `app/security-headers.conf`: if Cloudflare ever stops
stamping its edge-injected script with the nonce it reads from our response header, any
revision from before that PR still serves the `'unsafe-inline'` policy byte for byte.
Once no such revision is left, the lever is a revert PR through the normal pipeline
instead — slower, but by then the question has long been answered live.

One thing is deliberately not built for that case: a Cloud Run environment variable that flips the
policy inside a running revision. nginx cannot read the process environment from its
configuration, so it would take a startup templating step (`envsubst` into a writable
path — and `/etc/nginx` is read-only in the unprivileged image), which neither CI nor a
local checkout here can exercise. A mechanism whose failure mode is "the container does
not start", and which nothing can test, is a worse rollback than a traffic split the
deploy pipeline already proves on every build.

## Debugging Tips

### Database Connection Issues
```bash
psql -U anyplot -d anyplot -h localhost
uv run alembic current
```

### Import Errors
```bash
uv pip list
uv sync --reinstall
```

### Test Failures
```bash
pytest -v          # Verbose
pytest -s          # Show prints
pytest --pdb       # Debug on failure
```

## Releases & Changelog

The release notes ARE the changelog — they accumulate PR-by-PR, so cutting a release is pure
mechanics (see `agentic/commands/release.md` for the executable flow).

- **`changelog.d/<slug>.md`**, one fragment per PR, is what a PR writes — never a NEW bullet in
  `CHANGELOG.md` itself, which is the line two sibling PRs then conflict on. A fragment is a slice
  of the changelog in the changelog's own format ([Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
  categories over bold-titled bullets, the PR ref appended by `/pull_request` once the number
  exists — a bare `(#NNNNN)` placeholder is refused; rules and an example in
  `changelog.d/README.md`), and the CI job "Changelog (fragment)" refuses both a missing fragment
  and a bullet ADDED to `[Unreleased]`. Added, not merely different: a bullet is identified by its
  bold title, so correcting the wording of one already there passes, and only a new title (or one
  more copy of a title already there) belongs in a fragment. **Exempt** (would drown the file):
  catalogue-only PRs under `plots/`, the automated plot pipeline's output (spec-create,
  impl-generate/review/repair/merge, spec auto-polish, daily-regen PRs) and individual Dependabot
  bumps — these are summarized in aggregate at release time (an italic *Catalog* line at the end
  of the version section and a single **Dependencies:** bullet under `### Changed`) — plus any PR
  labelled `skip-changelog`.
- **Versioning** is product communication: major for milestone releases (new language waves,
  rebrands, breaking URL/schema changes — v2.0.0/v3.0.0 precedent), minor for feature batches,
  patch for fix-only. Version lives in `pyproject.toml`, mirrored in `uv.lock` and
  `app/package.json`.
- **Release flow**: on a small `release/vX.Y.Z` PR,
  `uv run python -m tools.changelog release X.Y.Z --title "<Codename>"` folds every fragment under
  `## [X.Y.Z] — YYYY-MM-DD — <Codename>`, bumps `pyproject.toml`, `uv.lock` and `app/package.json`,
  repoints the compare links and deletes the fragments; the two aggregate lines are added by hand
  afterwards. After merge, an annotated tag `vX.Y.Z` is pushed and `gh release create` publishes
  that section **condensed** — never verbatim (owner rule, 2026-08-28; the v3.1.0 page ran to 640
  lines) — titled `vX.Y.Z — <Codename>`. The shape of the condensation is in `CLAUDE.md`
  § "Changelog + releases".
- **Product integration**: the site masthead displays the latest release tag live
  (`app/src/hooks/useLatestRelease.ts` fetches the GitHub `releases/latest` API with a 1 h
  localStorage cache) and the About page links to the GitHub releases, so publishing the release
  is user-visible without a deploy.
- The changelog rule is duplicated in `CLAUDE.md`, `.github/copilot-instructions.md`, and
  `agentic/commands/pull_request.md` — keep all three in sync when changing it.

## Key Documentation Files

- **CHANGELOG.md**: Keep-a-Changelog record of notable changes; source of release notes
- **docs/contributing.md**: How to add/improve specs and implementations
- **docs/workflows/overview.md**: Automation flows and label system
- **docs/concepts/vision.md**: Product vision
- **docs/reference/repository.md**: Directory structure
- **docs/reference/api.md**: API endpoints reference
- **docs/reference/database.md**: Database schema
- **prompts/README.md**: AI agent prompt system

## Project Philosophy

- **No manual coding**: AI generates and maintains all plot implementations
- **Spec improvements over code fixes**: If a plot has issues, improve the spec, not the code
- **Your data first**: Examples work with real user data, not fake data
- **Community-driven**: Anyone can propose plots via GitHub Issues
- **AI quality review**: Claude evaluates quality (cascading thresholds: 90/80/70/60/50, max 4 repairs)
- **Full transparency**: All quality feedback stored in repository (`metadata/{language}/{library}.yaml`)

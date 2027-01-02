# Development guide

Guide for setting up a local development environment.

---

## Prerequisites

- **Python 3.14+**
- **Node.js 24** and yarn — `app/.nvmrc` names the version to use (`nvm use` in `app/`), the
  same one CI runs. `app/package.json` enforces only the build path's floor (22.12); the
  dev-only test stack reaches higher (jsdom installs on `^22.22.2 || ^24.15.0 || >=26.0.0`, so
  Node 23 and 24.0 to 24.14 are out), which the version `.nvmrc` names satisfies. The app
  image's builder stays on the 22 line.
- **PostgreSQL** (or access to Cloud SQL)
- **uv** - Fast Python package manager

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh
```

---

## Backend setup

```bash
# Clone and install
git clone https://github.com/MarkusNeusinger/anyplot.git
cd anyplot
uv sync --all-extras

# Fetch the agents' tree-sitter grammars once per pack version; the service never downloads one
uv run python -m tools.tree_sitter_grammars

# Database configuration
cp .env.example .env
# Edit .env with your DATABASE_URL:
# DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/anyplot

# Run migrations
uv run alembic upgrade head

# Start API server
uv run uvicorn api.main:app --reload
# → http://localhost:8000/docs
```

---

## Frontend setup

```bash
cd app
yarn install
yarn dev
# → http://localhost:3000
```

For production build:
```bash
yarn build
```

---

## Running tests

```bash
# All tests
uv run pytest

# Only unit tests (fast, no DB needed)
uv run pytest tests/unit

# Only integration tests (SQLite in-memory)
uv run pytest tests/integration

# Only E2E tests (requires TEST_DATABASE_URL)
uv run pytest tests/e2e

# With coverage report (sources configured in pyproject.toml)
uv run pytest tests/unit tests/integration --cov --cov-report=html

# Unit and integration suites on one worker per CPU (pytest-xdist)
uv run pytest tests/unit tests/integration -n auto
```

The CI job "Run Tests" (`.github/workflows/ci-tests.yml`) runs the unit and
integration tests on the four CPUs of the hosted runner:

```bash
uv run pytest tests/unit tests/integration -n 4 --dist worksteal --durations=25 \
  --cov=core --cov=api --cov=automation --cov=agents
```

That job installs the eight `lib-*` extras the renderer image installs and
sets `ANYPLOT_REQUIRE_LIBRARIES=1`. A test that needs a plotting library
imports it through `tests/libraries.py`: on your machine it skips when the
library is missing, and in CI it fails. To run those tests locally, install
the same extras:

```bash
uv sync --extra test --extra agents --extra lib-matplotlib --extra lib-seaborn \
  --extra lib-plotnine --extra lib-altair --extra lib-pygal --extra lib-letsplot \
  --extra lib-plotly --extra lib-bokeh
```

The job also sets up the JavaScript render runtime with the `setup-node`
action and sets `ANYPLOT_REQUIRE_JS_RUNTIME=1`. The tests of the render
harness (`automation/js-render/render.mjs`) need Node, the packages of the root
`package-lock.json` and Playwright's Chromium. On your machine they skip when
one is missing, and in CI they fail. To run them locally, install the packages
and the browser:

```bash
npm ci
npx playwright install chromium
```

The e2e tests run in a separate job, "Run E2E Tests", after it. The job starts
a throwaway PostgreSQL 18 container, so it needs no database secret and no GCP
login, and it runs for every PR author. It sets `ANYPLOT_REQUIRE_POSTGRES=1`:
on your machine the e2e tests skip without a database, and in CI they fail. To
run them locally against a container of your own:

1. Start the container:

   ```bash
   docker run --rm -d --name anyplot-e2e -e POSTGRES_USER=postgres \
     -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=test -p 127.0.0.1:55433:5432 postgres:18
   docker exec anyplot-e2e sh -c 'until pg_isready -q -h 127.0.0.1; do sleep 0.2; done'
   ```

   The second command returns when PostgreSQL accepts connections. The address
   in `-p` keeps the container, whose password anyone can guess, off your
   network.

2. Run the tests. With the flag, a database that can't be reached fails the
   run instead of skipping it:

   ```bash
   ANYPLOT_REQUIRE_POSTGRES=1 \
     TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:55433/test \
     uv run pytest tests/e2e
   ```

3. Stop the container, which also deletes it: `docker stop anyplot-e2e`.

`-n` is not in the pytest defaults, so a single file or test still runs in one
process. For a full run, add `-n auto` (one worker per CPU): on four CPUs the
CI-equivalent run takes about 80 s instead of about 3.5 minutes in one
process. Tests must not depend on the order they run in or share a fixed file
path, because each worker runs a different slice of the suite in its own
process.

### The guard against production

Your shell or your `.env` can name the production database. The tests never see
it: `tests/conftest.py` loads `tests/production_guard.py` before anything else,
and that module does two things:

- It sets `DATABASE_URL`, `INSTANCE_CONNECTION_NAME`, `DB_PASS`, and the secrets
  and service addresses of `core/config.py` to an empty text, and turns
  `load_dotenv` off. Processes that a test starts inherit both.
- It refuses every connection except to a server that the test process itself
  started, and fails the test that tried, even when the code under test catches
  the error. The report names the address and the line that asked for it. Patch
  the client there. For a host name that async code looks up, the report can name
  only the address, because `asyncio` does the lookup in a helper thread.

The E2E tests are the one exception: each may connect to the server in
`TEST_DATABASE_URL`, and to no other. Point that variable at a throwaway
container, never at the production instance. The guard doesn't see the
connections of a process that a test starts, or of a C library with its own
sockets.

### The pinned catalogue

The unit tests that read catalogue implementations or metadata read them as
they were at one fixed commit, `PIN` in `tests/catalogue_pin.py`, not from your
working tree. The pipeline merges regenerated plots at any time, and a pull
request that changes only `plots/*/implementations/**` and
`plots/*/metadata/**` starts no "Run Tests" job. A test that read those files
from the working tree therefore broke with no red check on the pull request
that broke it, and failed on the next unrelated code pull request instead.

On first use, the tests extract `plots/` of that commit with `git archive` to
`~/.cache/anyplot/catalogue-<commit>/` (under `$XDG_CACHE_HOME` when you set
it), which every checkout and worktree shares. If your clone lacks the commit,
the tests stop with a message that names the fetch command; they never fall
back to the working tree. Tests that read only `specification.md` or
`specification.yaml` files still read the working tree, because a change to a
specification file runs the tests. A catalogue snapshot that the agents tests
build with `snapshot_from_repo` comes from the pin as a whole, its
specification text included.

### Re-pin the catalogue

Move the pin in a pull request of its own, when a test needs catalogue files
newer than the pin or after a large regeneration:

1. Pick a commit on `main`, usually the latest one: `git rev-parse origin/main`.
2. Set `PIN` in `tests/catalogue_pin.py` to that commit.
3. Run the unit tests: `uv run pytest tests/unit -n auto`.
4. Adapt each test that fails to the files as they are at the new commit. A
   failure shows what the regenerations changed, so read it before you change
   an assertion.
5. Add a changelog fragment and open the pull request.

Old `~/.cache/anyplot/catalogue-*` directories are not read again once the pin
moves; you can delete them.

**Coverage target**: 90%+ on tested modules (`core/`, `api/`, `automation/`, `agents/`).
Coverage config is in `pyproject.toml` (`[tool.coverage]`) and `codecov.yml`. Coverage
measures through `sys.monitoring` (`core = "sysmon"`), coverage's default on
Python 3.14; on Python 3.13 the C tracer made a serial run about 45 % slower.
`branch` stays off: sysmon measures branches on 3.14, but turning it on changes
the reported coverage.

---

## Code quality

Both linting and formatting must pass for CI. Ruff is in the `dev` extra, so
the commands name it: they then work in any environment, including a fresh
worktree or one that a narrower `uv sync` left without it.

```bash
# Check linting
uv run --extra dev ruff check .

# Auto-fix linting issues
uv run --extra dev ruff check . --fix

# Check formatting
uv run --extra dev ruff format --check .

# Auto-format
uv run --extra dev ruff format .
```

**Always run before committing:**
```bash
uv run --extra dev ruff check . && uv run --extra dev ruff format .
```

---

## Database

### Local PostgreSQL

Set `DATABASE_URL` in `.env`:
```
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/anyplot
```

### Cloud SQL (development)

For Cloud SQL access, your IP must be in the authorized networks. Set:
```
DATABASE_URL=postgresql+asyncpg://user:pass@CLOUD_SQL_PUBLIC_IP:5432/anyplot
```

### Migrations

```bash
# Apply all migrations
uv run alembic upgrade head

# Create new migration
uv run alembic revision --autogenerate -m "description"

# Check current version
uv run alembic current
```

Run these only against a database of your own, such as a local PostgreSQL.
The Cloud SQL database is the shared production database, and it receives a
new revision only through `sync-postgres.yml` after the merge.

To verify a new revision:

1. Push the branch and open the PR. The CI job `Verify Migrations`
   (`.github/workflows/ci-migrations.yml`) runs on every PR that touches
   `alembic/`, `alembic.ini`, `core/database/`, `pyproject.toml` or `uv.lock`.
   On a throwaway PostgreSQL 18 container it checks for a single head, runs
   `alembic upgrade head` and `alembic check`, compares the CHECK constraints
   with the models, and downgrades every revision the PR adds and upgrades
   again. It needs nothing on your machine.
2. Optional: to check before you push, run the same checks locally against a
   throwaway PostgreSQL with the `/verify-migrations` skill
   (`.claude/skills/verify-migrations/SKILL.md`). It starts the database with
   Docker, or with the `pgserver` wheel where Docker doesn't run, and exports
   the throwaway `DATABASE_URL` in the same command as every alembic call, so
   no check can reach production.

How a merged revision reaches production, and how to revert one, is in
[Database migrations](reference/database.md#database-migrations).

---

## Environment variables

Copy `.env.example` and configure:

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | PostgreSQL connection string |
| `GOOGLE_APPLICATION_CREDENTIALS` | No | Path to service account JSON |
| `ENVIRONMENT` | No | `development` or `production` |
| `ORIGIN_SECRET` | No | Production only — leave unset locally and in tests. Arms the [origin gate](reference/api.md#origin-gate), which refuses every request that did not come through Cloudflare |

---

## Project structure

```
anyplot/
├── api/                # FastAPI backend
├── app/                # React frontend
├── core/               # Shared business logic
├── plots/              # Plot specifications and implementations
├── prompts/            # AI agent prompts
├── tests/              # Test suite
│   ├── unit/           # Fast, mocked tests
│   ├── integration/    # SQLite in-memory
│   └── e2e/            # Real PostgreSQL
└── docs/               # Documentation
```

See [Repository Structure](reference/repository.md) for details.

---

## Useful commands

```bash
# Run single test file
uv run pytest tests/unit/api/test_routers.py

# Run single test
uv run pytest tests/unit/api/test_routers.py::test_get_specs -v

# Debug test failures
uv run pytest --pdb

# Check database connection
uv run python -c "from core.database import is_db_configured; print(is_db_configured())"
```

---

## Troubleshooting

### Import errors
```bash
uv sync --reinstall
```

### Database connection issues
```bash
# Test connection
psql -U anyplot -d anyplot -h localhost

# Check migrations
uv run alembic current
```

### Test failures
- Unit/integration tests should work without DATABASE_URL
- E2E tests are skipped if `TEST_DATABASE_URL` is not set, or if the database can't be reached
- "The test reached for a real server" names a connection that the test has to patch: see
  [The guard against production](#the-guard-against-production)
- Run `uv run pytest tests/unit -v` to isolate issues

# Database schema

## Overview

anyplot uses **PostgreSQL** (Cloud SQL) as the primary data store for the website. The database contains **all data needed to serve the frontend** - specs, implementations (including full code), and metadata.

**Key Principle**: Repository is source of truth, database is derived via `sync-postgres.yml`. The exceptions are the two feedback tables, `feedback` and `agent_feedback`: their rows are written by the API and are the source of truth themselves.

---

## Database stack decision

| Database | Status | Use Case | When to Consider |
|----------|--------|----------|------------------|
| **PostgreSQL** | ✅ **Current** | All data: specs, implementations, tags, quality scores | Start here - handles everything |
| **Google Cloud Storage** | ✅ **Current** | Preview images, user-generated plots | Already implemented |
| **GitHub** | ✅ **Current** | Code, specs, workflow state (via labels) | Already implemented |

**Current Approach**: All data in PostgreSQL + GCS + GitHub.

---

## What's stored where

### Stored in the database (PostgreSQL)

**Specs:**
- Full spec content (title, description, applications, data, notes)
- Tags (JSONB with plot_type, domain, features, data_type)
- Metadata (created, updated, issue, suggested)
- Sources (JSONB: the works that gave the idea and the literature the values follow; NULL when the spec names none)

**Implementations:**
- Full Python source code (`impls.code`)
- GCS URLs for preview images
- Quality scores and review feedback
- Generation metadata (model, workflow run, versions)

**Feedback:**
- Site feedback from the feedback widget and the plot votes (`feedback`), with its triage status
- One row per quick-feedback case of the agent chat (`agent_feedback`): the reaction, the message, hashed user and session ids, the run's metadata, and the triage state (status, tags, expected outcome, promotion, supersession); never the conversation, code, images or data

**Shared links:**
- One counter per day, platform, and page for the link previews that messengers and social networks fetch (`link_shares`): a count, with no address, no user agent, and no time of day

**Search misses:**
- One counter per day and text for the gallery searches that found nothing in the whole catalogue (`search_misses`): the text, the day, and a count, with no address, no user agent, no time of day, and no session; pseudonymous, read by the operator only, and deleted after 180 days

**Other:**
- Library information (name, version, docs URL)

### Stored in GCS (Google Cloud Storage)

- Preview images (PNG, thumbnails)
- Interactive HTML plots (plotly, bokeh, altair, etc.)
- The files of each agent chat feedback case, in the private bucket `gs://anyplot-agent-cases` in the Netherlands (`europe-west4`, a single region) under `cases/<case_id>/` (the PNGs, `plot.py`, `data.csv` only when the sender ticked the box, and `manifest.json`); a lifecycle rule deletes them after 180 days

### Stored in GitHub

- Source of truth for all code and specs (`plots/` directory)
- Quality reports (as Issue comments)
- Workflow state (via labels on Issues/PRs)

### Not stored anywhere permanently

- User uploaded data (processed in-memory only). The one exception is a quick-feedback case of the agent chat, which anyone who uses the chat can send: its `manifest.json` keeps the conversation and the dataset profile with up to 5 sample rows whether or not the data box is ticked, and its `data.csv` holds the whole data only when the sender ticked the box. Both stay in `gs://anyplot-agent-cases` until the lifecycle rule deletes them after 180 days (`api/agent_cases.py`)

---

## Database schema

### Type compatibility (PostgreSQL & SQLite)

The database models use **custom SQLAlchemy types** (`core/database/types.py`) that work with both PostgreSQL (production) and SQLite (tests):

| Field Type | PostgreSQL (Prod) | SQLite (Tests) | Custom Type |
|------------|-------------------|----------------|-------------|
| String arrays | `ARRAY(String)` | JSON text | `StringArray` |
| JSON fields | `JSONB` | `JSON` | `UniversalJSON` |
| UUIDs | `UUID` | `String(36)` | `UniversalUUID` |

**Benefits**:
- Production uses optimized PostgreSQL native types
- Integration tests run with SQLite in-memory; PostgreSQL in CI is limited to the E2E tests and the migration check (see [Database migrations](#database-migrations)), each on its own throwaway PostgreSQL 18 container, never on Cloud SQL
- Same code/tests work in both environments

When a query branches on the dialect, the SQLite suite runs only the SQLite arm. Compile the PostgreSQL arm in a unit test and assert its operator and bind values; `tests/unit/core/database/test_repositories.py` does this for the spec tag filter and the agent case tag filter.

**See**: `core/database/types.py` for implementation details.

---

### Tables

```sql
-- Plot specifications (library-agnostic)
CREATE TABLE specs
(
    id          VARCHAR PRIMARY KEY,      -- "scatter-basic"
    title       VARCHAR NOT NULL,         -- "Basic Scatter Plot"
    description TEXT,                     -- From specification.md
    applications VARCHAR[],               -- Use cases
    data        VARCHAR[],                -- Data requirements
    notes       VARCHAR[],                -- Optional hints
    created     TIMESTAMP,                -- When spec was created
    issue       INTEGER,                  -- GitHub issue number
    suggested   VARCHAR,                  -- GitHub username who suggested
    tags        JSONB,                    -- {plot_type, domain, features, audience, data_type}
    sources     JSONB,                    -- {data, inspired_by, references}; NULL when none
    history     JSONB,                    -- Spec update history
    updated_at  TIMESTAMP DEFAULT NOW()
);

-- Supported plotting libraries
CREATE TABLE libraries
(
    id                VARCHAR PRIMARY KEY,      -- "matplotlib", "seaborn", "plotly"
    name              VARCHAR NOT NULL,         -- "Matplotlib"
    version           VARCHAR,                  -- "3.9.0"
    documentation_url VARCHAR,                  -- "https://matplotlib.org"
    description       TEXT                      -- Short library description
);

-- Library-specific implementations
CREATE TABLE impls
(
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    spec_id         VARCHAR NOT NULL REFERENCES specs (id) ON DELETE CASCADE,
    library_id      VARCHAR NOT NULL REFERENCES libraries (id) ON DELETE CASCADE,

    -- Code
    code            TEXT,                       -- Python source code

    -- Preview URLs (GCS)
    preview_url     VARCHAR,                    -- Full PNG: gs://anyplot-images/plots/.../plot.png
    preview_html    VARCHAR,                    -- Interactive: gs://anyplot-images/plots/.../plot.html

    -- Version info
    python_version  VARCHAR,                    -- e.g., "3.14"
    library_version VARCHAR,                    -- e.g., "3.9.0"

    -- Test results: [{"py": "3.11", "lib": "3.8.5", "ok": true}, ...]
    tested          JSONB,

    -- Quality & Generation
    quality_score   FLOAT,                      -- 0-100
    generated_at    TIMESTAMP,
    updated         TIMESTAMP,                  -- Last update
    generated_by    VARCHAR,                    -- Model ID: "claude-opus-4-7"
    issue           INTEGER,                    -- GitHub Issue number
    workflow_run    BIGINT,                     -- GitHub Actions run ID

    -- Review feedback (for regeneration)
    review_strengths  VARCHAR[],                -- What's good about this implementation
    review_weaknesses VARCHAR[],                -- What needs improvement

    -- Extended review data (issue #2845)
    review_image_description TEXT,              -- AI's visual description of the plot
    review_criteria_checklist JSONB,            -- Detailed scoring breakdown; `drawn_by_file` beside the categories says why library mastery has no points
    review_verdict  VARCHAR(20),                -- "APPROVED" or "REJECTED"

    updated_at      TIMESTAMP DEFAULT NOW(),

    UNIQUE (spec_id, library_id)
);

-- Indexes for performance
CREATE INDEX idx_impls_spec ON impls (spec_id);
CREATE INDEX idx_impls_library ON impls (library_id);

-- Site feedback: the floating widget and the plot votes (written by the API)
CREATE TABLE feedback
(
    id          UUID PRIMARY KEY,
    message     VARCHAR(500),
    reaction    VARCHAR(20),                -- thumbs_up, thumbs_down, bug, idea
    contact     VARCHAR(255),
    path        VARCHAR(500),
    spec_id     VARCHAR(100),
    library_id  VARCHAR(50),                -- set only by a plot vote; a vote belongs to the version it was cast on:
                                            -- before or after impls.updated (core/plot_votes.py)
    language    VARCHAR(50),                -- the programming language of a plot vote
    user_agent  VARCHAR(500),
    viewport    VARCHAR(20),
    session_id  VARCHAR(64),
    ip_hash     VARCHAR(64),                -- "hmac:" + a per-process salted HMAC of the client IP, for the rate limit;
                                            -- cleared once its 10-minute window has passed (the unsalted SHA-256
                                            -- of older rows was cleared once by hand on 2026-11-02 after a snapshot)
    status      VARCHAR(20) NOT NULL,       -- new, in_progress, done, wont_solve
    created_at  TIMESTAMP NOT NULL DEFAULT NOW(),

    CONSTRAINT ck_feedback_reaction_valid
        CHECK (reaction IS NULL OR reaction IN ('thumbs_up','thumbs_down','bug','idea')),
    CONSTRAINT ck_feedback_status_valid
        CHECK (status IN ('new','in_progress','done','wont_solve'))
);

CREATE INDEX ix_feedback_created_at ON feedback (created_at DESC);
CREATE INDEX ix_feedback_ip_hash_created_at ON feedback (ip_hash, created_at DESC);
CREATE INDEX ix_feedback_spec_library ON feedback (spec_id, library_id);

-- Quick-feedback cases of the agent chat (written by the API)
CREATE TABLE agent_feedback
(
    id              VARCHAR(25) PRIMARY KEY,    -- the case id: "20261012T143005Z-1a2b3c4d"
    manifest_schema INTEGER NOT NULL,           -- the manifest's schema (1)
    created_at      TIMESTAMP NOT NULL,         -- UTC, from the manifest
    case_uri        VARCHAR(255) NOT NULL,      -- gs://anyplot-agent-cases/cases/<id>/
    user_hash       VARCHAR(20) NOT NULL,       -- an admin's HMAC user id, or "pub_" + a per-process salted hash
                                                -- of a public caller's tab id
    session_hash    VARCHAR(16) NOT NULL,       -- the agents service's per-process salted key of the session
                                                -- (rows from before that change: the id's plain SHA-256)
    spec_id         VARCHAR(100),
    library_id      VARCHAR(50),
    locale          VARCHAR(16),                -- the session's UI locale ("de-CH")
    reaction        VARCHAR(20) NOT NULL,       -- thumbs_up, thumbs_down, bug, idea
    message         VARCHAR(500),
    include_data    BOOLEAN NOT NULL,           -- the case holds data.csv
    status          VARCHAR(20) NOT NULL,       -- new, in_progress, done, wont_solve
    result_version  INTEGER NOT NULL,           -- the rated version, 1 to 999; 0 is the chat itself
    replaces        VARCHAR(25),                -- the case id an edit names
    model           VARCHAR(100),
    model_version   VARCHAR(100),
    judge_model     VARCHAR(100),
    prompt_hash     VARCHAR(16),                -- one hash over the prompt hashes
    pipeline_status VARCHAR(20),                -- ok, needs_attention, failed, ...
    attempts        INTEGER,
    tokens          INTEGER,
    cost_estimate   FLOAT,
    files           VARCHAR[] NOT NULL,         -- the case's file names

    -- Triage state, never in a manifest
    tags            VARCHAR[] NOT NULL,         -- lowercase slugs, at most 10
    expected        VARCHAR(10),                -- accepted, rejected
    promoted_at     TIMESTAMP,
    superseded_by   VARCHAR(25),                -- the case id that replaced this one
    updated_at      TIMESTAMP NOT NULL DEFAULT NOW(),

    CONSTRAINT ck_agent_feedback_reaction_valid
        CHECK (reaction IN ('thumbs_up','thumbs_down','bug','idea')),
    CONSTRAINT ck_agent_feedback_status_valid
        CHECK (status IN ('new','in_progress','done','wont_solve')),
    CONSTRAINT ck_agent_feedback_expected_valid
        CHECK (expected IS NULL OR expected IN ('accepted','rejected'))
);

CREATE INDEX ix_agent_feedback_session_version ON agent_feedback (session_hash, result_version);
CREATE INDEX ix_agent_feedback_spec_library ON agent_feedback (spec_id, library_id);
CREATE INDEX ix_agent_feedback_tags ON agent_feedback USING GIN (tags);

-- Shared links: one counter per day, platform and page
CREATE TABLE link_shares (
    day DATE NOT NULL,
    platform VARCHAR(32) NOT NULL,          -- A preview platform's name, or "other"
    verified BOOLEAN NOT NULL,              -- Cloudflare verified the fetcher as a bot it knows
    page VARCHAR(20) NOT NULL,              -- home, plots, spec_overview, spec_detail
    spec_id VARCHAR(100) NOT NULL,          -- "" where the page has none
    language VARCHAR(50) NOT NULL,          -- "" where the page has none
    library_id VARCHAR(50) NOT NULL,        -- "" where the page has none
    fetches INTEGER NOT NULL,
    PRIMARY KEY (day, platform, verified, page, spec_id, language, library_id),
    CONSTRAINT ck_link_shares_page_valid
        CHECK (page IN ('home','plots','spec_overview','spec_detail'))
);

-- Search misses: one counter per day and text, private, kept for 180 days
CREATE TABLE search_misses (
    day DATE NOT NULL,                      -- The UTC day of the search
    query VARCHAR(40) NOT NULL,             -- The text, normalised: lowercase, single spaces
    count INTEGER NOT NULL,
    PRIMARY KEY (day, query)
);
```

**Note**: Tags are stored as JSONB in the `specs` table (not a separate table).

---

## Table details

### `specs`

**Purpose**: Store library-agnostic plot specifications

**Key Fields**:
- `id` - Spec identifier (e.g., "scatter-basic")
- `title` - Display title
- `description` - Full description from specification.md
- `applications` - Use cases array
- `data` - Data requirements array
- `tags` - JSONB with structured tags (plot_type, domain, features, audience, data_type)
- `sources` - The `sources` block of `specification.yaml` as `core/spec_sources.py` normalizes it: `data`
  (`invented`, `computed`, or `real`), `inspired_by`, and `references`, each entry with `title`, `url`, and an
  optional `doi` or `isbn`; empty lists are left out. SQL NULL when the spec names none, so `sources IS NULL` finds
  those specs. The sync skips a block that fails the check, with a warning. The column is deferred in the model:
  only the loaders by id (`SpecRepository.get_by_id` and `get_by_id_with_code`) read it. Added by migration
  `21d93eb1afd4`. The block's rules are in
  [`specification.yaml`](repository.md#plotsspecification-idspecificationyaml)

**Example Row**:
```json
{
  "id": "scatter-basic",
  "title": "Basic Scatter Plot",
  "description": "A fundamental scatter plot showing relationship between two variables...",
  "applications": ["Show correlation", "Compare distributions"],
  "data": ["x: numeric values", "y: numeric values"],
  "notes": ["Use alpha for overlapping points"],
  "created": "2025-01-10T08:00:00Z",
  "issue": 42,
  "suggested": "CoolContributor",
  "tags": {
    "plot_type": ["scatter", "point"],
    "domain": ["statistics"],
    "features": ["basic", "2d"]
  }
}
```

---

### `libraries`

**Purpose**: Track supported plotting libraries

**Example Rows**:
```sql
INSERT INTO libraries (id, name, version, documentation_url) VALUES
('matplotlib', 'Matplotlib', '3.9.0', 'https://matplotlib.org'),
('seaborn', 'Seaborn', '0.13.0', 'https://seaborn.pydata.org'),
('plotly', 'Plotly', '5.18.0', 'https://plotly.com/python'),
('altair', 'Altair', '5.2.0', 'https://altair-viz.github.io');
```

---

### `impls`

**Purpose**: Track library-specific implementations of specs

**Key Fields**:
- `spec_id` - References spec
- `library_id` - Which library
- `code` - Full Python source code
- `preview_url` - GCS URL to full-size image
- `preview_html` - GCS URL to interactive HTML (optional)
- `quality_score` - AI quality score (0-100)
- `python_version` - Python version used for generation
- `library_version` - Library version used

**Example Row**:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "spec_id": "scatter-basic",
  "library_id": "matplotlib",
  "code": "import matplotlib.pyplot as plt\n...",
  "preview_url": "https://storage.googleapis.com/anyplot-images/plots/scatter-basic/matplotlib/plot.png",
  "preview_html": null,
  "python_version": "3.13",
  "library_version": "3.9.0",
  "quality_score": 92.0,
  "generated_at": "2025-01-15T10:30:00Z",
  "generated_by": "claude-opus-4-7",
  "issue": 42,
  "workflow_run": 12345678
}
```

**Unique Constraint**: `(spec_id, library_id)` - one implementation per spec per library

---

### `agent_feedback`

**Purpose**: Index the quick-feedback cases of the agent chat and hold their triage state. The feedback route (`POST /debug/agent/sessions/{sid}/feedback` for admins, its public twin under `/agent/`) inserts one row per case right after the case's files are in `gs://anyplot-agent-cases`, and the "agent cases" section of `/debug` reads and updates it through the case routes ([Feedback triage](api.md#feedback-triage)). The row is the source of truth for the triage; the bucket holds the files until its lifecycle rule deletes them after 180 days, and the row stays, so the class statistics outlive the files. Created by migration `b4e7a9c2d6f1`.

**Key Fields**:
- `id` - The bucket's case id: the UTC time in ISO 8601 basic format and eight random hex digits, so ids sort by time and link a row to its files under `cases/<id>/`
- `reaction`, `message`, `include_data`, `result_version`, `replaces` - What the sender submitted; `include_data` says whether the case holds `data.csv`. `result_version` 0 (since 2026-10-12) is feedback on the chat itself, from a session that made no plot: such a case has no image and no `plot.py`, no pipeline status, and cannot be promoted
- `user_hash`, `session_hash` - Hashed ids; the table holds no email address and no session id. `session_hash` groups the cases of one session, so that a corrected submission replaces the earlier one. It is made under a salt that lives only in the running agents service (for a bundle from a service before the change, in the running API), so it cannot be made again from a session id in a request log. A row stored before this change holds the session id's plain SHA-256, which can be made again for as long as a log still holds that id, 30 days at most
- `locale` - The session's UI locale, the manifest's `language`; unlike `feedback.language`, which holds a programming language
- `model`, `model_version`, `judge_model`, `prompt_hash`, `pipeline_status`, `attempts`, `tokens`, `cost_estimate` - The run's metadata from the case manifest; `model_version`, `tokens` and `cost_estimate` are `null` until the agents service stamps them. `prompt_hash` is one hash over the bundle's per-instruction hashes; since 2026-10-30 they include the catalogue reviewer's (`reviewer_catalogue`), so every case's `prompt_hash` shifted once on that day without any prompt changing
- `status` - The triage state, the same four values as `feedback.status`; `done` and `wont_solve` retire a case
- `tags` - Failure classes, lowercase slugs that match `^[a-z0-9-]{1,40}$`, at most 10
- `promoted_at`, `expected` - When the case was promoted to the regression harness, and the outcome the harness expects (`accepted` or `rejected`); `agents/evals/sync_cases.py` reads both
- `superseded_by` - The case that replaced this one: an edit whose `replaces` names this case with the same `session_hash` and `result_version`. Superseded rows are hidden in the triage list by default and never deleted

Every column but the triage state copies the field of the same name in the case's `manifest.json` (`core.agent_cases.row_from_manifest`); the conversation, the code, the images and the data stay in the bucket.

**Example Row**:
```json
{
  "id": "20261012T143005Z-1a2b3c4d",
  "manifest_schema": 1,
  "created_at": "2026-10-12T14:30:05",
  "case_uri": "gs://anyplot-agent-cases/cases/20261012T143005Z-1a2b3c4d/",
  "user_hash": "adm_0123456789abcdef",
  "session_hash": "9f8e7d6c5b4a3f2e",
  "spec_id": "scatter-basic",
  "library_id": "matplotlib",
  "locale": "de-CH",
  "reaction": "thumbs_down",
  "message": "The legend covers the largest points.",
  "include_data": true,
  "status": "new",
  "result_version": 2,
  "replaces": null,
  "model": "claude-haiku-5-5",
  "model_version": null,
  "judge_model": "claude-haiku-5-5",
  "prompt_hash": "3c1f9a0b7d2e4f68",
  "pipeline_status": "ok",
  "attempts": 1,
  "tokens": null,
  "cost_estimate": null,
  "files": ["plot-light.png", "plot.py", "data.csv", "manifest.json"],
  "tags": [],
  "expected": null,
  "promoted_at": null,
  "superseded_by": null,
  "updated_at": "2026-10-12T14:30:06"
}
```

---

### `link_shares`

**Purpose**: Count how often a link to the site was shared. A messenger or a social network fetches a page's preview image when a person shares its link; the API adds one to the row of that day, platform, and page after it served the image (`api/shared_links.py`). The "shared links" tile on `/stats` and the section on `/debug` read the sums. The full description is in [Plausible analytics tracking](plausible.md#shared-links).

**Key Fields**:
- `day` - The UTC day of the fetch. No time of day is stored
- `platform` - One name from a closed set in the code (`whatsapp`, `teams`, `slack`, ...), or `other` for a client that is neither a preview platform nor a known crawler. The column has no CHECK, because the set grows with every platform that learns to preview links
- `verified` - Whether Cloudflare verified the fetcher as a bot it knows. The platform's name comes from a user agent the client wrote and the row keeps no user agent, so this is what tells a platform's own fetch from a client that signs as one. Part of the key, so the two are counted apart; the public numbers add them up
- `page` - `home`, `plots`, `spec_overview` (a spec's hub), or `spec_detail` (one implementation)
- `spec_id`, `language`, `library_id` - The plot the page shows; the empty string where the page has none, never NULL
- `fetches` - The count

**Why the key columns are never NULL**: the seven of them are the primary key, and the counter is one `INSERT ... ON CONFLICT DO UPDATE SET fetches = fetches + 1`. A NULL in a key conflicts with nothing, so every fetch would add a row and the count would stay at one.

**What a row never holds**: an address, a user agent, or anything else of the request. The rows are kept without a time limit.

---

### `search_misses`

**Purpose**: Keep a private list of the gallery searches that found nothing in the whole catalogue, so the owner sees what the catalogue lacks and which words the search doesn't know. The gallery sends the finished text of such a search to `POST /search/miss`, and the API adds one to the row of that day and text (`api/search_misses.py`). The section "search misses" on `/debug` reads the list, names the days that reached the cap, and deletes a text or a whole day. No public page shows it, and the list is the operator's alone. The full description is in [Plausible analytics tracking](plausible.md#the-private-list-of-search-misses).

**Key Fields**:
- `day` - The UTC day of the search. No time of day is stored
- `query` - The text, normalised by the API with the app's rule: compatibility forms folded (Unicode form NFKC), lowercase, typographic apostrophes, hyphens, and dashes made plain, a soft hyphen dropped, single spaces, at most 40 characters, and at least 2
- `count` - How often the text was searched that day

**What a text may hold**: a visitor could type anything into the search field, so the app sends and the API keeps a text only when it reads as a search for a plot and shows something: letters and combining marks of any script (a mark only on a letter or a mark), at most six decimal digits, spaces, `- _ . + # / & ' ( ) % ,`, the middle dots `·` and `・`, and the Hebrew geresh, gershayim, and maqaf, the Tibetan tsheg, and the Ethiopic wordspace, and at least one letter or digit. The rule judges the whole folded text before anything is cut: only a text that passed is cut to 40 characters, and the cut text is judged once more, since a cut can end on a joiner. So the refusals hold for what was typed, also past the 40th character, and a long address or number is never kept in part. The API drops a raw text longer than 200 characters unread, so it never keeps a part of a text it didn't read; the app never sends one. That keeps out an e-mail address (`@`), a link with its scheme (`:`), a phone number (the digits), and control, format, direction, and other ignorable characters (a Hangul filler, a variation selector), except a zero width non-joiner or joiner between two letters or marks. It doesn't keep out every personal text: a name, a name with a year, a host name, a link without its scheme (`www.example.org/reset/abcdef`, `bit.ly/3xyz9`), an e-mail address spelled with "at", a street address, with or without its comma, a date of birth in six digits, a six-digit code, a licence plate, a password of letters and digits, or a token such as `sk-live-abcdefghijklmnop` passes, since none of them can be told from a search by its characters. The other way round, a script that marks its words with signs the rule doesn't know is undercounted: traditional Mongolian, for one, whose free variation selectors are refused as characters that show as nothing.

**How it is written**: the day and the text are the primary key, and the counter is one `INSERT ... ON CONFLICT DO UPDATE SET count = count + 1`, so two equal searches of a day are one row. Once a day holds 1,000 different texts, a new text is dropped while a text already there still counts. The day's size is read in a statement before the insert, and the API runs at most two writes at once per instance, so a day can end one text over per instance: the cap bounds how far a flood can grow the table and isn't an exact count. The API deletes the rows more than 180 days old, one period for every text, also one searched only once. It runs the delete once a day: after a count, at the API's start, and when the owner reads the list; a failed delete is tried again by the next of them. The owner's list shows the same window. It is a best-effort counter: a flood can fill a day, and a write in flight when an instance stops is lost.

**What a row never holds**: an address, a user agent, a time of day, a session, a hash, or anything else of the request. The text travels in the request body only and is never logged. A row names nobody, but it is pseudonymous, not anonymous: the platform's request log keeps one line per `POST /search/miss` for 30 days, with its time and user agent, and until then a text could be matched to such a line by its day.

**The database's own log**: the API binds the text as a statement parameter, never as part of the statement's text. The instance sets none of PostgreSQL's logging flags that would write parameters or statements (`log_statement`, `log_min_duration_statement`, `log_parameter_max_length`, `log_parameter_max_length_on_error`, or pgAudit), and Query Insights is off, so a search text doesn't reach the database's own log; this was checked on 2026-11-18. That is a property of the instance's settings, not of the code: setting any of these flags, or turning Query Insights on, can write the texts into the database's log, so read this section before you change them.

**Snapshots**: a `pg_dump` snapshot taken before a risky change is kept for good, so it leaves this table's rows out (`--exclude-table-data=search_misses`, the form the snapshot rule in `CLAUDE.md` gives). Otherwise a text would outlive its 180 days, and an entry deleted on request would stay in a file nobody deletes. The table's definition is still dumped. The list is a note on what the catalogue lacks; nothing depends on restoring it. That covers `pg_dump` only: Cloud SQL's own backups copy every table. The automated ones expire by themselves, while a manual one (`gcloud sql backups create`, under [Manual backups](#manual-backups)) holds the texts until someone deletes it, so delete it once the change it guarded is done.

---

## Data access patterns

### 1. Browse all plots (with implementation count)

```sql
SELECT s.id, s.title, s.description, s.tags,
       COUNT(DISTINCT i.library_id) as library_count,
       MAX(i.quality_score) as best_quality_score
FROM specs s
LEFT JOIN impls i ON s.id = i.spec_id
GROUP BY s.id, s.title, s.description, s.tags
ORDER BY best_quality_score DESC, s.updated_at DESC;
```

### 2. Get implementations for a spec

```sql
SELECT i.*, l.name as library_name
FROM impls i
JOIN libraries l ON i.library_id = l.id
WHERE i.spec_id = 'scatter-basic'
ORDER BY i.quality_score DESC;
```

### 3. Search by tags (JSONB)

```sql
SELECT s.*
FROM specs s
WHERE s.tags->'plot_type' ? 'scatter'
  AND s.tags->'domain' ? 'statistics'
ORDER BY s.updated_at DESC;
```

---

## Database migrations

### Migration strategy

Use **Alembic** for schema migrations:

```bash
# Create new migration
uv run alembic revision -m "add new column"

# Apply migrations
uv run alembic upgrade head

# Rollback
uv run alembic downgrade -1
```

Never run these against the shared production database by hand: production
schema changes reach Cloud SQL only through `sync-postgres.yml` after the merge
(see [How a migration reaches production](#how-a-migration-reaches-production)).

### Migration files

Revisions live in `alembic/versions/<revision>_<slug>.py`, for example:

```python
# alembic/versions/b4e7a9c2d6f1_add_agent_feedback_table.py
revision = "b4e7a9c2d6f1"
down_revision = "a7c3e9d1f5b8"

def upgrade() -> None:
    op.create_table("agent_feedback", ...)
    op.create_index("ix_agent_feedback_tags", "agent_feedback", ["tags"], postgresql_using="gin")

def downgrade() -> None:
    op.drop_index("ix_agent_feedback_tags", table_name="agent_feedback")
    op.drop_table("agent_feedback")
```

Declare every index and CHECK constraint that a migration creates in
`core/database/models.py` as well. `alembic check` compares the indexes and
proposes to drop an undeclared one; the CHECK constraints are compared by the
CI job below, because `alembic check` does not see them.

### How a migration reaches production

1. **Before the merge**, the workflow `ci-migrations.yml` (check
   `Verify Migrations`) runs on every PR that touches `alembic/`,
   `alembic.ini`, `core/database/`, `pyproject.toml` or `uv.lock`. On a
   throwaway PostgreSQL 18 service container, the major version production
   runs, it checks that the revision graph has exactly one head, runs
   `alembic upgrade head` and `alembic check`, compares the CHECK constraints
   of the migrated schema with the models' by name and quoted values, and
   downgrades to the base commit's head and upgrades again, so every revision
   the PR adds is reversed. The job tests the PR at its last push: when two
   migration PRs fork from the same head and merge one after the other, the
   second head shows up only after the merge, in the push run on `main` and in
   `sync-postgres.yml`, because ruleset `main` does not require branches to be
   up to date. For the local loop before you push, see
   [Migrations](../development.md#migrations).
2. **After the merge**, `sync-postgres.yml` runs on every push to `main` that
   touches `plots/**` or `alembic/versions/**`. Its step "Run database
   migrations" runs `alembic upgrade head` against Cloud SQL before the step
   that syncs the plots. Nothing orders it before the API deploy, which runs in
   parallel: code that needs the new schema meets the old one for the minutes
   in between.

### Revert a migration PR

Every later `sync-postgres.yml` run, plots pushes included, starts with
`alembic upgrade head`. If production's `alembic_version` names a revision
whose file is gone, that step fails with
`Can't locate revision identified by '<revision>'`, and the plots stop syncing
until someone downgrades production by hand. So never revert a migration PR
whole:

- Keep the revision file in the revert. The revision stays resolvable, and an
  unused table or column is harmless.
- Or downgrade production first, then revert. No workflow runs a downgrade,
  so this is a one-off `alembic downgrade <previous revision>` against Cloud
  SQL, after a backup (see [Manual backups](#manual-backups)); it drops what the
  revision created, rows included.

---

## Connection management

### Connection modes

anyplot supports two connection modes (priority order):

| Mode | Environment | Variable | Description |
|------|-------------|----------|-------------|
| Direct URL | Local development | `DATABASE_URL` | Connects via public IP |
| Cloud SQL Connector | Cloud Run | `INSTANCE_CONNECTION_NAME` | Uses IAM auth, no public IP needed |

### Local development (direct connection)

```bash
# .env
DATABASE_URL=postgresql+asyncpg://user:pass@34.x.x.x:5432/anyplot
```

Requires IP to be authorized in Cloud SQL Authorized Networks.

### Cloud Run (Cloud SQL Connector)

```bash
# Set via Secret Manager / cloudbuild.yaml
INSTANCE_CONNECTION_NAME=project:region:instance
DB_USER=anyplot
DB_PASS=xxx
DB_NAME=anyplot
```

Uses `cloud-sql-python-connector[asyncpg]` for secure connection without exposing public IP.

### GitHub Actions (`sync-postgres.yml`)

The sync job connects through the same connector. Its four values
(`INSTANCE_CONNECTION_NAME`, `DB_USER`, `DB_PASS`, `DB_NAME`) are secrets of the
GitHub environment `production-database`, not repository secrets. The
environment's branch policy admits only `main`, so a workflow on any other
branch can't read them, and a manual start of the sync on another branch is
refused.

When the database password changes, update the environment's secret:

```bash
gh secret set DB_PASS --env production-database
```

The command prompts for the value. Don't store these names as repository
secrets again: a workflow on any pushed branch could read them there. The
sync wouldn't show the mistake, because an environment secret takes precedence
over a repository secret with the same name.

### Connection pooling

```python
# core/database/connection.py
engine = create_async_engine(
    "postgresql+asyncpg://",
    async_creator=get_conn,  # Cloud SQL Connector
    pool_size=5,             # Connections in pool
    max_overflow=10,         # Additional connections if needed
    pool_pre_ping=True       # Verify connection before use
)
```

---

## Backup strategy

### Automated backups

Cloud SQL automatic backups of `anyplot-db`:
- Daily, in a window that starts at 19:00 UTC
- The 30 most recent backups are retained, about 30 days
- Point-in-time recovery with 7 days of transaction logs
- Stored in the EU multi-region

To see the current settings, run this read-only command:

```bash
gcloud sql instances describe anyplot-db --format="yaml(settings.backupConfiguration)"
```

A row deleted from the database therefore stays in these automated backups for about 30 days. The
setting counts backups, not days, so a day without a successful backup adds a day. A manual backup
or a snapshot taken by hand is not removed by this retention. The privacy section of the legal page
(`app/src/pages/LegalPage.tsx`, "your rights") and its crawler copy in `api/routers/seo.py`
(`_LEGAL_BOT_BODY`) say that the database's automatic backups keep a deleted entry for about 30
days; if you change the retention, update both.

### Manual backups

Before major changes:
```bash
gcloud sql backups create \
  --instance=anyplot-db \
  --description="Before migration 005"
```

---

## Performance considerations

### Indexes

Strategic indexes for common queries:
- Spec lookups by ID (primary key)
- Implementation searches by spec_id and library_id
- JSONB GIN index for tag searches

### Query optimization

Use `EXPLAIN ANALYZE` for slow queries:
```sql
EXPLAIN ANALYZE
SELECT s.*, COUNT(i.id) as impl_count
FROM specs s
LEFT JOIN impls i ON s.id = i.spec_id
GROUP BY s.id;
```

---

## Data lifecycle

### New plot flow

```
1. Spec created (via spec-create.yml)
   → INSERT INTO specs (from specification.md + specification.yaml)

2. Implementation generated (via impl-generate.yml)
   → INSERT INTO impls (code, preview URLs, quality_score)

3. Sync on merge (via sync-postgres.yml)
   → Database updated from plots/ directory
```

### Update flow

```
1. New version of implementation
   → UPDATE impls SET preview_url=..., quality_score=..., updated_at=NOW()
   → GCS images overwritten with latest version
```

### Deletion flow

```
1. Complete removal (rare)
   → DELETE FROM specs WHERE id=...
   → Cascade deletes impls
```

---

## Security

### Access control

- API has full read/write access (service account)
- Frontend has read-only access via API
- No direct database access from frontend or n8n
- Secrets stored in Google Secret Manager

### SQL injection prevention

Use parameterized queries (SQLAlchemy ORM):
```python
# ✅ Good
await session.execute(
    select(Spec).where(Spec.id == spec_id)
)

# ❌ Bad (never do this)
await session.execute(f"SELECT * FROM specs WHERE id = '{spec_id}'")
```

### Data privacy

The privacy section of the legal page ([anyplot.ai/legal#privacy](https://anyplot.ai/legal#privacy), `app/src/pages/LegalPage.tsx`) states how long each kind of data is kept and where it runs. If you change what a store below holds, update that section and its crawler copy in `api/routers/seo.py` (`_LEGAL_BOT_BODY`) too.

What visitors leave in the database, the case bucket, and the logs:

- `feedback` holds each entry of the site's feedback widget and each plot vote: the message, the reaction, the optional contact field, the page, the window size, the user agent, and a session id that the browser draws with Web Crypto (from the time, on a browser without it) and keeps for its own entries (`core/database/models.py` `Feedback`, `app/src/utils/feedback.ts` `newFeedbackSessionId`, `app/src/components/FeedbackWidget.tsx`).
- Its `ip_hash` is a salted HMAC of the client IP address, used only for the rate limit and the duplicate check. The salt is drawn per process and never logged or configured, so it dies with the process, and each submission that reaches the database first clears the hashes older than 10 minutes (`api/routers/feedback.py` `_hash_ip`, `_clear_expired_ip_hashes`).
- `link_shares` counts the link previews that messengers and social networks fetch, per day, platform, page, and whether Cloudflare verified the fetcher, with no address, no user agent, and no time of day (`core/database/models.py` `LinkShare`).
- `search_misses` holds the gallery searches that found nothing: the text a visitor typed, its UTC day, and a count, with no address, no user agent, and no time of day, deleted after 180 days. A visitor could type anything; the app and the API keep only a text that reads as a search for a plot (no `@`, no `:`, at most six digits), and the list is the operator's alone. A row is pseudonymous: only its day could match it to a line of the 30-day request log (`core/database/models.py` `SearchMiss`, `api/search_misses.py` `RETENTION_DAYS`, [`search_misses`](#search_misses)).
- `agent_feedback` holds one row per feedback case of the agent chat: the reaction, the message, hashed user and session ids, and the run's metadata, never the conversation, code, images, or data (`core/database/models.py` `AgentFeedback`).
- The case's files are in the private bucket `gs://anyplot-agent-cases`: `manifest.json` with the conversation and the dataset profile, which holds up to 5 sample rows whether or not the box is ticked, for a case about a plot also the PNG of each rendered theme and `plot.py`, and `data.csv` only when the sender ticked `# include data.csv`, which starts unticked ([Feedback capture](../concepts/agent-network.md#feedback-capture), `api/agent_cases.py`, `agents/anyplot/schemas.py` `MAX_SAMPLE_ROWS`, `app/src/sections/agent-chat/ResultFeedback.tsx`).
- An agent chat session (its data, chat, and plots) lives only in the agents service's memory. The service drops it once it has been idle for `AGENT_SESSION_IDLE_S` (3600 seconds by default, `agents/anyplot/settings.py` `session_idle_s`), and at the latest when the instance ends; it never reaches the database ([Session hash](agent-telemetry.md#session-hash)).
- The agent chat's usage telemetry holds no content and goes to a log bucket, not to the database. Its lines are pseudonymous rather than anonymous: a line can be matched by its timestamp to Cloud Run's request logs, which hold the client IP address ([Agent usage telemetry](agent-telemetry.md#what-is-recorded-and-what-never-is), [Session hash](agent-telemetry.md#session-hash)).

---

## Monitoring

### Key metrics

Track in Cloud SQL:
- Query performance (slow query log)
- Connection pool usage
- Storage usage
- Backup success/failure

### Alerting

Set up alerts for:
- Storage > 80% full
- Connection pool exhausted
- Failed backups
- Slow queries > 1 second

---

*For API endpoints using this database, see [api.md](./api.md)*

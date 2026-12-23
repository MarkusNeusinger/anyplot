"""The agent instructions must keep pointing at things that exist.

`CLAUDE.md` and `.github/copilot-instructions.md` both open with the claim that
they stay in sync, and both are read as binding shorthand — CLAUDE.md is loaded
into every Claude Code session, copilot-instructions.md into every Copilot
review. Nothing checked either claim, and both drift the same quiet way: a path
moves, a link rots, a rule gets tightened in one file and not the other, and
the guide keeps reading as authoritative while it sends the next agent
somewhere that no longer exists.

Seven cheap pins, none of which needs the database, the network or a checkout of
anything but this repository:

1. every backtick-quoted repo path in the agent-facing files resolves;
2. every relative Markdown link resolves, and every same-page anchor points at
   a heading that is there;
3. every skill the routing table names exists as `.claude/skills/<name>/SKILL.md`;
4. the rules that are supposed to be mirrored are present on BOTH sides;
5. `.claude/guardrails.md` stays a companion — every section it carries maps to
   a binding one-liner in CLAUDE.md, and the file says so about itself;
6. the model routing CLAUDE.md delegates to `agentic/docs/agent-operations.md`
   is stated there, and CLAUDE.md still points at it;
7. the `/audit` command's roster, its auditor files and the tree agree: every
   path an auditor is sent to exists, every auditor has a file and a model, and
   every top-level directory has an auditor or a stated reason to have none.

(4) is deliberately a keyword pin, not a text diff: the two files address
different audiences and paraphrase each other, so requiring byte equality would
force false uniformity. What it catches is a rule silently living in only one
of them.

This pins what the guides already say. It is not the place to introduce a rule
— write the rule in both guides first, then add its keywords here.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from tests.markdown_anchors import headings


REPO_ROOT = Path(__file__).resolve().parents[2]

CLAUDE_MD = REPO_ROOT / "CLAUDE.md"
COPILOT_MD = REPO_ROOT / ".github" / "copilot-instructions.md"
GUARDRAILS_MD = REPO_ROOT / ".claude" / "guardrails.md"
AGENT_OPERATIONS_MD = REPO_ROOT / "agentic" / "docs" / "agent-operations.md"

AGENT_FILES = [
    CLAUDE_MD,
    COPILOT_MD,
    GUARDRAILS_MD,
    AGENT_OPERATIONS_MD,
    REPO_ROOT / "agentic" / "docs" / "project-guide.md",
    REPO_ROOT / "agentic" / "commands" / "prime.md",
]

_BACKTICKED = re.compile(r"`([^`\n]+)`")
_MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")

# A backticked span is only treated as a path when it looks like one and
# carries no shell or placeholder syntax. Everything else in backticks is a
# command, an identifier, a label, a header name or a value.
_PATH_SHAPED = re.compile(r"^[\w./@-]+$")
_FILE_SUFFIXES = {
    ".cff",
    ".conf",
    ".gz",
    ".html",
    ".jl",
    ".js",
    ".json",
    ".lock",
    ".md",
    ".mjs",
    ".mts",
    ".py",
    ".sh",
    ".toml",
    ".ts",
    ".tsx",
    ".txt",
    ".yaml",
    ".yml",
}

# Files with no extension are real paths too, and the suffix rule above drops
# them silently — `api/Dockerfile` and `app/Dockerfile` are named in the guides
# and would have gone unchecked. Matched on the basename, so
# `prism/r` and `app/app/src`, which are prose rather than locations, stay out.
_EXTENSIONLESS_FILES = {"CODEOWNERS", "Dockerfile", "LICENSE", "Makefile", "Procfile"}

# Paths the guides name deliberately although they are absent: templates that
# only exist once a developer copies them, and directories the rules define
# ahead of the first file that will live in them.
_KNOWN_ABSENT: set[str] = {".env", "app/.env"}

# Skill-shaped tokens that are NOT repository skills. `/update-config` is a
# Claude Code harness skill, which CLAUDE.md says in the same breath it names
# it; `/pull_request` and the other slash names under `agentic/commands/` are
# commands, resolved by the path pin instead.
_HARNESS_SKILLS = {"update-config"}
_SKILL_TOKEN = re.compile(r"`/([a-z][a-z0-9-]+)`")


def _looks_like_path(token: str) -> bool:
    """Only multi-segment paths are checked.

    A bare basename (`CHANGELOG.md`, `conftest.py`) is prose shorthand in these
    files, not a location claim — pinning those would force every mention to
    carry a full path and make the guides harder to read, which is the opposite
    of the point.
    """
    if not _PATH_SHAPED.match(token) or token.startswith(("http", "@")):
        return False
    if token in _KNOWN_ABSENT:
        return False
    # A `../`-relative fragment is a claim about a location relative to
    # something else in the same span — the symlink target in `.claude/commands/
    # → ../agentic/commands/` — and resolving it against the repository root
    # would be wrong. `test_the_commands_symlink_points_where_it_says` pins that
    # one properly, by following the link rather than by matching its text.
    if token.split("/")[0] in {".", ".."}:
        return False
    normalised = token.strip("/")
    if "/" not in normalised:
        return False
    if token.endswith("/") or Path(token).suffix in _FILE_SUFFIXES:
        return True
    return Path(token).name in _EXTENSIONLESS_FILES


def _candidate_paths(text: str) -> set[str]:
    """Every repo path claimed inside a code span.

    A span is split on whitespace before the shape test, because a span is not
    always one path: `` `.claude/commands/ → ../agentic/commands/` `` is a
    sentence about two of them, and treating it as a single token let the whole
    claim through unchecked. Fragments that are not
    path-shaped — the arrow, a command word, a flag — fail the test and drop
    out, which is what makes the split safe.
    """
    return {fragment for span in _BACKTICKED.findall(text) for fragment in span.split() if _looks_like_path(fragment)}


def _flat(text: str) -> str:
    """Lowercased with runs of whitespace collapsed.

    Both guides hard-wrap their prose, so a rule's phrase is regularly split
    across two lines; matching the raw text would report a rule as missing
    purely because of where the line broke.
    """
    return re.sub(r"\s+", " ", text).lower()


@pytest.mark.parametrize("path", AGENT_FILES, ids=lambda p: p.name)
def test_agent_file_exists(path: Path) -> None:
    assert path.is_file(), f"{path} is referenced as an agent instruction file"


@pytest.mark.parametrize("agent_file", AGENT_FILES, ids=lambda p: p.name)
def test_backticked_paths_resolve(agent_file: Path) -> None:
    """Every backticked repo path in the agent instructions exists.

    A path that has moved makes the instruction actively misleading — the agent
    follows it, finds nothing, and improvises.
    """
    missing = sorted(
        token
        for token in _candidate_paths(agent_file.read_text(encoding="utf-8"))
        if not (REPO_ROOT / token.strip("/")).exists()
    )
    assert not missing, f"{agent_file.name} points at paths that do not exist: {missing}"


@pytest.mark.parametrize("agent_file", AGENT_FILES, ids=lambda p: p.name)
def test_markdown_links_resolve(agent_file: Path) -> None:
    """Relative links land on a file, and same-page anchors on a heading.

    Both forms rot silently: nothing renders an error, the link simply goes
    nowhere, and a reader who follows it concludes the guide is stale.
    """
    text = agent_file.read_text(encoding="utf-8")
    anchors = headings(text)

    broken: list[str] = []
    for target in _MD_LINK.findall(text):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        if target.startswith("#"):
            if target[1:] not in anchors:
                broken.append(target)
            continue
        # Relative to the linking file, which is also how GitHub resolves it.
        # A leading slash reads as repo-root-relative to a human but as
        # site-root to GitHub's renderer, where it 404s — so it is reported,
        # not resolved generously.
        relative = target.split("#")[0]
        if not (agent_file.parent / relative).exists():
            broken.append(target)

    assert not broken, f"{agent_file.name} links to targets that do not exist: {broken}"


def test_the_commands_symlink_points_where_it_says() -> None:
    """CLAUDE.md documents `.claude/commands/ → ../agentic/commands/` as what
    makes slash-command resolution work, and tells agents not to write commands
    into `.claude/commands/` directly.

    The path pin only proves both ends exist. This follows the link, because
    the failure worth catching is the one where somebody replaces the symlink
    with a real directory: both paths still resolve, the guide still reads
    true, and every command written on either side quietly stops matching the
    other.
    """
    link = REPO_ROOT / ".claude" / "commands"
    assert link.is_symlink(), f"{link} is documented as a symlink"
    assert link.resolve() == (REPO_ROOT / "agentic" / "commands").resolve()


@pytest.mark.parametrize(
    ("link", "target", "raw"),
    [
        (REPO_ROOT / "AGENTS.md", CLAUDE_MD, "CLAUDE.md"),
        (REPO_ROOT / ".agents" / "skills", REPO_ROOT / ".claude" / "skills", "../.claude/skills"),
    ],
    ids=["AGENTS.md", ".agents-skills"],
)
def test_the_agents_bridge_links_point_at_the_claude_sources(link: Path, target: Path, raw: str) -> None:
    """`AGENTS.md` and `.agents/skills/` are how agy, Codex and other non-Claude
    agents find the rules and skills (CLAUDE.md, "Claude Code Configuration").

    Same failure as the commands link: a real file or directory in their place
    still exists and still reads plausibly, but it is a third copy nobody keeps
    in sync. The raw link text is pinned as well, because a relative link is
    what keeps it valid in every checkout and worktree; an absolute one resolves
    on the machine that made it and nowhere else.
    """
    assert link.is_symlink(), f"{link} is documented as a symlink"
    assert link.readlink() == Path(raw), f"{link} should be the relative link {raw}"
    assert link.resolve() == target.resolve()


def test_every_named_skill_exists() -> None:
    """The routing table in CLAUDE.md sends work to `.claude/skills/<name>/`.

    A skill named there but never written is worse than no table: the agent
    invokes it, gets nothing, and proceeds without the verification loop the
    table promised.
    """
    named = set(_SKILL_TOKEN.findall(CLAUDE_MD.read_text(encoding="utf-8"))) - _HARNESS_SKILLS
    available = {p.name for p in (REPO_ROOT / ".claude" / "skills").iterdir() if p.is_dir()}
    commands = {p.stem for p in (REPO_ROOT / "agentic" / "commands").glob("*.md")}

    unknown = sorted(named - available - commands)
    assert not unknown, f"CLAUDE.md names skills or commands that do not exist: {unknown}"

    without_manual = sorted(
        name for name in named & available if not (REPO_ROOT / ".claude" / "skills" / name / "SKILL.md").is_file()
    )
    assert not without_manual, f"skill directories without a SKILL.md: {without_manual}"


# Rules that must reach BOTH audiences. Each entry is a human-readable name
# plus the keywords that identify the rule in either file's own wording; a rule
# counts as present when every keyword appears (case-insensitively).
#
# Every entry's keywords have to carry the rule's OBLIGATION, not only its
# subject. A pin on the topic alone stays green while the guides are rewritten
# to say the opposite, which is worse than no pin: the suite then reports that
# a rule is mirrored when what is mirrored is its subject matter (Copilot
# review, twice — the pipeline rule and the changelog rule).
MIRRORED_RULES = {
    "output is always English": ["always write in english"],
    "prose follows the Google style guide": [
        "prose follows the google developer documentation style guide",
        "docs/reference/style-guide.md",
    ],
    # The keywords carry the PROHIBITION as well as the duty: a fragment is
    # added AND no bullet is added to `CHANGELOG.md`. A pin on "changelog.d"
    # alone would stay green if a guide were rewritten to allow both. "new" is
    # part of the pin because the gate tells a CORRECTED bullet from an added
    # one — the prohibition is on adding, and the phrase has to say so.
    "every PR adds a changelog fragment, never a new CHANGELOG.md bullet": [
        "changelog.d/<slug>.md",
        "never a new bullet in `changelog.md`",
        'changelog (fragment)"',
    ],
    "a release is condensed, never copied": ["condensed, never copied", "agentic/commands/release.md"],
    "never echo secret values": ["never echo secret"],
    "structural fix over symptomatic fix": ["structural fix over symptomatic fix"],
    # The obligation (fix it, even out of scope) AND its limit (the ~20-line bar,
    # ask first above it). Copilot's guide once said the opposite — test only
    # your own changes, leave pre-existing failures alone.
    "fix small build/test blockers, ask first if larger": [
        "fix small build/test blockers directly, even when out of scope",
        "~20 lines",
        "ask first rather than deferring silently",
    ],
    # No `pip` fallback for either audience.
    "python tooling is uv only": ["`uv` only", "never `pip`", "instead of falling back to `pip`"],
    # The pin carries the prohibition and its one exit (explicit approval), not
    # just the topic "lint".
    "proper lint fixes only, no disable comments": [
        "proper lint fixes only",
        "never use disable comments",
        "unless explicitly approved",
    ],
    # The obligation is where provenance goes, not only that comments explain:
    # a pin on "why" alone would stay green if the guides allowed names and
    # dates in comments again.
    "comments say why, not who": ["comments say why, not who", "goes into the commit message or the pr description"],
    # The repository's most consequential rule, and the one an agent that opens
    # and edits PRs is most able to break: specs and implementations go through
    # the workflows, and their PRs are merged by `impl-merge`, never by hand.
    #
    # The keywords carry the PROHIBITION, not just its subject. A bare
    # "manually merge" would stay green if both guides were rewritten to say
    # agents may do it — the pin would name the rule while protecting the
    # opposite of it. Both guides were normalised on "never"
    # so the negative phrase itself is what is matched.
    "never merge a pipeline PR by hand": ["never manually merge", "never bypass"],
    # The prohibition (no whole file from one side) and the duty that follows a
    # conflict (run the audit and read it). A pin on "merge conflict" alone would
    # stay green with the audit step deleted from either guide.
    "resolve a merge conflict inside its markers, then audit": [
        "resolve a merge conflict inside its markers",
        "never take a whole file from one side during a merge",
        ".claude/skills/open-pr/scripts/merge_audit.py origin/main",
    ],
    # The prohibition and its scope (every author). An agent that adds a CI job,
    # and a reviewer who reads one, both have to know it; the workflow itself is
    # held by TestCiHoldsNoProductionCredential in test_workflows.py.
    "CI's test jobs hold no production credential": [
        "no job in `ci-tests.yml` has a gcp login or a database secret, whoever opened the pr",
        "the e2e tests run against a throwaway postgresql 18",
    ],
}


@pytest.mark.parametrize("rule", sorted(MIRRORED_RULES), ids=lambda r: r.replace(" ", "-"))
def test_rule_is_mirrored_in_both_guides(rule: str) -> None:
    """A rule the repository relies on must not live in only one of the guides.

    CLAUDE.md never reaches Copilot, and copilot-instructions.md never reaches
    a Claude Code session; a rule in one file only is a rule half the agents
    never see.
    """
    keywords = MIRRORED_RULES[rule]
    claude = _flat(CLAUDE_MD.read_text(encoding="utf-8"))
    copilot = _flat(COPILOT_MD.read_text(encoding="utf-8"))

    missing_in = [
        name
        for name, text in (("CLAUDE.md", claude), ("copilot-instructions.md", copilot))
        if not all(keyword.lower() in text for keyword in keywords)
    ]
    assert not missing_in, f"rule {rule!r} is missing from: {', '.join(missing_in)}"


def test_each_guide_names_the_other_as_its_companion() -> None:
    """The sync claim is what the rest of this file enforces. If it is deleted,
    the mirroring stops being a promise and these tests stop meaning anything.

    Matched on the companion SENTENCE, not on the other file's name: each guide
    mentions the other elsewhere too — CLAUDE.md in the changelog rule, the
    Copilot guide in several sections — so a name check would stay green with
    both opening claims deleted.
    """
    claude = _flat(CLAUDE_MD.read_text(encoding="utf-8"))
    copilot = _flat(COPILOT_MD.read_text(encoding="utf-8"))

    assert "companion guide `.github/copilot-instructions.md`" in claude
    assert "companion guide `claude.md`" in copilot
    for name, text in (("CLAUDE.md", claude), ("copilot-instructions.md", copilot)):
        assert "both files must stay in sync" in text, f"{name} dropped the sync claim"


def test_guardrails_split_stays_subordinate() -> None:
    """The rationale file must stay a companion, never become the rule.

    Two ways this split rots: CLAUDE.md loses the pointer, so nobody finds the
    rationale; or `.claude/guardrails.md` starts reading like the authority, so
    a rule ends up living only there — where no session loads it.
    """
    claude = _flat(CLAUDE_MD.read_text(encoding="utf-8"))
    guardrails = _flat(GUARDRAILS_MD.read_text(encoding="utf-8"))

    assert ".claude/guardrails.md" in claude, "CLAUDE.md no longer points at the rationale file"
    assert "is the rule and this is the commentary" in guardrails, (
        "`.claude/guardrails.md` must state that CLAUDE.md wins — without it the "
        "companion file starts reading like the authority"
    )


# Every `##` section of `.claude/guardrails.md` → a phrase that must appear in
# CLAUDE.md, where the binding one-liner lives. The map is explicit on purpose:
# adding a section to the companion file fails the test until its rule is
# registered here, and registering it forces you to name the CLAUDE.md line it
# belongs to. A disclaimer sentence alone would not have caught that.
#
# The phrases are searched in the whole of CLAUDE.md rather than in one
# section, because this repository states its rules across "Important Rules"
# and "Development Workflow"; each anchor therefore carries the rule's
# OBLIGATION and not just its subject, so it cannot match some other mention.
#
# A section that carries several obligations registers all of them, not just
# the one its title is about: the delegation section adds the worktree line and
# the Edit/Write precedence to the routing rule, and a single anchor on the
# title would stay green while either of those was deleted from CLAUDE.md and
# left living only in the companion file — exactly the drift these tests exist
# to catch. The routing table itself lives in `agentic/docs/agent-operations.md`
# and is pinned there (AGENT_OPERATIONS_ANCHORS); CLAUDE.md keeps the pointer
# that makes it binding and the two `agy` prohibitions, which no session may
# miss.
GUARDRAIL_SECTION_ANCHORS = {
    "Pick the agent by the work": [
        "pick the agent by the work",
        "agentic/docs/agent-operations.md",
        "that routing is binding",
        "all `git` stays inside the agent's own worktree",
        "repo files are modified only with edit/write",
        "claude never runs `agy` itself",
        "never extract, copy, or proxy the agy login",
    ],
    "External-system writes need explicit, named authorization": [
        "explicit, named authorization",
        "permission-classifier denial anywhere in the session",
    ],
    "Long-running work reports progress proactively": [
        "never let the user be the one to ask",
        "no new commit and no message for about 30 minutes is a suspected stall",
        "after every context compaction, re-check each delegate's real state",
    ],
    "After every merge, check that the site renders": [
        "after every merge, check that the site renders",
        "`scripts/site-smoke.mjs`",
        "nothing else merges until the site renders",
    ],
    "Modify repo files only with the Edit/Write tools": ["heredocs/sed", "outranks any harness or agent-mode reminder"],
    "Resolve a merge conflict inside its markers": [
        "resolve a merge conflict inside its markers",
        "never take a whole file from one side during a merge",
        "read its report before you push",
    ],
    "Never use `git stash`": [
        "never use `git stash`",
        "the stash list belongs to the whole repository",
        "merge a pr without `--delete-branch`",
    ],
    "A gate's own exit code decides": [
        "a gate's own exit code decides",
        "`set -o pipefail`",
        "pin the old value in the tests written against it",
    ],
}


def _guardrail_sections() -> list[str]:
    return re.findall(r"^## (.+)$", GUARDRAILS_MD.read_text(encoding="utf-8"), re.M)


def test_every_companion_section_is_registered() -> None:
    """A new section in the companion file must be registered, both ways.

    Unregistered section → a rule could live only where no session loads it.
    Registered but absent section → the map grants cover to nothing and rots.
    """
    sections = set(_guardrail_sections())
    registered = set(GUARDRAIL_SECTION_ANCHORS)
    assert not sections - registered, f"unregistered sections in guardrails.md: {sorted(sections - registered)}"
    assert not registered - sections, f"registered but missing from guardrails.md: {sorted(registered - sections)}"


@pytest.mark.parametrize("section", sorted(GUARDRAIL_SECTION_ANCHORS), ids=lambda s: s[:40])
def test_companion_section_has_a_binding_rule(section: str) -> None:
    """Every obligation a rationale section elaborates is stated in CLAUDE.md."""
    claude = _flat(CLAUDE_MD.read_text(encoding="utf-8"))
    missing = [anchor for anchor in GUARDRAIL_SECTION_ANCHORS[section] if anchor.lower() not in claude]
    assert not missing, f"guardrails.md § {section!r} elaborates rules CLAUDE.md no longer states: {missing}"


# The routing obligations CLAUDE.md delegates to `agentic/docs/agent-operations.md`
# ("that routing is binding"). Each anchor carries an obligation, not a topic,
# for the same reason as above: the model of the main and the planning session,
# the model tier of each kind of subagent, the Gemini lane's limits, the check
# before a code PR opens, and the condition on a second opinion.
AGENT_OPERATIONS_ANCHORS = [
    "spend claude tokens last",
    "the main session runs on opus; the owner starts a planning session on fable when the plan matters",
    "a subagent runs on opus (`model: opus`) when it changes state outside its own worktree",
    "on sonnet for bounded work inside its own worktree that a command verifies",
    "on haiku only to read or poll",
    "escalate to fable for high-risk reviews",
    "as brief files in `~/projects/anyplot-briefs/` (a `gemini`-labelled issue only when the owner asks for one)",
    "that the owner works in his interactive agy session",
    "one package of at most 20 to 25 files per fresh agy subagent",
    "`/gemini-task`",
    "gemini pushes only its `gemini/*` branch and opens only draft prs",
    "which claude reviews before marking them ready",
    "claude never runs `agy` itself",
    "never extract, copy, or proxy the agy login",
    "checks every code pr claude opens before it opens (gemini 3.8 flash;",
    "diffs only of docs, instruction files, changelog fragments, or `plots/`, diffs under about 20 lines, and "
    "dependabot bumps excepted",
    "runs only when the owner asks for one",
]


def test_agent_operations_states_the_routing() -> None:
    """The routing CLAUDE.md makes binding by reference is actually stated.

    CLAUDE.md keeps only the pointer, so a routing rule deleted from the
    operations doc would leave CLAUDE.md pointing at a table that no longer
    says it.
    """
    operations = _flat(AGENT_OPERATIONS_MD.read_text(encoding="utf-8"))
    missing = [anchor for anchor in AGENT_OPERATIONS_ANCHORS if anchor.lower() not in operations]
    assert not missing, f"agentic/docs/agent-operations.md no longer states: {missing}"


def test_agent_operations_defers_to_claude_md() -> None:
    """The operations doc is binding only through CLAUDE.md, and says so.

    Without that sentence it starts reading as a second authority beside
    CLAUDE.md, and a disagreement between the two has no tie-breaker.
    """
    operations = _flat(AGENT_OPERATIONS_MD.read_text(encoding="utf-8"))
    assert "`claude.md` is the rule" in operations, (
        "`agentic/docs/agent-operations.md` must state that CLAUDE.md wins when the two disagree"
    )


# The `/audit` command sends each auditor to the paths its file names. An
# auditor sent to a path that is gone reports nothing about it, and so does a
# directory no auditor is sent to: in both cases the report shows a clean area
# where nobody looked.
AUDIT_COMMAND = REPO_ROOT / "agentic" / "commands" / "audit.md"
AUDITOR_FILES = sorted((REPO_ROOT / "agentic" / "commands" / "audit").glob("*-auditor.md"))

# A row of the roster table: the auditor, its surface and dimensions, its model.
# The last cell is taken as it stands, so a row with an empty or malformed model
# cell is still a roster row and fails the model pin instead of dropping out of it.
_ROSTER_ROW = re.compile(r"^\s*\| `([a-z-]+-auditor)` \|(.*)\|([^|\n]*)\|\s*$", re.M)
# A row of the prompt index: the auditor and the file that holds its prompt.
_INDEX_ROW = re.compile(r"^\| `([a-z-]+-auditor)` \| `(agentic/commands/audit/[a-z-]+-auditor\.md)`", re.M)
_AUDIT_MODELS = {"opus", "fable"}

# Top-level directories that deliberately have no auditor, each with its reason.
_UNAUDITED_TOP_LEVEL = {
    ".agents": "a link to `.claude/skills/`, which the agentic-auditor reads",
    ".design-sync": "sync scaffolding that leaves the repository after 2026-12-14",
    "changelog.d": "changelog fragments, which the changelog job checks",
}


def _audit_roster() -> dict[str, tuple[str, str]]:
    """Each auditor of the roster table with its surface cells and its model."""
    text = AUDIT_COMMAND.read_text(encoding="utf-8")
    return {name: (cells, model.strip()) for name, cells, model in _ROSTER_ROW.findall(text)}


@pytest.mark.parametrize("audit_file", [AUDIT_COMMAND, *AUDITOR_FILES], ids=lambda p: p.name)
def test_audit_command_paths_resolve(audit_file: Path) -> None:
    """Every backticked repo path in the audit command and its auditors exists."""
    missing = sorted(
        token
        for token in _candidate_paths(audit_file.read_text(encoding="utf-8"))
        if not (REPO_ROOT / token.strip("/")).exists()
    )
    assert not missing, f"{audit_file.name} sends an auditor to paths that do not exist: {missing}"


def test_audit_roster_matches_the_auditor_files() -> None:
    """The roster, the prompt index and the files on disk name the same auditors.

    The orchestration reads the roster from `audit.md` and each prompt from its
    file, so an auditor missing from one of the three is never run, or runs
    without a prompt.
    """
    on_disk = {path.stem for path in AUDITOR_FILES}
    roster = set(_audit_roster())
    index = dict(_INDEX_ROW.findall(AUDIT_COMMAND.read_text(encoding="utf-8")))
    assert on_disk, "no auditor files found under agentic/commands/audit/"
    assert roster == on_disk, f"roster table and auditor files differ: {sorted(roster ^ on_disk)}"
    assert set(index) == on_disk, f"prompt index and auditor files differ: {sorted(set(index) ^ on_disk)}"
    misfiled = {name: path for name, path in index.items() if path != f"agentic/commands/audit/{name}.md"}
    assert not misfiled, f"prompt index rows that point at another auditor's file: {misfiled}"


def test_audit_roster_names_a_model_for_every_auditor() -> None:
    """Each roster row ends in a model the routing knows.

    A workflow agent started without a model inherits the session's, so a row
    without one silently runs on whatever model happened to start the audit.
    """
    unknown = {name: model for name, (_, model) in _audit_roster().items() if model not in _AUDIT_MODELS}
    assert not unknown, f"roster rows whose last cell is not one of {sorted(_AUDIT_MODELS)}: {unknown}"


def test_every_tracked_top_level_directory_has_an_auditor() -> None:
    """A new top-level directory is read by some auditor, or exempt for a reason.

    A directory that arrives without an auditor looks clean in every later
    report, however much code it holds.
    """
    tracked = subprocess.run(
        ["git", "ls-files", "-z"], cwd=REPO_ROOT, capture_output=True, check=True, text=True
    ).stdout.split("\0")
    top_level = {path.split("/", 1)[0] for path in tracked if "/" in path}
    # The first segment of every path a roster row names. A row writes full
    # paths, so a segment that is no top-level directory is not a surface.
    named = {
        token.split("/", 1)[0]
        for cells, _ in _audit_roster().values()
        for span in _BACKTICKED.findall(cells)
        for token in span.split()
        if "/" in token
    }
    unread = sorted(top_level - set(_UNAUDITED_TOP_LEVEL) - named)
    assert not unread, (
        f"no row of the roster table in agentic/commands/audit.md names these directories: {unread}; "
        "give one an auditor, or add it to _UNAUDITED_TOP_LEVEL with its reason"
    )
    gone = sorted(set(_UNAUDITED_TOP_LEVEL) - top_level)
    assert not gone, f"_UNAUDITED_TOP_LEVEL exempts directories that no longer exist: {gone}"

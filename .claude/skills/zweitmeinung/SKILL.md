---
name: zweitmeinung
description: Get an outside second opinion on the current plan, design or diff from Google Gemini through Vertex AI (4 Carbon for second opinions the owner asks for, 3.8 Flash for the check of every code PR Claude opens; read-only tools over the repository), optionally side by side with a Fable subagent, and compare it with your own view. For Claude only; Gemini in agy never runs it. Use when the owner asks for a "Zweitmeinung", a second opinion, a Gemini or Google opinion, or a Fable and Gemini review of a plan, and for the Flash check before Claude opens a PR. Never implements anything by itself.
---

# Zweitmeinung (second opinion)

Goal: an independent critique of the current plan or change from a model family other
than yours, compared honestly with your own view. The skill gathers and compares
opinions; it never implements a suggestion on its own. The owner decides.

This skill is for Claude. Gemini in the owner's agy session sees it through
`.agents/skills/` but never runs it: it would be asking itself.

**Never run `agy` from Claude.** Google's Antigravity FAQ, and a forum reply of 2026-10-16
not marked as Google staff (discuss.ai.google.dev/t/189905), say that running the Antigravity CLI from a third-party
coding agent such as Claude Code under a consumer login (the owner's Google AI Ultra)
breaks the terms and can get the account suspended, even with the unmodified binary and
no token access. The Gemini part therefore runs through `gemini_review.py` in this
directory: Gemini on Vertex AI in project `anyplot`, location `global` (the owner's choice
on 2026-10-21; the site's own agents stay on `eu`), billed to the anyplot billing account,
where the Google AI Ultra Cloud credit ($100 a month) applies. Implementation work for
Gemini goes through briefs the owner works in his own interactive agy session
(`/gemini-task`).

## 1. Check the setup

```bash
GR="env -u GOOGLE_GENAI_USE_ENTERPRISE -u GOOGLE_GENAI_USE_VERTEXAI uv run -q --no-project --with google-genai==2.29.0 python -I $(git rev-parse --show-toplevel)/.claude/skills/zweitmeinung/gemini_review.py"
$GR check
```

- It uses the local Google Cloud login (ADC, `gcloud auth application-default login`), so
  it runs on the owner's machine, not in a cloud session. Never print or copy credentials;
  the script handles them and Gemini never sees them.
- `not reachable`: show the owner the reason line and continue with Fable alone. Do not
  fall back silently to another model.

## 2. Who reviews

**The owner's standing rules (2026-10-15, 2026-10-21, 2026-10-22, 2026-10-28 and 2026-11-16):**

- **The owner asks for a "Zweitmeinung" or a second opinion:** Fable and Gemini 4 Carbon
  (`gemini-4-carbon`, the default since 2026-11-16, thinking `high`: the owner wants it
  to think), both in parallel. Only when he asks (owner, 2026-10-28): a plan does not get
  one by default, so offer it for a large plan instead of running it. Google describes
  Carbon as its strongest reasoning model and Gemini 4 Argon, the default until then, as
  the efficient one, with faster answers and fewer tokens per turn. Argon stays one flag
  away (`--model gemini-4-argon`) for the case that Carbon is not reachable: Google's
  Vertex page restricts Carbon to verified enterprise customers in select regions, and
  project `anyplot` answered on `global` on 2026-11-16. Say in the report which model
  ran; never switch silently.
- **Every code PR Claude opens, before it opens** (`/open-pr` section 1 names the
  exceptions: docs, instruction files, changelog fragments, `plots/`, under about 20
  lines, Dependabot; nobody asks): Gemini
  3.8 Flash alone (`--model gemini-3.8-flash`; Flex PayGo turns on by itself, half
  price), so that Copilot's one round finds nothing. Flash is on probation, see step 4.
  Fable joins only for high-risk changes (security, prod data, sandbox, privacy,
  credentials) or when Gemini reports something serious.
- **A diff Gemini wrote** (`/gemini-task`): a Gemini review never counts as the
  independent review of Gemini's work. A fresh Opus subagent reviews the diff from the
  acceptance criteria alone. Fable for high risk.
- Copilot reviews every PR last, whatever ran before.

Only when the owner names other models, or explicitly asks to choose, propose 2–3 Gemini
models with AskUserQuestion, recommended option first (`--model <id>`). Never a Claude
model: the point is a foreign opinion, and Fable covers the Claude side.

## 3. Build the briefing

Gemini has five read-only tools and uses them on its own:

- `list_files`, `read_file`, `read_files` (up to 10 files in one call), `search`: the
  files git tracks in `--root` (a worktree of the code under review), plus everything in
  `--data` as `data/...`. Untracked files (`.env`, local settings), symlinks leading
  outside, and secret-looking names in `--data` never appear.
- `http_get`: GET on `https://api.anyplot.ai` only (no `/debug`, no `/mcp`, no
  redirects).

Each tool turn re-sends the whole conversation and is paid again, so whatever Gemini will
certainly need goes into the first prompt: `--diff-base <ref>` inlines the diff and the
changed files (lock files, binary files and files over 60 KB are left to the tools), and
`--attach` adds further files from `--root` or `--data`. The briefing then names what to
check rather than pasting everything. Write it into a private temp directory
(`D=$(mktemp -d)`, `$D/briefing.md`), in English:

- **Context:** what the system is, in 3–6 lines.
- **The plan or change** to review, compact (decisions the owner already took are marked
  as such; the reviewer may still challenge them, but must say so). For a diff: say that
  it and the changed files follow the briefing.
- **Where to look:** the paths and live endpoints the critique centres on.
- **Questions:** the specific points you want challenged.
- **Requested output:** verdict (sound / sound with changes / rethink); findings ranked by
  severity with `path:line` evidence and a concrete fix; what it would do differently;
  claims it could not verify marked as such. Plain text, under about 1,000 words.

Other prefetched material goes into `$D/data/`: files from outside the repository,
read-only SELECT results, build logs, PR threads; `--attach` the parts Gemini will
certainly read. Strip personal data (feedback messages, emails, IP hashes) and never put
a secret there; the script refuses obvious secret file names in `--data`, but the content
is your responsibility.

**A diff over about 60 KB is attached, not inlined.** Check the size first
(`git diff origin/main...<ref> | wc -c`). Above about 60 KB, `--diff-base` puts so much
into every turn that the run can end on its input budget before it answers: on
2026-10-31 a 90,000-character diff cost $0.30 and returned "no answer: input budget" at
about 99k tokens per turn. Leave `--diff-base` out, write the diff without fixtures, docs
and changelog fragments to `$D/data/<slug>.diff`, attach it, and tell Gemini in the
briefing to review from it with at most six tool calls. Run it from the repository root,
since the pathspecs are relative to the current directory:

```bash
git diff origin/main...<ref> -- . ':(exclude)docs' ':(exclude)changelog.d' ':(exclude,glob)**/fixtures/**' \
  > "$D/data/<slug>.diff"
```

One attachment holds at most 300,000 bytes; split a larger diff by directory.

**`--attach` paths resolve against your current directory, not against `--root`.** The
script accepts a path only if it resolves to an existing file inside `--root` or
`--data`, and shows it to Gemini as `path/in/repo` or `data/<name>`. Anything else ends
the run with exit 2 before the first model call, and the round trip is lost: on
2026-10-29 `data/pr3b.diff` ("attachment is not a file") and `agents/anyplot/data/kinds.py`
("attachment lies outside --root and --data") were both resolved in the shared checkout.
Pass absolute paths (`"$W/agents/…"`, `"$D/data/<slug>.diff"`), and write each file
before the run starts.

Gemini's safety filter refuses prompts that read like attacks (finding or using tokens,
probing isolation); the script then exits 3 with a `block_reason`. Rephrase as a review
question; for real security probing use Fable.

## 4. Run the second opinion

For a change under review, point `--root` at a throwaway detached worktree of its head.
Flex gets 5 minutes per run. Once its turns add up to that, or one times out or meets a 429
or 5xx, the rest of the run goes online (`flex_fallback` in the summary, the wait per turn
in `per_turn_seconds`). Run the review in the background:

```bash
mkdir -p "$D/data"
W="$D/wt" && git fetch -q origin && git worktree add -q --detach "$W" <ref>
$GR [--model gemini-3.8-flash] review --briefing "$D/briefing.md" --root "$W" --diff-base origin/main \
  --data "$D/data" --out "$D/gemini.md" > "$D/gemini.json"
echo "exit=$?"
git worktree remove --force "$W"
```

`--model` goes before `review`. For a plan without code changes, `--root` is a worktree
of `origin/main`, or the current branch's worktree, which the tools only read.

A container run against the review worktree, such as a renderer image a Fable reviewer
starts to reproduce a finding, writes as root unless told otherwise, and the root-owned
files it leaves (a `__pycache__` on 2026-10-31) make `git worktree remove --force` fail
with "Permission denied". Mount the worktree read-only (`-v "$W":/w:ro`) or run the
container with `--user "$(id -u):$(id -g)"`. If it already happened, hand the files back
through the same image, then remove the worktree:

```bash
docker run --rm --network none --user 0 -v "$W":/w --entrypoint chown <image> -R "$(id -u):$(id -g)" /w
git worktree remove --force "$W"
```

- **Exit 0:** read `$D/gemini.md`. `$D/gemini.json` holds turns, tool calls, token counts
  (also per turn, to see the cache hit rate), `traffic_type` (`ON_DEMAND_FLEX` confirms
  Flex) and `est_cost_usd` at Vertex list price for `global`, per 1M tokens: Carbon and
  Argon $4 / $20 / cached $0.20; Flash $1.50 / $7.50 / $0.15, and half of that when
  every turn ran on Flex. `model_version` names the model that answered.
- **Exit 2:** setup or input problem; the message says which. **Exit 3:** blocked, or no
  answer (the model kept calling tools after the budget). **Exit 4:** the answer stopped
  early (`finish_reason`); use what is there and say so.
- **Bounds:** 8 tool turns and 600k input tokens summed over all turns (`--max-turns`,
  `--max-input-tokens`). Then the tool responses tell Gemini to answer from what it has
  (`stopped_by`), and two more tool calls at most are refused before the run ends.
- **Cost, from the ledger's runs of 2026-10-21 to 2026-10-31:** Flash, 40 runs, $0.07 to
  $1.14 per review, median $0.27, the middle half $0.13 to $0.32; Argon, 16 runs, $0.35 to
  $1.64, median $1.21, the middle half $1.01 to $1.31. The six Flash runs above $0.70 all
  summed 0.8 to 1.4 million tokens over their turns, so a large diff, not the model, sets
  the price. The owner's account merges about 8 PRs a day, so routine reviews must stay
  cheap. Carbon costs the same per token as Argon and thinks longer: on a briefing of
  24,000 tokens at thinking `high`, two runs thought for 23,000 and 28,000 tokens, took
  412 and 496 seconds, and cost about $0.60 and $0.70 (2026-11-30).
- **A long silence is normal, and the connection survives it.** Until 2026-11-30 no request
  that took longer than about 240 seconds ever came back: of 1,307 recorded turns in 221 runs,
  none lies between 240.3 and 900 seconds, and the six above 900 are a timeout plus a shorter
  second or third attempt. A connection without traffic was dropped on the way after about
  four minutes, and the request then sat out its 900 seconds, up to three times over. That is
  why Carbon "hung" on most briefings. The script now sends TCP keepalive probes. The proof
  was one prompt sent three times at the same moment: with probes it answered after 412
  seconds, streamed after 496 seconds, and without probes nothing had arrived after 1,500
  seconds, so a longer timeout doesn't help. The review that had failed three times then
  answered, its last turn after 489 seconds. A turn of ten minutes is therefore no hang. A
  `ReadTimeout` comes after 15 minutes and is a real one: say so and fall back to Argon.
- **A large diff gets one question per run.** On 2026-11-02 Flash at thinking `high` gave
  no output on an attached diff of about 75 KB, twice; `--no-flex --thinking medium
  --max-turns 3` answered in about 3 minutes. On 2026-11-29, on a branch of 4,000 lines,
  two whole-diff runs ended at the output limit, and one question per run with one or two
  attached files, `--thinking low --max-turns 2`, and "no tool calls" in the briefing
  finished five times out of five. Every finding of those five runs was wrong when checked
  against the code, so check each claim before you act on it.
- **All attachments follow one `--attach`.** The flag takes a list, and a second `--attach`
  replaces the first list.
- **Flash is on probation.** The owner's decision on 2026-10-22: measure it on real PRs,
  with no extra test runs. On every PR Flash reviewed, once Copilot's review is in, add
  `copilot_findings` (the real ones) and `matched_copilot` (how many of those Flash also
  had) to that run's ledger line. Since 2026-10-28 Flash runs before the PR opens and its
  findings are fixed first, so `copilot_findings` counts what Copilot still raises after a
  Flash pass, and `flash_fixed` how many Flash findings were fixed before the PR opened.
  After about 10 PRs, report the balance to the owner.
- **Ledger:** append one JSON line to `~/.claude/team-ledger.jsonl`: `date`, `repo`,
  `task`, `lane` (`gemini-review` or `fable-review`), `model`, `gemini_tokens` (prompt +
  output + thoughts), `est_cost_usd`, `claude_tokens`, `findings` (count),
  `true_positives` (findings you verified).

Fable (when step 2 calls for it): spawn a subagent with `model: "fable"` and the same
briefing. It may also read the repository read-only, in a detached worktree it removes
afterwards. Run it in parallel with the Gemini call, and note its token use from the
completion notification for the ledger. A Fable subagent can finish without delivering its
report, and its write of a report file can be refused, so ask for both in the brief: "write
the complete report to <scratch path>; if that write is refused, put the complete report in
your final message".

## 5. Report

Summarise each opinion in a few bullets, then compare:

| Point | You | Gemini | Fable |
|---|---|---|---|

- **Agree:** what all sides see the same way.
- **Disagree:** where they differ, and why you think so. Verify claims against the code
  before you accept them; drop what you cannot substantiate.
- **What I would adopt:** concrete changes, ranked, each with its reason.
- **Open decisions for the owner:** phrased as option questions (AskUserQuestion), with
  your recommendation first.

Write the report in the owner's language. Nothing is implemented automatically; changes
only follow the owner's decision. If the work later goes into a PR, the Copilot review
there is the third, independent check; do not skip it because a second opinion exists.

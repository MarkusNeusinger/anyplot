# Guardrails — the long version

`CLAUDE.md` states each working rule as one line: the rule and its shortest
reason. This file holds what does not fit there — the incident that produced
the rule, the recipe it implies, the numbers that make it credible.

The split exists because `CLAUDE.md` is loaded into **every** session, so its
cost is paid on every turn, while a retro narrative is needed only when
someone actually hits the situation. Nothing here is a new rule. If this file
and `CLAUDE.md` ever disagree, `CLAUDE.md` is the rule and this is the
commentary that fell behind.

Sections follow the order in which `CLAUDE.md` states the rules.

---

## Pick the agent by the work

Owner directive, 2026-08-11, refined 2026-08-16, 2026-10-21, 2026-10-28, and
2026-10-29. The binding routing this section comments on is
`agentic/docs/agent-operations.md`, which `CLAUDE.md` points to.

**The lanes (2026-10-28).** The Anthropic weekly limit runs out long before
the owner's Google AI Ultra quota, so the work is split by what it needs, and
work that Google's quota can do goes there first.

| Work | Who | Why |
|---|---|---|
| The main session | Opus; Fable when the owner starts a planning session on it | Fable plans; execution then runs in an Opus session |
| Subagent that changes state outside its worktree (`gcloud`, `gh` writes, labels, merges, prod) or makes judgment calls | Opus | Owner: he does not trust the smaller models with writes |
| Subagent with bounded work inside its own worktree, verified by a command it runs | Sonnet | Cheaper for work whose result a command checks; never writes outside its worktree |
| Reads or polls with credentials (CI, deploys, `gh`/`gcloud` state); creates Todoist tasks | Haiku | Cheap; never changes state |
| High-risk reviews (security, prod data, sandbox, privacy); genuinely hard reasoning | Fable | About 2.5 times Opus per token at API prices, so only where it pays |
| Larger steps and long refactors, and the main driver once Claude tokens run low late in the week | Gemini, in the owner's interactive agy session, through a brief file in `~/projects/anyplot-briefs/`, one package of at most 20 to 25 files per fresh agy subagent, independent packages in parallel (`/gemini-task`) | The owner decides what runs without asking; Gemini pushes a `gemini/*` branch and opens a draft PR; Claude reviews it, marks it ready, and follows it through |
| Check of every code PR Claude opens, before it opens; not for diffs only of docs, instruction files, changelog fragments, or `plots/`, under about 20 lines, or Dependabot (owner, 2026-10-29) | Gemini 3.8 Flash through Vertex AI in project `anyplot`, location `global`, on Flex PayGo (`/zweitmeinung`) | Copilot gets one round per PR, so its findings should already be fixed; half price on Flex, median $0.27 per review ($0.07–1.14 over 40 runs to 2026-10-31) |
| Second opinion, only when the owner asks for one | Fable and Gemini 4 Carbon side by side (owner, 2026-11-16; Gemini 4 Argon before that and as the fallback), Carbon on the same Vertex route with thinking high | Stronger across files; Carbon is Google's strongest reasoning model at Argon's price per token and spends more tokens per turn. Argon's median was $1.21 per run ($0.35–1.64 over 16 runs to 2026-10-31); Carbon has no ledger runs yet. Both Gemini lanes are paid per token and covered by the $100 monthly Google Cloud credit that comes with Google AI Ultra; Gemini reads tracked repository files, prefetched data, and the public API through read-only tools, with no shell and no credentials |

The pipeline's model choices are separate. Sonnet's lane is narrow on purpose:
it never runs `gh` writes, `git push`, or `gcloud`, and a task whose result no
command can check goes to Opus.

**Briefs instead of issues for Gemini (owner, 2026-10-29).** Every Gemini task
used to need its own `gemini`-labelled issue; the owner wanted to hand over
larger packages with less ceremony. A second opinion (Fable and Gemini 4
Argon) rejected a pasted work order: it exists nowhere durable until Gemini's
first push, and Claude's review would read Acceptance from Gemini's own PR
text. So Claude writes a read-only brief file into `~/projects/anyplot-briefs/`,
outside both checkouts: Gemini cannot commit it by accident, and the Acceptance
it is judged against is not in the tree it edits. The read-only bit only stops
an accidental edit, since agy runs as the same Unix user (Copilot on #12458);
the skill's rule that Gemini never edits a brief carries the rest. The draft PR
carries a copy, and Claude deletes the file after the merge. An issue remains for a task the owner wants in the public
backlog. Both reviewers also found that the skill fed every issue comment to
Gemini, while it already filtered PR comments to the owner's; issue comments
are filtered the same way now. Packages stay at 20 to 25 files per fresh
session because of the 2026-10-24 drift (a convention dropped for 76 files
after about 22).

**Gemini scales out with agy subagents (owner, 2026-10-30).** The owner wanted
Gemini to scale when there is work for several agents. Research against the
Antigravity docs on 2026-10-30 found two mechanisms. Subagents
(`invoke_subagent`) run concurrently in the background, start without the
parent's conversation, can each get an isolated Git worktree, and report back
to the parent; agy deletes that worktree when the subagent ends. `/teamwork`
runs a fixed team of roles (coordinator, orchestrator, workers, critics,
auditors) on paid plans, but in its own folder `~/teamwork_projects/<project>`,
with no branches or PRs in its docs, so it does not fit work on this
repository. So independent packages go to one subagent each, at most eight at
a time (the docs give no concurrency limit and no quota figures; the owner
says when the quota runs short), each pushing its own `gemini/<slug>-<k>`
branch before it ends. The coordinator merges them into one branch and opens
one draft PR per task, not one per package: every PR costs a Copilot round, a
changelog fragment, CI, a merge, and a deploy (owner, 2026-10-30).
Running agents in parallel inside the owner's own agy session is a documented
product feature; what Google's FAQ forbids is a third-party agent such as
Claude Code driving agy under the consumer login.

**Google Jules, 2026-10-28 to 2026-10-29 (retired).** For two days Google
Jules took credential-free tasks of about 30 minutes through its official MCP
server: 300 tasks a day on Ultra, each counted once whatever it consumed, PRs
only into a `feature/*` branch, which Claude merged. The tasks paid off only
when a command could verify them. Claude's share was the prompt, every watch
event (each one a Claude turn), and the review, and on 2026-10-29 only three of
nine page-split variants kept their page unchanged. Flash beat Gemini 3 Pro on
the same prompts, Pro opening an empty commit and committing helper scripts.
The same day Google announced that Jules takes no new sessions after
2026-11-11 and shuts down on 2026-12-31, and the owner removed the lane. Two
things outlast it: the CI rule below, and the checks that prove a refactor
left behaviour unchanged, now in `/gemini-task`.

**CI tests run without production credentials (2026-10-29, 2026-12-22).** The Fable
second opinion on the lane found that `ci-tests.yml` logged in to GCP, started
the Cloud SQL proxy, and put the database password into the environment for
every PR author but Dependabot. A Jules PR therefore ran its tests with
production database access the moment it opened, before Claude had read a line,
and Jules reads a public repository where an issue can carry a prompt injection.

Skipping the login steps was not enough, as Copilot's review of #12429
pointed out: a job with `id-token: write` lets any code in it mint a GitHub
OIDC token and trade it at the Workload Identity provider itself. So the fix
has to move the permission, not just the steps. The first one put every GCP
step into the `Run E2E Tests` job and skipped that job for a list of bot
authors. A list has to be right for every author still to come, and the
December audit found an author it lacked, so the credentials went instead:

- No job in `ci-tests.yml` has `id-token`, a GCP login, or a database secret.
  `Run E2E Tests` starts a throwaway `postgres:18` service container, as
  `ci-migrations.yml` does, and runs for every author, so a Dependabot bump
  that breaks PostgreSQL access now turns red before the merge. The author
  list only withholds the Codecov token.
- `ANYPLOT_REQUIRE_POSTGRES=1` fails that job when the container is missing.
  Until then an unreachable database skipped every e2e test and the required
  check stayed green.
- `ci-image.yml`'s `renderer-image`, the only `ci-*.yml` job with `id-token`,
  never runs for a PR by Google Jules or `claude[bot]`, and its Artifact
  Registry login skips Dependabot PRs.
- The price: no CI test connects to Cloud SQL anymore. The deploy smoke in
  `api/cloudbuild.yaml` still checks that a new API revision reaches it
  before the revision gets traffic.

`TestCiHoldsNoProductionCredential` in `tests/unit/workflows/test_workflows.py`
pins the permissions, the secrets, the push branches, the author conditions,
and the container. Those conditions name the PR author, because
`github.actor` alone is not enough: on Jules branches most runs showed the
repository owner as the actor, and it changes with whoever pushes last. Jules's
name stays in the conditions until Jules shuts down on 2026-12-31, because
closing a Jules PR wakes its session, which can push again.

**No CI on pushes to `feature/**` (2026-10-29).** The PR-author conditions had
a gap the first feature-branch run exposed within the hour. Jules names its
own branch after the one it starts from (`feature/head-metadata-dedup-<session
id>`), and `ci-lint`, `ci-tests`, `ci-migrations`, and `ci-image` also ran on
every push to `feature/**`. A push run has no PR, so no author, and the
pusher is the repository owner, because Jules pushes with the owner's GitHub
grant. The `renderer-image` job of that push run got its GCP login before
Claude cancelled it; only code Jules had not touched ran with it. Since then
`feature/**` is gone from every push trigger, so a feature branch and Jules's
branches under it get CI only through pull requests, or from a run that
someone starts by hand. Such a run has no PR author either, so read the branch
before you start `ci-image` on it. Since 2026-12-22 a push starts `ci-tests`
and `ci-image` on `main` only.

**Why not headless Gemini implementation.** Measured on 2026-10-21:

- **Commands would run unattended.** `agy -p` cannot ask for permission, so
  letting Gemini run commands needs `--dangerously-skip-permissions`. On this
  machine that means unattended commands with the owner's credentials.
- **A container does not fix it.** agy's login is a `cloud-platform` token of
  an account that is project owner, so copying it into a container moves owner
  rights in with it. A hostname allowlist does not confine it: Google front
  ends route by the `Host` header, so a request sent to
  `daily-cloudcode-pa.googleapis.com` with `Host: sqladmin.googleapis.com`
  reaches Cloud SQL Admin.
- **The token broker hit the terms.** A broker that kept the token outside the
  container worked technically. It breaks the Antigravity terms (section 6:
  third-party tools or proxies accessing the service), for which Google
  suspended accounts in 2026, so it was removed the same day.

So nothing extracts, copies, or proxies the agy login.

**Why Claude never runs agy (2026-10-21).** Until that day Claude ran
read-only `agy -p` for second opinions. Google's Antigravity FAQ says that
wrapping `agy` inside third-party coding agents is not supported under
consumer plans, and that using third-party tools such as Claude Code to access
Antigravity can get the account suspended. A forum reply on 2026-10-16 (Google
AI Developers Forum, topic 189905) answered a setup like ours with "No under
consumer plans", even for the unmodified binary run as a local subprocess
without touching the token; a check on 2026-10-30 found it is not marked as a
Google staff reply, so the FAQ is the authority. Only the owner's own scripts
and CI are allowed. For third-party agents Google recommends calling Gemini models
through Gemini Enterprise (Google Cloud) or a Google AI Studio API key. So
second opinions call Gemini through Vertex AI, which is plain Google Cloud
usage, and only the owner starts agy, for `/gemini-task`.
The site's own agents stay on the `eu` location; second opinions use `global`,
which is 10 % cheaper and the only location with Flex PayGo.

**What the Vertex route costs (2026-10-21 and 2026-10-22).** The first Argon
review cost $1.01, and the owner's account merges about 8 PRs a day, so
routine reviews moved to Flash. Every tool turn re-sends the whole
conversation, so the cost is mostly turns:

- `--diff-base` puts the diff and the changed files into the first prompt, and
  `read_files` reads several files in one call.
- The tool configuration stays the same on every turn. A last turn without
  tools lost Vertex's implicit cache, and Flash kept calling tools anyway.
- Flex PayGo halves the price of 3.8 Flash; Argon has no Flex. Flex gets 5
  minutes per run, then the run goes online. The SDK retries timeouts too, so
  one review waited over an hour on 15-minute attempts on 2026-10-22, and
  with 5 minutes per request the next one still ran for over 25 minutes.
- Not worth it: explicit caching (not offered for Argon), Batch (asynchronous,
  up to 24 hours), the Interactions API (the history is still processed and
  paid), and pruning old tool output (it breaks the cached prefix).

**Long agy tasks run unattended (owner, 2026-10-22).** The owner trusts Gemini
in his own session to keep to the rules as he trusts Claude, so for a long task
he lets it run tests and builds without asking. That is his interactive use of
his own account, not automation around it. The clone holds no `.env`, and agy
starts with a minimal environment.

Escalation is for judgment calls, not for every detail. Within its briefed
scope a delegate decides routine matters itself and documents them; otherwise
delegation gains nothing. What comes back to the main loop, which keeps the
overview, is anything that changes scope, contradicts the brief or the docs,
or would be expensive to redo. Say that split explicitly in the prompt:
decide-and-document versus return-as-finding.

**Two lines every brief carries** (2026-09-05). A delegate reads `CLAUDE.md`
like anyone else, but it also receives harness reminders that arrive LATER in
its context and therefore read as the more recent instruction. In auto mode
one of them prescribes editing files through `sed`, heredocs and short
scripts. In the sibling repository three agents in one day followed it against
the Edit/Write rule, two of them for the single-token `sed -i` that fills the
PR number into a changelog fragment — the same fragment format this repository
uses. A fourth ran `git checkout -b` in the SHARED checkout, which moves a ref
the owner's own working tree is sitting on. So spell both out in the brief, in
the brief's own words:

1. Repo files are modified ONLY with Edit/Write — `CLAUDE.md` wins over the
   auto-mode reminder.
2. All `git` happens in the agent's own worktree; the shared checkout is left
   on the branch it was found on.

Neither is new policy. Both are precedence a brief has to make explicit,
because an agent cannot infer precedence from the order messages arrived in.

**What else a brief says, from what went wrong without it.**

- **Scratch files carry the agent's name.** Subagents of one session share one
  scratchpad directory. On 2026-12-05 one agent's `check.sh` overwrote a
  sibling's `check.sh` in the middle of a run, and a helper that a sibling
  replaced runs against the wrong worktree with results that look plausible.
  Prefix every scratch file with the package or agent name, and read a helper
  again before you trust its output after a long run.
- **Every owner decision known at spawn time goes into the brief.** On
  2026-11-01 six follow-up messages reached a busy delegate only after it had
  opened its PR on the old brief. For a later scope change, ask the delegate
  to start its reply with "received", and before merging check the branch for
  each added item instead of trusting the report.
- **A delegate waits in the foreground.** Background watchers, monitors and
  task notifications don't reliably wake an idle delegate: on 2026-11-02 four
  agents sat idle for over 5 hours, and on 2026-11-09 one sat for two hours
  while CI went green and the review arrived. Brief a delegate to wait with
  bounded foreground loops (`gh pr checks <n> --watch`, polling an output
  file) and to fetch the review itself. A wait on `pgrep -f <script>` never
  ends, because the waiting shell's own command line carries the pattern.

**One builder per scope, and one message per round** (2026-10-31 retro). The
review-fix rounds of a change stay with the builder that wrote it: it already
holds the context, and a fresh agent would spend its first hour rebuilding
it. New scope gets a new delegate on a fresh worktree instead of being fed to
a long-lived one instruction by instruction. In the session of 2026-10-28 to
2026-10-31, four builders that were steered that way (`ci-auth`,
`js-page-export`, `pb1-exec`, `pb2-serve`) grew to 11 to 19 MB of transcript
with two compactions each. Every message to an idle delegate also costs the
main loop a turn when the hand-back arrives: 67 messages drew 28 hand-backs
and at least 14 main-loop turns that only acknowledged an idle notice. So
collect what a delegate needs to hear, review findings and corrections
together, and send it as one message.

## External-system writes need explicit, named authorization

The rule is the asking. This section is about what to hand over once the
answer is yes and the agent still cannot run the command itself.

Some prod runbooks are refused by the harness permission classifier rather
than by the owner — the `gcloud run services update` plus `update-traffic`
pair that arms the site's origin gate is one, observed 2026-09-04. Reaching
for a different phrasing of the same command is the wrong move: the classifier
is not an obstacle to route around. Stopping half-way is not the danger
either, when the runbook is built for it — the pair in
`infra/cloudflare/README.md` § "Arming, in full" stages the new revision and
promotes it by name, so a config that fails to render leaves the revision
never ready and traffic on the old one, which the README calls a safe failure
and the reason its step 4 is not optional. The real danger is reading the
STAGED revision as the finished one and reporting an arm that never took
traffic.

The pattern that works: write the runbook as ONE script in the scratchpad —
never into the repo — and hand the owner a single line to paste:

```
! bash /tmp/…/scratchpad/arm-origin-gate.sh
```

The script does the whole pair under `set -euo pipefail`, echoes what it is
about to change, and ends by reading the state back — for that gate, the
`x-origin-gate` response header AND `status.traffic`, because only the second
says which revision answered. Rules for it: one action per script, and no
secret values in its output.

**The reverse direction is its own script, not the same one with a flag.**
`infra/cloudflare/README.md` § "Rolling back" is explicit about why: a
rollback has to run in the worst state the service can be in, which includes
the secret having been disabled during the incident — so it never looks the
SECRET up. It still resolves the serving revision and its image, because it
has to; what it must not do is depend on anything the incident may have taken
away.

Afterwards, VERIFY from the session with a read the agent is allowed to make,
instead of trusting a "done" in chat. A runbook that shipped this way belongs
in the owning README, so the next round starts from a reviewed text rather
than a fresh improvisation.

**A denial binds the whole session, delegates included** (2026-10-31). The
classifier refused a delegate's download of `actionlint`. The main loop then
asked the same delegate, in a batch of instructions, to try it through a
Docker image instead, "and if that is blocked too, say so and I run it". The
classifier refused that message itself as an auto-mode bypass, at 15:02 UTC.
The harness's own guidance speaks of denials "in your session", which reads
as if a peer were a fresh start; it is not, because the peer runs under the
same owner's permission decision. So a denial anywhere in the session is
final for every agent in it. The next step goes to the owner: the exact
command for a named yes, or a `!` line to run. Here the owner said yes and the
pinned image ran at 15:09.

**Console wizards: a private artifact the owner's own browser agent follows**
(2026-10-31). Some setups exist only as clicks in a vendor console, such as
the Claude Console workload identity federation for CI. The WSL session has
no Chrome tools, so when the owner asked it to set this up through Claude in
Chrome, it could not. What worked: write the steps as a private artifact,
each field name copied from the vendor's documentation rather than recalled,
with the values to enter and the result to paste back. The owner handed the
link to Claude in Chrome in the owner's own browser, which clicked through
the wizard, and the result came back about 10 minutes after the request (14:37 to
14:48 UTC).

## After every merge, check that the site renders

Owner rule, 2026-10-22, after an outage nothing caught.

**What happened.** A Dependabot batch merged nine PRs in an afternoon, one
lock file at a time, each with green checks. One of them, vite 8.0.16 to
8.1.6 (#12225), deployed at 17:55 UTC. Rolldown 1.1.5 put its CJS-interop
runtime helper into the app's `theme` chunk, which imports `mui`, while
`mui` imports the helper back. The chunk cycle left the helper undefined, the
bundle threw `TypeError: t is not a function` at module load, and every page
on anyplot.ai rendered blank. Every PR check passed, including "Build app
image and smoke the origin gate", which proves nginx serves the shell but
never runs the JavaScript. The deploy was green too. The site stayed blank for
about 45 minutes; a cloud session found the cause and shipped vite 8.3.5
(#12235), which emits the helper as its own `rolldown-runtime` chunk.

**The check.** `scripts/site-smoke.mjs` loads `/`, `/plots` and
`/scatter-basic` in headless Chromium and fails on a status other than 200,
an uncaught page error, or a `#root` with next to no text; it also checks
`api.anyplot.ai/health`. It takes about two seconds. The recipe is in
`/open-pr` §4. Run against a build of the broken commit, it fails exactly as
the outage did; against a healthy one it passes, with the CORS error of a
foreign origin reported as a warning only.

**Two layers.** The `app-image` job of `ci-image.yml` runs the same script
against the built container before the merge, so a bump that breaks the boot
fails its PR. It runs when the container's inputs change (`package.json`,
`yarn.lock`, `vite.config.ts` and the like), not for `app/src` edits, and it
cannot see what only production has: the CDN, the origin gate armed, the real
data. The post-merge run covers those, and every merge that never builds the
container.

**Why after every merge.** A merge that touches no `app/` file can still
break the site through the API, a Cloudflare rule, or a data change, and the
run costs seconds. A `FAIL` stops further merges until the site renders,
because each extra merge widens the set of suspects and the revert.

## Long-running work reports progress proactively

**What happened (2026-10-30).** The `plot-all-pill` builder wrote "The gates
are still running (test and build); waiting for them to finish" at 12:09 UTC
and ended its turn on that line, without a commit and without a report; it
never woke again. The context compaction at 16:27 UTC summarised it as "still
working on the Flash fixes", and the main loop trusted the summary, which is
the only thing that survives a compaction. The main loop itself made no entry
between 17:48 and 19:46 UTC. At 19:46 the owner asked "läuft wirklich noch
was?" ("is anything really still running?"), and the answer at 19:50 was that
nothing had run since midday. The changes in the worktree were nearly
complete; the main loop finished them into #12478. On 2026-10-31 at 16:08 the
owner was again the first to say that work had gone idle ("es ist einiges
idle weiter").

**The check.** About 30 minutes with no new commit and no message from a
delegate is a suspected stall. So is any "still working" that a compaction
summary hands over. Before repeating one, read the delegate's real state:

```bash
# ListAgents first: is it listed, busy or idle?
git -C <worktree> log -1 --format='%ci %h %s'   # its last commit, and when
git -C <worktree> status --porcelain | head     # uncommitted work it may have left
```

Idle, with no commit since the brief and changes left in the worktree,
means stopped, whatever the summary says. Report it to the owner at once,
with that evidence, and then either send the delegate one message that
resumes it or take the work over. A delegate that ended its turn "waiting
for" its own background job is the pattern to look for: nothing guarantees
it is woken when the job finishes.

## Modify repo files only with the Edit/Write tools

Appending with `>>` counts — appending at the end of a file is exactly the
forbidden path, however little it feels like editing.

When a Bash command legitimately mutates a tracked file (a formatter, codegen,
`git checkout`), read the file again before the next edit; stale-state errors
cascade otherwise.

The moment this rule gets broken is when an edit ANCHOR fails — "string not
found", "file modified since read". The answer is a fresh targeted read plus a
longer anchor, never a regex rewrite from a heredoc. The other moment is a
change small enough to feel exempt: a one-token substitution reads like a
`sed` job, and `sed -i` on a changelog fragment is how three delegated agents
in one day broke the rule in the sibling repository (2026-09-05). Size is not
the criterion; the tool is.

The exemptions are narrow and stated in `CLAUDE.md`: GitHub Actions workflows
and codegen scripts write files by design. An interactive session is never one
of those.

---

## Resolve a merge conflict inside its markers

`git checkout --ours <file>` and `--theirs <file>` answer a conflict by taking
the whole file from one side. The conflict goes away, and so does every hunk
the other side changed in that file without a conflict: git had already merged
those, and the command throws that merge away. Nothing fails afterwards. The
file is valid, the tests pass, and the merge commit reads as "kept our
version".

On 2026-11-17 a merge of `main` into a feature branch resolved one conflicting
line in `docs/concepts/agent-network.md` that way, after comparing only that
line. Three passages that #13145 had added to the same file that morning were
gone, and the branch merged as #13163. Another session noticed the missing
text, and #13164 restored it the next morning. An audit of the 52 merge
commits on that session's branches found no second file.

The recipe:

1. Resolve inside the markers: open the file, keep what both sides meant in
   each conflict, and delete the markers.
2. After a merge that had a conflict, run the audit from the branch's worktree
   and read what it prints:

   ```bash
   python3 .claude/skills/open-pr/scripts/merge_audit.py origin/main
   ```

   It redoes every merge commit of the branch mechanically and compares the
   result with what was committed:

   - `DROPPED OUTSIDE A CONFLICT` is a line one side added in a hunk that
     merged cleanly and that the result no longer has: the mark of a whole
     file taken.
   - `CHANGED BY HAND OR A SIDE TAKEN` is a file without any conflict that
     still differs from the mechanical merge.
   - `resolved against …` lists lines of the conflict itself, the
     resolution's own choice.
   - `CONFLICT WITHOUT MARKERS` is a change against a deletion, a rename or a
     binary file, and `CONFLICTED SUBMODULE POINTER` a pointer into another
     repository: the audit names both and leaves the comparison to you.

   Exit code 1 means there is something to look at, not that the merge is
   wrong: a test adapted to the other side's new function signature shows up
   as changed by hand and is right. Exit code 2 means the audit did not run.
3. Count what a merge changed with `git diff --numstat`. A grep for lines that
   start with `+` or `-` misses Markdown bullets, which start with `-`
   themselves.

`--ours` and `--theirs` do nothing to a path that has no conflict, so they
cannot be used to "take our side" of a cleanly merged file either; that is
`git checkout HEAD -- <file>`, and the audit reports it.

---

## Never use `git stash`

The stash list belongs to the repository, and every worktree reads and writes
the same one. On 2026-11-18 a delegate ran `git stash push -- <file>` on a
clean file in its own worktree. Nothing was stashed, so the `git stash pop`
that followed applied the repository's old `stash@{0}`, a work-in-progress
state on `main` from long before, into the delegate's worktree, with conflicts
in 20 paths. The pop stopped at the conflicts, so the stash stayed in the list
and nothing was lost. The same thing happened to another session the next day.

What to do instead:

- To read old code, use `git show <commit>:<path>`.
- To run old code, export it: `git archive <commit> <paths> | tar -x -C <scratch dir>`.
- After such an incident, check `git stash list`, the worktree's
  `git status --porcelain`, and that its diff holds only its own files.

A delegate's brief says this in its own words, like the two lines every brief
carries.

`gh pr merge --delete-branch` is the second trap of a worktree. Run from a
worktree that has the PR's branch checked out, it deletes the local branch and
checks out `main` there, and the next merge elsewhere fails with "'main' is
already used by worktree". The repository deletes the remote branch itself, so
merge without the flag and remove the merged worktree as `/open-pr` §4
describes.

---

## A gate's own exit code decides

On 2026-11-17, before #13145 merged, two things nearly let a red state
through.

`uv run pytest … | tail -3` exits with the status of `tail`. A background run
reported "exit code 0" with "2 failed" in its last line. Nothing was pushed,
because the line was read. Run a gate so that its own exit code decides: use
`set -o pipefail`, or write the output to a file and exit with the gate's
code. Read the count line as well.

The second was a default that flipped. The reply figure check changed its
default from `enforce` to `log`. With the test module on the new default, 16
of its 57 tests failed, and 41 stayed green without testing `enforce` any
more. Two tests in another file relied on the old default too, and only the
whole suite showed them. So when a default changes:

1. Pin the old value for the tests that were written against it (an autouse
   fixture in the module).
2. Add tests for the new default.
3. Run the whole suite.
4. Try the pin the other way round once, to see how many tests depend on it.

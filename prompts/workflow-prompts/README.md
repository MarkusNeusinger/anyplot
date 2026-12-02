# Workflow Prompts

Centralized prompt templates for GitHub Actions workflows that invoke
`anthropics/claude-code-action@v1`.

## How prompts are wired

Each workflow embeds a short `prompt:` block under the Claude action that does
two things:

1. Tells Claude to read the relevant prompt file from disk (the bulk of the
   instructions live there, version-controlled separately from the workflow YAML).
2. Lists per-run variables (`LIBRARY`, `SPEC_ID`, `PR_NUMBER`, `ATTEMPT`, …) as
   plain bullets that Claude treats as context — there is no `sed`-substitution
   step, the variables flow into the prompt YAML at workflow runtime via
   GitHub Actions templating.

Example (from `.github/workflows/impl-review.yml`):

```yaml
- uses: anthropics/claude-code-action@<sha>  # v1
  with:
    # Exactly one credential, from the job's "Resolve Claude credentials" step
    # (docs/workflows/overview.md#claude-credentials)
    anthropic_api_key: ${{ steps.claude_auth.outputs.mode == 'api' && secrets.ANTHROPIC_API_KEY || '' }}
    claude_code_oauth_token: ${{ steps.claude_auth.outputs.mode == 'subscription' && secrets.CLAUDE_CODE_OAUTH_TOKEN || steps.claude_auth.outputs.mode == 'subscription-2' && secrets.CLAUDE_CODE_OAUTH_TOKEN_2 || '' }}
    anthropic_federation_rule_id: ${{ steps.claude_auth.outputs.federation_rule_id }}
    anthropic_organization_id: ${{ steps.claude_auth.outputs.organization_id }}
    anthropic_service_account_id: ${{ steps.claude_auth.outputs.service_account_id }}
    anthropic_workspace_id: ${{ steps.claude_auth.outputs.workspace_id }}
    claude_args: "--model sonnet"
    prompt: |
      Read `prompts/workflow-prompts/ai-quality-review.md` and follow those instructions.

      Variables for this run:
      - LIBRARY: ${{ steps.pr.outputs.library }}
      - SPEC_ID: ${{ steps.pr.outputs.specification_id }}
      - PR_NUMBER: ${{ steps.pr.outputs.pr_number }}
      - ATTEMPT: ${{ steps.attempts.outputs.display }}
```

## Available Prompts

| File | Workflow | Purpose |
|------|----------|---------|
| `impl-generate-claude.md` | `impl-generate.yml` | Initial code generation for one (spec, library) |
| `impl-repair-claude.md` | `impl-repair.yml` | Repair after a rejected AI review (max 4 attempts) |
| `ai-quality-review.md` | `impl-review.yml` | Quality evaluation of a generated implementation |
| `report-analysis.md` | `report-validate.yml` | Triage and structure user-submitted issue reports |
| `spec-polish-claude.md` | `daily-regen.yml` | Daily light-touch spec quality polish |
| `impl-similarity-claude.md` | `daily-regen.yml` | Daily impl-similarity dedup analysis |

## Plot-type characteristics

Each `plots/{spec-id}/specification.md` can end with a `## What a good version
looks like` section: 3-6 column-0 `- ` bullets naming the observable properties
of a good render of that plot type. Each bullet starts with its kind:
`A good version shows:` for an affirmative property, or
`Expected, not a defect:` for a permission (never penalized, never a target,
never an improvement ref). The prompts share it as follows:

- `spec-create.yml` writes it for every new spec (from
  `prompts/templates/specification.md`) and checks it with
  `automation/scripts/spec_characteristics_lint.py` before it commits; CI runs
  the same lint (`contract` over every spec, blocking; `style` over the changed
  specs, warnings).
- `spec-polish-claude.md` never adds, edits or removes it.
- `impl-generate-claude.md`, `impl-repair-claude.md` and `plot-generator.md`
  build toward its `A good version shows:` bullets, never shape the data to
  produce a permission, and decline weaknesses that contradict the section.
- `ai-quality-review.md` and `prompts/quality-criteria.md` ("Plot-Type
  Characteristics") score against it. When a spec has no section, the review
  infers the characteristics from Description, Data and Notes.

## Variable Reference

Variables are documented per prompt file (most accept the same `LIBRARY`,
`SPEC_ID`, `LANGUAGE`, `ATTEMPT`, `PR_NUMBER` set). They are **not** substituted
by the workflow into the prompt body via `sed` — the workflow embeds them as
plain bullet lines and Claude reads them as context.

| Variable | Example | Notes |
|----------|---------|-------|
| `LANGUAGE` | `python` | One of `python`, `r`, `julia`, `javascript` — derived per-library from `LIBRARIES_METADATA` in `core/constants.py` |
| `LIBRARY` | `matplotlib` | One of the 15 supported libraries (see `LIBRARIES_METADATA` in `core/constants.py`) |
| `SPEC_ID` | `scatter-basic` | Matches `_SPEC_ID_RE` (lowercase alphanum + hyphens) |
| `PR_NUMBER` | `42` | Pull-request number under review |
| `ATTEMPT` | `1` / `2` / `3` / `4` | Repair attempt counter (1-indexed, max 4) |
| `BRANCH` | `implementation/scatter-basic/matplotlib` | Branch being worked on |

## Why External Prompts?

1. **Testability** — Prompts can be validated independently (see `tests/unit/prompts/`).
2. **Consistency** — Same instructions across `claude` and `claude_retry` steps in the same workflow.
3. **Maintainability** — Single place to update; workflow YAMLs stay short and readable.
4. **Version control** — Git history tracks all prompt changes (`git log -p prompts/workflow-prompts/`).
5. **Security** — Untrusted user input (issue body, branch name) is not interpolated into the prompt body; per-run variables are passed as plain bullets, not as templated values.

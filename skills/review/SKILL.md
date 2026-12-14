---
name: review
description: Review your own changes before a commit or PR, the way a demanding senior colleague would. Checks correctness, typical mistakes in AI-written code, blast radius on existing behavior, tests, and the craft of touched user-facing parts, then drafts the PR description. Use when the user runs /sensei:review, or asks to review their diff, branch or PR before shipping.
disable-model-invocation: true
argument-hint: "[base branch, commit or PR number]"
---

# Review

Catch what the author, human or AI, is blind to before anyone else sees it. Be direct and specific, and skip style nits that a formatter would catch.

Talk to the user in their language.

## 1. Scope

- The diff against `$ARGUMENTS` if given (a branch, commit or PR number). Otherwise: committed changes since the merge-base with the default branch, plus uncommitted changes.
- Read the related brief in `.sensei/briefs/` if one exists, and `.sensei/taste.md`.
- State the intent of the change in one line, taken from the brief, branch name or commit messages. If it is unclear, ask. Every finding is judged against this intent.

## 2. Check

Work through these in order. Open the surrounding code, not just the diff lines.

1. **Correctness**: logic, edge cases (empty, null, zero, very large, duplicates), async and cancellation, error handling, concurrency, time zones, culture-specific formatting.
2. **Typical AI-code mistakes**:
   - APIs, props, options or config keys that do not exist in the versions this project uses;
   - behavior changed outside the stated intent;
   - tests bent to pass: weakened asserts, blindly updated snapshots, skipped or deleted tests;
   - a new helper that duplicates one the codebase already has;
   - abstraction added for a single use;
   - leftover debug output, commented-out code, unrelated reformatting.
3. **Blast radius**: find every caller of changed functions, components, endpoints, events and config (search for them). Flag contract changes (API shape, DB schema, message formats), migrations, and anything that needs a feature flag or a rollout order.
4. **Tests**: would at least one test fail without this change? Is the new behavior covered, including the edge cases from point 1?
5. **Craft**: if UI, API responses or CLI output changed, apply `../polish/references/craft-checklist.md` to the touched parts only. Check consistency with neighboring screens and endpoints.
6. **Scope**: changes unrelated to the intent should go in a separate commit or PR.

## 3. Report

Start with a verdict: **Ship**, **Ship after fixes**, or **Rework**.

Then up to 10 findings, most severe first:

```
[blocker] src/billing/Invoice.cs:88: rounding moved before tax; totals change for every existing invoice.
          Fix: round after tax, as before; add a test with 3 line items at 19%.
```

Severities: `blocker` (wrong, or will break something), `should` (real risk or gap), `nit` (only if cheap and useful). End with one line on what is good about the change.

## 4. Fix

Offer to fix the blockers and shoulds. Apply only what the user approves, then re-run the relevant tests.

## 5. PR description

Draft it, ready to paste:

```markdown
## What and why
## How
## Risk and blast radius
## How to test
## Screenshots
<before and after, needed if UI changed>
```

## 6. Close

If the findings share a pattern, give one line on the habit behind it, for example: "Two blockers came from accepting generated code without opening its callers. Ask Claude for the blast radius before editing shared code. (Track B)"

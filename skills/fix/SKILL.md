---
name: fix
description: Bug discipline. Use when something is broken - an error, a stack trace, a crash, a wrong value, a failing test - to reproduce first, find the root cause, fix minimally and add a regression test.
user-invocable: false
---

# Fix

A fix is done when the bug is proven gone and cannot come back quietly. "I changed something and it seems to work" is not done.

Talk to the user in their language. Tell the user the reproduction and the root cause as you reach them, and go on without waiting for a reply. Stop and ask only when the behavior turns out to be intended (step 3) or the bug cannot be reproduced (step 2).

## 0. Size it

If the bug is trivial and obvious (a typo, a wrong constant, a division by zero, an off-by-one with a clear line), say so and take the short path, still in this order: a failing test that shows the bug, then the fix, then the test passes. Otherwise follow every step.

## 1. Understand

Restate the bug in three lines:
- **Expected**: what should happen.
- **Actual**: what happens instead, and where.
- **Scope**: who or what is affected, and since when, if known.

Look before asking. Read the code path. Only when the code alone does not explain the bug, check the recent history of the area: `git log --oneline -10 -- <files>`. Ask the user only for what you cannot find, such as exact input data or environment.

## 2. Reproduce first

Do not change production code until the bug is reproduced.

- Prefer a failing automated test at the lowest level that shows the bug: unit, then integration, then end-to-end. Use the project's existing test style and location.
- Run it and show that it fails for the right reason.
- If an automated test is not possible (pure layout, environment-specific), write exact manual steps. If the app is running and a browser tool is available, reproduce it there and take a screenshot.
- If you cannot reproduce it, stop and say what you tried. Ask for the missing input. Do not guess-fix.
- If you cannot write or run tests in this session, still show the failing test you would add, and say what it asserts, **before** you show any fix. The order is part of the discipline, not a formality.

## 3. Root cause

Trace from the symptom to the cause. Explain it in at most three sentences:

> **Symptom**: the total shows NaN% for a new partner.
> **Cause**: the ratio divides by `stats.total`, which is 0 before the first sync.
> **Why it slipped through**: no test covers an empty partner, and the type allows 0.

Name the layer that missed it in "Why it slipped through". If the code looks deliberate (a comment, a test that asserts it, or a commit message you already read), stop and ask the user before changing it: say who changed it, when, in which commit and pull request (`../do/references/ask.md`, "History"), and what going back would undo.

Name it when a fix would only patch the symptom: a null check, a try/catch, a retry, a default value placed where the bad value shows up, not where it is created. Prefer fixing the cause. If a symptom patch is the right call (a hotfix, or the cause sits in code you don't own), say so explicitly and note the follow-up.

## 4. Smallest fix

- Change only what the root cause requires.
- No refactors, renames or formatting in the same change. List any you noticed under "later".
- Keep the existing style and patterns of the surrounding code.

## 5. Prove it

- One shell call: the reproduction test, the tests of every file the fix touched, and the typecheck, chained with `&&`. Not the module's whole suite: CI owns the wide run.
- For UI bugs, look at the screen again, read-only on real records.
- Records already saved with the wrong value, and whoever else read it: when the fix leaves them wrong, say so in the close.
- Only when the fix changes a business rule or more than three files: that call with `run_in_background: true` and, in the same message, one outside look by the agent `sensei:fresh-eyes` (`../eyes/references/fresh-eyes.md`).

## 6. Siblings

The same mistake often lives in more than one place. One targeted search (`Grep`) for the same call or the same wrong assumption. List what it finds with `file:line`; do not open or fix them. The user decides; they may belong in a separate change.

## 7. Record and guard

Only for a bug that reached production (a bug found during development gets its regression test and nothing more): find the commit that brought it in with `git blame -L <from>,<to> <file>`, and add one entry at the top of `.sensei/defects.md`, written by hand:

```markdown
## YYYY-MM-DD: <symptom, one line>
- Introduced: <short sha>
- Missed by: <no test for this case | review | environment>
- Regression test: <test name>
```

For any bug, production or not: if the cause is a pattern that can recur (the same wrong assumption in several places, a whole class of input), propose one guard beyond the regression test in the close, and add it only on the user's yes: a lint rule, an architecture test, an item in `.sensei/review.md` (the project's own review checklist, checked by every `/sensei:ship` look), or a principle in `.sensei/taste.md` for UI. The same bug class should not escape twice.

## 8. Close

At most eight lines, the notes of the fresh eyes not counted, ready for the commit message:

```
Cause: ...
Fix: ...
Test: <test name>, red before, green after
Siblings: <none | file:line, ...>
```

Then "Fresh eyes:" with their notes, when they looked.

Add `Recorded in .sensei/defects.md` only after step 7, and at most one line of suggestions: refactors noticed, or, when users saw a raw error or a blank area, one small improvement such as a clear error message (craft principles 7 and 8 in `../craft/references/craft-checklist.md`). Then: "`/sensei:ship` to commit, `/sensei:ship pr` to go on to the pull request."

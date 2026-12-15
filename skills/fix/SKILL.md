---
name: fix
description: Bug discipline. Use when something is broken - an error, a stack trace, a crash, a wrong value, a failing test - to reproduce first, find the root cause, fix minimally and add a regression test.
user-invocable: false
---

# Fix

A fix is done when the bug is proven gone and cannot come back quietly. "I changed something and it seems to work" is not done.

Talk to the user in their language. Keep the user in the loop at the two points that matter: the reproduction and the root cause.

## 0. Size it

If the bug is trivial and obvious (a typo, a wrong constant, an off-by-one with a clear line), say so. Take the short path: fix, add a regression test, done. Otherwise follow every step.

## 1. Understand

Restate the bug in three lines:
- **Expected**: what should happen.
- **Actual**: what happens instead, and where.
- **Scope**: who or what is affected, and since when, if known.

Look before asking. Read the code path. Check recent history of the area: `git log --oneline -10 -- <files>`, `git log -S '<suspect code>'`. Ask the user only for what you cannot find, such as exact input data or environment.

## 2. Reproduce first

Do not change production code until the bug is reproduced.

- Prefer a failing automated test at the lowest level that shows the bug: unit, then integration, then end-to-end. Use the project's existing test style and location.
- Run it and show that it fails for the right reason.
- The gates run the fast tests at the end of each turn. While you stop to show the user the reproduction, mark it as red on purpose: `python3 <plugin root>/hooks/gate.py expect-red` (the plugin root is two levels above this skill's directory). The mark ends with the next edit.
- If an automated test is not possible (pure layout, environment-specific), write exact manual steps. If the app is running and a browser tool is available, reproduce it there and take a screenshot.
- If you cannot reproduce it, stop and say what you tried. Ask for the missing input. Do not guess-fix.

## 3. Root cause

Trace from the symptom to the cause. Explain it in at most three sentences:

> **Symptom**: the total shows NaN% for a new partner.
> **Cause**: the ratio divides by `stats.total`, which is 0 before the first sync.
> **Why it slipped through**: no test covers an empty partner, and the type allows 0.

Use `git blame` and `git log -S` on the lines involved to find the commit that introduced the bug. Read its `Sensei-Verified` trailer: `build,test[,review]` means a gate passed it (a test gap), `skipped` means a gate was skipped, no trailer means it was ungated. Name the layer that missed it in "Why it slipped through". If the behavior was introduced on purpose (read the commit message), tell the user before changing it.

Name it when a fix would only patch the symptom: a null check, a try/catch, a retry, a default value placed where the bad value shows up, not where it is created. Prefer fixing the cause. If a symptom patch is the right call (a hotfix, or the cause sits in code you don't own), say so explicitly and note the follow-up.

## 4. Smallest fix

- Change only what the root cause requires.
- No refactors, renames or formatting in the same change. List any you noticed under "later".
- Keep the existing style and patterns of the surrounding code.

## 5. Prove it

- The reproduction test now passes.
- Related tests still pass. Run the tests for the touched module, not only the new one.
- For UI bugs, look at the screen again.

## 6. Siblings

The same mistake often lives in more than one place. Search for the pattern: the same call, the same copy-pasted block, the same wrong assumption. List what you find with `file:line`. Fix those only if the user approves. They may belong in a separate change.

## 7. The user's side

If the bug reached end users, check what they saw: a raw error, a blank area, a silent failure? If that experience was poor, propose one small improvement, such as a clear error message or a designed empty state (craft principles 7 and 8 in `../craft/references/craft-checklist.md`). Keep it optional and separate from the fix.

## 8. Wrap up

Give a summary ready for the commit message or PR:

```
Symptom: ...
Cause: ...
Fix: ...
Test: <test name>, fails before, passes after
Introduced: <commit> (<trailer or 'ungated'>)
Siblings: <none | list, fixed or not>
Later: <refactors noticed, not done>
```

Then: "`/sensei:ship` when you are ready to commit."

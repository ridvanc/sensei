---
name: ship
description: Finish the current work - review sized to the diff, full tests, commit, PR description, then a short retro.
disable-model-invocation: true
argument-hint: "[base branch, commit or PR number]"
---

# Ship

Take the work from "done in the editor" to "committed, described and learned from". Talk to the user in their language.

`GATE` means `python3 <plugin root>/hooks/gate.py`; the plugin root is two levels above this skill's directory.

Never push, open a PR or post anything without the user's yes in this conversation.

## 1. Scope

- Base: `$ARGUMENTS` if given, otherwise the merge-base with the default branch.
- `git status --short` and `git diff --stat`. If unrelated changes are mixed in, propose how to split them (separate commits) and ask. Stage only what belongs to this work.
- `GATE status` for the task card and unverified files.

## 2. Size

From the staged diff (`git diff --cached --numstat`) and `.sensei/config.json`:

- **Small**: one file, up to ~30 lines, no shared path. No model review: the commit gate's scan is enough. Read the diff once yourself for anything obviously wrong.
- **Medium and large**: full review, step 3.

## 3. Review

Follow `references/review.md` against the staged diff. Fix approved blockers and shoulds, re-stage, and re-run the relevant tests.

When the review is done and the staged diff is final, record it: `GATE mark-review`. The commit gate needs this mark for diffs over `review_threshold_lines` or touching `shared_paths`. The mark is tied to the exact staged diff; any change after it needs a new review.

## 4. Full check

Run `commands.test` and any other configured command except `build`, `test_fast` and `dev` (lint, web tests). Red stops here: fix, or tell the user what fails and ask. Do not commit on red.

## 5. Commit

Write a conventional commit message from the task card and the diff: subject under 72 characters, body with why and risk when it is not obvious. Commit with `git commit`. The commit gate runs on it.

If the gate blocks, fix what it names. Do not work around it. Skip it only if the user explicitly says so (`SENSEI_SKIP=1 git commit …`); the trailer then says `skipped`.

## 6. PR description

Follow `references/pr.md`. Show it, then ask in one question whether to push and open the PR (`gh pr create`), or leave it for them. Do only what they choose.

## 7. Retro

Last step, every time, unless `retro` is `off` in the config. Follow `references/retro.md`.

Then delete the task card for this branch if the work is complete.

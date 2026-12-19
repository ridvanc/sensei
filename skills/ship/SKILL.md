---
name: ship
description: Finish the current work - review sized to the diff, full tests, commit, PR description, then a short retro.
disable-model-invocation: true
argument-hint: "[base branch, commit or PR number]"
---

# Ship

Take the work from "done in the editor" to "committed, described and learned from". Talk to the user in their language.

`GATE` means `python3 <plugin root>/hooks/gate.py`; the plugin root is two levels above this skill's directory. Write the path out in every command: a shell variable for it makes Claude Code stop and ask permission.

Never push, open a PR or post anything without the user's yes in this conversation.

No rediscovery. What this conversation already knows (the files, why they changed, the test commands in `.sensei/config.json`, results already printed) is not looked up again: no re-reading changed files, no repeated `git status`/`git diff`, no searching for how tests run. Read a reference file only when its step runs, and at most once per conversation.

Steps by size, decided in step 2:

| Size | Steps |
|---|---|
| Small | Scope, Check, Commit, one-line retro |
| Medium | Scope, Review, Check, Commit, Retro |
| Large | Scope, Verify (logic changes only), Review, Check, Commit, Retro |

The PR description (step 6) runs only when the user asks to push or open a PR. Put the steps for the size in your task list (the app's plan list, TodoWrite or TaskCreate, whichever you have), mark each in progress as you start it and done as soon as it is: the user follows ship in the status bar.

## 1. Scope

- Base: `$ARGUMENTS` if given, otherwise the merge-base with the default branch.
- `git status --short` and `git diff --stat`. If unrelated changes are mixed in, propose how to split them (separate commits) and ask. Stage only what belongs to this work.
- `GATE mine` when several Claude sessions share this checkout: it lists this session's files, other sessions' files and files no edit explains. Stage this session's files by name, never with `git add -A` or `git commit -a`; leave other sessions' files out, and ask about the unexplained ones. The commit gate refuses another session's staged files.
- `GATE status` for the task card and unverified files.

## 2. Size

From the staged diff (`git diff --cached --numstat`) and `.sensei/config.json`:

- **Small**: one file, up to ~30 lines, no shared path. No model review: the commit gate's scan is enough. Read the diff once yourself for anything obviously wrong.
- **Medium**: full review, step 3.
- **Large** (over `review_threshold_lines`, shared code or a migration): the full review, with independent verification first (step 2b) when it changes logic.

UI alone does not make a change large: a screen's layout, text and styling is checked by its existing tests, the end-of-turn tests and the review, not by new tests.

## 2b. Verify (large logic changes only)

Run it only when the large change alters logic: calculations, validation, state or approval transitions, data access, an API contract. Skip it for presentation (layout, text, styling, wiring an existing component), and when `.sensei/config.json` has `"gates": {"verifier": false}`.


1. Start the `verifier` agent with the task card path, the base commit and `commands.test_fast`. It writes edge-case tests and tries to break the change; it never sees this conversation.
2. For each red test it reports: fix the code (not the test), then rerun. The tests stay as regression tests; stage them with the change.
3. Run `GATE test-validity --base <base>`. New tests must fail on the base and pass now. A "suspect" test passes on the base too, so it does not test this change: strengthen it or say why it is fine.

## 3. Review

Follow `references/review.md` against the staged diff, with the verifier's report in hand for large work. Run `GATE patterns --staged`: each `missing:` line is a should finding, unless the pattern's `When` does not fit that file; then say why in one line. Fix approved blockers and shoulds, re-stage, and re-run the relevant tests.

When the review is done and the staged diff is final, record it: `GATE mark-review`. The commit gate needs this mark for diffs over `review_threshold_lines` or touching `shared_paths`. The mark is tied to the exact staged diff; any change after it needs a new review.

## 4. Check

Small and medium: `GATE run test_fast`. Large: `GATE run test`. Then any other configured command except `build`, `test_fast`, `test`, `test_files` and `dev` (lint, web tests). Each records a green run for this exact tree, so the commit gate does not run the tests again, and returns at once when the tree is already green.

Run it once, after the review fixes and with the final staged diff: no edits, stash or branch switch between this check and the commit, since any change to the tree makes the commit gate run the tests again.

Red stops here. A red test in a file this work does not touch and that does not import a changed file is not this work's failure: rerun that file alone once, then tell the user what fails and ask, without debugging it. A red in this work's files: fix it. Do not commit on red.

## 5. Commit

If `.sensei/config.json` has `publish` (the user's own finishing skill or command, for example `/publish-branch`), hand the commit and push to it after step 4 instead of doing steps 5 and 6 yourself. Tell it which files belong to this work. Its commit may land in another worktree: the gates there accept files whose diffs were green and reviewed here. Then go to step 7 with `--ref <the commit it made>`.

Write a conventional commit message from the task card and the diff: subject under 72 characters, body with why and risk when it is not obvious. Commit with `git commit`. The commit gate runs on it.

If the gate blocks, fix what it names. Do not work around it. Skip it only if the user explicitly says so (`SENSEI_SKIP=1 git commit …`); the trailer then says `skipped`.

## 6. PR description

Only when the user asked to push or open a PR. Follow `references/pr.md`. Show it, then ask in one question whether to push and open the PR (`gh pr create`), or leave it for them. Do only what they choose.

## 7. Retro

Last step, unless `retro` is `off` in the config. Small and clean: one line from `GATE retro`'s output, then `GATE retro --log clean --type <type>`, without reading `references/retro.md`. Otherwise follow `references/retro.md`. Log once: `GATE retro --log` refuses a second row for the same commit.

Then delete this session's task card (`task_card` from `GATE status`) if the work is complete.

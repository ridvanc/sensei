---
name: ship
description: Finish the current work - a look at what it produces, the work's tests, commit, PR description on request.
disable-model-invocation: true
argument-hint: "[base branch, commit or PR number]"
---

# Ship

Take the work from "done in the editor" to "committed". Talk to the user in their language. Budget: about a minute. No full suite (CI owns it), no helper scripts: git and the project's own commands only.

Never push, open a PR or post anything without the user's yes in this conversation.

No rediscovery. What this conversation already knows (the files, why they changed, the commands in `.sensei/config.json`, results already printed) is not looked up again. Read a reference file only when its step runs.

## 0. Context, once

Read once per conversation, each only if it exists, and skip any already in this conversation: `~/.claude/sensei/profile.md` (its `## Summary`: who the user is and the language to speak), `.sensei/team.md` (rules for this repo: follow them), `.sensei/config.json` (the project's commands), `.sensei/project.md` (the project map: the reference file for each kind of work). In a linked worktree without `.sensei/`, read the main worktree's. Usually `/sensei:do` already read them.

## 1. Scope

- Base: `$ARGUMENTS` if given, otherwise the merge-base with the default branch.
- `git status --short` and `git diff --stat` once. Stage only this work's files, by name, never `git add -A`. If unrelated or another session's changes are mixed in, leave them out and say so in one line.

## 2. Look at the result

One look, not a re-review. Skip it for a small diff (one file, up to ~30 lines), and when this conversation already looked at the result (a render or a read of the changed paths) with no edit since.

- Screen work: the changed screen as the user meets it, from a render the work already ran, a browser tool, or one throwaway render (delete it after). If the work already said "screen not seen", do not render again: say so in the close. Is each thing the user asked for there, and is anything broken: a missing state, cut or untranslated text, an action a read-only user can no longer reach?
- Logic, API or data work: read the changed paths once for empty, null and error cases.
- If `.sensei/review.md` exists (items added after escaped bugs), check the diff against each item, even when the look itself is skipped.

A clear defect: fix it. Everything else: up to three one-line suggestions in the close, with where and why. Do not build them.

## 3. Check

One shell call, after the review fixes: the typecheck (`commands.build`) and this work's test files (`commands.test_files`, or the test runner with those files) chained with `&&`. Skip a command this conversation already ran green on the same files with no edit since. Never `commands.test_fast` or the full suite (`commands.test`) unless the user asks: CI owns the wide run.

Red: a test in a file this work does not touch and that does not import a changed file is not this work's failure; tell the user, do not debug it. A red in this work's files: fix it, then rerun only those test files (`commands.test_files`). Do not commit on red.

## 4. Commit

If `.sensei/config.json` has `publish` (the user's own finishing skill or command), hand the commit and push to it, naming this work's files.

Otherwise write a conventional commit message from the request and the diff: subject under 72 characters, body with why and risk when it is not obvious. `git commit`.

## 5. PR description

Only when the user asked to push or open a PR. Follow `references/pr.md`. Show it, then ask in one question whether to push and open the PR (`gh pr create`), or leave it for them.

## 6. Close

The commit hash, the checks that ran, and the suggestions from step 2. Nothing more.

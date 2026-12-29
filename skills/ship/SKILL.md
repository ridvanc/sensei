---
name: ship
description: Finish the current work - a look at what it produces, fresh eyes when the work has not had them, the work's tests, commit, and with "pr" the push and pull request.
disable-model-invocation: true
argument-hint: "[pr | push] [base branch, commit or PR number]"
---

# Ship

Take the work from "done in the editor" to "committed", and with `pr` to an open pull request. Talk to the user in their language. Budget: about a minute, two when the fresh eyes still have to look. No full suite (CI owns it), no helper scripts: git and the project's own commands only.

Never push, open a PR or post anything without the user's yes in this conversation. `pr` or `push` in `$ARGUMENTS`, in any language ("pushla", "PR aç"), is that yes: `push` for the push alone, `pr` for the push and the pull request. Do not ask again, except when the fresh eyes find that the work goes the wrong way or rests on a rule nobody decided (step 2).

No rediscovery. What this conversation already knows (the files, why they changed, the commands in `.sensei/config.json`, results already printed) is not looked up again. Read a reference file only when its step runs.

## 0. Context, once

Read once per conversation, each only if it exists, and skip any already in this conversation: `~/.claude/sensei/profile.md` (its `## Summary`: who the user is and the language to speak), `.sensei/team.md` (rules for this repo: follow them), `.sensei/config.json` (the project's commands), `.sensei/project.md` (the project map: the reference file for each kind of work), `.sensei/lead.md` (how the business works, and the questions the lead asks). In a linked worktree without `.sensei/`, read the main worktree's. Work in several repos: the files of each one, and every step below once per repo. Usually `/sensei:do` already read them.

## 1. Scope

- Base: the branch, commit or PR number in `$ARGUMENTS` if given, otherwise the merge-base with the default branch.
- `git status --short` and `git diff --stat` once. Stage only this work's files, by name, never `git add -A`. If unrelated or another session's changes are mixed in, leave them out and say so in one line. A file that holds both this work's and someone else's changes: ask.

## 2. Look at the result

One look, not a re-review. Skip it for a small diff (one file, up to ~30 lines), and when this conversation already looked at the result (a render or a read of the changed paths) with no edit since.

- Screen work: the changed screen as the user meets it, from a render the work already ran, a browser tool on an app that already runs (real records are read-only: open, filter, scroll), or one throwaway render (delete it after). If the work already said "screen not seen", do not render again: say so in the close. Is each thing the user asked for there, and is anything broken: a missing state, cut or untranslated text, an action a read-only user can no longer reach?
- Logic, API or data work: read the changed paths once for empty, null and error cases.
- If `.sensei/review.md` exists (items added after escaped bugs), check the diff against each item, even when the look itself is skipped.

A clear defect (it crashes, a state is missing, something the request asked for is not there): fix it. What the code charges, counts, approves or shows to whom is a business rule, not a defect: when its answer looks wrong and neither the request nor `.sensei/lead.md` settles the point, change nothing and ask in the close, with the case and what happens in it today. This holds for a one-line change and for the notes of the fresh eyes too. Everything else: up to three one-line suggestions in the close, with where and why. Do not build them.

### Fresh eyes

You made this work, so your own look agrees with it. `/sensei:do` ends with an outside look by an agent that knows only the request and the result; work that did not come through it, or changed in substance since, gets that look here. Running `/sensei:ship` is the user's request for this agent.

Follow `../eyes/references/fresh-eyes.md`: what goes without it, the lines to send to the agent `sensei:fresh-eyes`, and what to do with the answer. Send it in one message with step 3's shell call, that call first and with `run_in_background: true`, or they run one after the other; both are back before the commit.

## 3. Check

One shell call, after the fixes of step 2: the typecheck (`commands.build`) and this work's test files (`commands.test_files`, or the test runner with those files) chained with `&&`. Skip a command this conversation already ran green on the same files with no edit since. Never `commands.test_fast` or the full suite (`commands.test`) unless the user asks: CI owns the wide run.

Red: a test in a file this work does not touch and that does not import a changed file is not this work's failure; tell the user, do not debug it. A red in this work's files: fix it, then rerun only those test files (`commands.test_files`). Do not commit on red.

A green run stays valid when the commit moves to a new branch from the latest base. Run again there only if the base has since changed a file this work touches; otherwise say in the close which base the checks ran on.

## 4. Commit

**With `publish`** in `.sensei/config.json` (the user's own skill or command that commits, pushes and opens the PR): commit, push and PR are one step, and it owns all of it. Do not commit first; that makes a second branch to clean up.

- `pr` or `push` was given: hand over now, with this work's files, a topic and the results of step 3. For `push`, tell it to leave the PR out.
- Otherwise ask one question: push and open the PR, or only commit. Yes: hand over. Only commit: go on below.

**Without it**, or for a commit alone:

- Never commit on a branch others share (`main`, `master`, `dev`, `develop`, the default branch). If the working tree holds only this work, `git switch -c <branch>`. If it holds other changes too, leave the tree and its branch alone: `git worktree add <temp folder> -b <branch> origin/<base>`, bring over only this work (`git diff HEAD --binary -- <files>` into `git apply --3way`, new files copied), commit there, remove the worktree. If something does not apply, undo both and say so.
- Message: the style of the repo's last commits, or a conventional commit. Subject under 72 characters, body with why and risk when it is not obvious.

## 5. Push and pull request

Only with the user's yes; without one, end step 6 with that single question.

- Push the branch: `git push -u origin <branch>`. The same branch name in every repo the work touches.
- Description from `references/pr.md`.
- Open it with the host's own tool when it is installed: `gh pr create`, `glab mr create`. Any other host (Bitbucket, Azure DevOps): give the create-PR link the push printed, with the title and description ready to paste. Do not write an API script and do not send the user to a sign-in page.
- Several repos: say which pull request has to go out first, and why.

## 6. Close

The commit hash and branch, or the pull request link, per repo; the checks that ran; at most three suggestions in all, one or two short sentences each, the notes of the fresh eyes first and marked as theirs ("Fresh eyes: nothing to add" when there were none). With a pull request, one line more: "A review remark about something we should have seen? Paste it to `/sensei:do`, it becomes a question for next time." Nothing more.

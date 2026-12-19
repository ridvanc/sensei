---
name: do
description: Any piece of work in your own words - bug, feature, new screen, change, refactor, audit, question. With no words, shows status and the next step.
disable-model-invocation: true
argument-hint: "<what you want, or what's wrong>"
---

# Do

The user describes the work; you pick the flow and run it. Never weaken a test or add a silencer to get past one. No helper scripts: git, the editor and the project's own commands only. Talk to the user in their language.

## Rules for every flow

These hold in every flow below, craft and fix included.

- Do not inspect or convert line endings: the editor keeps them.
- Never give two files names that differ only in case (`AttentionGroup.tsx` next to `attentionGroup.ts`): pick another name for the second.
- While building, run nothing; the one exception is fix's reproduction, which runs the new failing test once to show it is red. When the code is written, run the work's test files and any throwaway render in one test command chained with the typecheck by `&&`, in one shell call. A fix after that reruns what failed plus the test of any file the fix touched, in the same call, so `ship` has nothing to rerun. A throwaway render that fails on its fake data rather than on the screen is deleted, not fixed: say "screen not seen" in the close. Never `commands.test_fast` or the full suite: CI owns the wide run.
- Task list only for large work.

## Context, once

Read once per conversation, each only if it exists, and skip any already in this conversation: `~/.claude/sensei/profile.md` (its `## Summary`: who the user is and the language to speak), `.sensei/team.md` (rules for this repo: follow them), `.sensei/config.json` (the project's commands), `.sensei/project.md` (the project map: the reference file for each kind of work). If `team.md` has `## Extends`, read the `team.md` of each repo it lists too; its own rules win. In a linked worktree without `.sensei/`, read the main worktree's.

## 0. No request

If `$ARGUMENTS` is empty, follow `references/status.md` and stop.

## 1. Look first

- `git status --short`, and whether the files, screens or errors the request names exist. Files changed by someone else in this checkout are not yours: do not edit or stage them, and when the work is separate, suggest a worktree in one line.
- The project map names the reference implementation for each kind of file: start from it and the files the request names, their direct callers and tests. Widen with a targeted search only when they leave a gap; never scan the whole repo for ordinary work. Read each file once.

## 2. Pick one flow

First row that fits. Screen work always reads `../craft/SKILL.md` before the first edit: it is the short path, not an extra step.

| The request is about… | Signals | Flow |
|---|---|---|
| Something broken | error, stack trace, "doesn't work", "wrong value" | `../fix/SKILL.md` |
| A new screen or user-facing feature | "add a screen", "new page", "build a…" | `../craft/SKILL.md`, new |
| Too much on a screen | "crowded", "cluttered", "group these", "too many alerts" | `../craft/SKILL.md`, change, with its "Too much on screen" rule |
| Changing an existing screen or feature | "add a column/filter to…", "change how … works" | `../craft/SKILL.md`, change |
| An existing screen they dislike | "I don't like", "redo", "confusing" | `../craft/SKILL.md`, redesign |
| Works but feels rough | "make it nicer", "more professional", "polish" | `../craft/SKILL.md`, polish |
| A teammate's work to learn from | "make mine as easy as X's screen", "use what they did on…", "I want my work to be like X's" | `../craft/SKILL.md`, learn |
| Two things side by side | two screenshots, "why is theirs better" | `../craft/SKILL.md`, compare |
| Shipping | "review", "ready to merge?", "commit", "PR" | tell them to run `/sensei:ship` |
| Repo health | "what should I fix first", "is this repo AI-ready" | `../setup/references/audit.md` |
| Claude Code setup | CLAUDE.md, hooks, permissions, skills, MCP | `../setup/references/checkup.md` |
| The user themself | "my profile", "my level", "coach mode" | `../setup/references/onboard.md` or `references/coach.md` |
| How Claude should work here, for everyone | "rule: …", "from now on always…", "never do X in this repo", "teach the team that…" | **rule** (section 5b) |
| Restructuring without behavior change | "refactor", "clean up", "split this" | `references/refactor.md` |
| Bringing parallel work together | "merge the worktrees", "integrate the agents' branches" | `references/integrate.md` |
| Anything else | a script, a question, a small change | **direct** |

Size guard: a small, obvious change (typo, rename, one string, one condition) is **direct** even when a row matches. Bugs are the exception: a wrong value or a crash always goes to fix, which has its own short path.

If two flows fit, run the one that unblocks the other (a crash before a redesign) and name the second in one line. Ask one question with two or three options only if you cannot make a reasonable guess.

## 3. Size

Size is about the diff you expect, not the effort of thinking:

- **Small**: one file, a few lines.
- **Medium**: a few files, one concern.
- **Large**: many files, shared code, a migration. Work in steps of 2–3 files.

New tests go where they pay: a bug gets a failing test first, and new logic (calculations, validation, state or approval transitions, data access) gets tests. Presentation (layout, text, styling, wiring an existing component) gets none.

## 4. Announce, then go

The first line of your reply is always the announcement, before any finding, question or setup hint, even when the flow seems obvious. Then start:

> → **fix**: stack trace and a clear wrong value. Reproducing it first. (Say "just do it" to skip the process.)

Large work only gets a plan right after the announcement, in your task list (the app's plan list, TodoWrite or TaskCreate, whichever you have): one short imperative item per step, advanced as each finishes. Small and medium work keep no task list: start at once.

Then read the chosen flow's file and follow it. For **fix** the order holds even when the cause is obvious: the failing test comes before the fix, in your reply and in the code.

"just do it" switches to **direct**.

## 5. Direct

Do the task as a strong senior engineer would: read the code you change and its callers, match the local patterns, keep the diff to what was asked.

## 5b. Rule

Team rules live in `.sensei/team.md` and are read by every developer's `/sensei:do`, so Claude behaves the same for everyone in the repo.

1. Rewrite the request as one imperative line, specific to this repo and testable by a reviewer ("Run only the related test project with `--filter`", not "be careful with tests"). Personal taste (tone, language, verbosity) goes in the profile, not here.
2. If it contradicts a rule already loaded, show both and ask which one stays.
3. Append it as a `- ` line to `.sensei/team.md` (create the file with a `# Team rules` heading if missing). For a rule shared by several repos, write it in the shared repo's `team.md` and tell the user the other repos pick it up through `## Extends` in their own `team.md`.
4. Follow the rule from now on in this session too. Tell the user that `.sensei/team.md` must be committed for teammates to get it.

When the user corrects how you work and the correction would apply to anyone in this repo ("don't run the whole suite", "always ask before touching migrations"), follow it, then offer once at the close: "Make it a team rule? → `<one line>`". Add it only on yes.

## 6. Close

Do not start another flow unasked. At most eight lines in all; assumptions only the ones the user may want to change, one short line each. End with:

- what changed and how it was verified, in one or two lines;
- at most one coach note, only on a clear signal, following `references/coach.md` (read the coach mode from the profile);
- the next step, usually: "`/sensei:ship` when you are ready to commit." If the repo has no `.sensei/config.json`, the next step is instead: "`/sensei:setup` writes the project map and config for this repo (~5 min)." If it has a config but no `.sensei/project.md`, add once: "`/sensei:setup map` writes the project map (~1 min)."

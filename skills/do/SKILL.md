---
name: do
description: Any piece of work in your own words - bug, feature, new screen, change, refactor, audit, question. With no words, shows status and the next step.
disable-model-invocation: true
argument-hint: "<what you want, or what's wrong>"
---

# Do

The user describes the work; you pick the flow and run it. The gates (edit check, tests at the end of each turn, commit scan) run on their own: do not repeat their work, and never weaken a test or add a silencer to get past one.

Talk to the user in their language. `GATE` means `python3 <plugin root>/hooks/gate.py`; the plugin root is two levels above this skill's directory. Write the path out in every command: a shell variable for it makes Claude Code stop and ask permission.

## 0. No request

If `$ARGUMENTS` is empty, follow `references/status.md` and stop.

## 1. Look first

- `GATE status`: is the repo set up, is there a task card, are there unverified changes? If it lists `other_sessions`, another Claude session is changing this checkout: say so in one line, and when this work is separate from theirs, suggest a worktree before editing (EnterWorktree, or `claude -w <name>`). Never edit or stage its files; the gates refuse them anyway.
- `git status --short`, and whether the files, screens or errors the request names exist.
- Unless the request already names the exact file and the change is small: `GATE context "<the request, in the user's words>"`. It lists the files to read first, their direct dependencies and tests, and the project's reference implementation for each kind of file (from `.sensei/project.md`). Start there. Widen with a targeted search only when they leave a gap; never scan the whole repo for ordinary work. Do not re-read a file it marks "read earlier, unchanged". When it says nothing matches, the work is new: build it on the references it names.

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

## 3. Size and task card

Size is about the diff you expect, not the effort of thinking:

- **Small**: one file, a few lines. No card.
- **Medium**: a few files, one concern. Write the card.
- **Large**: many files, shared code, a migration. Write the card and work in steps of 2–3 files.

New tests go where they pay: a bug gets a failing test first, and new logic (calculations, validation, state or approval transitions, data access) gets tests. Presentation (layout, text, styling, wiring an existing component) gets none: its existing tests and the end-of-turn tests cover it.

The task card is `task_card_path` from `GATE status`: `.sensei/now/<branch>.md` (slashes in the branch name become `__`), or `<branch>@<session>.md` when another session on this branch already has one. It survives `/compact` and `/clear`: the SessionStart hook loads it back. Three lines, written by you, corrected by the user if needed:

```
# Task
Intent: <what changes for whom, one line>
Done when: <checks a reviewer can verify>
Must not break: <behavior, data or callers to keep>
```

Update it when the user changes the goal. Delete it when the work ships.

## 4. Announce, then go

The first line of your reply is always the announcement, before any finding, question or setup hint, even when the flow seems obvious. Then start:

> → **fix**: stack trace and a clear wrong value. Reproducing it first. (Say "just do it" to skip the process.)

Work with more than one step gets a plan right after the announcement, in your task list (the app's plan list, TodoWrite or TaskCreate, whichever you have): one short imperative item per step, the first in progress. Do not wait for approval: start at once, and advance the list as each step finishes, so the user always sees where the work stands. When the plan changes, rewrite the list.

Then read the chosen flow's file and follow it. For **fix** the order holds even when the cause is obvious: the failing test comes before the fix, in your reply and in the code.

"just do it" switches to **direct**. It does not switch off the gates. If the user explicitly wants a gate skipped, prefix that command with `SENSEI_SKIP=1`; the commit is marked `skipped`.

If the user says a gate block was wrong, record it first: `GATE fp "<why, a few words>"`. False positives are what the dogfood report counts.

## 5. Direct

Do the task as a strong senior engineer would: read the code you change and its callers, match the local patterns, keep the diff to what was asked.

## 5b. Rule

Team rules live in `.sensei/team.md` and reach every developer's session through the SessionStart hook, so Claude behaves the same for everyone in the repo.

1. Rewrite the request as one imperative line, specific to this repo and testable by a reviewer ("Run only the related test project with `--filter`", not "be careful with tests"). Personal taste (tone, language, verbosity) goes in the profile, not here.
2. If it contradicts a rule already loaded, show both and ask which one stays.
3. `GATE rule "<rule>"`. For a rule shared by several repos, add `--file <path to the shared repo>` and tell the user the other repos pick it up through `## Extends` in their own `team.md`.
4. Follow the rule from now on in this session too. Tell the user that `.sensei/team.md` must be committed for teammates to get it.

When the user corrects how you work and the correction would apply to anyone in this repo ("don't run the whole suite", "always ask before touching migrations"), follow it, then offer once at the close: "Make it a team rule? → `<one line>`". Add it only on yes.

## 6. Close

Do not start another flow unasked. End with:

- what changed and how it was verified, in one or two lines;
- at most one coach note, only on a clear signal, following `references/coach.md` (read the coach mode from the profile);
- the next step, usually: "`/sensei:ship` when you are ready to commit." If `setup` was false in a git repo, the next step is instead: "`/sensei:setup` turns on the gates for this repo (~5 min)." If `setup` is true but `project_map` is `missing`, add once: "`/sensei:setup map` writes the project map (~1 min)."

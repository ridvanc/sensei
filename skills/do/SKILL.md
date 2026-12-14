---
name: do
description: Single entry point for sensei. The user describes what they want or what is wrong in their own words; sensei decides which flow fits (fix, brief and build, redesign, polish, review, compare, audit, checkup, onboard, or just doing the task) and runs it. Use when the user runs /sensei:do followed by a free-form request.
disable-model-invocation: true
argument-hint: "<what you want, or what's wrong, in your own words>"
---

# Do

The user should not have to know which sensei command fits. They describe the problem; you pick the flow and run it.

Talk to the user in their language.

## 1. Read the request

The request is in `$ARGUMENTS`. It may include pasted screenshots, errors, stack traces, file paths or links. If it is empty, ask in one line: "What are you working on?"

Look at the context before classifying:
- `git status --short`: is there work in progress?
- Do the files, screens or errors the request names exist?
- Do `.sensei/taste.md` or a related brief in `.sensei/briefs/` exist?

## 2. Pick one flow

Use the first row that fits:

| The request is about… | Signals | Flow |
|---|---|---|
| Something broken | error, exception, crash, stack trace, "doesn't work", "wrong value", "should… but…" | `fix` |
| Disliking an existing screen and wanting it different | "I don't like", "redo", "confusing", "too technical", "users get lost" | `redesign` |
| A new screen, flow or user-facing feature | "add a screen", "new page", "build a…" | `brief`, then build |
| Adding to or changing an existing screen or feature | "add a button/column/filter to…", "change how … works" | `brief` in change mode, then build |
| Work that runs but feels rough | "works but ugly", "make it nicer", "more professional", "polish" | `polish` |
| Shipping | "review", "ready to merge?", "PR", "before I commit" | `review` |
| Two things side by side | two screenshots or artifacts, "why is theirs better" | `compare` |
| Repo health | "what should I fix first", "code quality", "is this repo AI-ready" | `audit` |
| Claude Code setup | CLAUDE.md, hooks, permissions, skills, MCP misbehaving | `checkup` |
| The user themself | "set me up", "my level", "my profile" | `onboard` |
| Anything else (a refactor, a script, a question, a small change) | | **direct**: do the task as a strong senior engineer would, with no ceremony |

Size guard: if the request is small and obvious (fix a typo, rename a variable, change one string), use **direct**, even when a row matches. Ceremony on tiny tasks is worse than none.

If two flows fit, choose the one that unblocks the other. A crash comes before a redesign. Mention the second flow as a follow-up in one line.

If you genuinely cannot tell (for example, "the mapping screen" with nothing else), ask one question with two or three options. Do not ask when a reasonable guess is available.

## 3. Announce, then go

Say which flow you chose and why, in one line, then start right away:

> → **fix**: there is a stack trace and a clear wrong behavior. I'll reproduce it first. (Say "just do it" to skip the process.)

If the user says "just do it", switch to **direct**.

## 4. Run the flow

Read the chosen flow's instructions and follow them fully, using the request as its arguments. They are in this plugin's `skills/<flow>/SKILL.md`, next to this skill's directory: `../fix/SKILL.md`, `../brief/SKILL.md`, `../redesign/SKILL.md`, `../polish/SKILL.md`, `../review/SKILL.md`, `../compare/SKILL.md`, `../audit/SKILL.md`, `../checkup/SKILL.md`, `../onboard/SKILL.md`.

For **brief, then build**:
1. Run the brief flow. Ask only what you cannot infer.
2. Then build from the brief. For anything larger than a few files, show a short plan first and check it against the brief.
3. Before calling it done, check the brief's acceptance list and states.

## 5. After the work

Do not start another flow unasked. Close with at most one line naming the natural next step, for example:

- after building: "Run `/sensei:polish` when you want a craft pass, and `/sensei:review` before committing."
- after a fix: "`/sensei:review` before committing."
- after polish or redesign: "`/sensei:review` before committing."

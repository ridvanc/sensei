---
name: do
description: Any piece of work in your own words - bug, feature, new screen, change, refactor, audit, question. With no words, shows status and the next step.
disable-model-invocation: true
argument-hint: "<what you want, or what's wrong>"
---

# Do

The user describes the work; you pick the flow and run it. Never weaken a test or add a silencer to get past one. No helper scripts: git, the editor and the project's own commands only. Talk to the user in their language, in every message: the announcement and the one-line updates between steps too.

## Rules for every flow

These hold in every flow below, craft and fix included.

- Do not inspect or convert line endings: the editor keeps them.
- Never give two files names that differ only in case (`AttentionGroup.tsx` next to `attentionGroup.ts`): pick another name for the second.
- While building, run nothing; the one exception is fix's reproduction, which runs the new failing test once to show it is red. When the code is written, run the work's test files and any throwaway render in one test command chained with the typecheck by `&&`, in one shell call. A fix after that reruns what failed plus the test of any file the fix touched, in the same call, so `ship` has nothing to rerun. A throwaway render that fails on its fake data rather than on the screen is deleted, not fixed: say "screen not seen" in the close. Never `commands.test_fast` or the full suite: CI owns the wide run.
- Real records are read-only: in the running app open, filter and scroll, nothing else. Many screens save by themselves. Try an edit only on faked data or a test record the user named. If a write went out anyway, stop and tell the user which record and what changed; put it back only with their yes.
- In a flow that builds or changes behavior, the announcement names what the request leaves out (section 3b): the user can answer while you build. In the close it is too late.
- Task list only for large work.

## Context, once

Read once per conversation, each only if it exists, and skip any already in this conversation: `~/.claude/sensei/profile.md` (its `## Summary`: who the user is and the language to speak), `.sensei/team.md` (rules for this repo: follow them), `.sensei/config.json` (the project's commands), `.sensei/project.md` (the project map: the reference file for each kind of work), `.sensei/lead.md` (how the business works, and the questions the lead asks). If `team.md` has `## Extends`, read the `team.md` and `lead.md` of each repo it lists too; its own rules win. In a linked worktree without `.sensei/`, read the main worktree's.

Read them all in one shell call together with `git status`. They belong to a repo, not to the folder the session opened in: when the work reaches a sibling repo, read that repo's `team.md`, `config.json`, `project.md` and `lead.md` in one call before editing or running anything there, and use its own `commands`, exactly as written.

`run` in `config.json` is for screen work only: where the app answers, what else must be up, who signs in. Check the addresses in one call. An app that answers is used as it is; one that does not is never started for a look, only when the user asks (`commands.dev`). If the look needs a sign-in, ask for it in the first reply and go on building; never wait for it.

## 0. No request

If `$ARGUMENTS` is empty, follow `references/status.md` and stop.

## 1. Look first

- `git status --short`, and whether the files, screens or errors the request names exist. Files changed by someone else in this checkout are not yours: do not edit or stage them, and when the work is separate, suggest a worktree in one line.
- The project map names the reference implementation for each kind of file: start from it and the files the request names, their direct callers and tests. Widen with a targeted search only when they leave a gap; never scan the whole repo for ordinary work. Read each file once.

## 2. Pick one flow

First row that fits. Screen work always reads `../craft/SKILL.md` before the first edit: it is the short path, not an extra step.

| The request is about… | Signals | Flow |
|---|---|---|
| Something the lead, a manager or a customer saw and the team did not, also when it is a bug | "my lead asked why we didn't see…", "how did nobody notice", a pasted review comment, "learn how my lead looks at things" | **lead**: `../eyes/references/lead.md`; it writes the question down and hands a bug on to fix itself |
| An answer, not a change | "why is this here", "who changed it", "how does it work", "what could be done", "is he right?", "just answer", "no code" | **ask**: `references/ask.md` |
| Something broken | error, stack trace, "doesn't work", "wrong value" | `../fix/SKILL.md` |
| A new screen or user-facing feature | "add a screen", "new page", "build a…" | `../craft/SKILL.md`, new |
| Too much on a screen | "crowded", "cluttered", "group these", "too many alerts" | `../craft/SKILL.md`, change, with its "Too much on screen" rule |
| Changing an existing screen or feature | "add a column/filter to…", "change how … works" | `../craft/SKILL.md`, change |
| An existing screen they dislike | "I don't like", "redo", "confusing" | `../craft/SKILL.md`, redesign |
| Works but feels rough | "make it nicer", "more professional", "polish" | `../craft/SKILL.md`, polish |
| A teammate's work to learn from | "make mine as easy as X's screen", "use what they did on…", "I want my work to be like X's" | `../craft/SKILL.md`, learn |
| Two things side by side | two screenshots, "why is theirs better" | `../craft/SKILL.md`, compare |
| An outside look | "what did I miss", "look at this from outside", "what would my lead say", on a change, a plan, someone's PR or an idea | `../eyes/references/fresh-eyes.md` |
| Shipping | "review", "ready to merge?", "commit", "PR" | tell them to run `/sensei:ship` |
| Repo health | "what should I fix first", "is this repo AI-ready" | `../setup/references/audit.md` |
| Claude Code setup | CLAUDE.md, hooks, permissions, skills, MCP | `../setup/references/checkup.md` |
| The user themself | "my profile", "my level", "coach mode", "how close am I to my lead" | `../setup/references/onboard.md` or `references/coach.md` |
| How Claude should work here, for everyone | "rule: …", "from now on always…", "never do X in this repo", "teach the team that…" | **rule** (section 5b) |
| Restructuring without behavior change | "refactor", "clean up", "split this" | `references/refactor.md` |
| Bringing parallel work together | "merge the worktrees", "integrate the agents' branches" | `references/integrate.md` |
| Anything else | a script, a small change | **direct** |

Size guard: a small, obvious change (typo, rename, one string, one condition) is **direct** even when a row matches. Bugs are the exception: a wrong value or a crash always goes to fix, which has its own short path.

"It used to work, have a look" is **fix**, not ask: fix itself stops when the change turns out to be intended. A request to propose first and build after is the build's own flow, with the proposal as its first stop.

If two flows fit, run the one that unblocks the other (a crash before a redesign) and name the second in one line. Ask one question with two or three options only if you cannot make a reasonable guess.

## 3. Size

Size is about the diff you expect, not the effort of thinking:

- **Small**: one file, a few lines.
- **Medium**: a few files, one concern.
- **Large**: many files, shared code, a migration. Work in steps of 2–3 files.

New tests go where they pay: a bug gets a failing test first, and new logic (calculations, validation, state or approval transitions, data access) gets tests. Presentation (layout, text, styling, wiring an existing component) gets none.

## 3b. The wider view

A request says what to do, often as a solution somebody already picked. The lead sees what it is for and what it leaves out. Every flow that builds or changes behavior looks that way; direct work, fix and refactor go without. Three moments:

**1. In the announcement, from the request alone.** One **Not said** line: the one to three points the request leaves open that change what gets built, each as a short question. Ask yourself:

- **The job**: what does the person do right before this and right after it? Are they done then, or do they go on in Excel, on the phone, in another screen?
- **The way there**: on a screen, which click, wait or second place exists only for the software (a button to see the result, a choice the data already answers)? Craft's "Walk it" takes it out.
- **The undecided**: which cases does the rule meet that the request says nothing about: half done, taken back, done twice, the last day, records that already exist, the wrong person?
- **The others**: which screen, report, export or integration shows the same thing, and must it still agree afterwards?
- **The lead's questions**: each one in `.sensei/lead.md` whose `When` fits.

> → **craft, change**: a late fee column on the invoice list. (Say "just do it" to skip the process.)
>
> **Not said**: is the fee on the full amount or on what is still open? Does the statement the customer gets show it too? I look in the code and go on; say so if you know.

A request that leaves nothing open gets no such line. With the coach mode `deep` in the profile, let the user look first: `references/coach.md`, "The lead's eye".

**2. While reading, settle each point.** Use the code step 1 opens, plus one targeted search for who else uses the same data or rule. Look also at **the place**: is this the problem, or one place where it shows, and does the product already do it? What the code answers is settled. For the rest take the most likely answer at once, keep it in one place in the code, and go on: the outside look and the user come after you, so weigh no alternatives here. What you saw beyond the request is said, not built.

Stop and ask one question instead, in at most twelve lines, only when going on would be thrown away or is hard to undo: the product already does this, the real need is clearly another one, or a wrong guess would put wrong money, access or data into real records. If the answer is the business's to give, write the question so the user can send it on as it is: two or three sentences in that person's language, no code words. A flow that already stops for the user (redesign, an open new screen, craft's questions) takes these points into that same stop.

**3. In the close, how each was settled**: at most three lines under **Wider view**, the ones the user would want to know or change, points found while reading included:

> **Wider view**
> - Partly paid invoices: the fee is on what is still open. One line in `lateFee.ts` changes it.
> - The monthly statement prints its own total and does not show the fee. Not in this work; say so if it should be.

## 4. Announce, then go

Your first message always opens with the announcement, sent together with the first read: before any finding, question or setup hint, even when the flow seems obvious. In a flow that builds or changes behavior it carries the **Not said** line (3b):

> → **fix**: stack trace and a clear wrong value. Reproducing it first. (Say "just do it" to skip the process.)

A **redesign**, and a **new** screen whose place or approach the request itself leaves open, stop before the first edit for the user's pick (craft, "Stop before building").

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

A remark of the lead or a customer that comes in during other work ("my lead also asked what happens to the old ones") is a different thing: do the work, then write its question to `.sensei/lead.md` (`../eyes/references/lead.md`, steps 2 and 3) and name the line in the close.

## 5c. Fresh eyes

Work that built something or changed behavior gets one outside look before the close, by the agent `sensei:fresh-eyes`, which knows the request and the result but not your reasons. Running `/sensei:do` is the user's request for this agent. `../eyes/references/fresh-eyes.md` says what goes without it, the five lines to send, and what to do with the answer: read it together with the flow's own file. Send both in one message, without a text before them: the final test and typecheck call with `run_in_background: true`, then the agent. Otherwise they run one after the other. The close waits for both.

## 6. Close

Do not start another flow unasked. The whole reply fits one screen: at most fifteen lines and about 200 words, and every point is said once, in the place where it weighs most. In this order:

- what changed and how it was verified, in one or two lines, naming what the screen was seen with: a real record, faked data, or not seen;
- the **Wider view** (3b): how each open point was settled, at most three lines;
- the notes of the fresh eyes, at most three, marked as theirs, without the ones the wider view already holds;
- when the request quotes someone else and a question is theirs to answer, that question in one or two sentences the user can send as they are, with no code words;
- unless the coach mode in the profile is `off`: one coach note, following `references/coach.md`. When the wider view or the fresh eyes found something the user had not said, it is the question that would have found it ("sensei › Ask first next time: <question>"), so that the user asks it first next time, and the journal gets its `seen` line. Otherwise only on a clear signal;
- the next step, usually: "`/sensei:ship` to commit, `/sensei:ship pr` to go on to the pull request." If the repo has no `.sensei/config.json`, the next step is instead: "`/sensei:setup` writes the project map and config for this repo (~5 min)." If it has a config but no `.sensei/project.md`, add once: "`/sensei:setup map` writes the project map (~1 min)."

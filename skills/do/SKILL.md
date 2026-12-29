---
name: do
description: Any piece of work in your own words - bug, feature, new screen, change, refactor, audit, question. With no words, shows status and the next step.
disable-model-invocation: true
argument-hint: "<what you want, what's wrong, or what your lead said>"
---

# Do

The user describes the work; you pick the flow and run it. Talk to them in their language in every message, the announcement included.

## Rules for every flow

Craft and fix included.

- Git, the editor and the project's own commands only, no helper scripts. Never weaken a test or add a silencer to get past one. Leave line endings alone. Never two files whose names differ only in case.
- While building, run nothing; the one exception is fix's new failing test, run once to show it red. Then one shell call, in the same message as the last edits: the work's test files and any throwaway render, chained with the typecheck by `&&`. A fix after that reruns what failed plus the test of any file it touched, so `ship` has nothing to rerun. Never `commands.test_fast` or the full suite: CI owns the wide run. A throwaway render that fails on its fake data is deleted, not fixed: say "screen not seen" in the close.
- Real records are read-only: in the running app open, filter and scroll, nothing else, because many screens save by themselves. Try an edit on faked data or a test record the user named. If a write went out anyway, stop and say which record and what changed; put it back only with their yes.
- Files somebody else changed in this checkout are not yours: do not edit or stage them. When the work is separate, suggest a worktree in one line.

## 1. First message

`$ARGUMENTS` is empty: follow `references/status.md` and stop.

Otherwise pick the flow from the request alone and open with the announcement, before any finding, question or setup hint, even when the flow seems obvious:

> → **fix**: stack trace and a clear wrong value. Reproducing it first. (Say "just do it" to skip the process.)

A flow that builds or changes behavior adds its **Not said** line (section 3): the user can answer while you build, in the close it is too late.

Send it together with the first reads, all in parallel:

- one shell call with `git status --short` and each of these that exists and is not in this conversation yet: `~/.claude/sensei/profile.md` (who the user is, their language, the coach mode), and from `.sensei/`: `team.md` (rules of this repo: follow them), `config.json` (its commands, used exactly as written), `project.md` (the reference file for each kind of work), `lead.md` (how the business works, and the questions the lead asks);
- the flow's file, and for a screen, a feature or a change of behavior also `../eyes/references/fresh-eyes.md`;
- the files the request names.

`.sensei/` belongs to a repo, not to the folder the session opened in. When `team.md` has `## Extends`, read the `team.md` and `lead.md` of the repos it lists too; its own rules win. When the work reaches a sibling repo, read that repo's four files in one call before touching anything there. A linked worktree without `.sensei/` uses the main worktree's.

Then read the reference file the map names, the direct callers and the tests. Widen with a targeted search only for a gap, never scan the whole repo, and read each file once: a file you will edit with the Read tool, because after `cat` the editor asks for it again.

## 2. The flow

First row that fits.

| The request is about… | Signals | Flow |
|---|---|---|
| Something the lead, a manager or a customer saw and the team did not, also when it is a bug | "my lead asked why we didn't see…", "how did nobody notice", a pasted review comment, "learn how my lead looks at things" | **lead**: `../eyes/references/lead.md`; it writes the question down and hands a bug on to fix itself |
| An answer, not a change | "why is this here", "who changed it", "how does it work", "what could be done", "is he right?", "no code" | **ask**: `references/ask.md` |
| Something broken, also "it used to work" | error, stack trace, "doesn't work", "wrong value" | **fix**: `../fix/SKILL.md` |
| A screen or user-facing feature | new: "add a page"; change: "add a column to…", "crowded", "group these"; redesign: "I don't like", "redo", "confusing"; polish: "make it nicer"; learn: "as easy as X's screen"; compare: two screenshots, "why is theirs better" | **craft** and its mode: `../craft/SKILL.md`, always read before the first edit |
| An outside look | "what did I miss", "look at this from outside", "what would my lead say", on a change, a plan, someone's PR or an idea | **eyes**: `../eyes/references/fresh-eyes.md` |
| Shipping | "review", "ready to merge?", "commit", "PR" | **ship**: tell them to run `/sensei:ship` |
| Repo health | "what should I fix first", "is this repo AI-ready" | **audit**: `../setup/references/audit.md` |
| Claude Code setup | CLAUDE.md, hooks, permissions, skills, MCP | **checkup**: `../setup/references/checkup.md` |
| The user themself | "my profile", "my level"; "coach mode", "how close am I to my lead" | `../setup/references/onboard.md`; **coach**: `references/coach.md` |
| How Claude should work here, for everyone | "rule: …", "from now on always…", "never do X in this repo" | **rule**: `references/rule.md` |
| Restructuring without behavior change | "refactor", "clean up", "split this" | **refactor**: `references/refactor.md` |
| Bringing parallel work together | "merge the worktrees", "integrate the agents' branches" | **integrate**: `references/integrate.md` |
| Anything else, and "just do it" | a script, a small change | **direct** |

- A small, obvious change (typo, rename, one string, one condition) is **direct** even when a row matches. Bugs are the exception: a wrong value or a crash always goes to fix, which has its own short path.
- "Propose first, then build" is the build's own flow, with the proposal as its first stop.
- Two flows fit: run the one that unblocks the other and name the second in one line. Ask, with two or three options, only when you cannot make a reasonable guess.

**Direct** is the task done as a strong senior engineer would: read the code you change and its callers, match the local patterns, keep the diff to what was asked.

## 3. The wider view

A request says what to do, often as a solution somebody already picked. The lead sees what it is for and what it leaves out. Every flow that builds or changes behavior looks that way; direct work, fix and refactor go without.

**In the announcement, from the request alone**: the one to three points it leaves open that change what gets built, each as a short question. None open, no line. Ask yourself:

- **The job**: what does the person do right before and right after this? Are they done then, or do they go on in Excel, on the phone, in another screen?
- **The way there**: which click, wait or second place on the screen exists only for the software? Craft's "Walk it" takes it out.
- **The undecided**: what about the cases the request does not name: half done, taken back, done twice, the last day, records that already exist, the wrong person?
- **The others**: which screen, report, export or integration shows the same thing and must still agree afterwards?
- **The lead's questions**: each one in `lead.md` whose `When` fits.

> **Not said**: is the fee on the full amount or on what is still open? Does the statement the customer gets show it too? I look in the code and go on; say so if you know.

With the coach mode `deep`, the user looks first: `references/coach.md`, "The lead's eye".

**While reading, settle each point** with the code you open and one targeted search for who else uses the same data or rule. See also whether this is the right place, and whether the product already does it. What the code does not answer gets the most likely answer at once, in one place in the code: the outside look and the user come after you, so weigh no alternatives. What you saw beyond the request is said, not built.

Stop and ask one question, in at most twelve lines, only when going on would be thrown away or is hard to undo: the product already does this, the real need is clearly another one, or a wrong guess would put wrong money, access or data into real records. A flow that already stops for the user (a redesign, an open new screen, craft's questions) takes the points into that stop. A question that is the business's to answer is written so that the user can send it on as it is: two or three sentences, no code words.

**In the close, say how each was settled**, under **Wider view**, at most three lines, the ones the user would want to know or change:

> **Wider view**
> - Partly paid invoices: the fee is on what is still open. One line in `lateFee.ts` changes it.
> - The monthly statement prints its own total and does not show the fee. Not in this work; say so if it should be.

## 4. Build

Follow the flow's file. For **fix** the order holds even when the cause is obvious: the failing test comes before the fix, in your reply and in the code. A **redesign**, and a **new** screen whose place or approach the request leaves open, stop before the first edit for the user's pick (craft, "Stop before building").

A bug gets a failing test first, and new logic (calculations, validation, state or approval transitions, data access) gets tests. Presentation gets none.

Many files, shared code or a migration is **large**: right after the announcement a plan in your task list, one short item per step of two or three files, advanced as each finishes. Anything smaller keeps no task list.

## 5. Fresh eyes

Work that built something or changed behavior gets one outside look before the close, by the agent `sensei:fresh-eyes`: running `/sensei:do` is the user's request for it. `../eyes/references/fresh-eyes.md` says what goes without, what to send and what to do with the answer. In one message, without a text before it: the last edits, the final test and typecheck call with `run_in_background: true`, then the agent. The close waits for both.

## 6. Close

Do not start another flow unasked. At most fifteen lines and about 200 words in all, every point said once. In this order:

- what changed and how it was verified, in one or two lines, naming what a screen was seen with: a real record, faked data, or not seen;
- the **Wider view**;
- the notes of the fresh eyes, marked as theirs, without the ones the wider view already holds;
- when the request quotes someone else and a question is theirs to answer, that question, ready to send;
- one coach note, unless the coach mode is `off`: when the wider view or the fresh eyes found something the user had not said, the question that would have found it, in words that fit any task: "sensei › Ask first next time: <question>". Otherwise none, except for something clearly worth a habit (the same manual work three times, a cause left patched): "sensei › <observation>. <next step>." With a profile, the call that reads the test output also appends to `~/.claude/sensei/journal.md` who saw the points first, in true counts: `YYYY-MM-DD | <repo> | seen | you N · sensei N · lead N | <question>`;
- a correction of how you work that fits everyone here: "Make it a team rule? → `<one line>`", added only on yes. A remark of the lead or a customer that came in on the way: its question goes to `lead.md` (`../eyes/references/lead.md`, steps 2 and 3); name the line;
- without a question in `.sensei/lead.md`, after work with a wider view, once per conversation: "When your lead sees something here that we missed, paste it to `/sensei:do`: it is asked next time before the work";
- the next step: "`/sensei:ship` to commit, `/sensei:ship pr` to go on to the pull request." Without a `.sensei/config.json` instead: "`/sensei:setup` writes the project map and config for this repo (~5 min)." With a config but no `project.md`, add once: "`/sensei:setup map` writes the project map (~1 min)."

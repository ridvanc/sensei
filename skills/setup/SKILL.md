---
name: setup
description: Set sensei up for this repo once - developer profile, repo commands, gates, git hooks, quick checkup and audit.
disable-model-invocation: true
argument-hint: "[profile | gates | audit]"
---

# Setup

Run once per repo, about 5 minutes of the user's time. Everything later (`/sensei:do`, `/sensei:ship`, the gates) reads what this writes, so nothing is rediscovered in later sessions.

Talk to the user in their language. Write files in English. The user is a mid or senior developer: no basics.

`GATE` below means `python3 <plugin root>/hooks/gate.py`; the plugin root is two levels above this skill's directory. Write the path out in every command: a shell variable for it makes Claude Code stop and ask permission.

With an argument, run only that part: `profile` (step 1), `gates` (steps 2–4), `ui` (step 5b), `map` (step 5c), `audit` (step 6).

## 0. Where are we

Run `GATE status`. If this is not a git repo, say that gates need git, do step 1 only, and stop. If `setup` is already true, show the current `.sensei/config.json` in a few lines and ask which part to redo.

## 1. Profile

If `~/.claude/sensei/profile.md` exists, say so in one line and move on. Otherwise follow `references/onboard.md` (interview, levels, profile file). Keep it to two short question batches.

## 2. Commands

Run `GATE detect`. It guesses the stack, the build, test and lint commands, and per-file checks. Read `references/config.md` for the config format and what makes a good fast test.

Then confirm with the user in **one** batch, showing your best guesses:

1. **Fast test**: the command a gate runs at the end of every turn with changes. Must finish in about 2 minutes. Suggest a filter (unit tests only, the main test project) if the full suite is slower.
2. **Full test**: what `/sensei:ship` runs before a commit.
3. **Per-file checks** after each edit: lint, format or a type check that takes a file. Keep each under ~10 seconds; drop a check that cannot take a single file.
4. **Shared code**: paths where any change needs a review (for example `src/Shared/**`, `packages/ui/**`). Can be empty.
5. **New tests only** (`test_files`): `detect` suggests one for vitest, jest, pytest, dotnet and go. With it, the end of a turn runs only the test files written or changed in this work, and the full fast test runs once at commit. Recommend it when the fast test takes more than a minute.

Run the fast test once now and time it. If it is red **before** any change, stop and tell the user: the gate would block every turn. Agree on a narrower command or fix first. If it fails because a database or service is down, note which one; the gate reports such runs as "could not verify" instead of blocking.

## 3. Write config

- `.sensei/config.json` as in `references/config.md`.
- `.sensei/.gitignore` with `state/`, `now/` and `look/*/` (screenshots; the look specs stay).
- Tell the user `.sensei/config.json` is meant to be committed, so the team gets the same gates.
- Ask once: "Any working rules Claude should follow here for everyone (test scope, what to ask before, branches)?" Add each answer with `GATE rule "<rule>"`. If the repo belongs to a product split across repos, offer `## Extends` in `.sensei/team.md` pointing at the repo that holds the shared rules.
- If `GATE status` lists anything under `not_in_git` (for example `.sensei/` is in `.gitignore` or `.git/info/exclude`), say that teammates will not get those files and ask before changing the ignore rule.

## 4. Git hooks

Run `GATE install-git-hooks`. It adds the same commit gate and the `Sensei-Verified` trailer to commits made outside Claude.

If it reports existing hooks (exit 3, for example husky or lefthook), show which ones and ask before running `GATE install-git-hooks --append`. If the hooks directory is committed (`core.hooksPath` inside the repo), say that appending changes a file the team shares.

## 5. Quick checkup

Run only the mechanical checks of `references/checkup.md` (its step 2) on CLAUDE.md and `.claude/`. Fix safe mechanical problems with the user's OK. Mention that `/sensei:do check my Claude setup` runs the full checkup.

If CLAUDE.md has no build and test commands, offer to add the confirmed ones in two lines.

## 5b. UI map

If the repo has a user interface, follow `references/ui.md`: it writes `.sensei/ui.md` and the golden screen, so every new screen starts from the product's own components. Ask first if the user wants to skip it for now; `/sensei:setup ui` runs it later.

## 5c. Project map

Follow `references/project-map.md`. It writes `.sensei/project.md`: layers, one reference implementation per kind of file, the team's vocabulary, key dependencies and constraints. `GATE context` reads it before every task, so the codebase is understood once, not per task. Skip if it already exists and `GATE map --check` says `ok`.

## 5d. Status line

Skip if `~/.claude/settings.json` already runs sensei's status line. Otherwise ask once: "Show sensei in Claude Code's status line (plan progress as a percent bar, tests running or green, other sessions here)? It adds `statusLine` to `~/.claude/settings.json`, turns on Claude Code's task list there (`env.CLAUDE_CODE_ENABLE_TODO_TOOLS`, off by default in the terminal; the plan bar needs it), and never replaces a status line you have." On yes: `GATE statusline --install`. Exit 3 means the user has a status line of their own: ask once whether sensei's part should show after it. On yes: `GATE statusline --install --combine`; `GATE statusline --remove` later puts theirs back as it was. The desktop app and VS Code need none of this: sensei pins the same line under the prompt there. An install from an older sensei is brought up to date at session start, on its own.

## 5e. Focus view

Even when 5d was skipped: unless `~/.claude/settings.json` already has `"viewMode": "focus"`, ask once: "Hide code in the transcript too (focus view: your prompt, one line per tool call with its +/- counts, and the answer)? It sets `viewMode` and the fullscreen renderer it needs (`tui`) in `~/.claude/settings.json`, and `claudeCode.focusView` in VS Code, leaving any value you set alone." On yes: `GATE focus --install`; `GATE focus --remove` takes it back.

## 6. Audit

Ask: "Run the repo audit now? Two read-only agents, a few minutes." On yes, follow `references/audit.md`. On no, say `/sensei:do audit this repo` runs it later.

## 7. Close

In a code block:

```
🥋 sensei is on in <repo>
⏱️ Fast test   <command> (<duration>)
🧭 Map         .sensei/project.md (<layers> layers, <patterns> patterns) | skipped
🔍 Checks      <globs>, or none
🪝 Git hooks   installed | appended | skipped
📟 Status line installed | after yours | skipped
🔇 Focus view  on | skipped
👉 Next        /sensei:do <your next task>
```

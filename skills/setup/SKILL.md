---
name: setup
description: Set sensei up for this repo once - developer profile, repo commands, quick checkup and audit.
disable-model-invocation: true
argument-hint: "[profile | commands | cleanup | ui | map | lead | audit]"
---

# Setup

Run once per repo, about 5 minutes of the user's time. `/sensei:do` and `/sensei:ship` read what this writes, so nothing is rediscovered in later sessions, and the lead's questions are asked of every piece of work. sensei runs no hooks: nothing runs between commands.

Talk to the user in their language. Write files in English. The user is a mid or senior developer: no basics.

`GATE` below means `python3 <plugin root>/hooks/gate.py`; the plugin root is two levels above this skill's directory. Write the path out in every command: a shell variable for it makes Claude Code stop and ask permission.

With an argument, run only that part: `profile` (step 1), `commands` (steps 2–3), `cleanup` (step 4), `ui` (step 5b), `map` (step 5c), `lead` (step 1b), `audit` (step 6).

## 0. Where are we

`git rev-parse --show-toplevel` and whether `.sensei/config.json` exists. If this is not a git repo, say that sensei needs git, do step 1 only, and stop. If the config exists, show it in a few lines and ask which part to redo.

## 1. Profile

If `~/.claude/sensei/profile.md` exists, say so in one line and move on. Otherwise follow `references/onboard.md` (interview, levels, profile file). Keep it to two short question batches.

## 1b. The lead's questions

The part of the setup that changes the work most: a question written here is asked before every piece of work it fits. Skip if `.sensei/lead.md` has questions, unless the user asked for `lead`.

Ask one thing: "What did your lead, manager or a customer last say you should have seen? Two or three remarks in your own words are enough." Then follow `../eyes/references/lead.md`:

- Remarks come: turn each into a question (its steps 2 and 3), write them and show them. Leave its step 4 for `/sensei:do`: setup changes no product code.
- "Nothing comes to mind", or nobody plays that role: "Starting from nothing" there, the starter list first. A message the user sends to the lead can be answered days later; `/sensei:do` takes the answer then.

The list never stays empty without the user having said no to the starter list. End with one line: "Whenever someone sees something you missed, paste it to `/sensei:do`."

## 2. Commands

Run `GATE detect`. It guesses the stack and its build and test commands. Read `references/config.md` for the config format.

Then confirm with the user in **one** batch, showing your best guesses:

1. **Build**: the typecheck or build `do` and `ship` run once when the work is written.
2. **Test files**: a command that runs only the given test files (`detect` suggests one for vitest, jest, pytest, dotnet and go). Without it, Claude passes the files to the test runner itself.
3. **Full test**: for reference and `integrate`; `do` and `ship` leave the wide run to CI.
4. **Finishing**: how a piece of work gets to a pull request here. Look for a skill or command of the user's own that does it (`~/.claude/commands/`, `~/.claude/skills/`, `.claude/commands/`, `.claude/skills/`: names or descriptions with push, publish, ship, pr) and offer it as `publish`. `/sensei:ship pr` then hands over to it. None, and the remote is not GitHub or GitLab: say that `ship` can only give the create-PR link until there is one.
5. **Running app**, only for a repo with an app or an API: the address it answers on, what else must be up, who signs in. Take the address from what is really used: a local override (`.env.local`, a launch profile) wins over the default. This becomes `run`.

Run each command you are about to save once, or check that it exists (`package.json` scripts, the solution file). A command CLAUDE.md names that does not exist is a finding: show it and offer to fix the line.

## 3. Write config

- `.sensei/config.json` as in `references/config.md`. If an older one has keys that file lists as no longer read, offer once to drop them.
- `.sensei/.gitignore` with `look/*/` (screenshots; the look specs stay).
- Tell the user `.sensei/` is meant to be committed, so the team gets the same commands, rules and map. If `git check-ignore -q .sensei/config.json` says it is ignored, ask before changing the ignore rule.
- Ask once: "Any working rules Claude should follow here for everyone (test scope, what to ask before, branches)?" Append each answer as a `- ` line to `.sensei/team.md` (create it with a `# Team rules` heading). If the repo belongs to a product split across repos, offer `## Extends` in `.sensei/team.md` pointing at the repo that holds the shared rules.

## 4. Cleanup

Run `GATE cleanup`. It takes out what an older sensei installed outside the plugin: the `# sensei-gate` blocks in this repo's git hooks (they ran the commit gate and added the `Sensei-Verified` trailer; the rest of each hook stays) and sensei's status line in `~/.claude/settings.json` (a status line the user had before is put back). Nothing to remove is fine. Say in one line what it removed.

## 5. Quick checkup

Run only the mechanical checks of `references/checkup.md` (its step 2) on CLAUDE.md and `.claude/`. Fix safe mechanical problems with the user's OK. Mention that `/sensei:do check my Claude setup` runs the full checkup.

If CLAUDE.md has no build and test commands, offer to add the confirmed ones in two lines.

## 5b. UI map

If the repo has a user interface, follow `references/ui.md`: it writes `.sensei/ui.md` and the golden screen, so every new screen starts from the product's own components. Ask first if the user wants to skip it for now; `/sensei:setup ui` runs it later.

## 5c. Project map

Follow `references/project-map.md`. It writes `.sensei/project.md`: layers, one reference implementation per kind of file, the team's vocabulary, key dependencies and constraints. `do` and `ship` read it, so the codebase is understood once, not per task. Skip if it already exists and `GATE map --check` says `ok`.

## 6. Audit

Ask: "Run the repo audit now? Two read-only agents, a few minutes." On yes, follow `references/audit.md`. On no, say `/sensei:do audit this repo` runs it later.

## 7. Close

In a code block:

```
🥋 sensei is set up in <repo>
🔨 Build       <command>
🧪 Test files  <command>, or none
🚀 Finish      <publish>, or commit only
🖥️ Run         <url>, needs <what else>, or none
🧭 Map         .sensei/project.md (<layers> layers, <patterns> patterns) | skipped
👁️ Lead        <n> questions | message ready to send | none, by choice
🧹 Cleanup     <what was removed> | nothing to remove
👉 Next        /sensei:do <your next task>
```

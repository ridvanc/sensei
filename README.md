<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img alt="sensei" src="assets/logo-light.png" width="420">
  </picture>
</p>

<p align="center"><b>Quality gates and a senior-peer workflow for Claude Code.</b></p>

<p align="center"><a href="README.tr.md">Türkçe</a></p>

https://github.com/user-attachments/assets/d1ca1557-f58c-4f53-b1c7-296acc533402

Install sensei once and use it for every task. Three commands, and hooks that check the work even when you forget the commands. It is built for mid and senior developers and never explains the basics.

- **Unverified work can't slip through.** After every edit a fast check runs. A turn that changed code ends with your fast tests, run by a hook, not by the model's word. Commits are scanned for weakened tests, silencers, debug leftovers and secrets, and get a `Sensei-Verified` trailer.
- **Screens that get used, not just screens that work.** A brief that describes the user's job, every state built, a look at the real screen, and a polish round against a craft checklist.
- **Every piece of work teaches something.** `ship` ends with a short retro, built from facts the gates collected: what went well, where time or tokens went, and one change for next time, ready to become a guard.
- **Light on tokens.** About 400 tokens of fixed cost per session. Green gates cost nothing; red ones send back at most 20 lines.

## What's new

**0.13.6**: one throwaway render; if it fails on fake data it is dropped and the close says the screen was not seen, and `ship` does not retry.

**0.13.5**: a fix reruns the tests of the files it touched, so `ship` reruns nothing; the close of `do` and `craft` is at most eight lines.

**0.13.4**: `ship` skips its look when `do` already looked with no edit since, and ends with no retro line.

**0.13.3**: the rules for every flow sit at the top of `do` and `craft`, so screen work follows them too.

**0.13.2**: fewer turns.
- Task list only for large work; `ship` keeps none.
- Tests and typecheck in one shell call; at most two throwaway renders.
- No line-ending checks; no file names that differ only in case.

**0.13.1**: no git hooks, no wide test run.
- `/sensei:setup` installs no git hooks, and removes the sensei blocks an older version left: commits run no Python.
- `do` and `ship` never run `test_fast` or the full suite: typecheck and the work's own test files only. CI owns the wide run.

**0.13.0**: lean. Do the work, look at the screen, suggest, done.
- No hooks and no Python while working: `do` and `ship` read the profile, `team.md`, config and project map themselves, once. No Python status line. Only `/sensei:setup` still runs its script.
- `do` and `ship` run no helper scripts: git, the editor and the project's own commands only.
- Checks are batched: nothing runs while building; at the end the work's tests in one command, the typecheck once.
- craft: build, then render the real screen once. No scoring rounds, critic or state specs unless asked.
- ship: scope, one look at the result with up to three suggestions, typecheck and fast tests in one call, commit. No verifier, no test-validity, no full suite (CI owns it), no commit gate.

**0.12.8**: ship stays a few minutes after a long do.
- Ship has a five-minute budget and repeats nothing `do` already did.
- Large work: the full suite starts in the background right after Scope and runs while verify and review do; the check then waits for it and runs the fast tests on the final tree.
- No verifier when the diff already has tests for its logic.
- A red full run is not run again whole: only the red files and the fast tests.
- `test-validity` runs only the new test files, with the checkout's `node_modules` (and `.venv`, `vendor`) linked into the base worktree. Before, the base had no dependencies, every test failed there and "valid" meant nothing.

**0.12.7**: screen work keeps its quality on the short path.
- Screen work always reads the craft skill before the first edit; a fast run had skipped it.
- A "too crowded" request gets a fixed target: one summary line at rest that opens from its header, opening by itself on anything blocking, the same layout for one item as for many, one detail open at a time. Shared lists go in the shared components folder; the open/close rules get one small test.
- Before done the real parent screen is rendered once, not only the new piece.

**0.12.6**: a shorter ship.
- The commit gate runs the tests last: a commit it refuses for a missing review, a staged secret or another session's file no longer waits minutes for tests first. In real ships that was 4–5 minutes per refused commit.
- Ship's check is sized: `test_fast` for small and medium work, the full `test` only for large. It runs once, on the final staged diff; a stash or edit after it made the commit gate run the tests again.
- A red test outside the work's files is rerun once and reported, not debugged.
- Steps by size: a small change is scope, check, commit and a one-line retro. The PR description runs only when asked. Nothing the conversation already knows is looked up again.

**0.12.5**: each check once.
- At session start Claude is told what the gates already verify and which configured commands (build, lint) to run once, when the work is done, instead of after every edit: on a slow typecheck or test suite that is most of a long task's time.
- New tests only where they pay: a bug gets a failing test first, new logic (calculations, validation, state or approval transitions, data access) gets tests, presentation (layout, text, styling) gets none. UI alone no longer makes a change large, so a screen change no longer starts the verifier and `test-validity`; craft's state spec is for new screens only.
- `"gates": {"verifier": false}` turns off the verifier, `test-validity` and the state spec for a repo.
- A repeated check is caught when the command first changes into the same checkout (`cd <repo> && ...`).
- Fix: `"gates": {"repeat": false}` was rejected as an unknown gate.

**0.12.4**: faster hooks, no repeated checks.
- Hooks no longer start git to find the repository: each one runs about twice as fast, and a tool call pays for two of them. Set `SENSEI_PYTHON` (in `env` of `~/.claude/settings.json`) to a Python that starts fast, for example a python.org install instead of the Microsoft Store one on Windows: the hooks and the desktop status bar use it.
- A check the session already ran on the same, unchanged tree (typecheck, lint, a test run) is refused with a pointer to the earlier output: it would only print the same result again. Change the code first, or prefix the command with `SENSEI_SKIP=1` for a flaky run. `"gates": {"repeat": false}` turns it off.
- The terminal status line works on a Windows console that is not UTF-8, and keeps a status line you had before without a stray separator.

**0.12.3**: nothing to run after an update.
- A status line an older sensei installed is brought up to date at the next session start, once, and the banner says what changed (from 0.12.0: the 5-second refresh, and on Windows the forward slashes). A setting you change afterwards stays as you set it.
- `/sensei:setup` asks about focus view even where the status line is already set up.

**0.12.2**: the status line on Windows.
- Claude Code runs a status line command in Git Bash on Windows, which drops backslashes: `statusline --install` now writes its paths with forward slashes, and a status line you had before sensei's runs in Git Bash too. Run `statusline --install` once more if you set it up on Windows before.

**0.12.1**: the status bar in every Claude Code app, and no code in the transcript.
- The status bar in the desktop app and VS Code: Claude Code draws its status line only in the terminal, so sensei pins the same line under the prompt there, kept current while Claude works, a long `/sensei:ship` included. In the desktop app the percent bar follows the app's own plan list. Nothing to set up: it comes with the plugin (a hooks module, `hooks/bar.ts`), and the terminal keeps its own status line.
- The terminal status line stays current between messages too: Claude Code reruns it only after a new message, so during a long test run or a quiet session it froze. `statusline --install` now asks Claude Code to rerun it every 5 seconds (`refreshInterval`; a run takes about 0.1 s), or as often as your own line asked. Run `statusline --install` once more to get it.
- `/sensei:ship` puts its steps (scope and size, review, full check, commit, PR description, retro) in the task list and checks each off, so the status bar shows how far ship has got.
- Focus view: `gate.py focus --install` (setup offers it; `statusline --install --focus` does both) turns on Claude Code's focus view: your prompt, one line per tool call with its +/- counts, and the answer, no code. It sets `viewMode` to `focus` and `tui` to `fullscreen` (focus view needs that renderer) in `~/.claude/settings.json`, and `claudeCode.focusView` in VS Code's user settings on Windows, macOS and Linux, leaving any value you set alone. `/focus` shows the steps again; `focus --remove` takes back only what install added. The desktop app keeps tool calls folded in its Normal transcript view.

**0.12.0**: several Claude sessions in one checkout, and a view of the work while it runs.
- Parallel sessions: sensei knows which session edited which file. A session can't edit another session's uncommitted file: the edit is refused with who holds it and since when, and `gate.py claim <file>` hands it over on your word. The end-of-turn tests run only for a session that changed something, and a red caused by another session's files is named, not "fixed". The commit gate refuses another session's staged files; a session commits its own verified files even while another session's work is red (`Sensei-Verified: build,test,carried`). `gate.py mine` tells `ship` what to stage. Shell commands count too: what a command changes is that session's edit, a command that writes another session's file (`sed -i`, a redirect, an inline script) or would throw away everyone's uncommitted work (`git stash`, `reset --hard`, `checkout .`, a branch switch) is refused, and a change one makes anyway is named. Task cards are per session on a shared branch. At session start Claude hears what the other session works on and suggests a worktree for separate work. A session that ends frees its files. `"gates": {"sessions": false}` turns it off.
- Plan first: with each request Claude is reminded to put work with more than one step in its task list before the first change, then go straight on (about 45 tokens a request; `"gates": {"plan": false}` turns it off). A request that reads as several steps (numbered items, or long) gets it as an order naming the tool to load (about 75 tokens). If the task list stays untouched, Claude hears it once more after the request's first command or change. Notes given once at session start, or worded as a suggestion, were skipped in live runs.
- Status line: `gate.py statusline --install` (setup offers it) shows the plan as a percent bar with the current step (the task when there is no plan), one word on the tests (⏳ running, ✅ green, ⚠️ unverified) and other sessions; nothing about single files. It never replaces a status line you have: `--install --combine` shows sensei's part after yours, and `--remove` puts yours back. Install also turns on Claude Code's task list (`env.CLAUDE_CODE_ENABLE_TODO_TOOLS`): the terminal CLI keeps it off by default, and without it there is no plan to show. `--remove` takes back only what install added.
- Visible gates: a session banner, a ✅ line when a turn's tests pass, ❌ when they send work back, and an icon dashboard for `/sensei:do`. All of it is for you and costs no model tokens.
- Fix: `"gates": {"edit": false}` no longer turns off the end-of-turn tests too.

**0.11.0**: gates that hold up under real use, and escaped bugs traced to their commit.
- Parallel-safe: hooks that fire together (parallel edits, subagents, two sessions in one repo) no longer overwrite each other's state.
- A broken `.sensei/config.json` is never silent. Session start, the edit check, the commit gate and the status name the problem: invalid JSON (with line and column), a wrong type, an unknown key ("did you mean …"), a timeout longer than its hook allows. Bad values are dropped and the rest still applies. `"gates": {"edit": false}` turns off the edit check alone.
- Git hooks fail open: when Python or the plugin is gone, a commit goes through with "commit not checked" instead of being blocked. Outdated hooks are refreshed at session start; `gate.py install-git-hooks --remove` takes them out.
- A fast test that leaves logs or reports behind keeps its green, and the status lists the files to `.gitignore`. A test that rewrites code is named, and the next turn checks again.
- The commit gate also sees `bash -c "git commit …"`, `sudo`, `env` and `time` prefixes, and subshells.
- Wider commit scan: conflict markers; Stripe, GitHub, Slack, Google, npm, Azure and AWS secrets, and secret values in committed `.env` files; Go, Rust, XCTest, Cypress, JUnit and .NET test files with their skip markers; more debugger leftovers; Python `except:` with only `pass`. `sensei-allow` now exempts its line from every rule.
- Measured: flaky runs (red, then green on the same tree with no change) in `report` and the status; gate time per piece of work in the retro; a hint when the fast test is slow and `test_files` is not set.
- Fix flow: `gate.py origin <file>:<line>` names the commits behind the lines and whether a gate saw them; `gate.py defect` writes the `.sensei/defects.md` entry.
- Look script: every spec problem listed at once, the missing tool named, a dev server that fails shows its last lines, and the server never keeps running after the script (Ctrl-C included).
- Housekeeping: the event log rotates at 1 MB, review marks older than 30 days are pruned, the edit check stays within its hook's time limit.

**0.10.2**: `gate.py` prints UTF-8 on every console. On Windows, `learn-from` no longer crashes on a commit message with non-ASCII letters.

**0.10.1**: a build that fails because a running app locks its output (`MSB3027`, "being used by another process", `EBUSY`) is reported as "could not verify", not as red. `detect` suggests `--artifacts-path` for .NET so builds stay off the running app's `bin/`.

**0.10.0**: make your work like a teammate's, even when they don't use Claude; shorter gate waits.
- `/sensei:craft learn <name>`: `gate.py learn-from "<name>"` finds the files that person touched most, grouped by kind (components, hooks, endpoints, services, tests). Their screens become UX patterns in `.sensei/taste.md`; their files become the reference implementations in `.sensei/project.md` that every later task copies.
- Shorter waits: with `commands.test_files` the end of a turn runs only the test files written or changed in this work (none changed, nothing runs); the full fast test runs once, at commit. `ship` runs the full test with `gate.py run test`, which records the green run, so the commit gate doesn't run the tests a second time. `detect` suggests `test_files` for vitest, jest, pytest, dotnet and go.
- Checkable patterns: a pattern can carry ``Check: `<glob>` ~ `<regex>` ``. `gate.py patterns` lists changed files that match the glob but miss the pattern; craft runs it after building, and `ship` turns each one into a review finding.

**0.9.0**: one team, one Claude.
- Team rules: `.sensei/team.md` is loaded into every developer's session and wins over personal preferences. Say "rule: …" to `/sensei:do`, or accept the offer after you correct Claude; `gate.py rule "<rule>"` appends it with your name and the date.
- Learn from a teammate's screen: `/sensei:craft learn <file, branch, PR, URL or screenshot>` turns what makes it easy (defaults, remembered filters, bulk actions, inline edit, keyboard paths) into one-line patterns under `## Patterns` in `.sensei/taste.md`. Every screen built later, by anyone, takes the patterns that fit into its brief, and the critic checks them.
- Shared across repos: `## Extends` in `team.md` or `taste.md` pulls the rules and patterns of another repo (for example an API and its UI). `gate.py taste` prints the merged bar.
- Session start and `status` warn when `.sensei/` files are not in git, so teammates would not get them.

**0.8.1**: gates that follow you into worktrees.
- A linked worktree without its own `.sensei/` uses the main worktree's config, quality bar and map.
- Verification travels with the change: a commit in a worktree passes the test and review checks for files whose exact diffs were green or reviewed in the main worktree. The trailer ends in `carried`.
- The commit gate follows `git -C <dir>`, `cd <dir> &&` and `git add <paths>`, skips an `--amend` with nothing staged, and also runs for PowerShell commands.
- Missing git hooks are reinstalled at session start. `ship` can hand the commit to your own skill (`publish` in the config). `retro --ref` reads another commit, and `retro --log` writes one row per commit.

**0.8.0**: project intelligence and context routing.
- `.sensei/project.md`: a short project map (layers, one reference implementation per kind of file, the team's vocabulary, key dependencies, constraints). Drafted by a script in `/sensei:setup map`, corrected once, committed. Never rebuilt per task.
- `gate.py context "<task>"`: before reading code, `do` asks a script which files matter: name and content matches, direct imports and type references, their tests, and the pattern to copy when nothing exists yet. No extra model call. Files already read and unchanged are marked so they are not read again (reset after `/compact` and `/clear`).
- Stale map detection: missing references and new code folders show up at session start and in the retro; only those lines are fixed.
- Measured, not claimed: the retro counts reads inside and outside the selection, the journal marks each piece of work `ctx` or `noctx`, and `do` compares tokens per work for each size class. `scripts/context_replay.py` replays past commits through the router (on a 1.9k-file .NET + React repo: 30% of the changed files found from the commit subject alone, selection ~2.4% of the code bytes).
- Repos without a map keep working: the router falls back to names and content.

**0.7.0**: depth and measurement.
- `verifier` agent: tries to break large changes with edge-case tests, from the task card and the diff only.
- Test validity: new tests must fail on the base commit and pass now (`gate.py test-validity`).
- SubagentStop gate: an agent in a worktree can't hand back red work.
- Escaped bugs are recorded in `.sensei/defects.md` with the layer that missed them, and pattern-level bugs get a guard.
- `do` gains `refactor` (pin behavior first) and `integrate` (bring parallel worktree branches together).
- Metrics in `/sensei:do`: work done, verified rate, escaped bugs, tokens per piece of work.

**0.6.0**: screens that get used.
- `setup` maps the product's UI building blocks to `.sensei/ui.md` and keeps a golden screen.
- The look script renders every state with faked API responses and checks console errors, overflow and accessibility, with no model tokens.
- `critic` agent scores the screenshots against the brief without seeing code; up to two polish rounds.
- A Playwright state spec stays in the repo as proof. Consistency check for raw colors, inline styles and arbitrary values. Accessibility joins the craft checklist.

**0.5.0**: three commands and gates. A breaking release.
- `/sensei:setup`, `/sensei:do`, `/sensei:ship` replace the 12 commands of 0.4 ([mapping](#old-commands)).
- Hooks: an edit check, a verify gate on Stop, a commit gate, git hooks and the `Sensei-Verified` trailer.
- A task card per branch that survives `/compact` and `/clear`.
- A retro at the end of `ship`, logged to your journal with size, verification and tokens.
- Fixed cost per session down from ~1,560 to ~270 tokens.

**0.4.0**: `do`, `fix`, `review`, `redesign`; change mode for `brief` and `polish`.
**0.3.0**: craft track: `brief`, `polish`, `compare`, `.sensei/taste.md`.
**0.2.0**: `checkup`. **0.1.0**: `onboard`, `audit`, the coach.

---

## Contents

1. [Requirements](#1-requirements)
2. [Install](#2-install)
3. [Set up a repo](#3-set-up-a-repo)
4. [Daily use](#4-daily-use)
5. [The gates](#5-the-gates)
6. [Retro and coaching](#6-retro-and-coaching)
7. [Files sensei creates](#7-files-sensei-creates)
8. [Using sensei with a team](#8-using-sensei-with-a-team)
9. [Update and uninstall](#9-update-and-uninstall)
10. [Troubleshooting](#10-troubleshooting)
11. [FAQ](#11-faq)

---

## 1. Requirements

- **Claude Code** with plugin support: terminal, IDE extensions or desktop app.
- **python3** (3.8 or newer), for the hooks.
- **Node and Playwright** in the project, only for the screen pipeline's look step. Without them, craft reasons through the states from the code. macOS with the Xcode command line tools and most Linux distributions have it. On Windows, use WSL or Git Bash with Python installed.
- **git**. Gates work only in git repositories.

## 2. Install

### Option A: from GitHub (recommended)

Inside Claude Code, run:

```
/plugin marketplace add ridvanc/sensei
```

```
/plugin install sensei@sensei-marketplace
```

Restart Claude Code.

### Option B: from a local clone

```bash
git clone https://github.com/ridvanc/sensei.git
```

```bash
claude --plugin-dir /path/to/sensei
```

The plugin is active only for that session.

### Check that it works

Type `/sensei` in Claude Code. You should see `sensei:setup`, `sensei:do` and `sensei:ship`. Then run `/sensei:do` with no words: it shows the status.

## 3. Set up a repo

```
/sensei:setup
```

About five minutes, once per repo:

1. **Profile**: two short question batches the first time you use sensei anywhere. Your role, how you use AI, your goals, and the coach mode.
2. **Commands**: sensei reads the repo and guesses build, test and lint commands. You confirm, in one batch, the **fast test** (runs at the end of each turn with changes; aim for under 2 minutes), the **full test** (runs in `ship`), per-file **checks**, and **shared code** paths that always need a review.
3. **Gates**: writes `.sensei/config.json` and installs the git hooks.
4. **Quick checkup** of CLAUDE.md and `.claude/`.
5. **Audit** of engineering quality and AI-readiness, if you want it now.

Gates stay off in repos without `.sensei/config.json`, so installing the plugin user-wide is safe.

## 4. Daily use

```
/sensei:do <what you want, or what's wrong>
/sensei:ship
```

`do` reads your words and picks the flow:

| You say… | Flow |
|---|---|
| a stack trace, "X shows NaN", "doesn't work" | **fix**: reproduce with a failing test, root cause, smallest fix, regression test, same bug elsewhere |
| "add a settings page" | **craft, new**: a brief (at most four questions, with guesses), built from the product's components (`.sensei/ui.md`), every state rendered by the look script, scored by the critic, up to two polish rounds, a state spec as proof |
| "add an export button to the invoices table" | **craft, change**: the same, plus today's flow and what must not break |
| "I don't like this screen" | **craft, redesign**: 2–3 wireframe directions, rebuilt step by step |
| "works but rough" | **craft, polish**: a craft score and one or two rounds |
| "why is theirs better than mine" | **craft, compare** |
| "make mine as easy as Ana's orders screen", "learn from Ana" | **craft, learn**: her screens become patterns in `.sensei/taste.md`, her files the references in `.sensei/project.md`; applied to every later screen and checked at `ship` |
| "rule: run only the related test project" | **rule**: added to `.sensei/team.md`, followed by every developer's Claude |
| "what should I fix first" | **audit** |
| "my hook doesn't fire" | **checkup** of your Claude setup |
| "refactor…" | **refactor**: behavior pinned by tests, then small steps |
| "merge the agents' worktrees" | **integrate**: overlaps first, merged one by one into an integration branch |
| anything small or else | **direct**, no ceremony |

Say "just do it" to skip the process. The gates still run.

For medium and large work, `do` writes a three-line **task card** (intent, done when, must not break) to `.sensei/now/<branch>.md`. It comes back after `/compact` and `/clear`, so long work keeps its decisions.

You don't have to type `/sensei:do`. Ask in plain words ("build the billing screen", "this crashes") and Claude loads the hidden **craft** and **fix** skills on its own. The gates run either way.

`/sensei:ship` finishes the work:

1. Stages what belongs to this work and proposes splitting the rest.
2. Reviews sized to the diff: small diffs rely on the commit scan; medium ones get a full review (correctness, AI-code mistakes, blast radius, tests, craft); large ones first go to the `verifier` agent, which writes edge-case tests, and the new tests are checked to fail on the base commit.
3. Runs the full test and other configured commands.
4. Commits through the commit gate.
5. Writes the PR description, then asks before pushing or opening a PR.
6. Runs the retro.

`/sensei:do` with no words shows where you stand: gates, task card, unverified files, verified commits, gate blocks and false positives, work done, escaped bugs, tokens per piece of work, and one next step.

### Several sessions in one checkout

Two Claude sessions in one folder used to mix their work: one session's tests failed on the other's half-done files, and a commit picked up both. sensei keeps them apart:

| | What happens |
|---|---|
| Edit | Each edit is recorded for its session. Another session's uncommitted file is refused, with who holds it and since when. `gate.py claim <file>` hands it over, on your word. |
| Shell command | What a command changes counts as that session's edit. A command that writes another session's file (`sed -i`, `>`, `tee`, `cp`, `rm`, an inline script) is refused, and so is one that would throw away or move everyone's uncommitted work: `git stash`, `reset --hard`, `checkout .`, `restore .`, `clean -f`, a branch switch. `git stash push -- <your files>` passes. A change a command makes to another session's file anyway is named to Claude at once. |
| End of turn | Tests run only for a session that changed something. If they fail on another session's files, Claude says so and leaves them alone. |
| Commit | Another session's staged files are refused. Your own verified files commit even while another session's work is red: the trailer says `carried`. `ship` stages from `gate.py mine`. |
| Task card | One per session on a shared branch (`.sensei/now/<branch>@<session>.md`). |
| Session start | Claude hears what the other session works on and suggests a worktree (`claude -w <name>`) for separate work, with its own tests and commits. |
| Session end | Its files are free again. A session that stops without ending frees them after 12 hours, or as soon as its process is gone. |

Separate tasks still belong in separate worktrees: `claude -w <name>`, or ask Claude to work in a worktree. Files changed before a session's first edit or command belong to no session; `mine` lists them for you to decide. `"gates": {"sessions": false}` turns this off.

### What you see while it works

- Session start: `🥋 sensei · 🛡️ gates on · ✅ tests green 3m ago · 📋 <task> · 👥 1 other session here`.
- Plan: work with more than one step starts with a plan in Claude's task list and goes straight on. The status line shows it as a percent bar.
- After a turn: `🥋 sensei ✅ tests green in 12s`, or `❌ tests red: sent back to Claude to fix (try 1 of 2)`.
- Claude Code's status line in the terminal, from `/sensei:setup` or `gate.py statusline --install` (`--combine` when you already have one: sensei's part comes after yours):

```
🥋 sensei │ ███░░░░░ 40% Writing the tests │ ⏳ tests running │ 👥 +1 session
```

These lines are for you; they cost no model tokens.

<a id="old-commands"></a>
**Coming from 0.4:**

| 0.4 | 0.5 |
|---|---|
| `onboard`, `checkup` | `/sensei:setup` (full checkup: `/sensei:do check my Claude setup`) |
| `audit` | `/sensei:setup`, later `/sensei:do audit this repo` |
| `brief`, `polish`, `redesign`, `compare` | `/sensei:do <request>`, or just ask |
| `fix` | `/sensei:do <bug>`, or just describe the bug |
| `review` | `/sensei:ship` |
| `help` | `/sensei:do` with no words |
| `coach off\|light\|deep` | `/sensei:do set coach mode to off` |

## 5. The gates

| Gate | When | What it does |
|---|---|---|
| Edit check | after each Edit or Write | Runs the matching per-file checks. A red check sends its last 20 lines back to Claude. |
| Agent | when a subagent finishes, often in its own worktree | The same check: an agent can't hand back red work. |
| Verify | when Claude ends a turn that changed code | Runs your fast test unless this exact tree already passed; with `test_files`, only the test files written or changed in this work. Red: Claude keeps working, at most twice per turn; then the change is marked unverified. A database or service that is down is reported as "could not verify", not as red. |
| Commit | on `git commit`, from Claude or from your terminal | Scans the staged diff, makes sure the fast test is green for this tree, and asks for a review on large or shared changes. |
| Trailer | on every commit with the git hooks | `Sensei-Verified: build,test,review`, or `skipped`. |
| Sessions | before each Edit, Write or shell command, at the end of a turn, at commit | Keeps parallel Claude sessions in one checkout out of each other's uncommitted files ([details](#several-sessions-in-one-checkout)). |
| Plan | with each request | Reminds Claude to put work with more than one step in its task list first, so you and the status line see where it stands. About 45 tokens a request. |
| Consistency | after editing a UI file | Points out raw hex colors, inline styles and arbitrary values (`w-[37px]`) outside token files. A hint by default; `"consistency": "block"` makes it a commit rule. |

The commit scan blocks:
- **weakened tests**: a test file losing assertions, a new `.skip(` / `.only(` / `[Ignore]` / `Skip =` / `@Disabled` / `t.Skip(` / `#[ignore]` / `@pytest.mark.skip`, a deleted test file, more than three snapshot files updated at once;
- **silencers without a reason**: `@ts-ignore`, `as any`, `eslint-disable`, `#pragma warning disable`, `null!`, `# type: ignore`, and empty `catch` blocks. A reason on the same line (`// eslint-disable-next-line no-console -- CLI output`) or a comment line just above lets it pass;
- **debug leftovers**: `console.log`, `debugger`, `Debug.WriteLine`, `breakpoint()`, `pdb.set_trace(`, `binding.pry` (allowed in paths listed in `allow_debug`);
- **secrets**: cloud keys, private keys, tokens, and secret values in a committed `.env` file (`.env.example` and public prefixes such as `VITE_` pass). They are never printed in full;
- **conflict markers** left from a merge.

In docs (`.md`, `.rst`, `.txt`) code samples are not leftovers or silencers; secrets and conflict markers still count. The Azure Storage emulator's published key passes.

`sensei-allow` on a line passes that line for every rule. To skip a gate on purpose, say so; Claude prefixes the command with `SENSEI_SKIP=1` and the commit is marked `skipped`. Skips are counted, not hidden.

All settings live in `.sensei/config.json`; see [`skills/setup/references/config.md`](skills/setup/references/config.md).

## 6. Retro and coaching

The last step of `ship` is a retro. A script collects the facts: diff size, the commit trailer, how often each gate fired, and the tokens used since the work started. Nothing is re-read.

- Clean, small work gets one line: `Retro: clean. 1 file, 12 lines, verified, ~38k tokens.`
- Otherwise at most three lines: what went well, where time or tokens went, one change for next time. If the change can become a guard (a lint rule, a check, a line in CLAUDE.md, a principle in `taste.md`), sensei proposes it and applies it only if you agree.

Each retro adds one line to `~/.claude/sensei/journal.md`: date, repo, type, size, verified, tokens, lesson, and whether the work started from a context selection.

The coach speaks only at the close of `do` and inside the retro, only on a clear signal, and at most once per session in `light` mode. Modes: `off`, `light` (default), `deep`.

### Tracks and levels

| Track | Focus |
|---|---|
| A. Context engineering | CLAUDE.md, repo navigability, memory |
| B. Verification | Tests as the oracle, reviewing AI output, guardrail hooks |
| C. Delegation | Planning, task sizing, subagents, parallel work |
| D. Extending | Skills, hooks, MCP, team plugins |
| E. AI product building | Claude API, tool use, agents, evals |
| F. Craft | Briefs, quality bar, polish rounds, taste |

Levels: L1 uses, L2 configures, L3 builds, L4 standardizes for the team. A level needs evidence in a repo.

## 7. Files sensei creates

| File | What it holds | Commit it? |
|---|---|---|
| `~/.claude/sensei/profile.md` | Your profile, levels, coach mode | No: personal |
| `~/.claude/sensei/journal.md` | Retro lines and coach notes | No: personal |
| `.sensei/config.json` | Commands, checks, gate settings | **Yes**: the team gets the same gates |
| `.sensei/team.md` | Team rules: how Claude works here, for everyone | **Yes** |
| `.sensei/taste.md` | The project's quality bar and the team's UX patterns | **Yes** |
| `.sensei/ui.md`, `.sensei/ref/` | UI building blocks and the golden screen | **Yes** |
| `.sensei/defects.md` | Escaped bugs: where they came from, which layer missed them, the guard added | **Yes** |
| `.sensei/review.md` | Project review items added after escaped bugs | **Yes** |
| `.sensei/project.md` | Project map: layers, reference implementations, vocabulary, constraints | **Yes** |
| `.sensei/look/` | Look specs (commit) and their screenshots (ignored) | Specs only |
| `.sensei/audit.md` | The latest audit | Optional |
| `.sensei/briefs/` | Briefs | Optional |
| `.sensei/now/` | Task cards, one per branch | No (setup ignores it) |
| `.sensei/state/` | Gate state: last green run, review marks | No (setup ignores it) |

## 8. Using sensei with a team

To have Claude Code offer sensei to everyone who opens the repo, add this to the project's `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "sensei-marketplace": {
      "source": { "source": "github", "repo": "ridvanc/sensei" }
    }
  },
  "enabledPlugins": {
    "sensei@sensei-marketplace": true
  }
}
```

Then commit `.sensei/config.json`, `.sensei/team.md` and `.sensei/taste.md`. Each developer runs `/sensei:setup` once: it skips the parts that already exist and installs the git hooks locally.

### Same behavior, same quality for everyone

Each developer has their own Claude; what they share is in `.sensei/`, committed:

- **How Claude works** (`team.md`): when one developer settles a way of working ("run only the related test project", "ask before touching migrations"), `/sensei:do rule: <rule>` adds it, and from the next session every developer's Claude follows it.
- **What good looks like** (`taste.md`): when a teammate builds a screen that is easy to use, `/sensei:craft learn <that screen>` writes down its patterns. The next screen anyone builds starts with them in its brief.
- **A teammate who doesn't use Claude**: `/sensei:craft learn <their name>` reads their work from git history. Pick their best screens and files; you get their patterns and reference files, and `ship` flags a changed file that misses one.
- **Several repos**: list the repo that holds the shared rules under `## Extends` in each repo's `team.md` and `taste.md`, as a path relative to the repo root or an absolute one:

```markdown
## Extends
- ../shared-repo
```

If `.sensei/` is in `.gitignore` or `.git/info/exclude`, none of this reaches the team; session start says so.

## 9. Update and uninstall

### Update an installed sensei

First refresh the marketplace, then update the plugin:

```bash
claude plugin marketplace update sensei-marketplace
```

```bash
claude plugin update sensei@sensei-marketplace
```

Restart Claude Code, then check the version:

```bash
claude plugin list
```

With `--plugin-dir` and a local clone, `git pull` is enough. The installed git hooks find the new version on their own.

After the update there is nothing else to run. The first session brings what sensei set up before up to date: its git hooks, and its status line once (the banner says what changed). The status bar in the desktop app and VS Code comes with the plugin. Focus view stays your choice: `/sensei:setup` asks, or run `gate.py focus --install`.

Claude Code updates a marketplace that isn't Anthropic's only when you ask. To get new versions at startup without the two commands, open `/plugin`, pick `sensei-marketplace` and choose Enable auto-update.

Uninstall:

```
/plugin uninstall sensei@sensei-marketplace
```

```
/plugin marketplace remove sensei-marketplace
```

Before you uninstall, take the git hooks out of each repo where you ran setup (they only remove the `# sensei-gate` blocks, your own hooks stay):

```bash
python3 "$(ls -d ~/.claude/plugins/cache/sensei-marketplace/sensei/*/hooks/gate.py | sort -V | tail -1)" install-git-hooks --remove
```

With a local clone: `python3 <clone>/hooks/gate.py install-git-hooks --remove`. Hooks left behind don't block commits: without the plugin they print "commit not checked" and let the commit through. If you turned on the status line or focus view, run the same command once with `statusline --remove` or `focus --remove` instead. Then remove your personal data:

```bash
rm -rf ~/.claude/sensei
```

## 10. Troubleshooting

**`/sensei:...` commands don't appear.**
Restart Claude Code. Open `/plugin` and check that `sensei` is installed and enabled.

**Nothing is checked.**
Gates need `.sensei/config.json` in the repo. Run `/sensei:do` with no words to see the status.

**sensei says `.sensei/config.json` is not valid JSON.**
The gates stay off until the file parses; the message names the line and column. Other problems (a wrong type, an unknown key) only drop that value and are listed at session start and in the status.

**A commit printed "commit not checked".**
The git hook found no Python 3.8+ or no sensei (moved or uninstalled), and let the commit through without a trailer. Reinstall sensei, or remove the hooks as in [Update and uninstall](#9-update-and-uninstall).

**The status lists `test_leftovers`.**
The fast test writes files that git does not ignore (logs, reports, coverage). The green still counts; add them to `.gitignore`. `changed_during_test` means the test changed code or tracked files, so the next turn verifies again.

**The verify gate blocks on a test that was already red.**
The fast test must be green on a clean checkout; setup checks this. Narrow `commands.test_fast` in `.sensei/config.json`, or fix the test. The same failure is blocked only once, never turn after turn.

**The fast test is too slow.**
Set `commands.test_files` (for example `npx --no-install vitest run {files}`, or `dotnet test App.sln --filter "{names}"`): the end of a turn then runs only the tests written or changed in this work, and the fast test runs once, at commit. Also point `test_fast` at unit tests only, for example one test project or `npm run test:unit`. The full suite belongs in `test`, which only `ship` runs.

**Builds fail while the app runs in the IDE.**
The running app locks its `bin/` files. Add `--artifacts-path artifacts/sensei` to the .NET build and test commands in `.sensei/config.json` (and ignore `artifacts/`): builds then write elsewhere. Until then, sensei reports such runs as "could not verify" instead of blocking.

**A scan rule is wrong for this line.**
Add a reason comment, or `sensei-allow` on the line. If a rule misfires often, open an issue with the line.

**Hooks fail with "python3: command not found".**
Install Python 3.8 or newer and make sure `python3` is on the PATH that Claude Code sees.

## 11. FAQ

**Does sensei send my code anywhere?**
No. sensei is Markdown instructions and one Python script that uses only the standard library. It makes no network calls. Your commands run locally, as you.

**What does it cost?**
About 400 tokens per session for skill and agent descriptions, plus a short session-start summary (at most ~1,600 characters). Green gates cost nothing. A red gate sends back at most 20 lines.

**Does it work with .NET, Java, Python, Go…?**
Yes. Commands come from your repo during setup. Setup recognizes .NET, Node, Python, Go and Rust out of the box; anything else you type in.

**Can I change the checklists?**
Fork and edit the files under `skills/*/references/`. For project rules, use `.sensei/taste.md` and `.sensei/config.json`.

---

MIT License · [Roadmap](PLAN.md)

# Changelog

**0.19.0**: smaller. What does not help you see what your lead sees is gone.
- Removed: the repo audit with its AI-readiness score, the checkup of your Claude setup, the compare mode of craft, the level table of the developer profile, the integrate flow for worktrees, and the look script with its Playwright specs.
- Craft looks at the screen in the running app or with a throwaway render, as it already did without the script. "Why is theirs better than mine" goes to craft's learn mode.
- "How close am I to my lead" stays: it counts who saw the points first and never needed the levels.
- Setup is two steps shorter. Files an older version wrote (`.sensei/audit.md`, `.sensei/look/`, `## Levels` in the profile) are no longer read; delete them if you like.
- Most of the removed text was loaded only when asked for, so everyday token use stays about the same. The evals were not run for this version.

**0.18.0**: the lead's questions come first.
- **Setup starts with them.** Right after the profile it asks for two or three remarks of your lead, manager or a customer and turns them into the first questions in `.sensei/lead.md`. Until now this was a late, optional step and the list could stay empty.
- **A starter list** of five questions for products with screens, for when nothing comes to mind: is it visible when the job is done, can it take fewer movements, where is each item used, how does it look with a real incomplete record, what does a choice cause elsewhere.
- **The remark is asked for when it is likely to come**: in the close of `do` while the list is empty, and in the close of `ship` when a pull request opens. `/sensei:do` with no words puts the list before the project map.
- Why: a small trial on one new screen, with Sonnet, one run each. With the lead's five questions, sensei and a CLAUDE.md both met 4.5 of 5; Claude without them met 2.
- The evals were not run for this version.

**0.17.2**: `do` reads less and takes fewer rounds.
- `skills/do/SKILL.md` is a quarter shorter, and the recipe for the outside look a sixth. The rule flow has its own file, and the one-line coach note no longer needs the whole coach file. Medium work loads about a third less instruction text.
- The last edits, the tests and the outside look go out in one message, and files that will be edited are opened once instead of twice.
- Measured side by side with 0.17.1, two runs each: a medium change takes 5 rounds to the model instead of 6 or 7, the main session reads back 123,000 tokens instead of 184,000, and the cost goes from $0.42 to $0.40. The time stays the same.
- Evals: a new case for the rule flow. The cases for the rewritten parts passed; the full set was not run for this version.

**0.17.1**: the same outside look in less time.
- The tests and the outside agent now really run side by side. Claude Code runs a test command and a foreground agent from one message one after the other, so the user waited for both in turn. The tests go to the background now, and the wait ends the moment they do.
- The outside look is an agent of the plugin (`sensei:fresh-eyes`). Its instructions are no longer written out again for every look; the call holds only the request, who uses it and where the result is. It reads in parallel, at most eight files, and does not open the brief, which holds the reasons.
- That agent runs on Sonnet instead of the session's model. On the same four cases it found the same main points as Opus. Ask for a look with Opus when you want one.
- Bug fixes with a test that failed first, and refactors, go without the look, unless a fix changes a business rule or more than three files. Asking for a look works at any size.
- Shorter close: about 200 words in all, and a point is said once, not in the wider view and again in the notes.
- Measured side by side with 0.17.0, two runs each: a medium change with 20 seconds of checks went from 77 to about 65 seconds and from $0.60 to $0.44; without checks from 57 to 50 seconds. Against 0.16.1, which had no outside look in `do`, that change takes about 15 seconds longer and costs about half as much again.
- The rule from 0.17.0 that ship asks about a business rule instead of changing it has now been run against its cases, and holds. The full set of cases was not run for this version.

**0.17.0**: sees what the request leaves out, and learns how your lead looks at work.
- **Not said.** Flows that build or change behavior open with the one to three points the request leaves open, read off the request itself, so you can answer while Claude builds. The points are settled from the code, and the close says how (**Wider view**, at most three lines). Claude stops and asks only when the work would be thrown away or is hard to undo, for example when the product already has that screen.
- **Fresh eyes at the end of every `do`**, no longer only in ship: bug fixes, refactors and medium changes too. One file with a few lines and no business rule goes without. The agent follows the person one step before and after the work, looks for who else uses the same data, and goes through a screen gesture by gesture. ship runs it only for work that has not had its look.
- **The lead's questions.** A remark of a lead, manager or customer ("why didn't you see this?") becomes a question in `.sensei/lead.md`, one level more general than the remark, with where to look. It is asked of every next piece of work whose `When` fits. Answers to rule questions are kept there as facts, so nothing is asked twice. `/sensei:setup lead` starts the file from past corrections, review comments or five questions to send.
- **The result follows the hand.** craft goes through the job once as its user before building and strikes the gestures that only serve the software. A step the request named (a Preview button) is replaced when the shorter way does the same at about the same size, and the reply says so. New principle in the craft checklist, now scored out of 24.
- **Growing into it.** The coach note is the question that would have found the costliest miss. The mode `deep` asks what you see before showing its list. "How close am I to my lead?" counts who saw the points first, now and two months ago. New track G, Judgment.
- ship leaves a business rule alone also when its answer looks plainly wrong (a paid invoice still charged a fee): it asks, with the case and its result today, and changes no code.
- `gate.py follow-ups <author>` lists the commits where that person changed code someone else had just touched.
- Cost, measured on the eval cases against 0.16.1: a medium change takes up to 50 seconds longer and costs up to twice as much. "just do it" skips it.
- Evals: four new cases, and Sonnet as the judge, because the default judge failed replies that plainly passed.

**0.16.1**: the fresh eyes look at the logic first.
- The outside agent walks one ordinary and two awkward cases with real values through the work and says where the answer is wrong, unfair or decided by nobody. Wrong logic comes before looks.
- It also runs for a new or changed business rule of any size (a calculation, an approval or status flow, who may see or do what). 0.16.0 skipped these as small.
- A rule nobody decided is put to the user as a question with the case and its result today; ship no longer picks one and changes the code.

**0.16.0**: fresh eyes before the commit.
- `/sensei:ship` has a new screen, a redesign or a large change looked at by an agent that did not do the work. It gets the request word for word and the result, not the reasons, and answers three questions: does this solve what the person was after, is there a simpler way or something in the product that already does it, where does a newcomer get stuck.
- At most three notes, no scores and no second round (the old `critic` scored and polished in rounds, and was removed for that cost). It runs next to the tests. Bug fixes, refactors and small or medium changes skip it; ask for it to get it at any size.
- A note that would throw the work away is shown before the push, also with `/sensei:ship pr`.

**0.15.0**: lessons from a week of real use in two repos.
- Real records are read-only when Claude looks at the running app: open, filter, scroll. A screen that saved by itself had changed a real draft during a look.
- `/sensei:ship pr` (or `push`) goes on to the push and the pull request without asking again. With `publish` in the config, commit, push and PR are one step owned by the user's own command; no commit before it. ship no longer commits on `main` or `dev`, leaves a tree with other changes alone, and does not write API scripts for hosts without a command line tool.
- Redesigns, and new screens when the request leaves the place or approach open, stop at two or three directions and wait for the pick. The rule was in `redesign.md` only and was skipped.
- New **ask** flow for questions and assessments: no file changes, the answer first, who, when and which pull request in one go, and a text to send to the person who asked.
- `.sensei/` is read for every repo the work touches, in the first shell call, also for small work.
- New `run` in the config: where the app answers, what else must be up, who signs in. A running app is used as it is, none is started just for a look, and the sign-in is asked for at the start without waiting for it.
- New screens and redesigns are held to `.sensei/taste.md` during the look, before the close. The close says what the screen was seen with: a real record, faked data, or not seen.
- Setup asks for `publish` and `run`, and checks that the commands it saves exist.
- Fix: a pattern `Check` on `dir/**/*.tsx` skipped the files directly in `dir` and still said `ok`.

**0.14.2**: a leaner fix flow.
- fix reports the reproduction and the cause and goes on; it stops only when the behavior looks intended or the bug cannot be reproduced. Before, "keep the user in the loop" could leave a run waiting for a reply.
- History only when the code does not explain the bug; `git blame` and the `.sensei/defects.md` entry only for bugs that reached production.
- Proof is one shell call: the reproduction test, the tests of the touched files and the typecheck, not the module's whole suite.
- Siblings: one targeted search, listed, not opened. The user's-side suggestion moves into the close, which keeps to eight lines.
- New speed case `speed-fix-long`: a bug whose symptom and cause are in different files.

**0.14.1**: evals with turns and time; CI green again.
- `scripts/eval.py` runs the eval suite and keeps scores, turns and seconds per case in `evals/RESULTS.md`. New `speed` cases fail when a typo or a one-line bug fix starts taking more turns, reads or a task list. Development only: the skills never call it.
- `detect` no longer suggests per-file checks or lint; `ship` checks `.sensei/review.md` itself; `do` and `pr.md` no longer read the removed status script or task cards.
- `do` says that fix's reproduction run is the one test run allowed while building.
- CI: Python 3.8 runs on ubuntu-24.04, since `ubuntu-latest` (26.04) has no 3.8.

**0.14.0**: the code and the docs match the hook-free sensei.
- Hook code removed: `hooks.json` has been empty since 0.13.0, so the hook entry points of `gate.py`, their tests, the desktop status bar (`hooks/bar.ts`), the `verifier` and `critic` agents, `context_replay.py` and the state spec template were never used. `gate.py` keeps `detect`, `map`, `taste`, `patterns` and `learn-from`.
- No `Sensei-Verified` trailer: `/sensei:setup cleanup` (`gate.py cleanup`) takes the `# sensei-gate` blocks out of a repo's git hooks, so commits no longer get the trailer, and takes sensei's status line out of `~/.claude/settings.json`, putting back a line you had before. `/sensei:do` with no words points older installs at it.
- `/sensei:setup` asks for the build and test-files commands only; status is plain git and file checks.
- `do` and `ship` read `## Extends` and the main worktree's `.sensei/` themselves.
- README rewritten for what sensei does today; release notes moved here.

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

<a id="old-commands"></a>
**Coming from 0.4:**

| 0.4 | 0.5 |
|---|---|
| `onboard`, `checkup` | `/sensei:setup` (the checkup is gone since 0.19.0) |
| `audit` | gone since 0.19.0 |
| `brief`, `polish`, `redesign`, `compare` | `/sensei:do <request>`, or just ask (`compare` is `learn` since 0.19.0) |
| `fix` | `/sensei:do <bug>`, or just describe the bug |
| `review` | `/sensei:ship` |
| `help` | `/sensei:do` with no words |
| `coach off\|light\|deep` | `/sensei:do set coach mode to off` |

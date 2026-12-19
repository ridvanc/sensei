# .sensei/config.json

The gates read this file. No file, no gates: every hook exits at once.

The file is checked on every read. Invalid JSON turns the gates off until it parses, and says so at session start, after each edit of the file, and on every commit (with line and column). A value of the wrong type, an unknown key (with "did you mean"), or a timeout longer than its hook allows is dropped and named; the rest of the file still applies. `gate.py status` lists the problems under `config_problems`.

```json
{
  "commands": {
    "build": "dotnet build App.sln",
    "test_fast": "dotnet test tests/App.UnitTests",
    "test": "dotnet test App.sln",
    "test_files": "dotnet test App.sln --no-restore --filter \"{names}\"",
    "web_test": { "run": "npm test", "cwd": "web" },
    "web_lint": { "run": "npm run lint", "cwd": "web" },
    "dev": { "run": "npm run dev", "cwd": "web" }
  },
  "checks": [
    { "glob": "*.ts,*.tsx", "run": "npx --no-install eslint {file}" },
    { "glob": "*.cs", "run": "dotnet format whitespace App.sln --verify-no-changes --include {file}" }
  ],
  "shared_paths": ["src/Shared/**"],
  "review_threshold_lines": 150,
  "ignore": ["*.md", "docs/**", ".sensei/**"],
  "allow_debug": ["scripts/**"],
  "timeouts": { "check": 60, "test_fast": 600 },
  "gates": { "stop": true, "commit": true },
  "retro": "on"
}
```

| Key | Used by | Notes |
|---|---|---|
| `commands.test_fast` | Stop gate, commit gate | Falls back to `test`, then `build`. Runs from the repo root, or from `cwd`. |
| `commands.test_files` | Stop gate | Optional; recommended when the fast test takes more than a minute. When set, the Stop gate runs only the test files written or changed since the last green run, with this command, and nothing when none were. The full `test_fast` runs once, at commit (skipped when `gate.py run test` was green for the same tree). Placeholders: `{files}` (paths, quoted, relative to `cwd`), `{names}` (file names without extension, joined by `\|`, for `dotnet test --filter`), `{dirs}` (their folders, for `go test`). |
| `commands.test` and other keys | `/sensei:ship` | Any extra key is run by ship as part of the full check. `dev` is never run by gates. |
| `checks` | Edit gate | `{file}` becomes the edited file's path, relative to the repo root (quoted). A red check sends its last 20 lines back to Claude. |
| `shared_paths` | Commit gate | Any staged change here needs a review mark. |
| `review_threshold_lines` | Commit gate | Above this many changed lines (lock files and snapshots excluded), a review mark is needed. Default 150. |
| `ignore` | Edit and Stop gates | Edits to these do not trigger tests. Default: docs, images, `.sensei/`. |
| `allow_debug` | Commit gate | Paths where `console.log` and similar are fine (CLIs, scripts). |
| `gates` | all | `false` turns one gate off: `edit`, `stop`, `agent`, `commit`, `sessions` (parallel Claude sessions kept apart), `plan` (the plan reminder with each request). |
| `timeouts` | all | Seconds per command key, or `check` for the edit checks. A hook has its own limit (fast tests 900 s, checks 90 s); a longer timeout is cut to it and named. |
| `retro` | `/sensei:ship` | `"off"` skips the retro. |
| `publish` | `/sensei:ship` | Optional. The user's own skill or command that commits and pushes (`"/publish-branch"`). Ship reviews and checks, then hands over. |

Worktrees: when `.sensei/` is not tracked (for example listed in `.git/info/exclude`), a linked worktree uses the main worktree's `config.json`, `taste.md`, `project.md` and `audit.md`. A commit there passes the test and review checks for files whose exact diffs were green or reviewed in the main worktree in the last 14 days; the trailer then ends in `carried`. The commit gate follows `git -C <dir>`, `cd <dir> &&` and `git add <paths>`, and does not judge the working tree for an `--amend` with nothing staged. Missing git hooks are reinstalled at session start.

A good fast test:

- Under ~2 minutes; it runs at the end of every turn that changed code.
- Covers the code people change most. Unit tests over slow end-to-end suites.
- Green on a clean checkout.
- Needs no manual setup. If it needs a database, say so in setup; when the database is down, the gate reports "could not verify" and does not block.

What the gates do:

- **Edit**: runs matching `checks` on the edited file (notebooks included). Silent when green. A check that cannot run (missing tool, bad `cwd`) is named once per session, then the edits it covers are not checked.
- **Stop**: if code changed since the last green run, runs `test_fast`, or with `test_files` only the new and changed test files. Red: blocks the turn with the last 20 lines, at most twice per turn, then marks the change unverified. The same failure in the next turn is not blocked again. Untracked non-code files the test writes (logs, reports) keep the green and show up as `test_leftovers` in the status: add them to `.gitignore`. A test that changes code or tracked files is shown as `changed_during_test`, and the next turn verifies again.
- **Commit** (PreToolUse on `git commit`, and the git `pre-commit` hook): scans the staged diff for weakened tests, silencers without a reason comment, empty catches, debug leftovers and secrets; makes sure `test_fast` is green for the current tree; needs a review mark (`gate.py mark-review`) for large or shared changes.
- **Sessions**: each edit is recorded for the Claude session that made it, and so is each file a shell command changes. Before an edit, and before a shell command that plainly writes the file (`sed -i`, a redirect, `tee`, `cp`, `rm`, an inline script), another live session's uncommitted file is refused; `gate.py claim <file>` hands it over on the user's word. The Stop gate runs only for a session with changes, and a red run names the other sessions' files. The commit gate refuses another session's staged files, and lets a session commit its own files whose diff was green while the tree is red (trailer `carried`). `gate.py mine` lists the split for ship. A shell command that would throw away or move everyone's uncommitted work (`git stash` without paths, `reset --hard`, `checkout .`, `clean -f`, a branch switch) is refused while another session has some, and a command that changed another session's file anyway is named to Claude. A session stays live until it ends, its process exits, or 12 hours pass without a hook from it.
- **Plan**: with each request (15 characters or more, not a slash command), Claude is reminded to put work with more than one step in its task list before the first change. About 45 tokens a request; on in a repo with gates, and elsewhere once a profile exists. A request that reads as several steps (two or more numbered or bulleted items, or 160 characters and more) gets an order instead, naming `ToolSearch "select:TaskCreate,TaskUpdate"` (about 75 tokens). In a repo with gates, when the transcript shows no TaskCreate, TaskUpdate, TodoWrite or plan-list call since the request, the note comes once more: after the request's first change, or for a request of several steps after its first command; never for subagents.
- **Log**: every block, skip and unverified turn goes to `.sensei/state/events.jsonl` in the main worktree, shared by all worktrees. `gate.py fp "<reason>"` marks the latest block as a false positive; `gate.py report [--days N]` summarizes the period.
- **Trailer**: `prepare-commit-msg` adds `Sensei-Verified: build,test[,review]`, or `skipped` when `SENSEI_SKIP=1`.
- **Git hooks fail open**: without Python 3.8+ or the plugin, they print "commit not checked" and let the commit through. Outdated hooks are refreshed at session start; `gate.py install-git-hooks --remove` takes the sensei blocks out and keeps the rest.

A silencer passes with a reason on the same line (`// eslint-disable-next-line no-console -- CLI prints to stdout`) or on a comment line right above it. `sensei-allow` on a line passes any scan rule for that line.

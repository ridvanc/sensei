# .sensei/config.json

The project's commands, written once by setup and read by `/sensei:do` and `/sensei:ship`. sensei runs no hooks: nothing reads this file between commands, and nothing runs on its own.

```json
{
  "commands": {
    "build": "dotnet build App.sln",
    "test_files": "dotnet test App.sln --no-restore --filter \"{names}\"",
    "test": "dotnet test App.sln",
    "dev": { "run": "npm run dev", "cwd": "web" }
  },
  "run": {
    "url": "http://localhost:5173",
    "needs": [{ "repo": "../shop-api", "url": "http://localhost:7003/health" }],
    "sign_in": "the user, in the browser pane"
  },
  "publish": "/publish-branch"
}
```

| Key | Used by | Notes |
|---|---|---|
| `commands.build` | `do`, `ship` | The typecheck or build, run once when the work is written. |
| `commands.test_files` | `do`, `ship` | Runs only this work's test files. Placeholders: `{files}` (paths, quoted, relative to `cwd`), `{names}` (file names without extension, joined by `\|`, for `dotnet test --filter`), `{dirs}` (their folders, for `go test`). Without it, Claude passes the files to the test runner itself. |
| `commands.test` | `integrate`, the user | The full suite. `do` and `ship` never run it: CI owns the wide run. |
| `commands.dev` | `do`, craft's look | How to start this repo's app, with the profile the other side expects. |
| `run` | `do`, craft's look | Optional. `url`: where the app answers. `needs`: what must be up as well, each with its address and, for a sibling repo, its path (that repo's own `commands.dev` starts it). `sign_in`: who signs in and how; never a password. An address that answers is used as it is. |
| `publish` | `ship` | Optional. The user's own skill or command that commits, pushes and opens the pull request. `/sensei:ship pr` checks the work and hands over; plain `/sensei:ship` asks first. |

Work that spans repos: each repo keeps its own `.sensei/`, and `do` and `ship` read the one of every repo they touch.

A command is a string, or `{ "run": "...", "cwd": "sub/dir" }` to run it from a subfolder.

Worktrees: when `.sensei/` is not tracked (for example listed in `.git/info/exclude`), a linked worktree has none of its own; `do` and `ship` then read the main worktree's `.sensei/` files.

Keys an older sensei wrote (`checks`, `shared_paths`, `gates`, `timeouts`, `ignore`, `allow_debug`, `review_threshold_lines`, `retro`, `test_fast`) are not read any more. Setup offers to drop them.

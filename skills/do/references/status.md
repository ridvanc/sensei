# Status

`/sensei:do` with no request. Show where things stand and the single best next step. Keep it under 15 lines.

## 1. Gather (scripts, no exploration)

- `python3 <GATE> status`: setup, task card, unverified files, last green run, git hooks, 30-day commit counts.
- `python3 <GATE> report`: the last 7 days of gate blocks, skips and false positives.
- `python3 <GATE> metrics`: the last 30 days of work, verified rate, escaped bugs and tokens per piece of work.
- Does `~/.claude/sensei/profile.md` exist? Read only its `coach_mode`.
- Last 5 lines of `~/.claude/sensei/journal.md`, if it exists.
- `git status --short | head -20`.

## 2. Show

```
sensei · <repo> · <branch>
Gates      on | off (no /sensei:setup yet) · git hooks ok | missing
Now        <task card intent, or "no task card">
Unverified <files changed since the last green run, or "none">
30 days    <gated> gated · <skipped> skipped · <ungated> ungated commits
7 days     <blocks> blocks · <skips> skips · <false positives> false positives
Work       <work> done · <verified rate> verified · ~<tokens per work>k tokens each
Context    map ok | stale | missing · <size>: ~<ctx avg>k with routing (n) vs ~<noctx avg>k without (n), only when both have data
Escaped    <gated> past the gates · <ungated> ungated · <guarded> got a new guard
Last work  <last journal line, short>
```

Then the three commands, one line each, in the user's language:

- `/sensei:setup`: once per repo. Profile, commands, gates, audit.
- `/sensei:do <what you want>`: any work. Bug, feature, screen, change, refactor, question.
- `/sensei:ship`: finish. Review, full tests, commit, PR description, retro.

## 3. Next step

Exactly one, the first that applies, with the reason in one line:

1. Not set up in this repo: `/sensei:setup`.
2. No profile: `/sensei:setup` (it starts with the profile).
3. Unverified files or uncommitted work: `/sensei:ship`.
4. Ungated or skipped commits are over a third of the last 30 days: say so; suggest installing the git hooks (`python3 <GATE> install-git-hooks`) or asking why skips happen.
5. No audit, or an audit older than 30 days: `/sensei:do audit this repo`.
5b. `project_map` is `missing`: `/sensei:setup map` (~1 min); `stale`: fix the lines `GATE map --check` lists.
6. Otherwise: "Describe your next task: `/sensei:do <what you want>`."

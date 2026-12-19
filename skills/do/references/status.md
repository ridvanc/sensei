# Status

`/sensei:do` with no request. Show where things stand and the single best next step. Keep it under 12 lines. No scripts.

## 1. Gather

In one shell call: `git status --short`, the branch, and which of these exist: `.sensei/config.json`, `.sensei/project.md`, `.sensei/team.md`, `.sensei/taste.md`, `.sensei/audit.md`, `~/.claude/sensei/profile.md`. Also whether `$(git rev-parse --git-path hooks)/pre-commit` or `prepare-commit-msg` holds `# sensei-gate`, or `~/.claude/settings.json` holds `sensei/statusline.py`: leftovers of an older sensei. Read the first lines of `audit.md` for its date and the open priorities (`[ ]`), and the coach mode from the profile's frontmatter.

## 2. Show

In a code block, so the columns line up. ✅ for present, ⚠️ for missing.

```
🥋 sensei · <repo> · <branch>
⚙️ Setup     ✅ config · ✅ map · ✅ team rules · ⚠️ no taste
👤 Profile   ✅ <coach mode> | ⚠️ none
✏️ Changes   <how many uncommitted files, or ✅ clean>
🔍 Audit     <date> · <open priorities> open | ⚠️ none
```

Then the three commands, one line each, in the user's language:

- `/sensei:setup`: once per repo. Profile, commands, project map, audit.
- `/sensei:do <what you want>`: any work. Bug, feature, screen, change, refactor, question.
- `/sensei:ship`: finish. A look, the work's tests, commit, PR description on request.

## 3. Next step

Exactly one, the first that applies, with the reason in one line:

0. Leftovers of an older sensei: `/sensei:setup cleanup` (its git hooks still add a `Sensei-Verified` trailer to every commit).
1. No `.sensei/config.json`: `/sensei:setup`.
2. No profile: `/sensei:setup profile`.
3. Uncommitted work: `/sensei:ship`.
4. No map: `/sensei:setup map` (~1 min).
5. No audit, or one older than 30 days: `/sensei:do audit this repo`. An open priority: name the first one.
6. Otherwise: "Describe your next task: `/sensei:do <what you want>`."

---
name: checkup
description: Inspect the Claude Code files in the current project (CLAUDE.md, AGENTS.md, .claude/settings*.json, skills, commands, agents, hooks, .mcp.json) for broken config, security risks, stale facts and wasted context, then help fix them. Use when the user runs /sensei:checkup, asks to review or clean up their CLAUDE.md or .claude setup, or asks why a skill, hook, command or permission rule is not working.
argument-hint: "[--user] [path]"
---

# Checkup

Find what is wrong with the project's Claude Code setup, explain each problem in one line, and fix what the user approves. The user is a mid or senior developer: be precise, skip basics.

Talk to the user in their language.

## 1. Inventory

Scope: the repo root, or the path in `$ARGUMENTS`. With `--user`, also inspect `~/.claude/CLAUDE.md` and `~/.claude/settings.json`.

Find with Glob, skipping `node_modules`, `bin`, `obj`, `dist`, `.git`:

- `**/CLAUDE.md`, `**/CLAUDE.local.md`, `AGENTS.md`
- `.claude/settings.json`, `.claude/settings.local.json`
- `.claude/skills/*/SKILL.md`, `.claude/commands/**/*.md`, `.claude/agents/*.md`
- Hook scripts referenced from settings
- `.mcp.json`

If none exist, say so, and offer to create a first CLAUDE.md from the repo (build, test and lint commands, architecture map, gotchas). Then stop.

Show the inventory as a short list with line counts.

## 2. Mechanical checks first

These are certain and cheap. Run them before any judgment:

- Every JSON file parses: `python3 -m json.tool <file> > /dev/null`.
- Every skill, command and agent file has valid YAML frontmatter.
- Every path, script, `@import` and command named in these files exists. Check `package.json` scripts, `*.csproj`/`*.sln`, `Makefile` and the like for commands.
- Shell hook scripts pass `bash -n`. Never execute a hook script.
- `git ls-files` shows whether `settings.local.json` or `CLAUDE.local.md` are committed.

## 3. Semantic checks

Read `references/checks.md` (in this skill's directory) and apply the checks for each file type found.

Claude Code evolves. If you are not sure a key, event or frontmatter field is valid in the current version, report it as "unverified" rather than as an error.

## 4. Report

Group findings into four kinds, in this order:

1. **Broken**: does not work today (bad JSON, wrong hook structure, missing script, skill that can never trigger).
2. **Risk**: security or safety (secrets, over-broad permissions, committed local files, hooks that download and execute code).
3. **Drift**: stale facts (commands, paths or names that no longer exist).
4. **Waste**: context cost with no benefit (generic advice, duplicated content, huge always-loaded files, noisy hook output).

Show counts per kind first, then at most 15 findings:

```
[B1] .claude/settings.json:14: hook uses exit 1 to block; only exit 2 blocks the tool call.
     Fix: exit 2 and write the reason to stderr.   (Track B)
```

Each finding gets `file:line`, the problem, the fix, and its track (A context, B verification, C delegation, D extending).

**Secrets**: never print a secret's value. Mask it (`sk-...4f2a`). If it is committed, say plainly that it must be rotated, because removing it from the file does not remove it from git history.

## 5. Fix

Ask how to proceed:
- **Safe fixes**: mechanical changes with no intended behavior change (JSON syntax, missing frontmatter fields, wrong paths, quoting). Apply them together, then list them.
- **One by one**: for anything that changes behavior (narrowing permissions, rewriting CLAUDE.md sections, changing hooks, moving content into skills). Show the diff for each and apply only what the user approves.
- **Report only**.

Rules:
- Never delete content without showing what is removed.
- Never write a secret into any file. Replace it with an environment variable reference and tell the user where to set it.
- After the edits, re-run the mechanical checks from step 2 and report the result.

## 6. Close

One line on the pattern behind the findings, with the next step. Example: "Three of the drift findings come from renamed scripts. A PostToolUse hook that greps CLAUDE.md for renamed commands would catch this. (Track D)"

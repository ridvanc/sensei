---
name: audit
description: Audit the current repository on two axes, engineering quality and AI-readiness, and write a prioritized findings report to .sensei/audit.md. Use when the user runs /sensei:audit or asks for a repo health check, an AI-readiness check, or what to fix first in this codebase.
disable-model-invocation: true
argument-hint: "[path or focus area]"
---

# Audit

Produce a short, evidence-backed, prioritized report. The reader is a mid or senior developer: no generic advice ("add more tests"), no basics. Every finding cites files.

Talk to the user in their language. Write the report file in English.

## 1. Scope and context

- Scope: the repo root, or the path or focus area in `$ARGUMENTS`.
- Read `~/.claude/sensei/profile.md` if it exists. Use their levels to pitch the "With Claude" advice: someone at D-L0 gets "ask Claude to…", someone at D-L2 gets "write a hook that…".
- Detect the stack from top-level files (`*.sln`, `*.csproj`, `Directory.Build.props`, `package.json`, `tsconfig.json`, `pyproject.toml`, `go.mod`…).
- If `.sensei/audit.md` exists, read it: this run reports the delta.

## 2. Delegate the two halves in parallel

Start both agents in one message:

- **sensei:repo-auditor**: engineering half. Pass scope, stack, and focus area.
- **sensei:readiness-scorer**: AI-readiness half. Pass scope, stack, and the absolute path of `references/ai-readiness-rubric.md` in this skill's directory.

## 3. Verify and merge

- Open the cited file and line for every finding you plan to put in the top priorities. Drop anything you cannot confirm.
- Merge duplicates across the two halves.
- Rank by impact ÷ effort. Keep at most 10 findings. The top 3 become Top priorities.
- Prefer findings that unblock others. Example: "no single test command" before "weak tests in module X".

## 4. Write `.sensei/audit.md`

Create `.sensei/` if missing. Use this shape; the SessionStart hook reads the `## Top priorities` section:

```markdown
# Sensei audit

- Date: YYYY-MM-DD
- Scope: <path>
- Stack: <detected>
- AI-readiness: NN/24 (prev: NN/24)

## Top priorities
1. [R2] <one-line title>: <one-line why it matters now>
2. ...
3. ...

## Scores
| Dimension | Score | Note |
|---|---|---|

## Findings
### [E1] <title>
- Severity: high | medium | low
- Evidence: `path/to/file.cs:42`, `path/other.ts:10`
- Why it matters: <concrete consequence in this repo>
- Fix: <what to change>
- With Claude: <how to do it with Claude, pitched to the user's level; name a skill, hook or prompt pattern when it fits>

## Strengths
- <max 3 lines; what to keep doing>

## Resolved since last audit
- <only when a previous audit exists>
```

## 5. Present

In chat, keep it short:
- AI-readiness score and the delta, if any.
- The top 3 priorities, one line each.
- Ask which one to tackle now. Offer two ways: "I do it and explain the key decisions" or "you drive, I review".

If any top finding is about Claude Code files (CLAUDE.md, `.claude/`, `.mcp.json`), add: "`/sensei:checkup` inspects and fixes those files in detail."

The first time `.sensei/` is created in a repo, mention once that it can be committed (to share with the team) or added to `.gitignore`.

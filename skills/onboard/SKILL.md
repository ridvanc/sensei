---
name: onboard
description: Set up or refresh the developer's sensei profile through a short interview and a quick scan of the current repo. Use when the user runs /sensei:onboard, asks to set up sensei, or wants to redo their profile or levels.
disable-model-invocation: true
---

# Onboard

Build the developer profile that every other sensei skill reads. The user is a mid or senior developer: never explain programming basics, and keep the whole flow under ~5 minutes of their time.

Talk to the user in their language. Write the profile file in English.

## 1. Check for an existing profile

Profile path: `~/.claude/sensei/profile.md`.

If it exists, show its Summary and Levels sections and ask: update a few answers, or start over? On update, ask only the questions they want to change.

## 2. Interview

Ask in two batches, multiple choice where possible. Do not ask more than these.

Batch 1:
- Role and experience: years, mid / senior / lead / architect, main stacks (backend and frontend).
- How they use AI today:
  - a) chat and autocomplete
  - b) agentic coding in IDE or CLI, occasionally
  - c) agentic daily, with their own CLAUDE.md or rules
  - d) have built skills, hooks, MCP servers or AI features in a product

Batch 2:
- Goal for the next 3 months (pick up to two): ship faster in own work / set up an AI workflow for the team / build AI features into a product / make the codebase easier for AI to work in / make my work more polished and user-friendly.
- Where AI lets them down most today (free text, one line is enough).
- Coach mode: `off` (only when asked), `light` (default, at most one short note per session), `deep` (up to three notes, suggests exercises).

## 3. Quick repo scan

Signals only, not an audit. Use Glob and short reads, about 10 tool calls at most:

- `CLAUDE.md`, `AGENTS.md`, `.cursorrules`: present? rough size?
- `.claude/`: settings, skills, commands, agents, hooks?
- `.mcp.json`
- Test projects or test folders, CI config (`.github/workflows`, `azure-pipelines.yml`, etc.)

If the working directory is not a code repo, skip this step and say so.

## 4. Propose starting levels

Read `references/levels.md` (in this skill's directory). Propose a level per track, L0 to L4, using the interview answers and repo signals as evidence. Be conservative: a level needs evidence, not intent. Show the table with a one-line reason per track and let the user correct it.

## 5. Write the profile

Create `~/.claude/sensei/` if missing, then write `profile.md` in exactly this shape (the SessionStart hook parses the frontmatter and the `## Summary` and `## Levels` sections):

```markdown
---
coach_mode: light
created: YYYY-MM-DD
updated: YYYY-MM-DD
---

# Developer profile

## Summary
- Senior backend dev, 13y, C#/.NET; frontend React. Uses agentic coding occasionally.
- Goals: team AI workflow; AI features in product.
- Pain: AI changes behavior silently in large refactors.
- Speak to them in: Turkish

## Levels
| Track | Level | Evidence |
|---|---|---|
| A Context | L1 | No CLAUDE.md yet; uses chat prompts |
| B Verification | L1 | ... |
| C Delegation | L1 | ... |
| D Extending | L0 | ... |
| E AI product | L0 | ... |
| F Craft | L1 | ... |

## Notes
Free-form notes sensei collects over time.
```

Keep Summary to at most 5 bullets: the hook injects it into every session.

## 6. Close

Three lines at most: where they stand, which track to push first given their goals, and the next step, `/sensei:audit` on this repo.

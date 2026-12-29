# Onboard

Build the developer profile that every other sensei skill reads. The user is a mid or senior developer: never explain programming basics, and keep the whole flow under ~5 minutes of their time.

Talk to the user in their language. Write the profile file in English.

## 1. Check for an existing profile

Profile path: `~/.claude/sensei/profile.md`.

If it exists, show its Summary and ask: update a few answers, or start over? On update, ask only the questions they want to change.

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
- Goal for the next 3 months (pick up to two): ship faster in own work / set up an AI workflow for the team / build AI features into a product / make the codebase easier for AI to work in / make my work more polished and user-friendly / see what my lead sees, before they say it.
- Where AI lets them down most today (free text, one line is enough).
- Coach mode: `off` (only when asked), `light` (default, at most one short note per piece of work), `deep` (up to three notes, and asks what a request leaves out before it shows what it sees). Recommend `deep` when they picked the lead's view as a goal.

## 3. Write the profile

Create `~/.claude/sensei/` if missing, then write `profile.md` in exactly this shape (`/sensei:do` and `/sensei:ship` read its `## Summary`; the coach reads the frontmatter):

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

## Notes
Free-form notes sensei collects over time.
```

Keep Summary to at most 5 bullets: `do` and `ship` read it once per conversation.

## 4. Close

Two lines at most: what sensei will do differently for them given their goals, and what setup does next.

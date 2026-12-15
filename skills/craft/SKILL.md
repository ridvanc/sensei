---
name: craft
description: Screen pipeline for user-facing work. Use when building a new screen, page or UI feature, changing an existing one, or when asked to polish, redesign or compare screens.
user-invocable: false
---

# Craft

A new screen should come out "used", not just "working". Quality is set by the brief, held by the project's existing patterns, and checked by looking at the result the way its user will.

Talk to the user in their language. The files below are in `references/`, next to this file.

## Modes

| Mode | When | Read |
|---|---|---|
| new | a new screen, page or user-facing feature | `brief.md`, then build, then `polish.md` (one round) |
| change | adding to or changing an existing screen | `brief.md` in change mode, then build, then `polish.md` on the change only |
| redesign | the user dislikes an existing screen | `redesign.md` |
| polish | it works but feels rough | `polish.md` |
| compare | "why is theirs better than mine" | `compare.md` |

`craft-checklist.md` is the scoring bar for all modes. `.sensei/taste.md`, if it exists, raises it.

## Build order (new and change)

1. **Understand**: the brief asks at most four questions in one batch, with your guesses filled in: who uses it, what question they open it with, what success looks like, constraints. Ask only what you cannot infer from the repo.
2. **Reference**: find the product's existing layout, table, form and empty-state components, tokens and wording, and the best existing screen. Build with those; do not invent a new style. No raw hex colors, inline styles or arbitrary values where tokens exist.
3. **Build**: structure first, then every state (empty, loading, error, partial, large volume, no permission), copy last.
4. **Look**: if the app runs and a browser tool is available, open the screen. Check text with page text and structure with the accessibility tree; take a screenshot only for layout, at reduced scale. Check the console for errors.
5. **Polish**: one round from `polish.md`, the three biggest gaps first. A second round only if the score is still under the bar in `taste.md` (default 16/20).

Done means: every state seen or reasoned through, no console errors, the brief's acceptance list checked, the craft score stated.

## Close

One line with the score and what remains, then point to `/sensei:ship`, which attaches before and after screenshots to the PR.

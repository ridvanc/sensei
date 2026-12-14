---
name: redesign
description: Rework an existing screen or flow the user is unhappy with. Rebuild the user's job, diagnose structural problems, propose two or three distinct directions as wireframes, then rebuild step by step without losing what users rely on. Use when the user runs /sensei:redesign, or says they don't like an existing screen and want to redo it, not just tidy it.
argument-hint: "<screen: file, folder, URL or screenshot> [what you dislike]"
---

# Redesign

Polish keeps the structure and raises the quality. Redesign questions the structure itself: what is shown, in which order, and for which question. The risk in redesigns is losing things users depend on and ending up with a different screen rather than a better one. This flow guards against both.

Talk to the user in their language.

## 1. Look at what exists

- Target: `$ARGUMENTS`. If the app is running and a browser tool is available, open the screen and take a screenshot. Otherwise, read the components and reconstruct what renders. Ask for a screenshot if layout matters.
- List the **current capabilities**: every action, filter, piece of information and shortcut the screen offers today. This becomes the "must not lose" list. Users rely on things the redesign author never noticed.
- If the user said what they dislike, take it as a symptom, not a spec.

## 2. Rebuild the job

Read the related brief in `.sensei/briefs/` and `.sensei/taste.md` if they exist. Otherwise, ask at most three questions, with your best guess shown:
1. Who uses this screen, and how technical are they?
2. What question do they bring when they open it?
3. What do they see when they succeed?

## 3. Diagnose

- Score the current screen with `../polish/references/craft-checklist.md`, for example "6/20".
- Name the top three **structural** problems: what is shown, in what order, what the screen is built around. Example: "built around two schema trees, while the user's question is 'am I ready?'".
- Keep surface issues (spacing, colors, copy) separate. Polish handles those later.

## 4. Directions

Propose two or three genuinely different directions. For each one:

```
Direction A: Readiness first
Idea: open on a preview of what the partner receives; missing fields highlighted.

┌──────────────────────────────────────────────┐
│ Partner ▾   Hotel: Sunny Bay ▾    12 missing │
├───────────────┬──────────────────────────────┤
│ Sections      │  Preview                     │
│ ✓ General     │  Name ........ Sunny Bay     │
│ ! Rooms (8)   │  Rooms ....... [ map → ]     │
│ ! Pools (4)   │                              │
└───────────────┴──────────────────────────────┘

Optimizes for: "am I ready?" at a glance
Cost: new preview component; reuses existing tree in an "Advanced" tab
Keeps: every current action (see must-not-lose list)
```

Recommend one and say why. Wait for the user to choose, or to mix directions.

## 5. Rebuild in steps

Rules:
- Keep API contracts and stored data unchanged unless the user agrees otherwise.
- Reuse the product's components, tokens and wording. Search for them before creating anything new.
- Every item on the must-not-lose list stays reachable. If something moves, say where it went.

Order, showing the result after each step:
1. **Structure**: layout, information hierarchy, primary action.
2. **States**: empty, loading, error, large volume.
3. **Copy and details**: labels, status lines, help text.

## 6. Before and after

- Re-score with the craft checklist: "6/20 → 16/20".
- Show a short before-and-after table over the principles that changed.
- Check the must-not-lose list item by item.
- Offer to save new principles to `.sensei/taste.md`.
- Suggest `/sensei:review` before committing, and before-and-after screenshots for the PR.

## 7. Close

One line on the habit behind the original design, for example: "The first version was built from the data model. Starting the next screen with /sensei:brief avoids the redesign. (Track F)"

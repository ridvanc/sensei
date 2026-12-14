---
name: polish
description: Review finished, working user-facing work (a screen, flow, API or CLI) against a craft checklist, score it, and improve it in one or two focused rounds, taking it from "does the job" to "pleasant to use". Use when the user runs /sensei:polish, or asks to make a screen more user-friendly, less technical or more professional, or a feature works but feels rough.
argument-hint: "[file, folder, URL or screenshot]"
---

# Polish

Working is the floor, not the bar. Look at the work the way its user will, find what makes it feel technical or rough, and fix it with the user's approval.

Talk to the user in their language.

## 1. Target and bar

- Target: `$ARGUMENTS` (a file, folder, URL or screenshot). Otherwise, the files changed in the working tree.
- Read `.sensei/taste.md` if it exists: its principles are part of the bar.
- If a brief for this work exists in `.sensei/briefs/`, read it: its user, question and success moment define what good means.
- Without a brief, state in one line who you assume the user is and what question they bring, and let the user correct you.

### Change to an existing screen?

If the target is a change to existing work (a feature added, a bug fixed), polish the **change**, not the whole screen:
- Score only the touched parts, and check that they match the surrounding screen.
- Add at most two "leave it better" suggestions in the touched area. Keep them small, optional and listed separately from the change.
- If the whole screen needs rethinking, say so in one line and suggest `/sensei:redesign`. Do not start it unasked.

## 2. Look at the real thing

Judge what the user sees, not what the code intends:

- **UI**: if the app is running and a browser tool is available, open the screen and take a screenshot. Check the empty, error and large-data states where you can. Otherwise, read the components and reconstruct what renders, and ask for a screenshot if layout matters.
- **API**: write two or three realistic requests, including a failing one, and read the responses or error bodies the code produces.
- **CLI**: read the help output and the error messages.

## 3. Score

Read `references/craft-checklist.md` (in this skill's directory). Score each principle that applies 0–2, with evidence. Report the craft score, for example "11/20", and list the gaps:

```
[P1] Status: "Mapped 94 / 834 (11%)" says nothing about readiness.     (principle 2)
     Change: "12 required fields missing" plus progress per section.
     Where: src/pages/Mapping/Header.tsx:40
```

At most seven gaps, ordered by impact on the user. Name what already works well in one line.

## 4. Fix

Ask how to proceed: **all**, **pick**, or **report only**.

When fixing:
- Reuse the product's existing components, tokens and wording. Search for them before creating anything new.
- Do not change API contracts, stored data or permissions without asking.
- Keep each round small enough to review. One or two rounds, not a rewrite.
- After each round, look again (step 2) and re-score. Show before and after: "11/20 → 17/20".

## 5. Close

- Offer to save any principle that came up repeatedly to `.sensei/taste.md`.
- One line on the habit behind the biggest gap, for example: "Most gaps trace back to a data-shaped request. Next time, start with /sensei:brief." (Track F)

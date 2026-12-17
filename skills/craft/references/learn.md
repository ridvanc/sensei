# Learn

A teammate built a screen that is easy to use. The goal: every screen Claude builds for anyone in this team gets the same ease, without the teammate having to explain it. Your job is to turn that screen into patterns that are written down, can be checked, and are applied from then on.

Talk to the user in their language. Write `taste.md` in English, or in the team's language if it already uses it.

## 1. Collect the screen

Accept any mix of: a file or folder, a branch or PR, a commit, a running URL, screenshots. Several screens are fine; the patterns they share matter most.

- Code: read the screen and the components it uses. For a branch or PR, read only its diff and the files it touches.
- Running app: if `.sensei/ui.md` has run steps and the screen is reachable, take screenshots of its main states with the look script.
- If the screen lives in another repo, read it there; patterns are about behavior, not about one codebase.

## 2. Find the ease

List what makes this screen easy for its user. Look for behavior, not styling:

- **Less typing**: sensible defaults, last used values remembered, search that filters as you type, autocomplete, paste of many values.
- **Fewer steps**: inline edit, bulk actions, keyboard shortcuts, the next step offered after success, no confirmation for undoable actions.
- **Less thinking**: the question the user brings answered first, status in words ("2 fields missing"), disabled actions that say why, preview before commit.
- **Fewer surprises**: unsaved-change guard, undo, optimistic updates with rollback, errors next to the field with the fix.
- **Scale**: paging or virtual lists, sticky headers, filters kept in the URL, empty and loading states that say what to do.

Skip what is already in `.sensei/taste.md` (`GATE taste`) or in `craft-checklist.md` as is. Keep at most six patterns per session, those the user would miss most.

## 3. Write each pattern

One line each, concrete enough that a reviewer can check a screen against it:

```
- <What the screen does>. When: <which screens it applies to>. How: <component, hook or API in this codebase>. Example: <path or link> (<who built it>).
```

For example:

```
- Lists remember filter, sort and page in the URL, so a shared or reloaded link opens the same view. When: any list with filters. How: useListState(). Example: screens/Orders/List.tsx (Ana).
```

If the "How" does not exist yet as a reusable piece, say so and offer to extract it; a pattern that each developer re-implements drifts.

## 4. Save

Show the lines, then append them under `## Patterns` in `.sensei/taste.md` (create the file and the section if missing; `## Principles` and `## Examples` stay as they are). For several repos of one product, save them in the repo that holds the shared rules and make sure the others list it under `## Extends` in their own `taste.md`.

Tell the user to commit `.sensei/taste.md`: that is how the teammate's Claude and every fresh clone get the same patterns.

## 5. Apply

Offer one of:
- A list of existing screens that miss a pattern, from a quick search, as candidates for `polish`.
- Nothing more, if the user only wanted to capture them; new screens pick the patterns up from now on.

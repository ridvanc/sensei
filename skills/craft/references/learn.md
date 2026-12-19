# Learn

A teammate's work is easier to use or cleaner than yours. The goal: every screen and file Claude builds gets the same quality, even when the teammate does not use Claude or sensei and never explains anything. Your job is to turn that screen into patterns that are written down, can be checked, and are applied from then on.

`GATE` below means `python3 <plugin root>/hooks/gate.py`; the plugin root is three levels above this file's directory.

Talk to the user in their language. Write `taste.md` in English, or in the team's language if it already uses it.

## 1. Collect the work

Accept any mix of: a person's name or email, a file or folder, a branch or PR, a commit, a running URL, screenshots. Several screens are fine; the patterns they share matter most.

For a person, run `GATE learn-from "<name or email>"` (`--since 12.months` for a quieter author). It lists the files they touched most, still in the tree, grouped by kind, and their recent commits. If it finds no commits, it lists the authors of that period: ask which one. Show the user the top components and files of each kind in one batch, with your pick of the 3–5 best marked, and let them correct it. Read only the confirmed files.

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
- <What the screen does>. When: <which screens it applies to>. How: <component, hook or API in this codebase>. Check: `<glob>` ~ `<regex>`. Example: <path or link> (<who built it>).
```

For example:

```
- Lists remember filter, sort and page in the URL, so a shared or reloaded link opens the same view. When: any list with filters. How: useListState(). Check: `src/**/*List.tsx` ~ `useListState\(`. Example: screens/Orders/List.tsx (Ana).
```

`Check` is optional and only for patterns that leave a mark in code: a hook, a component, a prop. `GATE patterns` reports changed files that match the glob (comma-separated globs are fine) but not the regex, and `ship` treats each one as a review finding. Test the check before saving: `GATE patterns <the example file>` must print `ok`, and `GATE patterns <a file that lacks it>` must report it. Leave `Check` out when a regex would guess; a noisy check gets ignored.

## 3b. Code, not only screens

When the work came from a person or includes non-UI files, look at how they write each kind of file: structure, validation, error handling, naming, test style. For each kind where their file is clearly the better one to copy, propose swapping the reference in `.sensei/project.md` under `## Patterns` (`- <kind>: <path> — <what to copy>`). Show old and new side by side and change only what the user approves. `GATE context` hands these references out as the pattern to copy in every later task. Habits that a reference file cannot show (for example "every endpoint returns a problem details body") become a pattern line with a `Check` if one fits, otherwise a constraint in `project.md`.

If the "How" does not exist yet as a reusable piece, say so and offer to extract it; a pattern that each developer re-implements drifts.

## 4. Save

Show the lines, then append them under `## Patterns` in `.sensei/taste.md` (create the file and the section if missing; `## Principles` and `## Examples` stay as they are). For several repos of one product, save them in the repo that holds the shared rules and make sure the others list it under `## Extends` in their own `taste.md`.

If others use sensei in this repo, tell the user to commit `.sensei/taste.md` and `.sensei/project.md`: that is how their Claude and every fresh clone get the same patterns. If only the user does, they can stay local.

## 5. Apply

Offer one of:
- A list of existing files that miss a pattern: `GATE patterns <folder or files>`, as candidates for `polish`.
- Nothing more, if the user only wanted to capture them; new screens pick the patterns up from now on.

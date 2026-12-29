# Craft checklist

What separates work that "does the job" from work people enjoy using. Twelve principles. Score each 0–2:

- 0: missing
- 1: partly there
- 2: done well

The craft score is out of 24, or twice the number of principles that apply (say "15/20, 1 n/a"). Each score needs evidence: a screenshot region, a component, a file and line, or an example response.

The principles are written for screens. The "Non-UI" line under each one translates it for APIs, CLIs and docs.

## 1. Outcome over structure
Show what the result will look like, not the data model behind it. A preview built from real data beats two schema trees side by side.
- Smell: the screen mirrors tables, JSON trees or internal objects.
- Non-UI: API responses shaped around the client's use case, not the DB rows. Docs start with an example of the result.

## 2. Status answers the user's question
Users open a screen with a question: "Am I ready?", "What is missing?", "What broke?". The status area answers it in words.
- Smell: raw counts with no meaning ("94 / 834 (11%)"). Is that good? What next?
- Better: "12 required fields missing", "18 of the 20 key fields are ready".
- Non-UI: a CLI prints a verdict and the next command, not just a dump.

## 3. The user's language
Use domain words the user says out loud. Put internal ids, codes, symbols and raw keys behind an "Advanced" toggle or a tooltip.
- Smell: `fx`, `code = 1`, `[country] Spain`, enum names, GUIDs, column names as labels.
- Non-UI: field names and error codes a client developer can guess without the source code.

## 4. The system explains itself
When the system decides something on the user's behalf, it says what and why: what is hidden, where something will appear, what will happen on save.
- Good: "16 fields are hidden because they are empty for this hotel", with a "Show empty" toggle.
- Smell: things silently disappear, are filtered or are reordered.

## 5. The next step is obvious
Prioritize and guide. Never dump 800 equal items. Show what matters most and where to continue.
- Smell: a long flat list, everything collapsed, no "start here".
- Better: progress per section, "most important unmapped fields first", a clear primary action.

## 6. Useful defaults
Open with something real: a sample record already selected, sensible filters, the last-used choice. An empty screen that needs three selections before it says anything is a tax.
- Smell: required selections before anything renders; placeholders as the only content.

## 7. Every state is designed
Empty, loading, error, partial, huge volume, no permission. Each one tells the user what is going on and what to do.
- Smell: blank areas, spinners forever, raw exception text, layouts that break with long names or 1000 rows.

## 8. Copy that helps
Labels, empty states and errors say what to do next. Buttons say what they do ("Save mapping", not "Submit").
- Smell: "Error occurred", "No data", "Invalid input".
- Non-UI: error bodies with what failed, why, and how to fix it.

## 9. Automation with control
When the system suggests something (auto-mapping, AI suggestions), the user can review, accept or reject it in bulk, and undo.
- Smell: a "Suggest" button that silently changes data, or suggestions with no way to review them.

## 10. Consistency
Same components, spacing, wording and patterns as the rest of the product. One way to do one thing.
- Smell: a new table style, a new button style, different terms for the same concept on two screens.

## 11. Everyone can use it
Keyboard, focus, labels and contrast work without a mouse or perfect eyesight.
- Every action is reachable with Tab and works with Enter or Space; focus is visible and moves to dialogs and back.
- Every input has a label a screen reader announces; icon-only buttons have an accessible name.
- Text contrast is at least 4.5:1 (3:1 for large text); state is never shown by color alone.
- Smell: clickable `div`s, `outline: none` without a replacement, placeholder as the only label, red/green as the only status.
- Non-UI: error messages that name the field; CLI output that does not rely on color.

## 12. The result follows the hand
The user sees what a choice does while making it, on the same screen, and never presses, waits or goes somewhere just to find out. Every step that serves only the software is gone.
- Smell: a Preview, Apply or Refresh button; the result on another tab or page; choosing blind and correcting afterwards; dragging as the only way when one click would do.
- Better: pick a field and it is there as the end user will see it, with real data; change its type and it changes in place; undo instead of "are you sure?".
- Non-UI: a CLI with `--dry-run` output next to the command, an API that returns the changed object instead of making the client fetch it.

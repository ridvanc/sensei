# Compare

The user sees that someone's work (often made with the same AI tools) is better than theirs, and wants to know why. Your job: turn "theirs feels better" into specific, evidence-backed differences, and trace each one back to a habit the user can change.

Compare artifacts, never people. Be direct about the gaps and credit what the user's work does well.

Talk to the user in their language.

## 1. Collect the two sides

Accept any mix of: pasted images, image paths, file or folder paths, URLs of a running app, PR numbers or branches, docs.

- **A, the reference**: the one perceived as better.
- **B, the user's**: the one to improve.

If only one side is given, ask for the other. If the two artifacts serve different purposes (like a preview screen and a mapping screen), that is fine: compare how each serves its user.

For code-only inputs, work out what the user would see: read the components, and if a running URL and a browser tool are available, look at the screen.

## 2. Calibrate

Read `worked-example.md` (next to this file) for the expected depth and tone, and `craft-checklist.md` for the principles to compare against.

## 3. Compare

Produce a table over the principles that apply: score A and B 0–2, with a short evidence note for each. Skip principles that do not apply. Then:

- **What B does well**: one or two lines. Keep these in the upgrade.
- **Top 3 gaps**: the differences that matter most to B's user.

## 4. The habit behind the gap

For each top gap, name the habit that most likely produced it:

- **Brief**: the request described data or mechanics, not the user's job. Write the probable brief for each side, side by side.
- **Iteration**: the first output was accepted without a critique pass.
- **Looking**: the result was checked by tests or compilation, but nobody used it as the target user would.
- **Bar**: no example or quality bar was given.

This section is the main lesson. Be specific to these two artifacts.

## 5. Upgrade plan

Up to five concrete changes for B, in order of user impact. Each one should be implementable in this codebase.

## 6. Keep the lessons

Turn the gaps into two to four one-line principles. Offer to append them to `.sensei/taste.md` under `## Principles`, creating the file if missing:

```markdown
# Quality bar

## Principles
- Screens open with a real sample record selected, never empty.

## Examples
- Good: <path or link>: <why>
```

When a gap is a behavior the reference has and B lacks (a default, a shortcut, a bulk action), write it as a pattern under `## Patterns` in the shape `learn.md` uses, not as a principle.

Show the lines before writing them. These principles are loaded into every future session, so keep each one short and concrete.

## 7. Next step

Offer one of:
- A polish pass on B to apply the upgrade plan now (`polish.md`).
- A brief the next time a similar screen is started (`/sensei:do` starts with one).

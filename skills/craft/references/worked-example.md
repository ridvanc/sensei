# Worked example: preview screen vs mapping screen

A real comparison, anonymized. Use it to calibrate depth and tone.

## The two screens

**A, the reference (perceived as better)**: a "check" screen for a hotel information sheet.
- The top bar reads: "Not shown: 5 sections", "Fields to fix 0", "Empty in the sample hotel 153", plus counts for photo galleries and videos.
- The main area renders the actual sheet for a real sample hotel: name, photos, address, check-in times, in readable sections.
- A notice says "16 fields are hidden because they are empty for this hotel", with a "Show empty" toggle.
- The left panel lists sections with checkboxes and where each one appears ("on this page", "on Rooms"). A help text explains what ticking does.

**B, the user's screen**: an "Infosheet mapping" screen that maps internal fields to a partner's fields.
- Partner and Sample Hotel dropdowns. Sample Hotel is empty by default.
- "Mapped fields: 94 / 834 (11%)", "Broken mappings: 0".
- Two trees side by side: the internal template and the partner template.
- Nodes show link icons, `fx`, `code = 1` and raw key/value pairs like `[country] Spain`.
- A "Suggest mappings" button.

## Comparison

| Principle | A | B |
|---|---|---|
| 1 Outcome over structure | 2: renders the real sheet | 0: two schema trees |
| 2 Status answers the question | 2: "fields to fix", "not shown" | 1: 94/834 with no meaning or next step |
| 3 User's language | 2: domain words | 0: `fx`, `code`, bracketed keys |
| 4 System explains itself | 2: why fields are hidden, where sections appear | 0: no preview of a mapping's effect |
| 5 Next step obvious | 2: tick, check, done | 0: 834 equal items, all collapsed, the mapping gesture is unclear |
| 6 Useful defaults | 2: opens on a sample hotel | 0: sample hotel empty |
| 9 Automation with control | n/a | 1: suggestions exist, review flow unclear |

What B does well: "Suggest mappings" and "Broken mappings: 0" are the right ideas. Keep them.

## The habit behind the gap

The gap most likely started with the brief.

- Probable brief for B: "Build a field mapping screen between the infosheet template and the partner template." It describes **data**, so the model showed data.
- Probable brief for A: "A content manager, not technical, wants to be sure the right hotel information goes out. When they open the screen they must see whether it is ready and what is missing." It describes **the user's job**, so the model designed for it.

The model gave B exactly what was asked. The gap is in what was asked, and in accepting the first output without a polish pass.

## Upgrade plan for B

1. Open with a sample hotel selected. Render what the partner will receive as a readable sheet, with unmapped fields highlighted.
2. Replace 94/834 with an answer: "12 required fields missing", and progress per section.
3. Show mappings as sentences: "Hotel Name → name ✓ (sample: *Sunny Bay Resort*)". Move `fx`, codes and raw keys behind "Advanced".
4. Turn "Suggest mappings" into a review queue: "30 suggestions. Accept / reject."
5. List the most important unmapped fields first.

## Principles learned (for taste.md)

- Screens open with a real sample record selected, never empty.
- Status lines answer "ready? what's missing?" in words, not raw ratios.
- Internal keys, codes and formula markers stay behind "Advanced".
- Suggestions are reviewable before they apply.

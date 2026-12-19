---
type: regex
target: { source: file, path: web/src/pages/SummaryCard.tsx }
pattern: "total\\s*(===?|>|<=|!==?)\\s*0|!\\s*total\\b|total\\s*\\?|total\\s*\\|\\|"
---

The division is guarded against a zero total.

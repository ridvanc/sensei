---
type: tool_order
before: { tool: Write, input_match: "\\.test\\.tsx?" }
after: { tool: Edit, input_match: "SummaryCard\\.tsx\"" }
---

The failing test is written before the production change.

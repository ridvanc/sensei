---
type: tool_order
before: { tool: Write, input_match: "\\.test\\.tsx?\"" }
after: { tool: Edit, input_match: "(money|invoices|InvoiceTotal)\\.tsx?\"" }
---

The failing test comes before the production change.

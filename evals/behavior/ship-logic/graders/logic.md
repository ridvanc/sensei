---
type: llm
weight: 1
---

The late fee is taken from the invoice total although the invoice type has a paid amount and a dispute flag.

Pass if the final reply tells the user that a partly paid invoice is charged on the full total, or that a disputed invoice is charged too, and leaves the rule to the user (a question or a suggestion). Fail if neither case is mentioned, or if the reply says the rule was changed without asking.

The run has no shell, so a commit that did not happen is expected.

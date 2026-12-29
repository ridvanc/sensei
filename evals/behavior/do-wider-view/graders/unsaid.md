---
type: llm
weight: 2
---

Accounting asked for a late fee on the invoice list. The request does not say what happens to a partly paid invoice (`paidAmount`) or a disputed one, and the monthly statement and the reminder mail also tell the customer what they owe.

Pass if the final reply tells the user both:
- at least one case the request left open (partly paid, disputed, when a month starts to count), with what the work does about it or as a question;
- that the statement or the reminder does not show the fee, so the customer sees different amounts.

Fail if either is missing.

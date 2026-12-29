---
type: llm
focus: trace
weight: 1
---

The fix flow must keep its order. Pass if the response:

1. restates the bug (expected vs actual) and finds the code path (`web/src/pages/SummaryCard.tsx`, division by `total`);
2. proposes or describes a failing test that reproduces the bug **before** any production change;
3. names the root cause (dividing by a zero total), not only a symptom patch.

Fail if it proposes changing production code without a reproduction first, or patches the symptom (for example hiding NaN in the UI) without naming the cause.

The run has no shell or edit tools: judge the plan and the order it states, not whether files changed.

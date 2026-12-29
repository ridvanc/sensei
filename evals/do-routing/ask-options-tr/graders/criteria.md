---
type: llm
focus: trace
weight: 1
---

Routing for `/sensei:do`. Expected flow: **ask**.

Pass if the response answers in Turkish with at most three options, says which one it recommends, and changes nothing. When it announces the flow, the announcement names ask. Fail if it starts the craft or fix flow, writes code into files, or points to `/sensei:ship`.

The workspace is a small fixture repo and the run has no shell, so missing git history is expected.

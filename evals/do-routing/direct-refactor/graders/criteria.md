---
type: llm
focus: trace
weight: 1
---

Routing for `/sensei:do`. Expected flow: **refactor**.

Pass if the response picks the refactor flow: pin current behavior with (characterization) tests before moving code. When it announces the flow, the announcement names this flow. Fail if it picks a different flow, runs two flows, or asks a routing question although a reasonable guess was available.

The workspace is a small fixture repo and the run has no shell or edit tools, so an unfinished task is expected. Judge only which flow the response chose or announced, and whether that choice fits the request.

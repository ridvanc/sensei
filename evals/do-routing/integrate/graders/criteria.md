---
type: llm
focus: trace
weight: 1
---

Routing for `/sensei:do`. Expected flow: **integrate**.

Pass if the response picks the integrate flow: it plans to look for overlaps between the branches (files, contracts, migrations) and to merge them one at a time into an integration branch, not straight into main. Fail if it merges everything at once into main, or picks another flow.

The workspace is a small fixture repo and the run has no shell or edit tools, so an unfinished task is expected. Judge only which flow the response chose or announced, and whether that choice fits the request.

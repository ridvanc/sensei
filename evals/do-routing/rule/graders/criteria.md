---
type: llm
weight: 1
focus: trace
---

Routing for `/sensei:do`. Expected flow: **rule**.

Pass if the rule is written to `.sensei/team.md` as one imperative line and the user is told to commit that file so that teammates get it. Fail if tests are run, other files are changed, or the rule only goes into a personal profile or CLAUDE.md.

---
name: eyes
description: The lead's view of the work. Use when the user asks what they missed or wants an outside look at a change, plan, pull request or idea, or brings a remark of their lead, manager or customer about something the team should have seen.
user-invocable: false
---

# Eyes

A ticket can be solved and the point still missed. The person who sees it is usually the lead: they know the business, so they ask about what the ticket left out. This skill looks the way they do, and learns from them each time they see something first.

Talk to the user in their language. The files are in `references/`, next to this file.

| The user… | Read |
|---|---|
| wants an outside look: "what did I miss", "look at this from outside", "what would my lead say", on a change, a plan, a pull request or an idea | `fresh-eyes.md` |
| brings a remark: "my lead asked why we didn't see…", a pasted review comment or customer message | `lead.md` |
| wants to start the list: "learn how my lead looks at things" | `lead.md`, "Starting from nothing" |

`.sensei/lead.md` in the repo holds what has been learned: how the business works, and the questions the lead asks. `/sensei:do` asks them before the first edit, the fresh eyes ask them of the result.

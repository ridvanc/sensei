---
name: help
description: Show what sensei can do and recommend the single best next command based on the user's current state (profile, audit, taste file, work in progress). Use when the user runs /sensei:help or /sensei, asks what sensei can do, or asks where to start with it.
---

# Help

Keep it short. Talk to the user in their language.

## 1. Check state

Without reading file contents beyond what is needed, check:
- `~/.claude/sensei/profile.md`: does it exist? If so, read the coach mode.
- `.sensei/audit.md`: does it exist, and what is its date?
- `.sensei/taste.md`: does it exist?
- Is there uncommitted work in the repo (`git status --short`)?
- Do Claude Code files exist (`CLAUDE.md`, `.claude/`)?

## 2. Show the map

Show this table, translated to the user's language:

| When | Command | What you get |
|---|---|---|
| **Anything: just describe it** | `/sensei:do <your words>` | sensei picks the right flow and runs it |
| First time | `/sensei:onboard` | Your profile and levels, ~5 min |
| Before building something user-facing, or changing an existing screen | `/sensei:brief <idea>` | A brief that describes the user's job, not the data |
| A bug to fix | `/sensei:fix <bug>` | Reproduced, root-caused, fixed, with a regression test |
| You don't like an existing screen | `/sensei:redesign <screen>` | 2–3 directions as wireframes, rebuilt step by step |
| It works but feels rough | `/sensei:polish [target]` | A craft score and a 1–2 round upgrade |
| Before a commit or PR | `/sensei:review` | A verdict, findings and a PR description |
| "Why is theirs better than mine?" | `/sensei:compare <theirs> <mine>` | Concrete gaps and the habits behind them |
| Repo health | `/sensei:audit` | Engineering and AI-readiness report, top 3 priorities |
| Claude setup is off | `/sensei:checkup` | Broken config, risks and stale facts in CLAUDE.md and `.claude/` |
| Change how often I speak | `/sensei:coach off\|light\|deep` | Coach mode |

## 3. Recommend one next step

Pick exactly one, the first that applies:

1. No profile: `/sensei:onboard`.
2. Uncommitted changes: `/sensei:review`, plus `/sensei:polish` first if they touch UI.
3. No audit in this repo, or an audit older than 30 days: `/sensei:audit`.
4. Claude Code files exist but no checkup was ever run: `/sensei:checkup`.
5. No taste file: "Next time a colleague's work looks better than yours, run `/sensei:compare` on the two."
6. Otherwise: "For your next task, just describe it: `/sensei:do <what you want>`."

State the reason in one line.

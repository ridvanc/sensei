# sensei

A Claude Code plugin that acts as a peer-level coach for mid and senior developers.

It does two things:
1. **Makes your project better.** It audits the repo for engineering quality and for AI-readiness: how well an AI agent can work in it.
2. **Makes you an AI-native developer.** It tracks your level across five tracks and drops short, concrete notes at the right moments. It never explains basics.

## Install

From a local clone:

```bash
claude --plugin-dir /path/to/sensei
```

Or through the marketplace, inside Claude Code:

```
/plugin marketplace add /path/to/sensei
/plugin install sensei@sensei-marketplace
```

## Use

| Command | What it does |
|---|---|
| `/sensei:onboard` | 5-minute interview plus repo scan. Creates your profile and starting levels. |
| `/sensei:audit [path]` | Engineering and AI-readiness audit. Writes `.sensei/audit.md` with the top 3 priorities. |
| `/sensei:checkup [--user]` | Inspects CLAUDE.md, `.claude/` settings, hooks, skills, agents and `.mcp.json`. Finds broken config, security risks, stale facts and wasted context, then fixes what you approve. |
| `/sensei:coach off\|light\|deep` | Sets how often the coach speaks. Default `light`: at most one note per session. |

Coaching is automatic. A SessionStart hook loads a short profile summary, and after a task Claude may add one line like this:

> sensei › Third controller migrated by hand. A skill with the target pattern would make the rest one-shot. (Track D)

You can also ask directly: "How could I have done this better with Claude?"

## Tracks

| Track | Focus |
|---|---|
| A. Context engineering | CLAUDE.md, repo navigability, memory |
| B. Verification | Tests as the oracle, reviewing AI output, guardrail hooks |
| C. Delegation | Planning, task sizing, subagents, parallel work |
| D. Extending | Skills, hooks, MCP, team plugins |
| E. AI product building | Claude API, tool use, agents, evals |

Levels: L1 uses, L2 configures, L3 builds, L4 standardizes for the team. A level needs evidence in a repo, not just intent.

## Where data lives

- `~/.claude/sensei/profile.md` and `journal.md`: your profile and coach log. Personal; shared across projects.
- `<repo>/.sensei/audit.md`: the project's audit. Commit it to share with your team, or add it to `.gitignore`.

## Roadmap

See [PLAN.md](PLAN.md). Next: `mission`, `retro`, `progress`, `review`.

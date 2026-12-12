# sensei

**Your AI-native engineering coach for Claude Code.**

Two developers use the same AI. One ships screens that merely work; the other ships screens people love. The difference isn't the model: it's the brief, the quality bar, and the polish pass. sensei teaches those habits on your own codebase, for mid and senior developers who don't need the basics explained.

- **Better work**: briefs that describe the user's job, a craft score for what you built, and a polish round that takes it from "does the job" to "pleasant to use".
- **Better repo**: an engineering and AI-readiness audit, plus a checkup that finds what's broken in your CLAUDE.md and `.claude/` setup.
- **Better you**: six growth tracks, levels backed by evidence, and one-line coaching notes at the right moment. Silent by default.

## Quick start

Inside Claude Code:

```
/plugin marketplace add ridvanc/sensei
/plugin install sensei@sensei-marketplace
```

Restart Claude Code, then:

```
/sensei:help
```

It checks where you are and tells you the one command to run next. The first time, that's `/sensei:onboard`, a 5-minute interview.

## Commands

| When | Command | What you get |
|---|---|---|
| First time | `/sensei:onboard` | Your profile and starting levels |
| Not sure | `/sensei:help` | The map, and the next best step |
| Before building something user-facing | `/sensei:brief <idea>` | A brief that describes the user's job, not the data |
| It works but feels rough | `/sensei:polish [target]` | A craft score and a 1–2 round upgrade |
| "Why is theirs better than mine?" | `/sensei:compare <theirs> <mine>` | Concrete gaps, and the habits behind them |
| Repo health | `/sensei:audit [path]` | Engineering and AI-readiness report, top 3 priorities |
| Claude setup is off | `/sensei:checkup [--user]` | Broken config, risks, stale facts and wasted context in CLAUDE.md, `.claude/` and `.mcp.json`, fixed with your approval |
| Too chatty, or too quiet | `/sensei:coach off\|light\|deep` | Coach mode. Default `light`: at most one note per session |

Screenshots work as input: paste them into `/sensei:compare` or `/sensei:polish`.

## A typical loop

1. `/sensei:brief "partner field mapping screen"`: sensei asks who uses it and what they need to see, then writes the brief.
2. Build it with Claude from the brief.
3. `/sensei:polish`: craft score 9/20. Two rounds later, 17/20.
4. The principles you keep repeating go into `.sensei/taste.md`, and every future session follows them.

## Coaching

A SessionStart hook loads a short summary of your profile and your project's quality bar. After a task, Claude may add one line:

> sensei › This screen shows both schemas side by side. The user wants to know if they're ready; /sensei:polish can turn it into a preview with a "what's missing" line. (Track F)

You can also ask: "How could I have done this better with Claude?"

## Tracks

| Track | Focus |
|---|---|
| A. Context engineering | CLAUDE.md, repo navigability, memory |
| B. Verification | Tests as the oracle, reviewing AI output, guardrail hooks |
| C. Delegation | Planning, task sizing, subagents, parallel work |
| D. Extending | Skills, hooks, MCP, team plugins |
| E. AI product building | Claude API, tool use, agents, evals |
| F. Craft | Briefs, quality bar, polish rounds, taste |

Levels: L1 uses, L2 configures, L3 builds, L4 standardizes for the team. A level needs evidence in a repo, not just intent.

## Where data lives

| File | What | Share? |
|---|---|---|
| `~/.claude/sensei/profile.md`, `journal.md` | Your profile and coaching log | Personal |
| `<repo>/.sensei/taste.md` | The project's quality bar | Commit it: your team gets the same bar |
| `<repo>/.sensei/audit.md` | Latest audit | Your call |
| `<repo>/.sensei/briefs/` | Briefs | Your call |

## Local development

```bash
claude --plugin-dir /path/to/sensei
```

## License

MIT

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img alt="sensei" src="assets/logo-light.png" width="420">
  </picture>
</p>

<p align="center"><b>Your AI-native engineering coach for Claude Code.</b></p>

<p align="center"><a href="README.tr.md">Türkçe</a></p>

<p align="center">
  <a href="assets/sensei-intro.mp4"><img src="assets/sensei-intro-poster.png" alt="Watch the 73-second intro video" width="270"></a>
</p>

Two developers use the same AI. One ships screens that merely work; the other ships screens people love. The difference isn't the model: it's the brief, the quality bar, and the polish pass. sensei teaches those habits on your own codebase. It is built for mid and senior developers and never explains the basics.

- **Better work**: briefs that describe the user's job, a craft score for what you built, and a polish round that takes it from "does the job" to "pleasant to use". It covers existing code too: bug fixes, features added to existing screens, redesigns, and a review before every PR.
- **Better repo**: an engineering and AI-readiness audit, plus a checkup that finds what's broken in your CLAUDE.md and `.claude/` setup.
- **Better you**: six growth tracks, levels backed by evidence, and one-line coaching notes at the right moment. Silent by default.

## What's new

**0.4.0**
- `/sensei:do`: one command. Describe the problem in your own words, and sensei picks the flow.
- Support for working on existing code:
  - `/sensei:fix` for bugs: reproduce first, then root cause and a regression test.
  - `/sensei:review` before a commit or PR.
  - `/sensei:redesign` for screens you don't like.
- `brief` has a change mode for existing screens. `polish` can score only what you changed.

**0.3.0**: Craft track: `brief`, `polish`, `compare`, `help`, and the `.sensei/taste.md` quality bar.
**0.2.0**: `checkup` for CLAUDE.md and `.claude/` files.
**0.1.0**: `onboard`, `audit`, and the coach.

Already installed? See [Update an installed sensei](#update-an-installed-sensei).

---

## Contents

1. [Requirements](#1-requirements)
2. [Install](#2-install)
3. [Your first 15 minutes](#3-your-first-15-minutes)
4. [The daily loop](#4-the-daily-loop)
5. [Command reference](#5-command-reference)
6. [Coaching](#6-coaching)
7. [Files sensei creates](#7-files-sensei-creates)
8. [Using sensei with a team](#8-using-sensei-with-a-team)
9. [Update and uninstall](#9-update-and-uninstall)
10. [Troubleshooting](#10-troubleshooting)
11. [FAQ](#11-faq)

---

## 1. Requirements

- **Claude Code** with plugin support. sensei works wherever Claude Code runs: terminal, IDE extensions, desktop app.
- **bash**, for the session-start hook. macOS and Linux have it. On Windows, use WSL or Git Bash.
- **git** is recommended. Several commands look at your working tree.

## 2. Install

### Option A: from GitHub (recommended)

Inside Claude Code, run:

```
/plugin marketplace add ridvanc/sensei
```

```
/plugin install sensei@sensei-marketplace
```

Restart Claude Code.

### Option B: from a local clone

Use this to try changes or to run your own fork:

```bash
git clone https://github.com/ridvanc/sensei.git
```

```bash
claude --plugin-dir /path/to/sensei
```

The plugin is active only for that session.

### Check that it works

Type `/sensei` in Claude Code. You should see `sensei:help`, `sensei:onboard`, `sensei:audit` and the rest. Then run:

```
/sensei:help
```

If the commands don't show up, see [Troubleshooting](#10-troubleshooting).

## 3. Your first 15 minutes

Open Claude Code in a real project you work on, not an empty folder.

### Step 1: `/sensei:onboard` (about 5 minutes)

sensei asks two short batches of questions:
- your role, experience and stack;
- how you use AI today, from autocomplete to building your own skills;
- your goal for the next three months, for example "make my work more polished";
- where AI lets you down;
- how often the coach should speak.

It also takes a quick look at the repo: whether it has a CLAUDE.md, a `.claude/` folder, tests and CI. Then it proposes a starting level for each of the six tracks. Correct anything that's wrong. The result is saved to `~/.claude/sensei/profile.md`.

### Step 2: `/sensei:audit` (2–5 minutes)

Two read-only agents scan the repo in parallel, one for engineering quality and one for AI-readiness. You get:
- an AI-readiness score out of 24;
- the top 3 priorities, each with file references, why it matters, how to fix it, and how to do the fix with Claude;
- a report saved to `.sensei/audit.md`.

Pick one priority and fix it, either with Claude driving and explaining, or with you driving and Claude reviewing.

### Step 3: `/sensei:checkup` (1–2 minutes)

If the repo has a `CLAUDE.md`, `.claude/` or `.mcp.json`, this finds hooks that never fire, permission rules with typos, commands that no longer exist, committed secrets and wasted context. It fixes what you approve.

You're set up. From here on, sensei mostly stays quiet until you call it.

### The one command to remember

```
/sensei:do <what you want, or what's wrong, in your own words>
```

You don't need to know which command fits. Describe the problem, and sensei picks the flow and runs it. It tells you in one line which flow it chose and why.

```
/sensei:do the mapping screen crashes with ZeroDivisionError for new partners   → fix
/sensei:do add a bulk export button to the mapping screen                       → brief (change mode), then build
/sensei:do I don't like the mapping screen, it's too technical                  → redesign
/sensei:do rename getData to fetchHotels                                        → just does it
```

Say "just do it" to skip the process for a task. When the work is done, sensei suggests the next step, such as polish or review, but does not start it unasked. The specific commands below are there when you want them.

## 4. The daily loop

This is where sensei pays off. Use it for any user-facing work: a screen, a flow, an API other people call.

```
 brief  ──►  build  ──►  polish  ──►  ship
   ▲                        │
   └──── taste.md ◄─────────┘
```

**1. Brief before you build.**

```
/sensei:brief partner field mapping screen
```

sensei asks at most five questions: who uses it, what question they bring when they open it, what success looks like, a reference to match, and constraints. Then it writes a brief and shows what your one-line request was missing. A request that describes *data* gets a screen that shows data. A brief that describes *the user's job* gets a screen built for that job.

**2. Build** with Claude from the brief, as you normally would.

**3. Polish when it works.**

```
/sensei:polish src/pages/Mapping
```

sensei looks at the result as its user would. If the app is running and a browser tool is available, it opens the screen; otherwise it reads the code. It scores the work on 10 craft principles, lists the gaps, and fixes the ones you choose, in one or two rounds: "9/20 → 17/20".

**4. Keep what you learned.** When a principle keeps coming up, sensei offers to add it to `.sensei/taste.md`. Every future session loads those principles, so the bar is set once and applies to everything that follows.

**When someone's work looks better than yours**, put the two side by side:

```
/sensei:compare ~/Desktop/their-screen.png ~/Desktop/my-screen.png
```

You can also paste screenshots straight into the prompt. sensei explains the concrete differences and the habit behind each one, such as the brief, iteration, checking the result by eye, or a quality bar.

### Working on existing code

Most days you're not building a new screen. You're fixing a bug, adding to an existing screen, or reworking one you don't like. Each case has its own loop:

| Situation | Loop |
|---|---|
| **Fixing a bug** | `/sensei:fix` ──► `/sensei:review` |
| **Adding a feature to an existing screen** | `/sensei:brief` (change mode) ──► build ──► `/sensei:polish` (only the change) ──► `/sensei:review` |
| **You don't like a screen** | `/sensei:redesign` ──► `/sensei:review` |
| **Tidying a screen that works** | `/sensei:polish` ──► `/sensei:review` |

**Fixing a bug**

```
/sensei:fix total shows NaN% for new partners
```

You can also paste an issue, an error message or a stack trace. sensei:
1. reproduces the bug first with a failing test, and does not change code before that test is red;
2. finds the root cause and explains it in three lines: symptom, cause, why it slipped through;
3. makes the smallest fix, with no refactors mixed in;
4. proves the fix: the test is green and related tests still pass;
5. searches for the same mistake elsewhere;
6. writes a summary ready for the commit message.

It also tells you when a fix only patches a symptom, like a null check placed where the bad value shows up rather than where it is created.

**Adding a feature to an existing screen**

```
/sensei:brief add a bulk export button to the mapping screen
```

`brief` sees that the screen already exists and switches to change mode. It reads the current screen first and writes down today's flow, the flow after the change, and a "must not break" list. Afterwards, `/sensei:polish` scores only what you touched, and offers at most two small "leave it better" fixes nearby. It never redesigns the whole screen unasked.

**You don't like a screen**

```
/sensei:redesign src/pages/Mapping   too technical, users get lost
```

sensei first lists everything the screen does today, so nothing users rely on gets lost. Then it rebuilds the user's job, diagnoses the structural problems, and proposes two or three distinct directions as wireframes. You pick one, and it rebuilds the screen step by step: structure, then states, then copy. It ends with a before-and-after score, for example "6/20 → 16/20".

**Before every commit or PR**

```
/sensei:review
```

sensei gives a verdict (Ship, Ship after fixes, or Rework) with up to 10 findings. It checks for:
- mistakes typical of AI-written code: invented APIs, tests bent to pass, duplicated helpers;
- blast radius: every caller of what you changed;
- test coverage;
- the craft of any touched UI.

It also drafts the PR description.

## 5. Command reference

| Command | Use it when | Arguments | Output |
|---|---|---|---|
| `/sensei:do` | Anything: describe it in your own words | free text, screenshots, errors | sensei picks the right flow below and runs it |
| `/sensei:help` | You're not sure what to do next | none | The command map and one recommended next step |
| `/sensei:onboard` | First time, or to redo your profile | none | `~/.claude/sensei/profile.md` |
| `/sensei:brief` | Before building something user-facing, or changing an existing screen | what you want to build or change | `.sensei/briefs/<date>-<name>.md` |
| `/sensei:fix` | A bug to fix | bug description, issue, error or stack trace | Reproduction test, root cause, fix, siblings, commit summary |
| `/sensei:redesign` | You don't like an existing screen | screen (file, folder, URL or screenshot), optionally what you dislike | Must-not-lose list, 2–3 wireframe directions, step-by-step rebuild |
| `/sensei:review` | Before a commit or PR | optional base branch, commit or PR | Verdict, findings, PR description |
| `/sensei:polish` | It works but feels rough or technical | file, folder, URL or screenshot (default: uncommitted changes) | Craft score, gaps, fixes you approve |
| `/sensei:compare` | Another piece of work looks better than yours | reference first, yours second: images, paths, URLs or PRs | Gap table, habits behind the gaps, upgrade plan |
| `/sensei:audit` | Repo health, or "what should I fix first?" | optional path or focus area | `.sensei/audit.md` |
| `/sensei:checkup` | Your Claude setup misbehaves | `--user` to include `~/.claude`, optional path | Findings in four groups (broken, risk, drift, waste), fixes you approve |
| `/sensei:coach` | Change how often the coach speaks | `off`, `light` or `deep` | Updates your profile |

Some skills also start on their own when they fit. For example, `checkup` starts if you ask "why isn't my hook firing?", and `polish` starts if you say "this screen feels too technical".

## 6. Coaching

At the start of every session, a hook loads a short summary of your profile, your project's quality bar and any open audit priorities: at most about 2,200 characters. After a task is done, Claude may add a single line:

> sensei › This screen shows both schemas side by side. The user wants to know if they're ready; /sensei:polish can turn it into a preview with a "what's missing" line. (Track F)

The coach speaks only on clear signals:
- repeated manual work that a skill could take over;
- a change that landed without verification;
- facts Claude had to rediscover, which belong in CLAUDE.md;
- an oversized task;
- a manual check a hook could enforce;
- a screen that shows the data model instead of the user's job;
- a first draft accepted without a polish pass.

| Mode | Behavior |
|---|---|
| `off` | Silent. Speaks only when you ask. The quality bar still applies. |
| `light` (default) | At most one note per session. |
| `deep` | Up to three notes per session, and offers ~10-minute exercises. |

You can always ask directly: "How could I have done this better with Claude?"

### Tracks and levels

| Track | Focus |
|---|---|
| A. Context engineering | CLAUDE.md, repo navigability, memory |
| B. Verification | Tests as the oracle, reviewing AI output, guardrail hooks |
| C. Delegation | Planning, task sizing, subagents, parallel work |
| D. Extending | Skills, hooks, MCP, team plugins |
| E. AI product building | Claude API, tool use, agents, evals |
| F. Craft | Briefs, quality bar, polish rounds, taste |

Every track has four levels: L1 uses, L2 configures, L3 builds, L4 standardizes for the team. A level needs evidence in a repo, not just intent.

## 7. Files sensei creates

| File | What it holds | Commit it? |
|---|---|---|
| `~/.claude/sensei/profile.md` | Your profile, levels and coach mode | No: it's personal and lives outside the repo |
| `~/.claude/sensei/journal.md` | A log of coaching notes | No: personal |
| `.sensei/taste.md` | The project's quality bar | **Yes**: your team gets the same bar |
| `.sensei/audit.md` | The latest audit | Optional |
| `.sensei/briefs/` | Briefs | Optional: useful in PR descriptions |

To keep everything except the quality bar out of git, add this to `.gitignore`:

```gitignore
.sensei/*
!.sensei/taste.md
```

Everything is plain Markdown, so you can edit any of it by hand. For example, you can lower a level or add a principle to `taste.md` directly.

## 8. Using sensei with a team

To have Claude Code offer sensei to everyone who opens the repo, add this to the project's `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "sensei-marketplace": {
      "source": { "source": "github", "repo": "ridvanc/sensei" }
    }
  },
  "enabledPlugins": {
    "sensei@sensei-marketplace": true
  }
}
```

Then:
- Commit `.sensei/taste.md`, so the whole team builds against one quality bar.
- Run `/sensei:audit` every few weeks. The report shows the delta from the previous run.
- Each developer runs `/sensei:onboard` once. Profiles stay personal.

## 9. Update and uninstall

### Update an installed sensei

Updating takes two steps: first refresh the marketplace, so Claude Code learns that a new version exists, then update the plugin. From a terminal:

```bash
claude plugin marketplace update sensei-marketplace
```

```bash
claude plugin update sensei@sensei-marketplace
```

Restart Claude Code. Then check the version:

```bash
claude plugin list
```

Inside Claude Code, the same thing: run `/plugin marketplace update sensei-marketplace`, then open `/plugin`, select sensei under installed plugins and choose update.

If you use `--plugin-dir` with a local clone, `git pull` in the clone is enough. Restart Claude Code afterwards.

Uninstall:

```
/plugin uninstall sensei@sensei-marketplace
```

```
/plugin marketplace remove sensei-marketplace
```

Remove your personal data too:

```bash
rm -rf ~/.claude/sensei
```

Project files live in each repo's `.sensei/` folder. Delete them there if you no longer want them.

## 10. Troubleshooting

**`/sensei:...` commands don't appear.**
Restart Claude Code. Then open `/plugin` and check that `sensei` is installed and enabled. With `--plugin-dir`, check that the path points to the folder containing `.claude-plugin/`.

**The coach never says anything.**
That's usually intended: the default is at most one note per session, and only on clear signals. Check that `coach_mode` in `~/.claude/sensei/profile.md` is not `off`, or switch to `/sensei:coach deep` for a while.

**The coach is too chatty.**

```
/sensei:coach off
```

**The session-start context is missing.**
The hook needs `bash`. Run it by hand to see its output:

```bash
bash /path/to/sensei/hooks/session-start.sh
```

On Windows, run Claude Code from WSL or Git Bash.

**My levels are wrong.**
Edit the `## Levels` table in `~/.claude/sensei/profile.md`, or run `/sensei:onboard` again and choose "update".

**The audit takes too long on a large monorepo.**
Point it at one area: `/sensei:audit src/billing`.

## 11. FAQ

**Does sensei send my code anywhere?**
No. sensei is only Markdown instructions and one bash script. It makes no network calls of its own. Your code goes only where Claude Code already sends it.

**Does it cost tokens?**
A little. The session-start context is at most about 2,200 characters. Commands cost what any Claude task of that size costs. The audit runs two agents on a smaller model.

**Does it work with .NET, Java, Python, Go…?**
Yes. The checks are stack-agnostic, and the audit includes extra hints for .NET and React.

**Can I change the checklists?**
Yes. Fork the repo and edit the files under `skills/*/references/`: the craft checklist, the AI-readiness rubric and the levels. For project-specific rules, use `.sensei/taste.md` instead.

---

MIT License · [Roadmap](PLAN.md)

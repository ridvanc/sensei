<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img alt="sensei" src="assets/logo-light.png" width="420">
  </picture>
</p>

<p align="center"><b>A senior-peer workflow for Claude Code.</b></p>

<p align="center"><a href="README.tr.md">Türkçe</a> · <a href="CHANGELOG.md">Changelog</a></p>

sensei is three commands for Claude Code: `setup` once per repo, `do` for any piece of work, `ship` to finish it. It is built for mid and senior developers and never explains the basics.

What it is, honestly: Markdown instructions that shape how Claude works, plus one small Python helper the skills call. **It runs no hooks.** Nothing checks the work on its own between commands, and nothing stops a commit. Quality comes from the workflow Claude follows: a failing test before a fix, the work's own tests and the typecheck run once at the end, one look at the real screen, and a short review before the commit. CI owns the wide test run.

- **Learns how your lead looks at work, and passes it on.** This is the heart of it. Every "why didn't you see this?" becomes a question in `.sensei/lead.md`, asked before the next piece of work it fits. The coach gives you the question, not only the answer, until you ask it first.
- **One entry point.** `/sensei:do` reads your words and picks the flow: fix, new screen, change, redesign, polish, refactor, rule, audit or a direct edit.
- **Sees what the request leaves out.** Before it builds, Claude says what nobody mentioned: the partly paid invoice, the statement that shows another number, the button that is only there for the software. When it is done, an agent that did not do the work looks at it from outside.
- **Screens that get used, not just screens that work.** A brief that describes the user's job, the product's own components, every state built, and one look at the real screen.
- **One team, one Claude.** Team rules, the project map and the UX patterns live in `.sensei/`, committed, so every developer's Claude works the same way.
- **Light on tokens and turns.** Nothing runs while building; checks run once, in one shell call. The fixed cost per session is checked in CI to stay under 700 tokens.

## Requirements

- Claude Code with plugin support: terminal, IDE extensions or desktop app.
- git.
- python3 (3.8 or newer), for `/sensei:setup` and the `learn` flow.
- Node and Playwright in the project, only for the look script. Without them, Claude looks at the screen another way or says it was not seen.

## Install

Inside Claude Code:

```
/plugin marketplace add ridvanc/sensei
```

```
/plugin install sensei@sensei-marketplace
```

Restart Claude Code and type `/sensei`: you should see `sensei:setup`, `sensei:do` and `sensei:ship`.

From a local clone instead: `claude --plugin-dir /path/to/sensei` (active for that session only).

## Set up a repo

```
/sensei:setup
```

About five minutes, once per repo:

1. **Profile** (first time anywhere): your role, how you use AI, your goals, the coach mode.
2. **Your lead's questions**: two or three remarks you remember ("why didn't you see…") become the first questions. Nothing comes to mind? A starter list of five, your lead's own corrections in git, review comments, or a message you send them.
3. **Commands**: sensei guesses the build and test-files commands; you confirm them in one batch. They go to `.sensei/config.json`.
4. **Team rules**, if you have any, to `.sensei/team.md`.
5. **Cleanup** of what an older sensei installed (see [Upgrading from 0.12 or older](#upgrading-from-012-or-older)).
6. **Quick checkup** of CLAUDE.md and `.claude/`.
7. **UI map** and **project map**: the product's components and golden screen, and one reference file per kind of work.
8. **Audit** of engineering quality and AI-readiness, if you want it now.

`/sensei:setup <part>` reruns one part: `profile`, `commands`, `cleanup`, `ui`, `map`, `lead`, `audit`.

## Daily use

```
/sensei:do <what you want, or what's wrong>
/sensei:ship
```

| You say… | Flow |
|---|---|
| "why is this column here", "who changed it", "what could be done, no code" | **ask**: the answer first, the history with its pull request, a text you can send on. No file changes |
| a stack trace, "X shows NaN", "doesn't work" | **fix**: a failing test first, root cause, smallest fix, the same bug elsewhere |
| "add a settings page" | **craft, new**: a short brief, built from the product's components, one look at the screen |
| "add an export button to the invoices table" | **craft, change**: the same, plus what must not break |
| "too crowded", "I don't like this screen", "make it nicer" | **craft**: too much on screen, redesign (two or three directions, you pick, then it builds), polish |
| "make mine as easy as Ana's orders screen" | **craft, learn**: her screens become patterns in `.sensei/taste.md` |
| "rule: run only the related test project" | **rule**: added to `.sensei/team.md`, followed by every developer's Claude |
| "my lead asked why we didn't see…", "learn how my lead looks at things" | **lead**: the question behind the remark goes to `.sensei/lead.md`, the bug gets fixed, up to three other places with the same gap are listed |
| "what did I miss", "look at this from outside" | **fresh eyes** on a change, a plan, a pull request or an idea |
| "how close am I to my lead" | who saw the open points first: you, sensei or your lead, now and two months ago |
| "refactor…", "merge the worktrees" | **refactor**, **integrate** |
| "what should I fix first", "my hook doesn't fire" | **audit**, **checkup** of your Claude setup |
| anything small | **direct**, no ceremony |

Say "just do it" to skip the process. Ask in plain words without `/sensei:do` and Claude loads the hidden `craft` and `fix` skills on its own.

`/sensei:do` with no words shows what is set up in the repo, uncommitted work, the audit's open priorities and one next step.

`/sensei:ship` finishes the work: stages only this work's files, takes one look at the result (up to three suggestions), runs the typecheck and the work's tests in one call, and commits. Work that has not had its outside look yet gets it here. `/sensei:ship pr` goes on to the push and the pull request. If you have your own command for that, set it as `publish` in `.sensei/config.json` and ship hands over to it.

### Working like your lead

The business asks for something, you solve the ticket, and your lead asks why nobody saw the rest. sensei works on that gap at three moments:

1. **At the start**, one *Not said* line: the points the request leaves open. "Is the fee on the full amount or on what is still open? Does the customer's statement show it too?" Claude goes on and you answer if you know. It stops only when going on would be thrown away or is hard to undo, for example when the product already has that screen.
2. **On a screen**, it goes through the job once as its user and takes out every click, wait and second place that is only there for the software. A Preview button becomes a result that follows the hand.
3. **At the end**, *fresh eyes*: an agent that knows only your request and the result, not the reasons. Does it solve the real need, does the logic hold in awkward cases, what else uses the same data? At most three notes. Defects are fixed, a rule nobody decided comes back as a question you can send to the business as it is. Your answer is kept in `.sensei/lead.md` and not asked again. A few lines in one file, a refactor, or a small fix with its own test goes without this look, unless a business rule changes.

What only your lead knows has to come in once. Paste each remark to `/sensei:do` ("my lead asked what happens to the old ones"); `/sensei:setup lead` starts the list. A small trial of ours says where the value is: on the same new screen, the two versions that had the lead's five questions met 4.5 of them, the one without met 2. One run each, and a CLAUDE.md with the same questions scored as high as sensei. The questions do the work; sensei is there to collect them and to ask them. With the coach mode `deep`, Claude asks what *you* see before it shows its own list.

Seeing more costs time and tokens: in our test runs a medium change took about 15 seconds longer and cost about half as much again. The outside look runs next to your tests, so with slow tests you hardly wait for it. "just do it" skips all of it.

When Claude looks at your running app, it only opens, filters and scrolls: real records are read-only.

## Files sensei creates

| File | What it holds | Commit it? |
|---|---|---|
| `~/.claude/sensei/profile.md` | Your profile, levels, coach mode | No: personal |
| `~/.claude/sensei/journal.md` | Coach notes, and who saw each open point first | No: personal |
| `.sensei/config.json` | The project's commands | **Yes** |
| `.sensei/team.md` | How Claude works here, for everyone | **Yes** |
| `.sensei/lead.md` | How the business works, and the questions your lead asks. No names | **Yes** |
| `.sensei/taste.md` | The quality bar and the team's UX patterns | **Yes** |
| `.sensei/project.md` | Project map: layers, reference files, vocabulary, constraints | **Yes** |
| `.sensei/ui.md`, `.sensei/ref/` | UI building blocks and the golden screen | **Yes** |
| `.sensei/defects.md` | Escaped bugs and the guard each one got | **Yes** |
| `.sensei/look/` | Look specs (commit) and their screenshots (ignored) | Specs only |
| `.sensei/audit.md` | The latest audit | Optional |

## Using sensei with a team

To have Claude Code offer sensei to everyone who opens the repo, add this to the project's `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "sensei-marketplace": { "source": { "source": "github", "repo": "ridvanc/sensei" } }
  },
  "enabledPlugins": { "sensei@sensei-marketplace": true }
}
```

Commit `.sensei/`. Each developer runs `/sensei:setup` once; it skips what already exists.

- **Rules**: `/sensei:do rule: <rule>` adds a way of working to `team.md`; from the next conversation every developer's Claude follows it.
- **Patterns**: `/sensei:do learn from <a screen, a PR or a name>` writes what makes a teammate's work good into `taste.md`, even when they don't use Claude.
- **Several repos**: list the repo that holds the shared rules under `## Extends` in `team.md` and `taste.md`:

```markdown
## Extends
- ../shared-repo
```

## Update and uninstall

```bash
claude plugin marketplace update sensei-marketplace
claude plugin update sensei@sensei-marketplace
```

Restart Claude Code. To get new versions at startup, open `/plugin`, pick `sensei-marketplace` and choose Enable auto-update.

### Upgrading from 0.12 or older

Older versions installed git hooks that ran a commit gate and added a `Sensei-Verified` trailer to every commit, and optionally a status line. sensei no longer uses either. Run this once in each repo where you ran setup:

```
/sensei:setup cleanup
```

It takes only the `# sensei-gate` blocks out of the git hooks (your own hooks stay) and sensei's status line out of `~/.claude/settings.json` (a line you had before comes back). Keys an older setup wrote to `.sensei/config.json` are ignored; setup offers to drop them.

### Uninstall

Run `/sensei:setup cleanup` first if you used 0.12 or older, then:

```
/plugin uninstall sensei@sensei-marketplace
/plugin marketplace remove sensei-marketplace
rm -rf ~/.claude/sensei
```

## Developing sensei

The eval suite in `evals/` runs with Claude Code's own `claude plugin eval`; `python3 scripts/eval.py` runs it in one command and records the scores, turns and seconds per case in `evals/RESULTS.md`, one history line per run. The `speed` cases (`--tag speed`) fail when a small fix starts taking more turns, reads or a task list. Replies are judged by Sonnet, since the default judge failed some that plainly passed. Run it before a release and commit `RESULTS.md` with the change. Each run calls the model on your account.

## FAQ

**Does sensei check my work automatically?**
No. Since 0.13 it runs no hooks: it is a workflow Claude follows when you use its commands. If you want enforcement, put it in CI or in your own git hooks.

**Does sensei send my code anywhere?**
No. Markdown instructions and one Python script with only the standard library, no network calls. Your commands run locally, as you.

**Does it work with .NET, Java, Python, Go…?**
Yes. Setup recognizes .NET, Node, Python, Go and Rust; anything else you type in.

**Can I change the checklists?**
Fork and edit the files under `skills/*/references/`. For project rules, use `.sensei/team.md` and `.sensei/taste.md`.

---

MIT License · [Plan](PLAN.md)
